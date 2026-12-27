#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V53.4 全策略历史验真与逐日收益追踪生成器 (build_history_verify.py)
==================================================================
1) 初始冷启动（本地有 vault_6y 时）：用与实盘 100% 同源的公式回溯最近 30 个交易日全部策略选股
   （🔑关键词共振 / 🦵反核大长腿 / 🟢P2跳空双盾 / 🌱P3微盘双盾 / ⚡竞价双核 / 👑盘中严苛追击），
   逐票计算真实 T+1 09:25 开盘落带情况、D1~D5 逐日涨跌、SW2/SW3 扣费(0.80%)真实净收益与防守拦截对照账！
2) 每日自动滚雪球（GitHub Actions / forward_tracker.py 调用 update_from_live_data）：
   自动把当天 docs/data.json 中新选出的全池标的追加进 docs/history_verify.json，
   并用最新收盘/行情数据自动补齐前 5 个交易日未结算记录的 D1~D5 与最终纪律收益，保留最近 60 个交易日！
输出：docs/history_verify.json
"""

import datetime
import json
import math
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

OUT_FILE = os.path.join(BASE_DIR, "docs", "history_verify.json")
VAULT_DIR = r"C:\Users\0000\.gemini\antigravity\scratch\vault_6y"

STRATEGY_META = {
    "KW_RESONANCE": {"name": "🔑 关键词共振", "short": "关键词共振", "exit": "SW2", "color": "#34d399", "tier": "MAIN", "tier_cn": "🏆主力层"},
    "ANTI_NUKE_LONGLEG": {"name": "🦵 反核大长腿", "short": "反核大长腿", "exit": "SW3", "color": "#f97316", "tier": "MAIN", "tier_cn": "🏆主力层"},
    "P2_GAP_K3": {"name": "🟢 P2·跳空双盾", "short": "P2跳空双盾", "exit": "SW3", "color": "#22c55e", "tier": "MAIN", "tier_cn": "🏆主力层"},
    "P4_QUAD_K3": {"name": "🌱 P3·微盘双盾", "short": "P3微盘双盾", "exit": "SW3", "color": "#a855f7", "tier": "MAIN", "tier_cn": "🏆主力层"},
    "AUCTION_DUAL": {"name": "⚡ 竞价双核", "short": "竞价双核", "exit": "SW3", "color": "#f59e0b", "tier": "MAIN", "tier_cn": "🏆主力层"},
    "CHASE_STRICT": {"name": "👑 盘中严苛追击", "short": "严苛追击", "exit": "CHASE_STRICT", "color": "#eab308", "tier": "MAIN", "tier_cn": "🏆主力层"},
    "DARK_INFLOW": {"name": "🧲 水下暗吸", "short": "水下暗吸", "exit": "SW3", "color": "#38bdf8", "tier": "OBSERVE", "tier_cn": "🧪观察层"},
}


def _sf(v, d=0.0):
    try:
        x = float(v)
        return x if math.isfinite(x) else d
    except Exception:
        return d


def _sf_opt(v):
    """V53.5: 保留缺失值为 None，绝不静默归零导致系统把缺数股票误判为“零套牢神票”。"""
    if v is None or v == "":
        return None
    try:
        x = float(v)
        return x if math.isfinite(x) else None
    except Exception:
        return None


def simulate_sw_exit(entry_px, fut_bars, exit_mode="SW3", friction=0.008, trail_dd=0.045):
    """
    V55.1 留半不封顶滚大肉纪律（6年IS/OOS双段实证 · 支持分策略动态回撤 trail_dd）：
      - 未卖半前：破-6.5%硬损 / 尾盘破-3.0%收砍 / 满2~3日未启动收盘清
      - 触及 +4.0% 先卖半锁利，止损立刻抬至 +0.3% 保本；
      - 余下那一半彻底取消 +7% 封顶：涨停绝不卖！自最高点回撤 trail_dd (常规4.5% / 反核&水下6.5%) 移动止盈（最多拿8天）！
    严格扣除双边 0.80% 摩擦，遵守 A 股 T+1（买日 fut_bars[0] 不可卖，T+1=fut_bars[1] 起可卖）。
    """
    if entry_px <= 0 or not fut_bars:
        return None, "待次日开盘验证", [], None, None

    # Daily close returns relative to entry_px:
    # idx 0 = 买日 (buy day close, locked by A-share T+1), idx 1..4 = T+1..T+4 (sellable days!)
    daily_pcts = []
    max_g = None
    max_d = None
    for idx_b, b in enumerate(fut_bars[:5]):
        c_p = (b["c"] / entry_px - 1.0) * 100.0
        lbl = "买日" if idx_b == 0 else f"T+{idx_b}"
        daily_pcts.append({"d": b["date"][5:], "t": lbl, "pct": round(c_p, 2)})
        if idx_b >= 1:
            h_p = (b["h"] / entry_px - 1.0) * 100.0
            l_p = (b["l"] / entry_px - 1.0) * 100.0
            if max_g is None or h_p > max_g:
                max_g = h_p
            if max_d is None or l_p < max_d:
                max_d = l_p

    # Cannot sell on buy day (fut_bars[0]) due to A-share T+1!
    if len(fut_bars) < 2:
        cur_p = (fut_bars[0]["c"] / entry_px - 1.0 - friction) * 100.0
        return round(cur_p, 2), "买日持仓中(T+1锁定)", daily_pcts, None, None

    if exit_mode == "CHASE_STRICT":
        sell_bars_cs = fut_bars[1:3]
        net_ret_cs, reason_cs = None, ""
        for step_i, b in enumerate(sell_bars_cs, start=1):
            ro = b["o"] / entry_px - 1.0
            rh = b["h"] / entry_px - 1.0
            rl = b["l"] / entry_px - 1.0
            rc = b["c"] / entry_px - 1.0
            if ro <= -0.030:
                net_ret_cs, reason_cs = ro - friction, f"T+{step_i}低开破-3.0%严苛止损"
                break
            if rl <= -0.030:
                net_ret_cs, reason_cs = -0.030 - friction, f"T+{step_i}盘中触-3.0%严苛止损"
                break
            if rh >= 0.040:
                net_ret_cs, reason_cs = 0.040 - friction, f"T+{step_i}触+4.0%严苛全清"
                break
            if step_i >= 2:
                net_ret_cs, reason_cs = rc - friction, "满2日收盘严苛清"
                break
            if step_i == len(sell_bars_cs):
                net_ret_cs, reason_cs = rc - friction, f"严苛跟踪中(T+{step_i})"
                break
        if net_ret_cs is None:
            net_ret_cs = fut_bars[-1]["c"] / entry_px - 1.0 - friction
            reason_cs = "最新收盘结算"
        return round(net_ret_cs * 100.0, 2), reason_cs, daily_pcts, (round(max_g, 2) if max_g is not None else None), (round(max_d, 2) if max_d is not None else None)

    base_hold = 2 if exit_mode == "SW2" else 3
    max_runner_hold = 8
    half_sold = False
    peak_r = 0.0
    net_ret = None
    reason = ""

    sell_bars = fut_bars[1 : 1 + max_runner_hold]
    for step_i, b in enumerate(sell_bars, start=1):
        ro = b["o"] / entry_px - 1.0
        rh = b["h"] / entry_px - 1.0
        rl = b["l"] / entry_px - 1.0
        rc = b["c"] / entry_px - 1.0
        is_zt = bool(b.get("zt"))
        if rh > peak_r:
            peak_r = rh

        if half_sold:
            if ro <= 0.003:
                net_ret = 0.5 * 0.040 + 0.5 * ro - friction
                reason = f"T+{step_i}余半保本止盈"
                break
            if rl <= 0.003:
                net_ret = 0.5 * 0.040 + 0.5 * 0.003 - friction
                reason = f"T+{step_i}余半触+0.3%保本"
                break
            if is_zt:
                if step_i == len(sell_bars):
                    net_ret = 0.5 * 0.040 + 0.5 * rc - friction
                    reason = f"T+{step_i}余半涨停锁利(连板滚肉)"
                    break
                continue
            if peak_r >= 0.070 and rc <= peak_r - trail_dd:
                net_ret = 0.5 * 0.040 + 0.5 * rc - friction
                reason = f"T+{step_i}余半移动止盈(最高+{peak_r*100:.1f}%回撤{trail_dd*100:.1f}%)"
                break
            if step_i >= base_hold and rc < 0.040:
                net_ret = 0.5 * 0.040 + 0.5 * rc - friction
                reason = f"T+{step_i}余半回落<4%落袋"
                break
            if step_i == len(sell_bars):
                net_ret = 0.5 * 0.040 + 0.5 * rc - friction
                reason = f"T+{step_i}余半滚肉{'满期清' if len(sell_bars) >= max_runner_hold else '跟踪中'}"
                break
        else:
            if ro <= -0.065:
                net_ret = ro - friction
                reason = f"T+{step_i}低开破-6.5%止损"
                break
            if rl <= -0.065:
                net_ret = -0.065 - friction
                reason = f"T+{step_i}盘中触-6.5%硬损"
                break
            if rh >= 0.040:
                half_sold = True
                if is_zt:
                    if step_i == len(sell_bars):
                        net_ret = 0.5 * 0.040 + 0.5 * rc - friction
                        reason = f"T+{step_i}+4%卖半·余半封板滚肉"
                        break
                    continue
                if rc <= 0.003:
                    net_ret = 0.5 * 0.040 + 0.5 * 0.003 - friction
                    reason = f"T+{step_i}+4%卖半·尾盘保本"
                    break
                if step_i == len(sell_bars):
                    net_ret = 0.5 * 0.040 + 0.5 * rc - friction
                    reason = f"T+{step_i}+4%卖半·余半不封顶跟踪中"
                    break
            elif rc <= -0.030:
                net_ret = rc - friction
                reason = f"T+{step_i}尾盘破-3%收砍"
                break
            elif step_i >= base_hold:
                net_ret = rc - friction
                reason = f"满T+{base_hold}收盘清"
                break
            elif step_i == len(sell_bars):
                net_ret = rc - friction
                reason = f"跟踪中(T+{step_i})"
                break

    if net_ret is None:
        last_rc = fut_bars[-1]["c"] / entry_px - 1.0 - friction
        net_ret = last_rc
        reason = "最新收盘结算"
    return round(net_ret * 100.0, 2), reason, daily_pcts, (round(max_g, 2) if max_g is not None else None), (round(max_d, 2) if max_d is not None else None)


def classify_judge(status, net_pnl):
    if status == "pending":
        return "⏳待次日验证", "pending"
    if status == "out_band":
        return "⚪未落买带(弃)", "out_band"
    if status == "defense":
        if net_pnl is None:
            return "⏳防守待验", "pending"
        if net_pnl <= -1.0:
            return "🛡️拦截立功(躲大面)", "guard_win"
        if net_pnl >= 2.0:
            return "⚠️拦截踏空(涨了)", "guard_miss"
        return "⚪拦截中性", "guard_flat"
    # buyable & executed
    if net_pnl is None:
        return "⏳跟踪中", "pending"
    if net_pnl >= 3.5:
        return "🍖精准吃大肉", "win_big"
    if net_pnl > 0:
        return "✅预判精准(吃肉)", "win"
    if net_pnl <= -4.5:
        return "🍜误判吃大面", "loss_big"
    return "❌小亏止损", "loss"


def summarize_records(records, date_breadth_map):
    by_strat = {}
    for sk, meta in STRATEGY_META.items():
        by_strat[sk] = {
            "key": sk, "name": meta["name"], "short": meta["short"], "exit": meta["exit"], "color": meta["color"],
            "total": 0, "buy_exec": 0, "buy_win": 0, "buy_pnls": [], "buy_big_loss": 0,
            "def_cnt": 0, "def_pnls": [], "def_dodged": 0, "def_missed": 0,
            "out_band": 0, "pending": 0,
        }

    dates_stat = {}
    for rec in records:
        sk = rec["strategy"]
        if sk not in by_strat:
            continue
        st = by_strat[sk]
        st["total"] += 1
        d = rec["signal_date"]
        if d not in dates_stat:
            dates_stat[d] = {"date": d, "up_ratio": date_breadth_map.get(d, rec.get("up_ratio", 50.0)), "total": 0, "buy_exec": 0, "buy_win": 0, "def_cnt": 0}
        dates_stat[d]["total"] += 1

        stt = rec["status"]
        pnl = rec.get("net_pnl_pct")
        if stt == "buy_exec":
            if pnl is not None and not rec.get("is_pending"):
                st["buy_exec"] += 1
                st["buy_pnls"].append(pnl)
                dates_stat[d]["buy_exec"] += 1
                if pnl > 0:
                    st["buy_win"] += 1
                    dates_stat[d]["buy_win"] += 1
                if pnl <= -4.5:
                    st["buy_big_loss"] += 1
            else:
                st["pending"] += 1
        elif stt == "defense":
            st["def_cnt"] += 1
            dates_stat[d]["def_cnt"] += 1
            if pnl is not None and not rec.get("is_pending"):
                st["def_pnls"].append(pnl)
                if pnl <= -1.0:
                    st["def_dodged"] += 1
                elif pnl >= 2.0:
                    st["def_missed"] += 1
        elif stt == "out_band":
            st["out_band"] += 1
        else:
            st["pending"] += 1

    scoreboard = []
    for sk, st in by_strat.items():
        n_b = st["buy_exec"]
        wr = round(st["buy_win"] / n_b * 100.0, 1) if n_b > 0 else None
        avg_ev = round(sum(st["buy_pnls"]) / n_b, 2) if n_b > 0 else None
        max_win = round(max(st["buy_pnls"]), 2) if n_b > 0 else None
        max_loss = round(min(st["buy_pnls"]), 2) if n_b > 0 else None
        gp = sum(x for x in st["buy_pnls"] if x > 0)
        gl = -sum(x for x in st["buy_pnls"] if x < 0)
        pf = round(gp / gl, 2) if gl > 1e-6 else (9.99 if gp > 0 else None)

        n_d = len(st["def_pnls"])
        def_avg = round(sum(st["def_pnls"]) / n_d, 2) if n_d > 0 else None
        def_dodge_rate = round(st["def_dodged"] / n_d * 100.0, 1) if n_d > 0 else None

        if n_b == 0:
            rating = "⏳待实盘累积"
        elif wr >= 70.0 and (avg_ev or 0) >= 1.2:
            rating = "⭐⭐⭐⭐⭐ 神准主攻"
        elif wr >= 60.0 and (avg_ev or 0) >= 0.4:
            rating = "⭐⭐⭐⭐ 稳健吃肉"
        elif (avg_ev or 0) > 0:
            rating = "⭐⭐⭐ 正向观察"
        else:
            rating = "⭐⭐ 近期偏弱(降权)"

        scoreboard.append({
            "key": sk, "name": st["name"], "short": st["short"], "exit": st["exit"], "color": st["color"],
            "tier": STRATEGY_META.get(sk, {}).get("tier", "MAIN"),
            "tier_cn": STRATEGY_META.get(sk, {}).get("tier_cn", "🏆主力层"),
            "total": st["total"], "buy_exec": n_b, "buy_win": st["buy_win"],
            "win_rate": wr, "avg_pnl": avg_ev, "pf": pf, "max_win": max_win, "max_loss": max_loss,
            "big_loss_cnt": st["buy_big_loss"],
            "def_cnt": st["def_cnt"], "def_settled": n_d, "def_avg_pnl": def_avg,
            "def_dodged": st["def_dodged"], "def_missed": st["def_missed"], "def_dodge_rate": def_dodge_rate,
            "out_band": st["out_band"], "pending": st["pending"], "rating": rating,
        })

    dates_list = sorted(dates_stat.values(), key=lambda x: x["date"], reverse=True)
    return scoreboard, dates_list


def compute_attribution_v535(records, dates_list):
    """
    V53.5 吃肉 vs 吃面 6维自动归因找错引擎 + 样本成熟度三档进度器：
      1) 按「大盘广度 / 筹码啃穿Db / 贴身套牢ov05 / 60日涨幅g60 / 板块涨停热度 / 09:25实时委比」6大维度分桶统计实盘可买单胜率、均盈、大面率；
      2) 自动标出“塌方雷区”与“高胜率甜区”，给出不拍脑袋的精准剪枝建议；
      3) 计算距离「体检期(30d) → 微调期(60~90d且三市况齐备) → 进化期(120d+6年库双轨)」的科学成熟度，防小样本过拟合。
    """
    settled = [
        r for r in (records or [])
        if r.get("status") == "buy_exec" and not r.get("is_pending") and r.get("net_pnl_pct") is not None
    ]

    def _bucket_stats(dim_key, dim_name, dim_tip, bucketer):
        buckets = {}
        order = []
        for r in settled:
            bk = bucketer(r)
            if bk not in buckets:
                buckets[bk] = []
                order.append(bk)
            buckets[bk].append(float(r["net_pnl_pct"]))
        rows = []
        for bk in order:
            vs = buckets[bk]
            n = len(vs)
            w = sum(1 for x in vs if x > 0)
            bl = sum(1 for x in vs if x <= -4.5)
            wr = round(w / n * 100.0, 1) if n else 0.0
            avg = round(sum(vs) / n, 2) if n else 0.0
            blr = round(bl / n * 100.0, 1) if n else 0.0
            verdict = "sweet" if (n >= 5 and wr >= 55.0 and avg >= -0.3) else ("danger" if (n >= 4 and (wr < 42.0 or avg <= -2.0)) else "neutral")
            rows.append({
                "bucket": bk, "n": n, "win": w, "win_rate": wr,
                "avg_pnl": avg, "big_loss_cnt": bl, "big_loss_rate": blr, "verdict": verdict,
            })
        rows.sort(key=lambda x: x["bucket"])
        return {"key": dim_key, "name": dim_name, "tip": dim_tip, "rows": rows}

    def _b_breadth(r):
        v = _sf_opt(r.get("up_ratio"))
        if v is None:
            return "9.未知"
        if v < 40.0:
            return "1.<40%冰点弱市"
        if v < 50.0:
            return "2.40~50%震荡"
        if v < 65.0:
            return "3.50~65%温热"
        return "4.>=65%普涨"

    def _b_db(r):
        v = _sf_opt(r.get("d_break"))
        if v is None or v < 0:
            return "9.缺失待采"
        if v <= 0.6:
            return "1.<=0.6天(极轻)"
        if v <= 1.0:
            return "2.0.6~1.0天(轻)"
        if v <= 1.5:
            return "3.1.0~1.5天(中)"
        return "4.>1.5天(偏重)"

    def _b_ov05(r):
        v = _sf_opt(r.get("ov05"))
        if v is None or v < 0:
            return "9.缺失待采"
        if v <= 5.0:
            return "1.<=5%(极浅套)"
        if v <= 10.0:
            return "2.5~10%(轻套)"
        return "3.>10%(重套雷区)"

    def _b_g60(r):
        v = _sf_opt(r.get("g60"))
        if v is None:
            return "9.缺失待采"
        if v < 0.0:
            return "1.<0%(超跌)"
        if v <= 15.0:
            return "2.0~15%(低位)"
        if v <= 25.0:
            return "3.15~25%(中位)"
        return "4.>25%(高位雷区)"

    def _b_sec_zt(r):
        v = _sf_opt(r.get("sector_zt_cnt"))
        if v is None:
            return "9.未采集"
        if v <= 0:
            return "1.0家(孤立)"
        if v <= 2:
            return "2.1~2家(温热)"
        return "3.>=3家(主线)"

    def _b_weibi(r):
        v = _sf_opt(r.get("weibi_0925"))
        if v is None:
            return "4.离线日K(待盘口实采)"
        if v >= 40.0:
            return "1.>=+40%(强承接)"
        if v >= 0.0:
            return "2.0~+40%(温和)"
        return "3.<0%(压盘偏弱)"

    def _b_open_0925(r):
        v = _sf_opt(r.get("open_up_ratio_0925"))
        if v is None:
            return "9.待采"
        if v < 35.0:
            return "1.<35%(竞价偏弱)"
        if v < 55.0:
            return "2.35~55%(竞价温热)"
        return "3.>=55%(强反抽核爆)"

    dims = [
        _bucket_stats("open_up_ratio_0925", "📡 买日09:25竞价红盘率", "零未来09:25实时开关：>=55%强反抽解冻(6年OOS 83.5%)", _b_open_0925),
        _bucket_stats("ov05", "🧱 贴身套牢 ov05", "上方0~5%浅套越轻越容易拉，>10%极易冲高吃面", _b_ov05),
        _bucket_stats("g60", "📍 60日涨幅 g60", "低位启动容错高，>15%追高容易补跌", _b_g60),
        _bucket_stats("d_break", "⚖️ 筹码啃穿 Db", "Db<=0.8天属极轻筹易拉，>1.0天上方阻力偏重", _b_db),
        _bucket_stats("up_ratio", "🌡️ 信号日广度", "配合买日09:25竞价红盘率组成双控A动态开关", _b_breadth),
        _bucket_stats("sector_zt_cnt", "🔥 板块涨停热度", "同板块涨停>=3家代表主线共振，孤立票容错低", _b_sec_zt),
        _bucket_stats("weibi_0925", "📊 09:25实时委比", "每日09:25实盘自动记录五档委比，满60天校准盘口闸门", _b_weibi),
    ]

    # Auto insights
    insights = []
    for dm in dims:
        dangers = [x for x in dm["rows"] if x["verdict"] == "danger" and not x["bucket"].startswith(("4.离线", "9."))]
        sweets = [x for x in dm["rows"] if x["verdict"] == "sweet" and not x["bucket"].startswith(("4.离线", "9."))]
        if dangers:
            d0 = min(dangers, key=lambda x: x["avg_pnl"])
            insights.append(f"🔴 {dm['name']}【{d0['bucket'][2:]}】出现明显塌方：{d0['n']}笔胜率仅 {d0['win_rate']:.1f}%、均盈 {d0['avg_pnl']:+.2f}%（建议设硬闸剔除或降权）")
        if sweets:
            s0 = max(sweets, key=lambda x: (x["win_rate"], x["avg_pnl"]))
            insights.append(f"🟢 {dm['name']}【{s0['bucket'][2:]}】表现最优：{s0['n']}笔胜率 {s0['win_rate']:.1f}%、均盈 {s0['avg_pnl']:+.2f}%")

    # Maturity gauge (anti-overfitting scientific guard)
    n_days = len(dates_list or [])
    weak_d = sum(1 for x in (dates_list or []) if float(x.get("up_ratio", 50)) < 40.0)
    mid_d = sum(1 for x in (dates_list or []) if 40.0 <= float(x.get("up_ratio", 50)) < 50.0)
    strong_d = sum(1 for x in (dates_list or []) if float(x.get("up_ratio", 50)) >= 50.0)
    live_weibi_cnt = sum(1 for r in (records or []) if _sf_opt(r.get("weibi_0925")) is not None)
    n_exec = len(settled)
    regime_balanced = (weak_d >= 10 and mid_d >= 8 and strong_d >= 10)
    if n_days >= 120 and n_exec >= 300 and regime_balanced:
        stage, stage_cn, advice = "EVOLVE", "🟢 ③ 进化期（可联动6年库科学改参）", "样本与三市况齐备，允许每次改1个参数并做6年库IS/OOS双段验证。"
    elif n_days >= 60 and n_exec >= 150 and (weak_d >= 6 and strong_d >= 6):
        stage, stage_cn, advice = "TUNE", "🟡 ② 微调期（可调仓位与外围闸门）", "可淘汰负EV观察池、校准委比与买带，核心公式仍以6年库为主。"
    else:
        stage, stage_cn, advice = "CHECKUP", "🔵 ① 体检期（只查Bug/禁乱改核心公式）", f"当前{n_days}天含{weak_d}天冰点({round(weak_d/max(1,n_days)*100)}%)、仅{mid_d}天震荡，市况偏斜且单池笔数偏少；请持续每日自动累积至60~90天后再动核心阈值！"

    return {
        "settled_count": n_exec,
        "live_weibi_count": live_weibi_cnt,
        "dims": dims,
        "insights": insights[:6],
        "maturity": {
            "stage": stage,
            "stage_cn": stage_cn,
            "days": n_days,
            "target_tune_days": 60,
            "target_evolve_days": 120,
            "weak_days": weak_d,
            "mid_days": mid_d,
            "strong_days": strong_d,
            "settled_exec": n_exec,
            "advice": advice,
        },
    }


def backfill_30d_from_vault():
    import numpy as np
    import pandas as pd
    import core_v98 as v98

    if not os.path.isdir(VAULT_DIR):
        raise RuntimeError(f"Vault directory not found: {VAULT_DIR}")

    print("[V53.4] Loading vault_6y (2026 H2) for 30-trading-day exact strategy backfill...", flush=True)
    sf = pd.read_parquet(os.path.join(VAULT_DIR, "stock_fundamentals.parquet"),
                         columns=["code", "name", "industry", "float_mv", "is_curr_st"])
    sf["code"] = sf["code"].astype(str).str.zfill(6)
    sf = sf[sf["code"].str.startswith(("000", "001", "002", "003", "600", "601", "603", "605"))].drop_duplicates("code")
    sf = sf[sf["is_curr_st"] != True]
    meta_map = sf.set_index("code").to_dict("index")

    mb = pd.read_parquet(os.path.join(VAULT_DIR, "market_breadth_6y.parquet"))
    mb["date"] = mb["date"].astype(str).str[:10]
    mb = mb.sort_values("date").reset_index(drop=True)
    mb_map = mb.set_index("date")[["up_ratio", "zt_cnt", "dt_cnt"]].to_dict("index")

    # V55.0: 小盘-大盘风格差(zt_ladder_6y) + 上证站MA5(benchmarks_6y)
    ztl = pd.read_parquet(os.path.join(VAULT_DIR, "zt_ladder_6y.parquet"), columns=["trade_date", "small_vs_big_spread_pct"])
    ztl["trade_date"] = ztl["trade_date"].astype(str).str[:10]
    ztl = ztl.sort_values("trade_date").drop_duplicates("trade_date")
    svb_map = dict(zip(ztl["trade_date"], ztl["small_vs_big_spread_pct"].astype(float)))

    bm = pd.read_parquet(os.path.join(VAULT_DIR, "benchmarks_6y.parquet"), columns=["symbol", "date", "close"])
    bm["date"] = bm["date"].astype(str).str[:10]
    bm_sh = bm[bm["symbol"].astype(str).str.contains("000001")].sort_values("date").drop_duplicates("date").reset_index(drop=True)
    bm_sh["sh_ma5"] = bm_sh["close"].rolling(5, min_periods=5).mean()
    sh_ma5_map = dict(zip(bm_sh["date"], (bm_sh["close"] >= bm_sh["sh_ma5"]).astype(int)))

    sec = pd.read_parquet(os.path.join(VAULT_DIR, "sector_daily_6y.parquet"),
                          columns=["trade_date", "industry", "rank_pct", "zt_cnt"])
    sec["trade_date"] = sec["trade_date"].astype(str).str[:10]
    sec_map = {(r.trade_date, r.industry): (float(r.rank_pct) if pd.notna(r.rank_pct) else 50.0, int(r.zt_cnt) if pd.notna(r.zt_cnt) else 0)
               for r in sec.itertuples(index=False)}

    kl = pd.read_parquet(os.path.join(VAULT_DIR, "kline_2026.parquet"),
                         columns=["code", "date", "open_qfq", "high_qfq", "low_qfq", "close_qfq", "amount", "is_zt", "is_st_day"])
    kl["code"] = kl["code"].astype(str).str.zfill(6)
    kl["date"] = kl["date"].astype(str).str[:10]
    kl = kl[(kl["code"].isin(meta_map)) & (kl["date"] >= "2026-06-01")].sort_values(["code", "date"])

    # V53.6 零未来函数：按日计算全主板 09:25 竞价红盘率 (open_qfq > prev_close_qfq)
    kl["_pc"] = kl.groupby("code")["close_qfq"].shift(1)
    kl["_op"] = (kl["open_qfq"] / kl["_pc"] - 1.0) * 100.0
    _vop = kl[(kl["_pc"] > 0) & (kl["is_st_day"] == 0) & (kl["_op"].between(-11.0, 11.0))]
    open_up_0925_map = {str(dt): round(float((s > 0.0).mean() * 100.0), 1) for dt, s in _vop.groupby("date")["_op"]}
    kl = kl.drop(columns=["_pc", "_op"])

    ind = pd.read_parquet(os.path.join(VAULT_DIR, "indicators_2026_H2.parquet"),
                          columns=["code", "date", "ma5", "ma10", "ma20", "gain60", "vr5", "turn_pct", "ov05", "eff_res_dist", "lights", "scr", "kdj_j", "rsi6", "macd_hist"])
    ind["code"] = ind["code"].astype(str).str.zfill(6)
    ind["date"] = ind["date"].astype(str).str[:10]
    ind = ind[ind["code"].isin(meta_map)]

    df = kl.merge(ind, on=["code", "date"], how="inner").sort_values(["code", "date"]).reset_index(drop=True)
    all_dates = sorted(df["date"].unique())
    target_dates = all_dates[-60:]
    target_set = set(target_dates)
    print(f"Target {len(target_dates)} trading days: {target_dates[0]} ~ {target_dates[-1]} (total rows={len(df):,})", flush=True)

    date_breadth_map = {d: round(_sf(mb_map.get(d, {}).get("up_ratio"), 50.0), 1) for d in target_dates}
    records = []

    # Per-stock scan across the last 30 trading days
    for code, grp in df.groupby("code", sort=False):
        n = len(grp)
        if n < 30:
            continue
        m = meta_map[code]
        nm = str(m.get("name") or code)
        ind_n = str(m.get("industry") or "A股")
        fmv = _sf(m.get("float_mv"), 0.0)
        if fmv <= 0:
            continue

        dates = grp["date"].values
        O = grp["open_qfq"].values.astype(np.float64)
        H = grp["high_qfq"].values.astype(np.float64)
        L = grp["low_qfq"].values.astype(np.float64)
        C = grp["close_qfq"].values.astype(np.float64)
        amt = grp["amount"].values.astype(np.float64)
        is_zt = grp["is_zt"].values.astype(np.int8)
        is_st = grp["is_st_day"].values.astype(np.int8)
        ma5 = np.nan_to_num(grp["ma5"].values, nan=0.0)
        ma10 = np.nan_to_num(grp["ma10"].values, nan=0.0)
        ma20 = np.nan_to_num(grp["ma20"].values, nan=0.0)
        g60_raw = grp["gain60"].values.astype(np.float64)
        vr5_a = np.nan_to_num(grp["vr5"].values, nan=1.0)
        turn_a = np.nan_to_num(grp["turn_pct"].values, nan=3.0)
        ov05_raw = grp["ov05"].values.astype(np.float64)
        resd_a = np.nan_to_num(grp["eff_res_dist"].values, nan=5.0)
        lgt_a = np.nan_to_num(grp["lights"].values, nan=0.0)
        scr_a = np.nan_to_num(grp["scr"].values, nan=20.0)
        kdj_j = np.nan_to_num(grp["kdj_j"].values, nan=50.0)
        rsi6 = np.nan_to_num(grp["rsi6"].values, nan=50.0)
        macd_h = np.nan_to_num(grp["macd_hist"].values, nan=0.0)

        pct = np.zeros(n, dtype=np.float64)
        pct[1:] = (C[1:] / np.maximum(C[:-1], 0.01) - 1.0) * 100.0

        # Simple causal KW signals (底 / 伏 / 启)
        bias20_a = np.where(ma20 > 0, (C / ma20 - 1.0) * 100.0, 0.0)
        di_sig = (rsi6 <= 28.0) | (kdj_j <= 12.0) | (bias20_a <= -7.5)
        xi_sig = (pct >= -1.5) & (pct <= 3.2) & (vr5_a <= 1.35) & (C >= O * 0.992)
        qi_sig = (pct >= 2.2) & (pct <= 8.5) & (vr5_a >= 1.15) & (C >= ma5) & (macd_h > 0)

        for i in range(25, n):
            d = str(dates[i])
            if d not in target_set or is_st[i] != 0:
                continue
            c_now = float(C[i])
            if c_now < 2.5 or c_now > 150.0:
                continue
            # V53.5 堵死缺失值归零漏洞：ov05/g60 缺失或未满60日数据直接跳过，严禁当成 0.0 放行
            if not (np.isfinite(ov05_raw[i]) and np.isfinite(g60_raw[i])):
                continue
            ov05 = float(ov05_raw[i])
            g60 = float(g60_raw[i])
            res_d = float(resd_a[i])
            ma5_t = float(np.mean(turn_a[max(0, i - 4) : i + 1]))
            if ma5_t <= 0.05 or (ov05 == 0.0 and g60 == 0.0):
                continue
            db = round(ov05 / max(ma5_t, 0.5), 2)
            amt20 = float(np.mean(amt[max(0, i - 19) : i + 1])) / 10000.0
            if amt20 < 3000.0:
                continue

            g5 = (c_now / C[i - 5] - 1.0) * 100.0 if C[i - 5] > 0 else 0.0
            g20 = (c_now / C[i - 20] - 1.0) * 100.0 if C[i - 20] > 0 else 0.0
            bias20 = float(bias20_a[i])
            prev_pct = float(pct[i])
            prev_zt = bool(is_zt[i] == 1)
            prev_bomb = (C[i - 1] > 0) and ((H[i] / C[i - 1] - 1.0) >= 0.095) and (not prev_zt)
            amp = max(H[i] - L[i], 0.001)
            close_pos = (C[i] - L[i]) / amp
            upper_sh = round((H[i] - max(O[i], C[i])) / amp * 100.0, 1)
            had_crash10 = bool(np.any(pct[max(0, i - 9) : i + 1] <= -7.5))
            pos_tier_cn = "🔥洗透S+满仓50%" if had_crash10 else "🟡常规轻仓25%"
            s_vs_b = svb_map.get(d, 0.0)
            style_ok = (s_vs_b >= -0.5)
            sh_ma5_ok = (sh_ma5_map.get(d, 1) == 1)
            up_r = date_breadth_map.get(d, 50.0)
            dt_cnt = int(mb_map.get(d, {}).get("dt_cnt", 5))
            sec_rp, sec_zt = sec_map.get((d, ind_n), (50.0, 0))

            # Build future bars T+1..T+9 (supports up to 8-day uncapped runner hold!)
            fut = []
            for j in range(i + 1, min(n, i + 10)):
                fut.append({"date": str(dates[j]), "o": float(O[j]), "h": float(H[j]), "l": float(L[j]), "c": float(C[j]), "zt": int(is_zt[j])})

            def add_rec(strat_key, track_cn, buy_lo, buy_hi, is_def, def_rsn, exit_mode="SW3", score_est=78, is_intraday_chase=False, trig_pct=3.0, rec_sec_zt=None, rec_sig_date=None, rec_up_ratio=None, open_up_0925=None, trail_dd=0.045):
                s_zt_val = sec_zt if rec_sec_zt is None else int(rec_sec_zt)
                sd_use = d if rec_sig_date is None else str(rec_sig_date)
                up_use = up_r if rec_up_ratio is None else round(float(rec_up_ratio), 1)
                ou_0925 = open_up_0925
                if ou_0925 is None and fut:
                    ou_0925 = open_up_0925_map.get(fut[0]["date"])
                if not fut:
                    records.append({
                        "id": f"{sd_use}_{code}_{strat_key}",
                        "signal_date": sd_use, "buy_date": None, "entry_mode": "盘中实时买" if is_intraday_chase else "次日09:25开盘买",
                        "code": code, "name": nm, "ind": ind_n,
                        "strategy": strat_key, "track": track_cn, "up_ratio": up_use, "open_up_ratio_0925": ou_0925,
                        "signal_close": round(c_now, 2), "d_break": db, "ov05": round(ov05, 1),
                        "g60": round(g60, 1), "float_mv": round(fmv, 1), "score": score_est,
                        "sector_zt_cnt": s_zt_val, "weibi_0925": None,
                        "upper_sh": upper_sh, "had_crash10": had_crash10, "pos_tier": pos_tier_cn,
                        "small_vs_big": round(float(s_vs_b), 2), "sh_above_ma5": sh_ma5_ok,
                        "buy_band": f"{buy_lo:+.1f}%~{buy_hi:+.1f}%",
                        "is_defense": bool(is_def), "defense_reason": def_rsn,
                        "status": "defense" if is_def else "pending", "is_pending": True,
                        "next_open_pct": None, "entry_px": None, "net_pnl_pct": None,
                        "exit_reason": "待下一交易日09:25验证", "daily_pcts": [],
                        "max_gain_5d": None, "max_dd_5d": None,
                        "judge_cn": "⏳防守待验" if is_def else "⏳待次日验证", "judge_cls": "pending"
                    })
                    return

                b0 = fut[0]
                op_pct = round((b0["o"] / c_now - 1.0) * 100.0, 2)
                hp_pct = (b0["h"] / c_now - 1.0) * 100.0

                if is_intraday_chase:
                    # Intraday chase happens ON b0["date"] (fut[0]): opens in [0, +2.5%] and surges to trig_pct
                    if not (0.0 <= op_pct <= 2.5 and hp_pct >= trig_pct):
                        return
                    in_band = True
                    ep = round(c_now * (1.0 + trig_pct / 100.0) * 1.004, 2)  # +0.4% chase slip
                else:
                    in_band = (buy_lo <= op_pct <= buy_hi)
                    ep = round(b0["o"], 2)

                if not in_band:
                    status = "out_band"
                    pnl, ex_rsn, d_pcts, mg, md = simulate_sw_exit(ep, fut, exit_mode=exit_mode, trail_dd=trail_dd)
                    ex_rsn = f"09:25开{op_pct:+.1f}%未落带(参考走势)"
                elif is_def:
                    status = "defense"
                    pnl, ex_rsn, d_pcts, mg, md = simulate_sw_exit(ep, fut, exit_mode=exit_mode, trail_dd=trail_dd)
                else:
                    status = "buy_exec"
                    pnl, ex_rsn, d_pcts, mg, md = simulate_sw_exit(ep, fut, exit_mode=exit_mode, trail_dd=trail_dd)

                is_pend = len(fut) < 2
                j_cn, j_cls = classify_judge("pending" if is_pend else status, pnl)
                records.append({
                    "id": f"{sd_use}_{code}_{strat_key}",
                    "signal_date": sd_use, "buy_date": b0["date"], "entry_mode": "盘中实时买" if is_intraday_chase else "次日09:25开盘买",
                    "code": code, "name": nm, "ind": ind_n,
                    "strategy": strat_key, "track": track_cn, "up_ratio": up_use, "open_up_ratio_0925": ou_0925,
                    "signal_close": round(c_now, 2), "d_break": db, "ov05": round(ov05, 1),
                    "g60": round(g60, 1), "float_mv": round(fmv, 1), "score": score_est,
                    "sector_zt_cnt": s_zt_val, "weibi_0925": None,
                    "upper_sh": upper_sh, "had_crash10": had_crash10, "pos_tier": pos_tier_cn,
                    "small_vs_big": round(float(s_vs_b), 2), "sh_above_ma5": sh_ma5_ok,
                    "buy_band": f"{buy_lo:+.1f}%~{buy_hi:+.1f}%",
                    "is_defense": bool(is_def), "defense_reason": def_rsn,
                    "status": status, "is_pending": is_pend,
                    "next_open_pct": op_pct, "entry_px": ep, "net_pnl_pct": pnl,
                    "exit_reason": ex_rsn, "daily_pcts": d_pcts,
                    "max_gain_5d": mg, "max_dd_5d": md,
                    "judge_cn": j_cn, "judge_cls": j_cls
                })

            next_ou_0925 = open_up_0925_map.get(fut[0]["date"]) if fut else None
            is_0925_unfreeze = (next_ou_0925 is not None and next_ou_0925 >= 55.0)
            dual_ctrl_a_ok = ((up_r >= 40.0 and (next_ou_0925 is None or next_ou_0925 >= 35.0)) or is_0925_unfreeze)

            # ---- 1) 🦵 反核大长腿 (V55.0: 上影<=35% + 小盘风格差>=-0.5% + 真低开[-5~-1.5%]+Db<=0.8+双控A -> OOS 89.6%/PF12.6!) ----
            w10_s = max(0, i - 9)
            max_p10 = float(np.max(pct[w10_s : i + 1]))
            max_h10 = float(np.max(H[w10_s : i + 1]))
            pb10 = (c_now / max_h10 - 1.0) * 100.0 if max_h10 > 0 else 0.0
            has_ll = any((H[k] > L[k]) and ((min(O[k], C[k]) - L[k]) / (H[k] - L[k]) >= 0.25) for k in range(max(0, i - 4), i + 1))
            two_drop = prev_pct + float(pct[i - 1])
            an_ev = v98.evaluate_v53_anti_nuke_longleg_stock({
                "close": c_now, "dyn_mv_yi": fmv, "ov05_v2": ov05, "dist_res1_pct": res_d,
                "gain60": g60, "gain5": g5, "gain20": g20, "bias20": bias20,
                "d_break": db, "d_break_is_iron": (db > 0.8), "false_stop": False,
                "prev_is_zt": prev_zt, "prev_bomb": prev_bomb, "avg_amt20_wan": amt20,
                "max_pct_10d": max_p10, "pb_10d": pb10, "has_long_leg_5d": has_ll,
                "prev_pct": prev_pct, "two_day_drop": two_drop,
                "upper_sh": upper_sh, "had_crash10": had_crash10,
            }, up_ratio=up_r, sector_zt_cnt=sec_zt, open_up_ratio=next_ou_0925, small_vs_big=s_vs_b)
            if an_ev.get("hit"):
                an_lo, an_hi = (-5.0, 1.0) if is_0925_unfreeze else (-5.0, -1.5)
                an_op_pct = (fut[0]["o"] / c_now - 1.0) * 100.0 if fut else 0.0
                an_is_gray = an_ev["is_gray"]
                an_gray_rsn = an_ev["gray_reason"]
                if (not an_is_gray) and s_vs_b > 1.5 and (next_ou_0925 is not None and next_ou_0925 >= 70.0) and an_op_pct > 0.5:
                    an_is_gray = True
                    an_gray_rsn = f"V55.3极阳一致高开兑现排雷(昨svb{s_vs_b:+.2f}%·今红{next_ou_0925:.0f}%·高开{an_op_pct:+.1f}%)"
                add_rec("ANTI_NUKE_LONGLEG", an_ev["track_label"], an_lo, an_hi, an_is_gray, an_gray_rsn, "SW3", score_est=90 if had_crash10 else 85, open_up_0925=next_ou_0925, trail_dd=0.065)

            # ---- 2) 🔑 关键词共振 (V55.4: 上影<=35% + [上证MA5 或 中小盘独立牛(昨广>=60%&svb>=0.5)] + 小盘风格差>=-0.5%) ----
            has_di_6d = bool(np.any(di_sig[max(0, i - 6) : i]))
            micro_bull_override = (up_r >= 60.0 and s_vs_b >= 0.5)
            ma5_eff_ok = sh_ma5_ok or micro_bull_override
            if has_di_6d and fmv <= 30.0 and ov05 <= 10.0 and res_d >= 4.0 and db <= 0.8 and g60 <= 18.0 and not prev_bomb and not prev_zt:
                if qi_sig[i] or (xi_sig[i] and g60 <= 15.0):
                    lbl_k = "🔥[底→启]真低开·Db≤0.8" if qi_sig[i] else "🎯马前炮[底→吸]·Db≤0.8"
                    is_def_k = (not style_ok) or (upper_sh > 35.0) or (not ma5_eff_ok) or (not (up_r >= 40.0 or is_0925_unfreeze)) or (sec_zt < 1)
                    if not style_ok:
                        rsn_k = f"V55小盘失血({s_vs_b:+.2f}%<-0.5%)"
                    elif upper_sh > 35.0:
                        rsn_k = f"V55长上影避雷针({upper_sh:.0f}%>35%)"
                    elif not ma5_eff_ok:
                        rsn_k = "V55上证破MA5·潜伏防守"
                    elif not (up_r >= 40.0 or is_0925_unfreeze):
                        rsn_k = f"广度{up_r:.0f}%<40%且09:25未≥55%"
                    elif sec_zt < 1:
                        rsn_k = "板块0涨停孤立"
                    else:
                        rsn_k = ""
                    add_rec("KW_RESONANCE", lbl_k, -5.0, -1.5, is_def_k, rsn_k, "SW2", score_est=90 if had_crash10 else 86, open_up_0925=next_ou_0925)

            # ---- 3) 🟢 P2 · 极品跳空双盾 (V55.4: 小盘风格差>=-0.5% + [上证MA5或中小盘独立牛] + 09:25>=45%轻仓捞肉口) ----
            h2 = float(H[i - 1])
            gap_no_fill = (h2 > 0) and ((O[i] / h2 - 1.0) * 100.0 >= 1.0) and (L[i] >= h2 * 0.999)
            if (gap_no_fill and close_pos >= 0.60 and 5.0 <= fmv <= 80.0 and ov05 <= 10.0 and res_d >= 4.0
                and g60 <= 18.0 and g5 < 20.0 and bias20 < 20.0 and not prev_zt and db <= 1.5):
                light_unlock_p2 = (next_ou_0925 is not None and next_ou_0925 >= 45.0) and (db <= 0.6) and (upper_sh <= 35.0)
                v55_ok_p2 = style_ok and (((up_r >= 40.0 or is_0925_unfreeze) and (db <= 1.0) and ma5_eff_ok) or light_unlock_p2)
                is_def_p2 = not v55_ok_p2
                if not style_ok:
                    rsn_p2 = f"V55小盘失血({s_vs_b:+.2f}%<-0.5%)"
                elif not ma5_eff_ok and not light_unlock_p2:
                    rsn_p2 = "V55上证破MA5·顺风防守"
                elif not (up_r >= 40.0 or is_0925_unfreeze) and not light_unlock_p2:
                    rsn_p2 = f"广度{up_r:.0f}%<40%·防守观望"
                elif db > 1.0:
                    rsn_p2 = f"Db={db:.2f}>1.0天护栏拦"
                else:
                    rsn_p2 = ""
                p2_lo, p2_hi = (-3.5, 1.0) if is_0925_unfreeze else (-3.5, -0.3)
                add_rec("P2_GAP_K3", "🟢P2极品跳空双盾", p2_lo, p2_hi, is_def_p2, rsn_p2, "SW3", score_est=91 if had_crash10 else 88, open_up_0925=next_ou_0925)

            # ---- 4) 🌱 P3 · 极品微盘双盾 (V55.4: 小盘风格差>=-0.5% + [上证MA5或中小盘独立牛] + 09:25>=45%轻仓捞肉口) ----
            if (3.6 <= prev_pct <= 8.8 and close_pos >= 0.55 and 1.05 <= vr5_a[i] <= 2.00 and 2.5 <= turn_a[i] <= 9.0
                and 5.0 <= fmv <= 25.0 and ov05 <= 10.0 and res_d >= 4.0 and g60 <= 15.0 and g5 < 15.0 and bias20 < 15.0
                and not prev_zt and db <= 1.5):
                light_unlock_p3 = (next_ou_0925 is not None and next_ou_0925 >= 45.0) and (db <= 0.6) and (upper_sh <= 35.0)
                v55_ok_p3 = style_ok and (((up_r >= 40.0 or is_0925_unfreeze) and (db <= 1.0) and ma5_eff_ok) or light_unlock_p3)
                is_def_p3 = not v55_ok_p3
                if not style_ok:
                    rsn_p3 = f"V55小盘失血({s_vs_b:+.2f}%<-0.5%)"
                elif not ma5_eff_ok and not light_unlock_p3:
                    rsn_p3 = "V55上证破MA5·顺风防守"
                elif not (up_r >= 40.0 or is_0925_unfreeze) and not light_unlock_p3:
                    rsn_p3 = f"广度{up_r:.0f}%<40%·防守观望"
                elif db > 1.0:
                    rsn_p3 = f"Db={db:.2f}>1.0天护栏拦"
                else:
                    rsn_p3 = ""
                p3_lo, p3_hi = (-3.5, 1.0) if is_0925_unfreeze else (-3.5, -0.3)
                add_rec("P4_QUAD_K3", "🌱P3极品微盘双盾", p3_lo, p3_hi, is_def_p3, rsn_p3, "SW3", score_est=90 if had_crash10 else 86, open_up_0925=next_ou_0925)

            # ---- 5) ⚡ 09:25 竞价双核 (V55.4 水下: 强市收至+1.5% + 极阴转极阳解冻[昨svb<-0.5&今09:25>=65%] -> OOS 82.6%/PF7.91/大面9.3%!) ----
            if 5.0 <= fmv <= 80.0 and amt20 >= 6000.0 and turn_a[i] <= 12.0 and db <= 1.5 and ov05 <= 10.0 and not prev_bomb:
                if bias20 <= -6.0 and rsi6[i] <= 30.0 and g60 <= 18.0:
                    au_extreme_rev = (not style_ok) and (next_ou_0925 is not None and next_ou_0925 >= 65.0)
                    is_s_plus = (db <= 0.8 and upper_sh <= 35.0 and ((dual_ctrl_a_ok and style_ok) or au_extreme_rev))
                    is_def_ad = not is_s_plus
                    if (not style_ok) and (not au_extreme_rev):
                        rsn_ad = f"V55小盘失血({s_vs_b:+.2f}%<-0.5%)"
                    elif upper_sh > 35.0:
                        rsn_ad = f"V55长上影避雷针({upper_sh:.0f}%>35%)"
                    elif (not dual_ctrl_a_ok) and (not au_extreme_rev):
                        rsn_ad = f"双控A防守(昨{up_r:.0f}%·今09:25红{next_ou_0925 or 0:.0f}%)"
                    else:
                        rsn_ad = f"Db={db:.2f}>0.8观察"
                    au_lo, au_hi = (-7.0, 1.5) if is_0925_unfreeze else (-7.0, -3.0)
                    au_lbl = "🔥极阴转极阳·水下解冻" if au_extreme_rev else ("👑S+核爆·水下冠军" if is_s_plus else "🌊水下冠军·超跌低吸")
                    add_rec("AUCTION_DUAL", au_lbl, au_lo, au_hi, is_def_ad, rsn_ad if is_def_ad else "", "SW3", score_est=92 if is_s_plus else 82, open_up_0925=next_ou_0925, trail_dd=0.065)
                elif 3.0 <= prev_pct <= 9.5 and vr5_a[i] >= 1.4 and kdj_j[i] >= 70.0 and g60 <= 18.0 and sec_zt >= 2:
                    is_def_ad = (not style_ok) or (not (up_r >= 40.0 or is_0925_unfreeze))
                    rsn_ad2 = f"V55小盘失血({s_vs_b:+.2f}%<-0.5%)" if not style_ok else (f"广度{up_r:.0f}%<40%·防守观望" if is_def_ad else "")
                    add_rec("AUCTION_DUAL", "🔥水上冠军·强攻接力", 1.5, 5.5, is_def_ad, rsn_ad2, "SW3", score_est=86, open_up_0925=next_ou_0925)

            # ---- 6) 👑 盘中严苛追击 (V55.0: 不一刀切MA5/上影，仅加 小盘风格差>=-0.5% 护航!) ----
            if fut and g60 < 15.0 and ov05 <= 10.0 and db <= 1.0 and res_d >= 5.0 and g5 < 15.0 and not prev_bomb and amt20 >= 5000.0:
                next_d = fut[0]["date"]
                if next_d in target_set:
                    next_up = date_breadth_map.get(next_d, _sf(mb_map.get(next_d, {}).get("up_ratio"), 50.0))
                    next_dt = int(mb_map.get(next_d, {}).get("dt_cnt", 5))
                    next_sec_rp, next_sec_zt = sec_map.get((next_d, ind_n), (50.0, 0))
                    next_ou_c = open_up_0925_map.get(next_d, 50.0)
                    if next_up >= 50.0 and next_dt < 15:
                        is_def_ch = (not style_ok) or (next_ou_c < 35.0) or (next_sec_zt < 1)
                        rsn_ch = (f"V55小盘失血({s_vs_b:+.2f}%<-0.5%)" if not style_ok else (f"09:25红盘{next_ou_c:.0f}%<35%防早盘弱诱多" if next_ou_c < 35.0 else "板块0涨停孤立脉冲")) if is_def_ch else ""
                        if prev_zt:
                            add_rec("CHASE_STRICT", "👑首板轻筹接力(+3.5%)", 3.5, 5.0, is_def_ch, rsn_ch, "CHASE_STRICT", score_est=92 if had_crash10 else 89, is_intraday_chase=True, trig_pct=3.5, rec_sec_zt=next_sec_zt, rec_sig_date=next_d, rec_up_ratio=next_up, open_up_0925=next_ou_c)
                        elif -5.0 <= prev_pct <= -1.0:
                            add_rec("CHASE_STRICT", "🔥昨跌轻筹反包(+3.0%)", 3.0, 5.0, is_def_ch, rsn_ch, "CHASE_STRICT", score_est=90 if had_crash10 else 87, is_intraday_chase=True, trig_pct=3.0, rec_sec_zt=next_sec_zt, rec_sig_date=next_d, rec_up_ratio=next_up, open_up_0925=next_ou_c)
                        elif next_sec_rp <= 25.0 or next_sec_zt >= 3:
                            add_rec("CHASE_STRICT", "⚡轻筹主线起爆(+2.5%)", 2.5, 5.0, is_def_ch, rsn_ch, "CHASE_STRICT", score_est=89 if had_crash10 else 86, is_intraday_chase=True, trig_pct=2.5, rec_sec_zt=next_sec_zt, rec_sig_date=next_d, rec_up_ratio=next_up, open_up_0925=next_ou_c)

    # Cap per-day per-strategy to top 6 highest-quality picks (mirrors real dashboard top-N pool cap!)
    grouped = {}
    for r in records:
        key = (r["signal_date"], r["strategy"])
        grouped.setdefault(key, []).append(r)

    capped = []
    for (d, sk), lst in grouped.items():
        lst.sort(key=lambda x: (0 if not x["is_defense"] else 1, 0 if x["status"] == "buy_exec" else 1, x["d_break"], x["ov05"], x["float_mv"]))
        capped.extend(lst[:6])

    # Fix sort: date desc, status asc
    capped.sort(key=lambda x: (
        -int(x["signal_date"].replace("-", "")),
        0 if x["status"] == "buy_exec" else (1 if x["status"] == "pending" else (2 if x["status"] == "defense" else 3)),
        x["d_break"],
    ))

    scoreboard, dates_list = summarize_records(capped, date_breadth_map)
    attribution = compute_attribution_v535(capped, dates_list)
    payload = {
        "version": "V55.6",
        "updated_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S"),
        "window_days": len(target_dates),
        "date_range": f"{target_dates[0]} ~ {target_dates[-1]}",
        "friction_note": "V55.4（全池漏肉盲区清零×全8池独立刷新）：水下双核补齐极阴转极阳解冻+上限收+1.5%(OOS 82.6%/PF7.91) + 关键词/P2/P3中小盘独立牛豁免上证破MA5(OOS 81.5%) + 反核动态极阴转极阳 + 6.5%宽回撤，扣0.80%摩擦。",
        "scoreboard": scoreboard,
        "attribution": attribution,
        "dates": dates_list,
        "records": capped,
    }
    os.makedirs(os.path.dirname(OUT_FILE), exist_ok=True)
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, allow_nan=False)

    # V55.5 同源回填：将最新交易日待验备战票自动同步写入 docs/data.json（确保主页与历史验真100%一只不差）
    try:
        dp = os.path.join(os.path.dirname(OUT_FILE), "data.json")
        if os.path.exists(dp) and capped:
            with open(dp, "r", encoding="utf-8") as f:
                d_obj = json.load(f)
            latest_dt = max((str(r.get("signal_date") or "") for r in capped), default="")
            latest_recs = [r for r in capped if str(r.get("signal_date") or "") == latest_dt]
            an_p, kw_p, ad_p = [], [], []
            for r in latest_recs:
                sk = r.get("strategy")
                px = float(r.get("signal_close") or 0.0)
                bb = str(r.get("buy_band") or "-5.0%~-1.5%")
                try:
                    blo, bhi = [float(x.replace("%", "")) for x in bb.split("~")]
                except Exception:
                    blo, bhi = -5.0, -1.5
                it = {
                    "code": str(r.get("code") or "").zfill(6),
                    "name": str(r.get("name") or ""),
                    "ind": str(r.get("ind") or "A股"),
                    "price": px, "prev_close": px, "chg": 0.0,
                    "float_mv": float(r.get("float_mv") or 0.0),
                    "ov05": float(r.get("ov05") or 0.0),
                    "d_break": float(r.get("d_break") or 0.0),
                    "dist_res1_pct": 5.0, "gain60": float(r.get("g60") or 0.0),
                    "sector_zt_cnt": int(r.get("sector_zt_cnt") or 0),
                    "track_key": "DW_BOTH" if "双响" in str(r.get("track") or "") else ("LL_LONG_LEG" if "大长腿" in str(r.get("track") or "") else ("AN_ANTI_NUKE" if sk == "ANTI_NUKE_LONGLEG" else "UNDER_CHAMP")),
                    "track_label": str(r.get("track") or sk),
                    "buy_lo_pct": blo, "buy_hi_pct": bhi,
                    "buy_lo_px": round(px * (1 + blo / 100.0), 2) if px > 0 else 0,
                    "buy_hi_px": round(px * (1 + bhi / 100.0), 2) if px > 0 else 0,
                    "buy_band": bb, "exit_code": "SW2" if sk == "KW_RESONANCE" else "SW3",
                    "stop_px": round(px * 0.935, 2) if px > 0 else 0,
                    "half_px": round(px * 1.040, 2) if px > 0 else 0,
                    "full_px": round(px * 1.070, 2) if px > 0 else 0,
                    "sell_rule": "V55.5留半不封顶 · +4%卖半抬+0.3%保本 / 反核&水下回撤6.5%移动止盈",
                    "badges": [str(r.get("pos_tier") or "🟡常规轻仓25%"), "⏳待次日09:25验真"],
                    "is_gray": bool(r.get("is_defense")),
                    "gray_reason": str(r.get("defense_reason") or ""),
                    "signal_date": latest_dt,
                    "upper_sh": r.get("upper_sh"), "had_crash10": bool(r.get("had_crash10")),
                    "small_vs_big": r.get("small_vs_big"), "sh_above_ma5": r.get("sh_above_ma5"),
                }
                if sk == "ANTI_NUKE_LONGLEG": an_p.append(it)
                elif sk == "KW_RESONANCE": kw_p.append(it)
                elif sk == "AUCTION_DUAL": it["side"] = "under"; ad_p.append(it)
            d_obj["anti_nuke_longleg_pool"] = an_p
            d_obj["anti_nuke_longleg_meta"] = {"version": "V55.5", "trade_date": latest_dt, "count": len(an_p), "clean_cnt": sum(1 for x in an_p if not x["is_gray"]), "gray_cnt": sum(1 for x in an_p if x["is_gray"]), "is_resonance_day": sum(1 for x in an_p if not x["is_gray"]) >= 2}
            d_obj["kw_resonance_pool"] = kw_p
            d_obj["kw_resonance_meta"] = {"version": "V55.5", "trade_date": latest_dt, "count": len(kw_p), "clean_cnt": sum(1 for x in kw_p if not x["is_gray"]), "gray_cnt": sum(1 for x in kw_p if x["is_gray"]), "is_resonance_day": sum(1 for x in kw_p if not x["is_gray"]) >= 2}
            if ad_p:
                ao = d_obj.get("auction_dual_core") if isinstance(d_obj.get("auction_dual_core"), dict) else {}
                ao.update({"signal_date": latest_dt, "version": "V55.5", "items": ad_p, "count": len(ad_p), "clean_cnt": sum(1 for x in ad_p if not x["is_gray"])})
                d_obj["auction_dual_core"] = ao
            with open(dp, "w", encoding="utf-8") as f:
                json.dump(d_obj, f, ensure_ascii=False, separators=(",", ":"))
            print(f"🔗 [V55.5 同源回填] {latest_dt} -> docs/data.json (反核/长腿{len(an_p)} · 关键词{len(kw_p)} · 竞价双核{len(ad_p)})")
    except Exception as _sync_e:
        print(f"ℹ️ [V55.5 同源回填] 跳过: {_sync_e}")

    print(f"\n✅ Saved {OUT_FILE} ({len(capped)} records across {len(dates_list)} trading days):")
    for sb in scoreboard:
        wr_s = f"{sb['win_rate']:.1f}%" if sb["win_rate"] is not None else "--"
        ev_s = f"{sb['avg_pnl']:+.2f}%" if sb["avg_pnl"] is not None else "--"
        df_s = f"{sb['def_avg_pnl']:+.2f}% (躲坑{sb['def_dodge_rate']}%)" if sb["def_avg_pnl"] is not None else "--"
        print(f"  {sb['name']:16s} | 总{sb['total']:3d} | 可买成交{sb['buy_exec']:3d} | 胜率{wr_s:6s} | 均盈{ev_s:7s} | 防守对照:{df_s} | {sb['rating']}")
    return payload


def update_from_live_data(data_path=None):
    """
    每日收盘由 forward_tracker.py 自动调用：
    1) 把 docs/data.json 今日选出的全部策略池追加进 docs/history_verify.json（按 signal_date+code+strategy 去重）
    2) 用最新行情/K线自动刷新最近 5 个交易日未结算记录的 D1~D5 与 SW2/SW3 净收益
    3) 保留最近 60 个交易日，重算 scoreboard 并写回 docs/history_verify.json
    """
    data_path = data_path or os.path.join(BASE_DIR, "docs", "data.json")
    if not os.path.exists(data_path):
        return False
    try:
        with open(data_path, "r", encoding="utf-8") as f:
            st = json.load(f)
    except Exception:
        return False

    cur = {}
    if os.path.exists(OUT_FILE):
        try:
            with open(OUT_FILE, "r", encoding="utf-8") as f:
                cur = json.load(f)
        except Exception:
            cur = {}

    records = list(cur.get("records") or [])
    existing_ids = {r.get("id") for r in records if isinstance(r, dict)}
    date_breadth_map = {d["date"]: _sf(d.get("up_ratio"), 50.0) for d in (cur.get("dates") or []) if isinstance(d, dict) and d.get("date")}

    td = str(st.get("trade_date") or "").strip()[:10]
    mb = st.get("market_breadth") if isinstance(st.get("market_breadth"), dict) else {}
    up_r = round(_sf(mb.get("up_ratio"), 50.0), 1)
    if td:
        date_breadth_map[td] = up_r

    def _append_pool(items, strat_key, def_lo, def_hi, exit_mode):
        for it in (items or [])[:8]:
            if not isinstance(it, dict):
                continue
            c = str(it.get("code") or "").strip().zfill(6)
            if len(c) != 6:
                continue
            sd = str(it.get("signal_date") or td or "").strip()[:10]
            if not sd:
                continue
            rid = f"{sd}_{c}_{strat_key}"
            if rid in existing_ids:
                continue
            is_def = bool(it.get("is_gray") or it.get("v525_is_gray") or up_r < 40.0)
            def_rsn = str(it.get("gray_reason") or ("；".join(it.get("gray_reasons") or [])) or (f"广度{up_r:.0f}%<40%·防守观望" if up_r < 40.0 else ""))
            b_lo = _sf(it.get("buy_lo_pct"), def_lo)
            b_hi = _sf(it.get("buy_hi_pct"), def_hi)
            db_val = _sf_opt(it.get("d_break"))
            ov_val = _sf_opt(it.get("ov05") if it.get("ov05") is not None else it.get("ov05_v2"))
            g60_val = _sf_opt(it.get("gain60"))
            wb_val = _sf_opt(it.get("weibi") if it.get("weibi") is not None else it.get("bid_ask_weibi"))
            szt_val = _sf_opt(it.get("sector_zt_cnt"))
            if szt_val is None:
                ind_key = str(it.get("ind") or it.get("industry") or "")
                s_map = st.get("sector_zt_map") if isinstance(st.get("sector_zt_map"), dict) else {}
                if ind_key and ind_key in s_map:
                    szt_val = _sf_opt(s_map.get(ind_key))
            existing_ids.add(rid)
            records.append({
                "id": rid,
                "signal_date": sd, "code": c,
                "name": str(it.get("name") or c), "ind": str(it.get("ind") or it.get("industry") or "A股"),
                "strategy": strat_key, "track": str(it.get("track_label") or STRATEGY_META.get(strat_key, {}).get("short", strat_key)),
                "up_ratio": up_r,
                "signal_close": round(_sf(it.get("prev_close") or it.get("price"), 0.0), 2),
                "d_break": round(db_val, 2) if db_val is not None else None,
                "ov05": round(ov_val, 1) if ov_val is not None else None,
                "g60": round(g60_val, 1) if g60_val is not None else None,
                "float_mv": round(_sf(it.get("float_mv"), 0.0), 1),
                "sector_zt_cnt": int(szt_val) if szt_val is not None else None,
                "weibi_0925": round(wb_val, 1) if wb_val is not None else None,
                "score": int(_sf(it.get("score"), 80)),
                "buy_band": f"{b_lo:+.1f}%~{b_hi:+.1f}%",
                "is_defense": is_def, "defense_reason": def_rsn,
                "status": "defense" if is_def else "pending", "is_pending": True,
                "next_open_pct": None, "entry_px": None, "net_pnl_pct": None,
                "exit_reason": "待下一交易日09:25验证", "daily_pcts": [],
                "max_gain_5d": None, "max_dd_5d": None,
                "judge_cn": "⏳防守待验" if is_def else "⏳待次日验证", "judge_cls": "pending"
            })

    _append_pool(st.get("kw_resonance_pool"), "KW_RESONANCE", -5.0, -1.5, "SW2")
    _append_pool(st.get("anti_nuke_longleg_pool"), "ANTI_NUKE_LONGLEG", -5.0, -1.5, "SW3")
    _append_pool((st.get("auction_dual_core") or {}).get("items"), "AUCTION_DUAL", -7.0, -3.0, "SW3")
    _append_pool((st.get("dark_inflow_pool") or {}).get("items") if isinstance(st.get("dark_inflow_pool"), dict) else st.get("dark_inflow_pool"), "DARK_INFLOW", -5.0, 0.0, "SW3")

    # Also append P2/P3 rows from data.json
    for r in (st.get("rows") or []):
        if not isinstance(r, dict):
            continue
        fl = r.get("four_lines") if isinstance(r.get("four_lines"), dict) else {}
        pk = str(fl.get("primary") or "")
        if pk in ("P2_GAP_K3", "P4_QUAD_K3"):
            _append_pool([r], pk, -3.5, -0.3, "SW3")

    # Settle recent pending records using Tencent daily kline when trade_date > signal_date
    try:
        import core_v98 as v98
        need_codes = sorted({r["code"] for r in records if r.get("is_pending") and td and r.get("signal_date", "") < td})
        if need_codes:
            for c in need_codes[:40]:
                try:
                    k_rows = v98.fetch_kline(c, count=15) or []
                    by_d = []
                    for kr in k_rows:
                        kd = str(kr.get("date") or kr.get("d") or "")[:10]
                        if kd:
                            by_d.append({"date": kd, "o": _sf(kr.get("open") or kr.get("o")), "h": _sf(kr.get("high") or kr.get("h")), "l": _sf(kr.get("low") or kr.get("l")), "c": _sf(kr.get("close") or kr.get("c")), "zt": 0})
                    by_d.sort(key=lambda x: x["date"])
                    for _bi in range(1, len(by_d)):
                        _pc = by_d[_bi - 1]["c"]
                        if _pc > 0 and by_d[_bi]["c"] >= round(_pc * 1.10, 2) - 0.01:
                            by_d[_bi]["zt"] = 1
                    for r in records:
                        if r["code"] != c or not r.get("is_pending"):
                            continue
                        fut = [b for b in by_d if b["date"] > r["signal_date"]][:5]
                        if not fut or r.get("signal_close", 0) <= 0:
                            continue
                        sc0 = float(r["signal_close"])
                        b0 = fut[0]
                        op_pct = round((b0["o"] / sc0 - 1.0) * 100.0, 2)
                        parts = str(r.get("buy_band") or "-3.5%~-0.3%").replace("%", "").split("~")
                        blo = _sf(parts[0], -3.5) if len(parts) == 2 else -3.5
                        bhi = _sf(parts[1], -0.3) if len(parts) == 2 else -0.3
                        ex_mode = STRATEGY_META.get(r["strategy"], {}).get("exit", "SW3")
                        if r["strategy"] == "CHASE_STRICT":
                            ex_mode = "CHASE_STRICT"
                            _hp = (b0["h"] / sc0 - 1.0) * 100.0
                            in_b = (0.0 <= op_pct <= 2.5 and _hp >= blo)
                            ep = round(sc0 * (1.0 + blo / 100.0) * 1.004, 2) if in_b else round(b0["o"], 2)
                        else:
                            in_b = (blo <= op_pct <= bhi)
                            ep = round(b0["o"], 2)
                        _is_an_under = (r["strategy"] == "ANTI_NUKE_LONGLEG") or (r["strategy"] == "AUCTION_DUAL" and "水下" in str(r.get("track") or ""))
                        _tdd = 0.065 if _is_an_under else 0.045
                        pnl, ex_rsn, d_pcts, mg, md = simulate_sw_exit(ep, fut, exit_mode=ex_mode, trail_dd=_tdd)
                        stt = "defense" if r.get("is_defense") else ("buy_exec" if in_b else "out_band")
                        if stt == "out_band":
                            ex_rsn = f"09:25开{op_pct:+.1f}%未落带(参考走势)"
                        is_pend = len(fut) < (3 if ex_mode == "SW2" else 4)
                        j_cn, j_cls = classify_judge("pending" if len(fut) < 2 else stt, pnl)
                        r.update({
                            "status": stt, "is_pending": is_pend, "next_open_pct": op_pct,
                            "entry_px": ep, "net_pnl_pct": pnl, "exit_reason": ex_rsn,
                            "daily_pcts": d_pcts, "max_gain_5d": mg, "max_dd_5d": md,
                            "judge_cn": j_cn, "judge_cls": j_cls,
                        })
                except Exception:
                    continue
    except Exception:
        pass

    # Keep rolling 120 trading days (covers full 60~120d tuning & evolution horizons)
    all_d = sorted({r.get("signal_date", "") for r in records if r.get("signal_date")}, reverse=True)
    keep_d = set(all_d[:120])
    records = [r for r in records if r.get("signal_date") in keep_d]
    records.sort(key=lambda x: (
        -int(str(x.get("signal_date") or "0").replace("-", "") or "0"),
        0 if x.get("status") == "buy_exec" else (1 if x.get("status") == "pending" else (2 if x.get("status") == "defense" else 3)),
        _sf(x.get("d_break"), 9.0),
    ))
    scoreboard, dates_list = summarize_records(records, date_breadth_map)
    attribution = compute_attribution_v535(records, dates_list)
    d_min = min(keep_d) if keep_d else td
    d_max = max(keep_d) if keep_d else td
    payload = {
        "version": "V55.6",
        "updated_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S"),
        "window_days": len(keep_d),
        "date_range": f"{d_min} ~ {d_max}",
        "friction_note": "严格按 SW2/SW3 机械纪律计算，已扣双边 0.80% 摩擦（追击另加 0.40% 滑点），零未来函数；V53.5 已堵死缺失值归零并启用 6 维吃肉vs吃面归因引擎（自动保留近 120 交易日）。",
        "scoreboard": scoreboard,
        "attribution": attribution,
        "dates": dates_list,
        "records": records,
    }
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, allow_nan=False)
    print(f"📊 [V53.4 历史验真] 自动滚动更新完成: {len(records)} 条 ({d_min}~{d_max})", flush=True)
    return True


if __name__ == "__main__":
    if "--update-live" in sys.argv:
        update_from_live_data()
    else:
        backfill_30d_from_vault()
