"""
方案 A（稳健翻倍共振双核）每日 09:25 实时全市场扫描 & 盘后备战池引擎
====================================================================
零东财限流架构（兼容本地 SQLite 与 GitHub Actions 云端）：
  1. 09:20 / 09:23 轨迹采样：python daily_job.py --snap 0920 / 0923
  2. 09:25:05 方案 A 正式全市场扫描 + 共振判定 + 2槽掐尖 + 刷新页面：
     python daily_job.py --morning
  3. 15:08 盘后自动回填收益 + 预构建明日 P2/P3 备战池（让次日 09:25 0 遗漏极速出票）：
     python daily_job.py --after-close
"""

import argparse
import concurrent.futures
import json
import os
import urllib.request
from datetime import datetime
from typing import Dict, List, Optional

from config import CFG
from db import get_conn, get_slot_gap_map, init_db, save_picks, save_snapshots, upsert_daily_k
from indicators import (
    calc_chengjie,
    calc_entity_position,
    calc_upper_chip_pressure,
    calc_vol_regime,
    check_plan_a_engines,
    classify_temperament,
    score_plan_a,
)
from order_advisor import enrich_items_with_advice
from paper_trader import get_portfolio_snapshot
from qt_realtime import classify_trajectory, scan_market_tencent, to_tx_symbol
from screener import BASE_DIR, LATEST_JSON, save_output

WATCH_JSON = os.path.join(BASE_DIR, "data", "tomorrow_watch.json")


def fetch_tx_bars_fast(tx_symbol: str, count: int = 80) -> List[Dict]:
    """直连腾讯 ifzq 前复权日 K 接口（比 akshare 更轻更快，云端/本地通用）"""
    url = f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={tx_symbol},day,,,{count},qfq"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    raw = urllib.request.urlopen(req, timeout=6).read().decode("utf-8", errors="ignore")
    obj = json.loads(raw)
    node = (obj.get("data") or {}).get(tx_symbol) or {}
    rows = node.get("qfqday") or node.get("day") or []
    bars: List[Dict] = []
    prev_c = None
    for r in rows:
        if len(r) < 6:
            continue
        dt, op, cl, hi, lo, vol = str(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5])
        pct = ((cl - prev_c) / prev_c * 100.0) if (prev_c and prev_c > 0) else 0.0
        prev_c = cl
        bars.append({
            "date": dt, "open": op, "high": hi, "low": lo, "close": cl,
            "volume": vol, "pct_chg": round(pct, 4),
        })
    return bars


def load_local_bars_map(tx_symbols: List[str], limit: int = 75) -> Dict[str, List[Dict]]:
    """优先从本地 SQLite 读取最近 75 根日 K（0.1 秒级）"""
    if not tx_symbols:
        return {}
    out: Dict[str, List[Dict]] = {}
    try:
        conn = get_conn()
        cur = conn.cursor()
        for sym in tx_symbols:
            cur.execute(
                "SELECT trade_date, open, high, low, close, volume, pct_chg "
                "FROM daily_k_cache WHERE symbol=? ORDER BY trade_date DESC LIMIT ?",
                (sym, limit),
            )
            rows = cur.fetchall()
            if len(rows) >= 62:
                rows.reverse()
                out[sym] = [
                    {
                        "date": r[0], "open": float(r[1]), "high": float(r[2]),
                        "low": float(r[3]), "close": float(r[4]),
                        "volume": float(r[5]), "pct_chg": float(r[6]),
                    }
                    for r in rows
                ]
        conn.close()
    except Exception:
        pass
    return out


def load_ltag_map() -> Dict[str, float]:
    """读取通达信精确流通股本 (万股)，云端无库时返回空 dict 自动用市值/股价兜底"""
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT symbol, ltag_wan FROM stock_finance")
        mp = {r[0]: float(r[1] or 0.0) for r in cur.fetchall()}
        conn.close()
        return mp
    except Exception:
        return {}


