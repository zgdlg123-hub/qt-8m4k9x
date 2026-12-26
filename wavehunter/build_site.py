"""Wavehunter 独立选股看板生成器（与 libgojni.so 6+1 标签及 DefaultParams 对齐版）。

固定使用 DefaultParams（64 项默认参数），输出 7 个原版标签：
  1. 强趋势 (strong)     — screenStrong
  2. 稳健趋势 (steady)   — screenSteady (基于 screenStock 二浪回调)
  3. 观察池 (watch)      — watchRow (B1/B2/B3/C3/C4/D1a/D1b 七关明细)
  4. 妖股探测 (yaogu)    — screenYaogu (0~8 评分标签)
  5. 涨停追踪 (zt_pool)  — identifyZtPool + ztLimitRatio (分板块涨停幅度)
  6. 资金潮汐 (tidal)    — identifyTidal (BullStr/DistMa5/YangRatio/LianYang/Turnover20)
  7. 周线 RS (weekly_rs) — weeklyScreen (26 周涨幅全市场分位排名)
"""
import argparse
import json
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path
import pandas as pd
from screener.db import iter_daily_bars, load_manifest, load_stock_meta
from screener.indicators import add_ma, add_macd, to_weekly
from screener.strategies import base_filter


EXIT_STRATEGIES = {
    "strong": "多头趋势延续：止盈 +20% / 止损 -8% / 最长持有 20 日",
    "steady": "二浪蓄势后波段操作：止盈 +15% / 止损 -7% / 最长持有 20 日",
    "watch": "观察池参考口径：跌破回调低点 / -6% 硬止损 (StopHard) / 跌破一浪起点",
    "yaogu": "妖股波动大快进快出：止盈 +12% / 止损 -8% / 最长持有 10 日",
    "zt_pool": "追高型隔日策略：止盈 +6% / 止损 -5% / 最长持有 3 日",
    "tidal": "资金驱动隔日策略：止盈 +5% / 止损 -5% / 最长持有 3 日",
    "weekly_rs": "周线级别中线跟随：止盈 +25% / 止损 -10% / 最长持有 20 日",
}

TOP_LIMIT = 200


def load_default_params() -> dict:
    root = Path(__file__).parent / "config"
    return json.loads((root / "default_params.json").read_text(encoding="utf-8"))


def zt_limit_ratio(code: str, name: str) -> float:
    """分板块涨停幅度（对应 wavehunter.ztLimitRatio）。"""
    c = code.split(".")[0].strip()
    nm = (name or "").upper()
    if "ST" in nm:
        return 4.8
    if c.startswith(("300", "301", "688", "689")):
        return 19.5
    if c.startswith(("8", "4", "92")):
        return 29.0
    return 9.5


def _tx_symbol(code: str) -> str:
    c = code.split(".")[0].strip()
    if c.startswith(("6", "9")):
        return f"sh{c}"
    if c.startswith(("8", "4")):
        return f"bj{c}"
    return f"sz{c}"


def fetch_realtime_quotes(codes: list[str]) -> dict[str, dict]:
    """批量从腾讯行情接口 (qt.gtimg.cn) 拉取当天实时快照。"""
    quotes = {}
    batch_size = 80
    today_str = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d")
    for i in range(0, len(codes), batch_size):
        chunk = codes[i:i + batch_size]
        syms = ",".join(_tx_symbol(c) for c in chunk)
        url = f"https://qt.gtimg.cn/q={syms}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                text = resp.read().decode("gbk", errors="ignore")
            for line in text.strip().splitlines():
                if "=" not in line or '"' not in line:
                    continue
                body = line.split('"', 1)[1].rsplit('"', 1)[0]
                parts = body.split("~")
                if len(parts) < 38:
                    continue
                code = parts[2]
                price = float(parts[3] or 0)
                if price <= 0:
                    continue
                quotes[code] = {
                    "date": today_str,
                    "open": float(parts[5] or price),
                    "close": price,
                    "high": float(parts[33] or price),
                    "low": float(parts[34] or price),
                    "volume": float(parts[6] or 0),
                    "amount": float(parts[37] or 0) * 10000,
                    "turnover": float(parts[38] or 0) if len(parts) > 38 and parts[38] else 0.0,
                }
        except Exception:
            continue
    return quotes


