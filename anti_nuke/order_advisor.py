"""
方案 A（稳健翻倍派 · 2 槽 × 50% · 多票共振日开火 · SW3 机械条件单）挂单参谋引擎
核心铁律：
  1. 跌停熔断（≥30只跌停） -> 🔴 强制休战，不买
  2. 孤立日（当天全市场 < 2 只达标） -> ⚪ 孤立日陷阱（7年实证胜率48%亏钱），建议股数=0，空仓观望！
  3. 多票共振日（当天 ≥ 2 只达标） -> 🔥 开火！按 09:25 实时盘口掐尖分锁定前 2 名：
       - 第 1 名：👑 黄金 1 仓（50% 资金）
       - 第 2 名：🥈 黄金 2 仓（50% 资金）
       - 第 3 名及以后：备选观察（仅当 1/2 仓弃单时替补）
  4. 自动算好手机券商 SW3 条件单精确价格：
       - 挂买价：今开 × 1.003（+0.3% 防踏空，开盘破 -2% 放弃）
       - 卖半价：买入价 × 1.040（+4.0% 卖一半，并把余半止损抬到 +0.3% 保本价）
       - 全清价：买入价 × 1.070（+7.0% 机械全清，封涨停顺延）
       - 核损价：买入价 × 0.935（-6.5% 硬止损）/ 14:55 收盘破 -3.0% 砍 / 最多拿 3 日
"""

from typing import Dict, List
from config import CFG


def advise_order(
    item: Dict,
    rank: int,
    market: Dict,
    total_capital: float = 100000.0,
) -> Dict:
    op = float(item.get("open", 0) or 0)
    if op <= 0:
        op = 10.0
    weibi = float(item.get("weibi", 0) or 0)
    temper = str(item.get("temperament", "平"))
    hits = item.get("hits", [])
    cb = bool(market.get("circuit_breaker", False))
    resonance_cnt = int(market.get("resonance_count", 0) or 0)
    is_resonance = resonance_cnt >= CFG["resonance_min_count"]

    limit_price = round(op * (1.0 + CFG["buy_slip_max_pct"] / 100.0), 2)
    abandon_price = round(op * 0.98, 2)

    # SW3 机械条件单精确价位
    sw3_half_price = round(limit_price * (1.0 + CFG["sw3_split_half_pct"] / 100.0), 2)
    sw3_be_price = round(limit_price * (1.0 + CFG["sw3_breakeven_pct"] / 100.0), 2)
    sw3_full_price = round(limit_price * (1.0 + CFG["sw3_full_tp_pct"] / 100.0), 2)
    sw3_close_stop = round(limit_price * (1.0 + CFG["sw3_close_stop_pct"] / 100.0), 2)
    sw3_nuke_price = round(limit_price * (1.0 + CFG["sw3_hard_nuke_pct"] / 100.0), 2)

    if cb:
        priority = "STOP"
        priority_label = "🔴 股灾熔断·不买"
        priority_color = "red"
        buy_window = "全市场跌停≥30只触发极端熔断，今日空仓保命"
        order_style = "强制空仓"
        shares = 0
        reason = "极端跌停潮时暂避锋芒，管住手就是赚。"
    elif not is_resonance:
        priority = "WAIT"
        priority_label = "⚪ 孤立日·只看不买"
        priority_color = "gray"
        buy_window = "今日仅 1 只达标（孤立日陷阱），7年实证胜率48%亏钱，严禁开仓！"
        order_style = "空仓观望"
        shares = 0
        reason = "单票孤军深入缺乏资金共振；只保留展示用于复盘，等共振日≥2只再开火。"
    elif rank == 1:
        priority = "P0"
        priority_label = "👑 黄金1仓 (50%)"
        priority_color = "gold"
        buy_window = "09:25:15~09:29:50 预埋，或 09:30~09:35 不破开盘直入"
        order_style = "限价 +0.3% 扫单（半仓主攻）"
        reason = f"多票共振日({resonance_cnt}只)第1顺位 · {'+'.join(hits)} · 委比{weibi:+.0f}%({temper})，锁入黄金1仓。"
        raw_lots = int((total_capital * CFG["per_slot_pct"]) // (limit_price * 100.0))
        shares = max(100, raw_lots * 100)
    elif rank == 2:
        priority = "P1"
        priority_label = "🥈 黄金2仓 (50%)"
        priority_color = "red"
        buy_window = "09:25:15~09:35 确认不破放弃线，与1仓同步分散"
        order_style = "限价 +0.3% 扫单（半仓主攻）"
        reason = f"多票共振日({resonance_cnt}只)第2顺位 · {'+'.join(hits)} · 委比{weibi:+.0f}%({temper})，锁入黄金2仓。"
        raw_lots = int((total_capital * CFG["per_slot_pct"]) // (limit_price * 100.0))
        shares = max(100, raw_lots * 100)
    else:
        priority = "P2"
        priority_label = f"备选替补 #{rank}"
        priority_color = "blue"
        buy_window = "仅当前 2 仓跌破放弃线或买不到时替补介入"
        order_style = "替补观察"
        shares = 0
        reason = "方案A严格2槽制（每槽50%），把资金集中在盘口最强的前2名。"

    exit_rule = (
        f"SW3机械单：冲+4%(¥{sw3_half_price:.2f})卖半并将余半止损抬至+0.3%(¥{sw3_be_price:.2f})保本｜"
        f"冲+7%(¥{sw3_full_price:.2f})全清(涨停顺延)｜核损-6.5%(¥{sw3_nuke_price:.2f})｜14:55破-3%(¥{sw3_close_stop:.2f})砍｜最多3日"
    )

    return {
        "priority": priority,
        "priority_label": priority_label,
        "priority_color": priority_color,
        "buy_window": buy_window,
        "order_style": order_style,
        "limit_price": limit_price,
        "abandon_price": abandon_price,
        "stop_loss_price": sw3_nuke_price,
        "sw3_half_price": sw3_half_price,
        "sw3_be_price": sw3_be_price,
        "sw3_full_price": sw3_full_price,
        "sw3_close_stop": sw3_close_stop,
        "sw3_nuke_price": sw3_nuke_price,
        "suggested_shares": shares,
        "suggested_amount": round(shares * limit_price, 0),
        "reason": reason,
        "exit_rule": exit_rule,
    }


def enrich_items_with_advice(items: List[Dict], market: Dict, total_capital: float = 100000.0) -> List[Dict]:
    # 自动补齐共振计数，防止调用方漏传
    m = dict(market)
    if "resonance_count" not in m:
        m["resonance_count"] = len(items)
    enriched = []
    for idx, it in enumerate(items, 1):
        copy_it = dict(it)
        copy_it["rank"] = idx
        copy_it["advice"] = advise_order(copy_it, idx, m, total_capital=total_capital)
        enriched.append(copy_it)
    return enriched