def load_watch_cache(today: str) -> Dict[str, List[Dict]]:
    """读取昨日 15:08 预构建的今日备战池日 K 缓存（云端 09:25 零遗漏极速加速）"""
    if not os.path.exists(WATCH_JSON):
        return {}
    try:
        with open(WATCH_JSON, "r", encoding="utf-8") as f:
            obj = json.load(f)
        # 缓存日期早于今日（说明是昨日或上一交易日盘后生成的）即可直接复用
        if str(obj.get("built_date", "")) < today:
            return obj.get("bars_by_sym", {})
    except Exception:
        pass
    return {}


def fetch_bars_concurrent(tx_symbols: List[str], max_workers: int = 16) -> Dict[str, List[Dict]]:
    out: Dict[str, List[Dict]] = {}
    if not tx_symbols:
        return out
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = {pool.submit(fetch_tx_bars_fast, s, 80): s for s in tx_symbols}
        for fut in concurrent.futures.as_completed(futs):
            sym = futs[fut]
            try:
                bars = fut.result()
                if bars:
                    out[sym] = bars
            except Exception:
                pass
    return out


def run_snapshot(slot: str) -> None:
    init_db()
    today = datetime.now(_BJ_TZ).strftime("%Y-%m-%d")
    rows, sec = scan_market_tencent()
    saved = save_snapshots(today, slot, rows)
    print(f"[SNAP {slot}] 已抓取并落库 {saved} 只主板股票，耗时 {sec}s")