def eval_watch_gates(df_ind: pd.DataFrame, p: dict) -> dict | None:
    """核心二浪回调 7 关检测（对应 wavehunter.screenStock / checkStock / watchRow）。"""
    win = int(p["window"])
    if len(df_ind) < max(win, 60):
        return None
    sub = df_ind.iloc[-win:].reset_index(drop=True)
    peak_idx = int(sub["high"].values.argmax())
    days_from_peak = len(sub) - 1 - peak_idx
    if days_from_peak < 1 or peak_idx < int(p["wave1_min"]):
        return None

    trough_start = max(0, peak_idx - int(p["trough_lookback"]))
    trough_rel = int(sub["low"].iloc[trough_start:peak_idx].values.argmin())
    trough_idx = trough_start + trough_rel
    w1_days = peak_idx - trough_idx
    if not (int(p["wave1_min"]) <= w1_days <= int(p["wave1_max"])):
        return None

    low_val = float(sub["low"].iloc[trough_idx])
    peak_val = float(sub["high"].iloc[peak_idx])
    if low_val <= 0 or peak_val <= low_val:
        return None

    gain = (peak_val - low_val) / low_val
    cur_close = float(sub["close"].iloc[-1])
    pb_low = float(sub["low"].iloc[peak_idx:].min())
    retrace = (peak_val - pb_low) / (peak_val - low_val)

    w1_vol = float(sub["volume"].iloc[trough_idx:peak_idx + 1].mean())
    pre_start = max(0, trough_idx - 20)
    pre_vol = float(sub["volume"].iloc[pre_start:trough_idx].mean()) if trough_idx > pre_start else w1_vol
    vol_expand = (w1_vol / pre_vol) if pre_vol > 0 else 1.0

    pb_vol = float(sub["volume"].iloc[peak_idx + 1:].mean()) if peak_idx + 1 < len(sub) else w1_vol
    pb_vol5 = float(sub["volume"].iloc[-min(5, days_from_peak):].mean())
    pb_vol_ratio = (pb_vol / w1_vol) if w1_vol > 0 else 1.0
    pb_vol5_ratio = (pb_vol5 / w1_vol) if w1_vol > 0 else 1.0

    under_start = max(0, trough_idx - int(p["macd_under_lookback"]))
    b1 = bool((sub["dif"].iloc[under_start:trough_idx + 1] < 0).any())
    b2 = bool((sub["dif"].iloc[trough_idx:peak_idx + 1] > 0).any())
    stable_n = int(p["stable_above0"])
    b3 = bool((sub["dif"].iloc[max(trough_idx, peak_idx - stable_n):peak_idx + 1] > 0).all())

    dif_now = float(sub["dif"].iloc[-1])
    dea_now = float(sub["dea"].iloc[-1])
    dif_tol = abs(peak_val) * float(p["dif_tol_rel"])
    dea_tol = abs(peak_val) * float(p["dea_tol_rel"])
    c3 = dif_now >= dif_tol
    c4 = dea_now >= dea_tol
    d1a = pb_vol_ratio <= float(p["pb_vol_cap"])
    d1b = pb_vol5_ratio <= float(p["pb_vol5_cap"])

    gates = [b1, b2, b3, c3, c4, d1a, d1b]
    passed = sum(1 for g in gates if g)
    return {
        "gain": gain,
        "w1_days": w1_days,
        "pb_days": days_from_peak,
        "retrace": retrace,
        "vol_expand": vol_expand,
        "pb_vol_ratio": pb_vol_ratio,
        "pb_vol5_ratio": pb_vol5_ratio,
        "b1": b1, "b2": b2, "b3": b3, "c3": c3, "c4": c4, "d1a": d1a, "d1b": d1b,
        "passed": passed,
        "dif": dif_now,
        "dea": dea_now,
        "close": cur_close,
        "w1_low": low_val,
        "w1_peak": peak_val,
    }


