"""Wavehunter 选股器命令行入口。"""
import argparse
import json
from pathlib import Path
from screener.db import load_stock_list, load_daily_bars
from screener.strategies import base_filter, screen_strong, screen_steady, screen_yaogu, weekly_rs_metrics


def load_params(preset: str) -> dict:
    root = Path(__file__).parent / "config"
    params = json.loads((root / "default_params.json").read_text(encoding="utf-8"))
    presets = json.loads((root / "presets.json").read_text(encoding="utf-8"))
    if preset not in presets:
        raise ValueError(f"未知预设: {preset}，可选: {list(presets)}")
    params.update(presets[preset]["overrides"])
    return params


def run(db_path: str, preset: str):
    p = load_params(preset)
    stocks = load_stock_list(db_path)
    strong, steady, yaogu, rs_pool = [], [], [], []

    for s in stocks:
        code, name = s["code"], s.get("name", "")
        df = load_daily_bars(db_path, code, limit=p["kline_days"])
        if not base_filter(code, df, p):
            continue

        if r := screen_strong(df, p):
            strong.append({"code": code, "name": name, **r})
        if r := screen_steady(df, p):
            steady.append({"code": code, "name": name, **r})
        if r := screen_yaogu(df, p):
            yaogu.append({"code": code, "name": name, **r})
        if r := weekly_rs_metrics(df):
            rs_pool.append({"code": code, "name": name, **r})

    # 周线强度 RS 分位排名筛选
    weekly_hits = []
    if rs_pool:
        rs_pool.sort(key=lambda x: x["ret_26w"])
        n = len(rs_pool)
        for i, item in enumerate(rs_pool):
            pctile = (i + 1) / n * 100
            if pctile >= p["rs_pctile"] and item["pb_2w"] >= p["rs_pullback"] and item["turn_up"]:
                weekly_hits.append({**item, "rs_pctile": round(pctile, 1)})

    print(f"=== 预设: {preset} ===")
    print(f"强趋势 ({len(strong)}): {strong[:10]}")
    print(f"稳健趋势 ({len(steady)}): {steady[:10]}")
    print(f"妖股探测 ({len(yaogu)}): {yaogu[:10]}")
    print(f"周线 RS ({len(weekly_hits)}): {weekly_hits[:10]}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Wavehunter 选股器")
    parser.add_argument("--db", required=True, help="你的每日更新 SQLite 数据库路径")
    parser.add_argument("--preset", default="standard", help="预设: standard / oscillation / weak_strict / extreme_defense")
    args = parser.parse_args()
    run(args.db, args.preset)