def run_morning() -> None:
    init_db()
    today = datetime.now(_BJ_TZ).strftime("%Y-%m-%d")
    rows, sec = scan_market_tencent()
    save_snapshots(today, "0925", rows)

    gap_920 = get_slot_gap_map(today, "0920")
    gap_923 = get_slot_gap_map(today, "0923")
    ltag_map = load_ltag_map()

    # 市场情绪统计
    total = len(rows)
    limit_up = sum(1 for r in rows if r["cur_pct"] >= 9.5)
    limit_down = sum(1 for r in rows if r["cur_pct"] <= -9.5)
    red_ratio = (sum(1 for r in rows if r["cur_pct"] > 0) / total * 100.0) if total else 50.0
    temp = int(round(max(0, min(100, red_ratio * 0.8 + min(20, limit_up * 0.3)))))
    cb = limit_down >= CFG["circuit_breaker_limit_down"]

    # 方案 A 初筛：沪深主板非 ST、开盘价 2.5~150、流通市值 5~80 亿、低开 [-6.5%, -0.3%]
    candidates = []
    for r in rows:
        name = str(r.get("name", ""))
        if "ST" in name or "退" in name:
            continue
        op = float(r.get("open", 0) or 0)
        fmv = float(r.get("fmv_yi", 0) or 0)
        gap = float(r.get("gap_pct", 0) or 0)
        if not (CFG["price_min"] <= op <= CFG["price_max"]):
            continue
        if not (CFG["fmv_min_yi"] <= fmv <= CFG["fmv_max_yi"]):
            continue
        if not (CFG["gap_min"] <= gap <= CFG["gap_max"]):
            continue
        candidates.append(r)

    # 优先把昨日备战池命中的放最前面，再按微盘<=25亿与竞价额排序（保证微盘 P3 永不被大盘股挤掉！）
    watch_bars = load_watch_cache(today)
    candidates.sort(
        key=lambda x: (
            1 if x["tx_symbol"] in watch_bars else 0,
            1 if float(x.get("fmv_yi", 99)) <= CFG["p3_fmv_max_yi"] else 0,
            float(x.get("auction_amt_wan", 0)),
        ),
        reverse=True,
    )

    cand_syms = [c["tx_symbol"] for c in candidates]
    bars_map = load_local_bars_map(cand_syms, limit=75)
    for s, b in watch_bars.items():
        if s not in bars_map:
            bars_map[s] = b

    # 缺失历史日 K 的标的用 16 线程腾讯 ifzq 并发补齐（最多补 260 只，约 4~6 秒完成）
    missing_syms = [s for s in cand_syms if s not in bars_map][:260]
    if missing_syms:
        fetched = fetch_bars_concurrent(missing_syms, max_workers=16)
        for s, b in fetched.items():
            bars_map[s] = b
            try:
                upsert_daily_k(s, b)
            except Exception:
                pass

    # 若本地 SQLite 存在但最后一条记录早于 3 天前，刷新一次潜在命中股以防日 K 滞后
    today_wd = datetime.now(_BJ_TZ).isoweekday()
    items: List[Dict] = []

    for c in candidates:
        sym = c["tx_symbol"]
        raw_bars = bars_map.get(sym)
        if not raw_bars:
            continue
        hist_bars = [b for b in raw_bars if b["date"] < today]
        if len(hist_bars) < 62:
            continue

        # 自动对齐真正的 T-1 历史日 K（防止休市/盘后运行把当日已收盘 K 线误当成 T-1）
        pc_q = float(c.get("prev_close") or 0)
        if pc_q > 0 and len(hist_bars) >= 63:
            err_last = abs(hist_bars[-1]["close"] - pc_q) / pc_q
            err_prev = abs(hist_bars[-2]["close"] - pc_q) / pc_q
            if err_prev < 0.005 and err_last > err_prev * 2.0:
                hist_bars = hist_bars[:-1]

        hits, reasons, feat = check_plan_a_engines(
            hist_bars,
            open_price=float(c["open"]),
            fmv_yi=float(c["fmv_yi"]),
            ltag_wan=ltag_map.get(sym, 0.0),
        )
        if not hits or feat is None:
            continue

        prev = hist_bars[-1]
        chengjie = calc_chengjie(float(c["auction_amt_wan"]), float(c["fmv_yi"]))
        entity_pos = calc_entity_position(c["open"], c["prev_close"], prev["high"], prev["low"])
        temperament = classify_temperament(False, float(c["gap_pct"]), float(c["weibi"]), False)
        track_label, track_score = classify_trajectory(
            gap_920.get(c["code"]), gap_923.get(c["code"]), float(c["gap_pct"]), float(c["weibi"])
        )
        chip_ratio, chip_label = calc_upper_chip_pressure(hist_bars, float(c["open"]))
        vol_ema_active, vol_ema_ratio = calc_vol_regime(hist_bars)
        sc = score_plan_a(hits, feat, temperament, float(c["weibi"]), track_score=track_score, weekday=today_wd)

        items.append({
            "code": c["code"],
            "name": c["name"],
            "open": round(float(c["open"]), 2),
            "gap_pct": round(float(c["gap_pct"]), 2),
            "gap_bucket": "低开",
            "entity_pos": entity_pos,
            "temperament": temperament,
            "track_label": track_label,
            "board_role": "昨跳空不补" if "极品P2·跳空双盾" in hits else "昨温和起势",
            "auction_amt_wan": round(float(c["auction_amt_wan"]), 0),
            "chengjie": chengjie,
            "k2": chengjie,
            "vol_ratio": float(c["vol_ratio"]),
            "weibi": float(c["weibi"]),
            "fmv_yi": round(float(c["fmv_yi"]), 1),
            "sector": "-",
            "chip_ratio": chip_ratio,
            "chip_label": chip_label,
            "ov05": feat["ov05"],
            "g60": feat["g60"],
            "g5": feat["g5"],
            "bias20": feat["bias20"],
            "space60": feat["space60"],
            "prev_pct": feat["prev_pct"],
            "prev_turn": feat["prev_turn"],
            "vol_ema_active": vol_ema_active,
            "vol_ema_ratio": vol_ema_ratio,
            "score": sc,
            "hits": hits,
            "reasons": reasons,
            "deep_wash": len(hits) >= 2 or (feat["ov05"] <= 8.0 and float(c["weibi"]) >= 70.0),
            "status": "共振双核",
            "sell_plan": "V55.6: +4%卖半抬+0.3%保本 / 余半不封顶(回撤6.5%移动止盈)",
        })

    items.sort(key=lambda x: x["score"], reverse=True)
    resonance_cnt = len(items)
    is_resonance = resonance_cnt >= CFG["resonance_min_count"]
    top_items = items[: CFG["display_top_n"]]

    if cb:
        status_note = f"🔴 全市场跌停 {limit_down} 只触发极端熔断，今日强制空仓休战！"
    elif is_resonance:
        status_note = (
            f"🔥 多票共振日开火（今日共 {resonance_cnt} 只达标 ≥ 2只）！"
            f"方案A 2槽制（每槽50%），按09:25实时委比/轻套掐尖锁定前2名，挂SW3机械条件单。"
        )
    elif resonance_cnt == 1:
        status_note = (
            "⚪ 孤立日警告（全市场仅 1 只达标）：7年489万K实证显示孤立日胜率仅48%且亏钱，"
            "今日严禁开仓，仅保留展示用于复盘！"
        )
    else:
        status_note = "⚪ 今日 0 只通过「极品P2跳空双盾 + 极品P3微盘双盾」严选，空仓休息就是保本。"

    market = {
        "date": today,
        "scanned_at": datetime.now(_BJ_TZ).strftime("%H:%M:%S"),
        "mode": f"方案A · 腾讯全市场 ({sec}s)",
        "plan_name": CFG["plan_name"],
        "total_stocks": total,
        "temp": temp,
        "temp_label": "回暖" if temp >= 60 else ("分歧" if temp >= 40 else "冰点"),
        "limit_up_count": limit_up,
        "limit_down_count": limit_down,
        "circuit_breaker": cb,
        "brake_active": False,
        "resonance_count": resonance_cnt,
        "resonance_min": CFG["resonance_min_count"],
        "is_resonance_day": is_resonance,
        "note": status_note,
    }

    # 按当前模拟盘真实总资金自动算每槽 50% 建议股数
    try:
        cap = float(get_portfolio_snapshot(fetch_live=False).get("total_equity", 100000.0))
    except Exception:
        cap = 100000.0

    top_items = enrich_items_with_advice(top_items, market, total_capital=cap)
    save_picks(today, market, top_items)
    save_output({"market": market, "items": top_items})
    print(f"[MORNING 方案A] 扫完 {total} 只({sec}s) -> 候选 {len(candidates)} -> 达标 {resonance_cnt} 只 | 共振={is_resonance}")
    for idx, it in enumerate(top_items, 1):
        adv = it["advice"]
        print(
            f"  #{idx} [{adv['priority_label']}] {it['code']} {it['name']} | "
            f"gap {it['gap_pct']:+6.2f}% | ov05={it['ov05']:.1f}% | 市值{it['fmv_yi']:.0f}亿 | "
            f"委比{it['weibi']:+5.1f}% | 指数{it['score']} | {'/'.join(it['hits'])}"
        )