def run_all(vault_dir: str, out_dir: str = "docs", realtime: bool = False):
    p = load_default_params()
    manifest = load_manifest(vault_dir)
    names = load_stock_meta(vault_dir)

    rt_quotes = {}
    if realtime and names:
        print(f"[realtime] 正在批量拉取 {len(names)} 只股票实时快照...")
        rt_quotes = fetch_realtime_quotes(list(names.keys()))
        print(f"[realtime] 成功获取 {len(rt_quotes)} 只股票实时行情")

    tabs = {
        "strong": [],
        "steady": [],
        "watch": [],
        "yaogu": [],
        "zt_pool": [],
        "tidal": [],
        "weekly_rs": [],
    }
    rs_pool = []
    latest_date = ""
    total_stocks = 0

    for code, df in iter_daily_bars(vault_dir, limit=int(p["kline_days"])):
        total_stocks += 1
        code_short = code.split(".")[0].strip()

        if realtime and code_short in rt_quotes:
            q = rt_quotes[code_short]
            last_d = str(df["date"].iloc[-1])[:10]
            if q["date"] > last_d:
                df = pd.concat([df, pd.DataFrame([q])], ignore_index=True)
            elif q["date"] == last_d:
                for col in ("open", "high", "low", "close", "volume", "amount", "turnover"):
                    if col in df.columns:
                        df.iloc[-1, df.columns.get_loc(col)] = q[col]

        d_last = str(df["date"].iloc[-1])[:10]
        if d_last > latest_date:
            latest_date = d_last
        name = names.get(code, names.get(code_short, ""))

        if not base_filter(code, df, p):
            continue

        # 单次计算指标，供全部 7 个标签复用
        df_ind = add_macd(add_ma(df, (5, 10, 20, 30, 60)))
        cur, prev = df_ind.iloc[-1], df_ind.iloc[-2]
        cur_close = float(cur["close"])
        prev_close = float(prev["close"])
        w_df = to_weekly(df) if len(df) >= 135 else None

        # 1. 强趋势 (strong)
        win = int(p["st_newhigh_win"])
        if len(df_ind) >= max(win, 65):
            ma_up = all(cur[f"ma{w}"] > prev[f"ma{w}"] for w in (5, 10, 30, 60))
            if ma_up and cur["ma5"] > cur["ma10"] and cur["dif"] > 0 and cur["dea"] > 0:
                if (not p["st_strict"]) or (cur["ma10"] > cur["ma30"] > cur["ma60"]):
                    win_high = float(df_ind["high"].iloc[-win:].max())
                    if cur_close >= win_high * 0.995:
                        retrace = (win_high - cur_close) / win_high if win_high > 0 else 1.0
                        if retrace <= float(p["st_retrace_cap"]):
                            tabs["strong"].append({
                                "code": code, "name": name,
                                "close": round(cur_close, 2),
                                "retr60_pct": round(retrace * 100, 2),
                                "dif": round(float(cur["dif"]), 3),
                                "dea": round(float(cur["dea"]), 3),
                            })

        # 2. 稳健趋势 (steady) & 3. 观察池 (watch) —— 共用 screenStock 七关
        wr = eval_watch_gates(df_ind, p)
        if wr is not None:
            gain_pct = wr["gain"] * 100
            ret_pct = wr["retrace"] * 100
            if wr["gain"] >= float(p["gain_min"]) and wr["passed"] >= 4:
                tabs["watch"].append({
                    "code": code, "name": name,
                    "close": round(cur_close, 2),
                    "passed": f"{wr['passed']}/7",
                    "gain_pct": round(gain_pct, 1),
                    "w1_days": wr["w1_days"],
                    "pb_days": wr["pb_days"],
                    "retrace_pct": round(ret_pct, 1),
                    "vol_exp": round(wr["vol_expand"], 2),
                    "pb_vol": round(wr["pb_vol_ratio"], 2),
                    "gates": [k for k in ("B1", "B2", "B3", "C3", "C4", "D1a", "D1b") if wr[k.lower()]],
                })
            if (
                gain_pct >= float(p["sb_gain_min"])
                and float(p["sb_retrace_lo"]) <= ret_pct <= float(p["sb_retrace_hi"])
                and wr["pb_days"] >= int(p["sb_min_days"])
                and cur_close > float(prev["high"])
                and wr["passed"] >= 5
            ):
                tabs["steady"].append({
                    "code": code, "name": name,
                    "close": round(cur_close, 2),
                    "w1_gain_pct": round(gain_pct, 1),
                    "retrace_pct": round(ret_pct, 1),
                    "pb_days": wr["pb_days"],
                    "passed": f"{wr['passed']}/7",
                    "dif": round(wr["dif"], 3),
                })

        # 4. 妖股探测 (yaogu, 0~8 标签)
        if len(df_ind) >= int(p["yg_break_days"]) + 20:
            rd = int(p["yg_recent_days"])
            recent = df_ind.iloc[-rd:]
            base_vol = float(df_ind["volume"].iloc[-60:-rd].mean())
            if base_vol > 0:
                vol_mult = float(recent["volume"].max()) / base_vol
                if vol_mult >= float(p["yg_vol_mult"]):
                    hl = float(df_ind["low"].iloc[-120:].min())
                    hh = float(df_ind["high"].iloc[-120:].max())
                    pos = (cur_close - hl) / (hh - hl) if hh > hl else 1.0
                    low_rec = float(recent["low"].min())
                    surge = (cur_close - low_rec) / low_rec if low_rec > 0 else 0.0
                    if pos <= float(p["yg_max_pos"]) and float(p["yg_min_surge"]) <= surge <= float(p["yg_max_surge"]):
                        rec_pct = recent["close"].astype(float).pct_change() * 100
                        big_yang = int((rec_pct >= 5.0).sum())
                        tags = []
                        if pos <= 0.3:
                            tags.append("深度低位")
                        if vol_mult >= float(p["yg_vol_mult"]) * 1.5:
                            tags.append("巨量启动")
                        else:
                            tags.append("显著放量")
                        if big_yang >= 2:
                            tags.append("多次大阳")
                        elif big_yang == 1:
                            tags.append("大阳启动")
                        if cur_close >= float(df_ind["high"].iloc[-int(p["yg_break_days"]):-1].max()):
                            tags.append("平台突破")
                        if w_df is not None and len(w_df) >= 3 and w_df["dif"].iloc[-1] > w_df["dea"].iloc[-1]:
                            tags.append("周线共振" if w_df["dif"].iloc[-1] > 0 else "周线改善")
                        tabs["yaogu"].append({
                            "code": code, "name": name,
                            "close": round(cur_close, 2),
                            "score": len(tags),
                            "vol_mult": round(vol_mult, 2),
                            "pos": round(pos, 2),
                            "surge_pct": round(surge * 100, 1),
                            "tags": tags,
                        })

        # 5. 涨停追踪 (zt_pool + ztLimitRatio 分板块涨停幅度)
        zwin = int(p["zt_window"])
        if len(df_ind) >= zwin + 5:
            ratio = zt_limit_ratio(code, name)
            sub = df_ind.iloc[-(zwin + 1):].reset_index(drop=True)
            pct = sub["close"].astype(float).pct_change() * 100
            zt_mask = pct >= ratio
            if zt_mask.any():
                zt_idx = int(zt_mask[zt_mask].index[-1])
                peak = float(sub["high"].iloc[zt_idx:].max())
                pb = (peak - cur_close) / peak if peak > 0 else 0.0
                if pb <= float(p["zt_pullback_cap"]):
                    zt_vol = float(sub["volume"].iloc[zt_idx])
                    vr = float(sub["volume"].iloc[-1]) / zt_vol if zt_vol > 0 else 1.0
                    tabs["zt_pool"].append({
                        "code": code, "name": name,
                        "close": round(cur_close, 2),
                        "limit_pct": int(round(ratio)),
                        "zt_date": str(sub["date"].iloc[zt_idx])[:10],
                        "days_ago": len(sub) - 1 - zt_idx,
                        "zt_count": int(zt_mask.sum()),
                        "pullback_pct": round(pb * 100, 2),
                        "vol_ratio": round(vr, 2),
                    })

        # 6. 资金潮汐 (tidal —— 对齐 BullStr/DistMa5/YangRatio/LianYang/Turnover20)
        tdays = int(p["tidal_days"])
        if len(df_ind) >= max(tdays, 25):
            sub = df_ind.iloc[-tdays:]
            yang_mask = sub["close"].astype(float) > sub["open"].astype(float)
            yang_ratio = float(yang_mask.mean()) * 100
            # 连阳天数
            lian_yang = 0
            for flag in reversed(yang_mask.tolist()):
                if flag:
                    lian_yang += 1
                else:
                    break
            ok = True
            if p["tidal_yang"] and lian_yang < 1:
                ok = False
            if ok and p["tidal_lianyang"] and lian_yang < 2:
                ok = False
            if ok and p["tidal_mid_trend"] and cur_close <= float(cur["ma20"]):
                ok = False
            if ok:
                turn20 = float(sub["turnover"].fillna(0).sum()) if "turnover" in sub.columns else 0.0
                amt_avg = float(sub["amount"].fillna(0).mean()) if "amount" in sub.columns else 0.0
                if turn20 >= float(p["tidal_turnover"]) or (turn20 == 0 and amt_avg >= 3e8):
                    ma5, ma10, ma20 = float(cur["ma5"]), float(cur["ma10"]), float(cur["ma20"])
                    bull_str = sum(1 for cond in (cur_close > ma5, ma5 > ma10, ma10 > ma20, cur["dif"] > 0) if cond)
                    dist_ma5 = (cur_close - ma5) / ma5 * 100 if ma5 > 0 else 0.0
                    tabs["tidal"].append({
                        "code": code, "name": name,
                        "close": round(cur_close, 2),
                        "bull_str": f"{bull_str}/4",
                        "dist_ma5_pct": round(dist_ma5, 2),
                        "yang_ratio_pct": round(yang_ratio, 1),
                        "lian_yang": lian_yang,
                        "turnover20": round(turn20, 1),
                    })

        # 7. 周线 RS 候选池
        if w_df is not None and len(w_df) >= 27:
            c_now = float(w_df["close"].iloc[-1])
            c_prev = float(w_df["close"].iloc[-2])
            c_26w = float(w_df["close"].iloc[-27])
            if c_26w > 0:
                h_2w = float(w_df["high"].iloc[-2:].max())
                rs_pool.append({
                    "code": code, "name": name,
                    "ret_26w": (c_now - c_26w) / c_26w * 100,
                    "pb_2w": (h_2w - c_now) / h_2w * 100 if h_2w > 0 else 0.0,
                    "turn_up": c_now > c_prev,
                    "close": round(c_now, 2),
                })

    if rs_pool:
        rs_pool.sort(key=lambda x: x["ret_26w"])
        n = len(rs_pool)
        for i, item in enumerate(rs_pool):
            pctile = (i + 1) / n * 100
            if pctile >= float(p["rs_pctile"]) and item["pb_2w"] >= float(p["rs_pullback"]) and item["turn_up"]:
                tabs["weekly_rs"].append({
                    "code": item["code"], "name": item["name"],
                    "close": item["close"],
                    "rs_pctile": round(pctile, 1),
                    "ret_26w": round(item["ret_26w"], 2),
                    "pb_2w": round(item["pb_2w"], 2),
                })

    tabs["strong"].sort(key=lambda x: x["retr60_pct"])
    tabs["steady"].sort(key=lambda x: x["w1_gain_pct"], reverse=True)
    tabs["watch"].sort(key=lambda x: (x["passed"], x["gain_pct"]), reverse=True)
    tabs["yaogu"].sort(key=lambda x: (x["score"], x["vol_mult"]), reverse=True)
    tabs["zt_pool"].sort(key=lambda x: (x["zt_count"], -x["pullback_pct"]), reverse=True)
    tabs["tidal"].sort(key=lambda x: (x["bull_str"], x["turnover20"], x["yang_ratio_pct"]), reverse=True)
    tabs["weekly_rs"].sort(key=lambda x: x["rs_pctile"], reverse=True)

    counts = {k: len(v) for k, v in tabs.items()}
    for k in tabs:
        tabs[k] = tabs[k][:TOP_LIMIT]

    cst = timezone(timedelta(hours=8))
    now_cst = datetime.now(cst)
    today_str = now_cst.strftime("%Y-%m-%d")
    stale_warn = f"数据截止 {latest_date}（非今日）" if latest_date and latest_date < today_str and now_cst.weekday() < 5 else ""

    payload = {
        "generated_at": now_cst.strftime("%Y-%m-%d %H:%M:%S CST"),
        "latest_trade_date": latest_date,
        "stale_warn": stale_warn,
        "realtime_mode": realtime,
        "total_scanned": total_stocks,
        "exit_strategies": EXIT_STRATEGIES,
        "params": p,
        "counts": counts,
        "tabs": tabs,
        "manifest": manifest,
    }

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (out / "index.html").write_text(render_html(payload), encoding="utf-8")
    print(f"已生成 6+1 标签对齐版网站: {out / 'index.html'} (日期={latest_date}, 扫描={total_stocks}, 命中={counts})")