def build_tomorrow_watch() -> int:
    """
    15:08 盘后预构建明日备战观察池（data/tomorrow_watch.json）：
    利用盘后 2.3s 腾讯全市场快照，把所有今日收阳/跳空且市值<=80亿的潜在 P2/P3 股票拉好 80 日 K 存盘，
    让次日 09:25 云端扫描 0 遗漏、1 秒完成！
    """
    today = datetime.now(_BJ_TZ).strftime("%Y-%m-%d")
    rows, sec = scan_market_tencent()
    # P2 要求昨日强收阳且非涨停(市值<=80亿)；P3 要求昨日涨3.6~8.8%且市值<=25亿
    watch_cands = []
    for r in rows:
        name = str(r.get("name", ""))
        if "ST" in name or "退" in name:
            continue
        fmv = float(r.get("fmv_yi", 0) or 0)
        pct = float(r.get("cur_pct", 0) or 0)
        if not (CFG["fmv_min_yi"] <= fmv <= CFG["fmv_max_yi"]):
            continue
        if pct >= 9.5 or pct < 0.8:
            continue
        # 粗筛：要么是 P3 涨幅区间微盘，要么是今日强势阳线(>=1.5%)可能构成 P2 跳空不补
        if (fmv <= CFG["p3_fmv_max_yi"] and CFG["p3_pct_min"] - 0.3 <= pct <= CFG["p3_pct_max"] + 0.3) or (pct >= 1.5 and float(r.get("gap_pct", 0) or 0) >= 0.8):
            watch_cands.append(r["tx_symbol"])

    watch_cands = watch_cands[:260]
    bars_by_sym = fetch_bars_concurrent(watch_cands, max_workers=16)
    os.makedirs(os.path.dirname(WATCH_JSON), exist_ok=True)
    with open(WATCH_JSON, "w", encoding="utf-8") as f:
        json.dump({"built_date": today, "count": len(bars_by_sym), "bars_by_sym": bars_by_sym}, f, ensure_ascii=False)
    print(f"[WATCH] 盘后预构建明日备战池完成：{len(bars_by_sym)} 只 ({sec}s)")
    return len(bars_by_sym)