def render_html(payload: dict) -> str:
    data_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    warn_html = f'<span class="badge warn">{payload["stale_warn"]}</span>' if payload.get("stale_warn") else ""
    rt_badge = '<span class="badge rt">盘中实时模式</span>' if payload.get("realtime_mode") else ""
    html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Wavehunter 独立选股看板</title>
<style>
  :root { --bg:#0b1120; --card:#162032; --card2:#0f172a; --text:#e2e8f0; --muted:#94a3b8; --accent:#38bdf8; --ok:#22c55e; --warn:#f59e0b; --border:#273449; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--text); padding:18px; }
  .wrap { max-width:1240px; margin:0 auto; }
  header { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px; margin-bottom:16px; }
  h1 { margin:0; font-size:22px; }
  .badges { display:flex; flex-wrap:wrap; gap:8px; }
  .badge { font-size:12px; padding:4px 10px; border-radius:999px; background:var(--card); border:1px solid var(--border); color:var(--muted); }
  .badge b { color:var(--ok); }
  .badge.warn { border-color:var(--warn); color:var(--warn); }
  .badge.rt { border-color:var(--accent); color:var(--accent); }
  .panel { background:var(--card); border:1px solid var(--border); border-radius:12px; padding:14px; margin-bottom:14px; }
  .row { display:flex; flex-wrap:wrap; align-items:center; gap:8px; }
  button { background:var(--card2); color:var(--text); border:1px solid var(--border); border-radius:8px; padding:8px 14px; cursor:pointer; font-size:13px; transition:.15s; }
  button:hover { border-color:var(--accent); }
  button.active { background:var(--accent); color:#0b1120; border-color:var(--accent); font-weight:600; }
  button.primary { background:var(--ok); color:#0b1120; border-color:var(--ok); font-weight:600; }
  input[type=text], input[type=number] { background:var(--card2); color:var(--text); border:1px solid var(--border); border-radius:8px; padding:7px 10px; font-size:13px; }
  .strat-tip { font-size:12px; color:var(--warn); margin:8px 0 0; }
  .table-wrap { background:var(--card); border:1px solid var(--border); border-radius:12px; overflow-x:auto; }
  table { width:100%; border-collapse:collapse; font-size:13px; }
  th, td { padding:10px 12px; border-bottom:1px solid var(--border); text-align:left; white-space:nowrap; }
  th { color:var(--muted); font-weight:500; background:rgba(15,23,42,.6); }
  .empty { padding:32px; text-align:center; color:var(--muted); }
  .tag { display:inline-block; padding:2px 6px; margin-right:4px; border-radius:4px; background:rgba(56,189,248,.15); color:var(--accent); font-size:12px; }
  .grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(160px,1fr)); gap:8px; margin-top:10px; }
  .param-item { display:flex; flex-direction:column; gap:4px; font-size:12px; color:var(--muted); }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>Wavehunter 独立选股看板（固定默认指标）</h1>
    <div class="badges">
      <span class="badge">最新数据日期: <b>__LATEST_DATE__</b></span>
      __WARN_HTML__
      __RT_BADGE__
      <span class="badge">扫描股票: <b>__TOTAL_SCANNED__</b></span>
      <span class="badge">更新: __GENERATED_AT__</span>
    </div>
  </header>

  <div class="panel">
    <div class="row" id="stratTabs"></div>
    <div class="strat-tip" id="stratTip"></div>
    <div class="row" style="margin-top:10px;">
      <input type="text" id="kwInput" placeholder="输入股票代码或名称筛选..." style="min-width:220px;" />
      <label style="font-size:12px;color:var(--muted);">最低价 <input type="number" id="minPrice" step="0.5" style="width:76px;" value="0"></label>
      <button class="primary" onclick="render()">立即筛选</button>
      <button onclick="document.getElementById('paramBox').hidden=!document.getElementById('paramBox').hidden">查看固定参数 (64)</button>
    </div>
    <div id="paramBox" hidden>
      <div class="grid" id="paramGrid"></div>
    </div>
  </div>

  <div class="table-wrap"><div id="tableBox"></div></div>
</div>
<script>
const DATA = __DATA_JSON__;
const STRATS = [
  ["strong", "强趋势"],
  ["steady", "稳健趋势"],
  ["watch", "观察池"],
  ["yaogu", "妖股探测"],
  ["zt_pool", "涨停追踪"],
  ["tidal", "资金潮汐"],
  ["weekly_rs", "周线 RS"],
];
let curStrat = "strong";

function render() {
  const counts = DATA.counts || {};
  document.getElementById("stratTabs").innerHTML = STRATS.map(([k,label]) =>
    `<button class="${k===curStrat?'active':''}" onclick="curStrat='${k}';render()">${label} (${counts[k] ?? 0})</button>`
  ).join("");
  document.getElementById("stratTip").textContent = "参考出场口径：" + ((DATA.exit_strategies||{})[curStrat] || "");

  document.getElementById("paramGrid").innerHTML = Object.entries(DATA.params || {}).map(([k,v]) =>
    `<div class="param-item"><span>${k}</span><input type="text" value="${v}" readonly></div>`
  ).join("");

  const kw = (document.getElementById("kwInput").value || "").trim().toLowerCase();
  const minPrice = parseFloat(document.getElementById("minPrice").value || "0") || 0;
  let rows = ((DATA.tabs || {})[curStrat] || []).filter(r => {
    if (kw && !String(r.code).toLowerCase().includes(kw) && !String(r.name||"").toLowerCase().includes(kw)) return false;
    if (minPrice > 0 && r.close !== undefined && Number(r.close) < minPrice) return false;
    return true;
  });

  const box = document.getElementById("tableBox");
  if (!rows.length) {
    box.innerHTML = `<div class="empty">当前条件下暂无命中股票</div>`;
    return;
  }
  const cols = Object.keys(rows[0]);
  box.innerHTML = `<table><thead><tr>${cols.map(c=>`<th>${c}</th>`).join("")}</tr></thead><tbody>` +
    rows.map(r => `<tr>${cols.map(c => {
      const val = r[c];
      if (Array.isArray(val)) return `<td>${val.map(t=>`<span class="tag">${t}</span>`).join("")}</td>`;
      return `<td>${val ?? ""}</td>`;
    }).join("")}</tr>`).join("") + `</tbody></table>`;
}
render();
</script>
</body>
</html>"""
    return (
        html.replace("__LATEST_DATE__", payload["latest_trade_date"] or "未知")
            .replace("__WARN_HTML__", warn_html)
            .replace("__RT_BADGE__", rt_badge)
            .replace("__TOTAL_SCANNED__", str(payload["total_scanned"]))
            .replace("__GENERATED_AT__", payload["generated_at"])
            .replace("__DATA_JSON__", data_json)
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", required=True, help="只读 Parquet 数据库目录")
    ap.add_argument("--out", default="docs", help="静态网站输出目录")
    ap.add_argument("--realtime", action="store_true", help="开启腾讯盘中实时行情快照拼接")
    args = ap.parse_args()
    run_all(args.vault, args.out, realtime=args.realtime)