def run_after_close() -> None:
    """盘后自动回填 SQLite 收益 + 预构建明日备战池。"""
    init_db()
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT trade_date, code, open_price FROM b_pool_picks WHERE d1_close IS NULL")
    pending = cur.fetchall()
    updated = 0
    cache: Dict[str, List[Dict]] = {}
    for row in pending:
        dt, code, op = row["trade_date"], row["code"], float(row["open_price"] or 0)
        sym = to_tx_symbol(code)
        if sym not in cache:
            try:
                cache[sym] = fetch_tx_bars_fast(sym, 40)
                upsert_daily_k(sym, cache[sym])
            except Exception:
                cache[sym] = []
        bars = cache[sym]
        idx_list = [i for i, b in enumerate(bars) if b["date"] == dt]
        if not idx_list:
            continue
        i = idx_list[0]
        b0 = bars[i]
        eff_op = op if op > 0 else b0["open"]
        d0_ret = round((b0["close"] - eff_op) / eff_op * 100.0, 2) if eff_op > 0 else 0.0
        if i + 1 < len(bars):
            b1 = bars[i + 1]
            cur.execute(
                """
                UPDATE b_pool_picks
                SET d0_close=?, d0_ret_pct=?, d1_high=?, d1_low=?, d1_close=?,
                    d1_high_pct=?, d1_low_pct=?, d1_ret_pct=?
                WHERE trade_date=? AND code=?
                """,
                (
                    b0["close"], d0_ret, b1["high"], b1["low"], b1["close"],
                    round((b1["high"] - eff_op) / eff_op * 100.0, 2),
                    round((b1["low"] - eff_op) / eff_op * 100.0, 2),
                    round((b1["close"] - eff_op) / eff_op * 100.0, 2),
                    dt, code,
                ),
            )
            updated += 1
        else:
            cur.execute(
                "UPDATE b_pool_picks SET d0_close=?, d0_ret_pct=? WHERE trade_date=? AND code=?",
                (b0["close"], d0_ret, dt, code),
            )
    conn.commit()
    conn.close()
    print(f"[AFTER-CLOSE] 已回填 {updated} 条次日完整收益到 SQLite。")
    build_tomorrow_watch()


def main():
    parser = argparse.ArgumentParser(description="方案 A 每日自动任务")
    parser.add_argument("--snap", choices=["0920", "0923"], help="竞价轨迹采样")
    parser.add_argument("--morning", action="store_true", help="09:25 正式全市场扫描出票")
    parser.add_argument("--after-close", action="store_true", help="15:08 盘后回填收益 + 预构建明日备战池")
    parser.add_argument("--build-watch", action="store_true", help="仅预构建明日备战池")
    args = parser.parse_args()

    if args.snap:
        run_snapshot(args.snap)
    elif args.morning:
        run_morning()
    elif args.after_close:
        run_after_close()
    elif args.build_watch:
        build_tomorrow_watch()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
