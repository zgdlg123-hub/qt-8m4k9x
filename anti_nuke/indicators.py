"""
方案 A（稳健翻倍共振双核）核心指标与公式引擎：
  1. 引擎 ①「极品 P2 · 跳空双盾」：昨日跳空≥1%不补昨高 + 强收≥0.60 + 市值≤80亿 + ov05≤12% + 防大面双盾
  2. 引擎 ②「极品 P3 · 微盘双盾」：昨日温和起势阳3.6~8.8% + 量比1.05~2.0 + 换手2.5~9% + 市值≤25亿 + ov05≤12% + 防大面双盾
  3. 09:25 实时盘口掐尖打分：综合引擎底分 + ov05轻套 + 微盘溢价 + 委比/低开抢筹气质 + 轨迹抢筹
  4. 保留上方筹码 ov05 / ov10、防大面双盾、均量体制等全部诊断指标供 K 线评价弹窗展示
"""

import math
from datetime import datetime, timedelta, timezone
_BJ_TZ = timezone(timedelta(hours=8))
from typing import Dict, List, Optional, Tuple
from config import CFG


def calc_chengjie(auction_amt_wan: float, fmv_yi: float) -> float:
    """承接 = 竞价成交额 ÷ 流通市值 × 100%"""
    if fmv_yi <= 0:
        return 0.0
    return round((auction_amt_wan / 10000.0) / fmv_yi * 100.0, 2)


def calc_entity_position(open_price: float, prev_close: float, prev_high: float, prev_low: float) -> float:
    """实体位：开盘价相对昨日收盘的偏离 (%)"""
    if prev_close <= 0:
        return 0.0
    return round((open_price - prev_close) / prev_close * 100.0, 2)


def _ema(values: List[float], span: int) -> float:
    if not values:
        return 0.0
    k = 2.0 / (span + 1.0)
    e = values[0]
    for v in values[1:]:
        e = v * k + e * (1.0 - k)
    return e


def calc_vol_regime(daily_bars: List[Dict]) -> Tuple[bool, float]:
    """均量线体制：比较成交量 EMA5 与 EMA60"""
    vols = [float(b.get("volume", 0.0) or 0.0) for b in daily_bars]
    if len(vols) < 10 or sum(vols) <= 0:
        return True, 1.0
    e_fast = _ema(vols[-CFG["vol_ema_fast"] * 3:], CFG["vol_ema_fast"])
    e_slow = _ema(vols[-CFG["vol_ema_slow"]:], CFG["vol_ema_slow"])
    if e_slow <= 0:
        return True, 1.0
    return e_fast > e_slow, round(e_fast / e_slow, 2)


def calc_ov_band(daily_bars: List[Dict], open_price: float, band_pct: float = 0.05) -> float:
    """
    计算近 60 日衰减成交量落在 (open_price, open_price * (1 + band_pct)] 上方套牢占比 (%)。
    band_pct=0.05 -> ov05（方案 A 极致轻套核心标尺，红线 <= 12.0%）
    """
    if not daily_bars or open_price <= 0:
        return 25.0
    window = daily_bars[-60:]
    n = len(window)
    ub = open_price * (1.0 + band_pct)
    total_w = 0.0
    upper_w = 0.0
    for idx, b in enumerate(window):
        age = n - 1 - idx
        vol = float(b.get("volume", 1.0) or 1.0)
        w = vol * (0.96 ** age)
        lo = float(b["low"])
        hi = float(b["high"])
        if hi <= lo:
            cl = float(b["close"])
            ov = 1.0 if (open_price < cl <= ub) else 0.0
        else:
            inter = min(hi, ub) - max(lo, open_price)
            ov = max(0.0, inter) / (hi - lo)
        total_w += w
        upper_w += w * ov
    return round((upper_w / total_w * 100.0), 1) if total_w > 0 else 25.0


def calc_upper_chip_pressure(daily_bars: List[Dict], open_price: float) -> Tuple[float, str]:
    """返回 (ov05比例 0~1, 筹码标签)"""
    ov05_pct = calc_ov_band(daily_bars, open_price, band_pct=0.05)
    ratio = round(ov05_pct / 100.0, 3)
    if ov05_pct <= 8.0:
        label = "极轻套✓"
    elif ov05_pct <= CFG["ov05_max_pct"]:
        label = "筹码干净"
    elif ov05_pct >= 25.0:
        label = "重套牢"
    else:
        label = "中性"
    return ratio, label


def classify_temperament(
    prev_limit_up: bool,
    gap_pct: float,
    weibi: float,
    prev_broken_board: bool = False,
) -> str:
    """09:25 实时盘口气质判定"""
    if prev_limit_up or prev_broken_board:
        if gap_pct >= 3.0:
            return "强转强"
        if gap_pct < 0:
            return "强转弱"
        return "平"
    if gap_pct >= 5.0:
        return "弱转强"
    if gap_pct <= CFG["temper_gap_threshold"]:
        if weibi >= CFG["weibi_grab_chip"]:
            return "低开抢筹"
        if weibi >= CFG["weibi_support"]:
            return "低开承接"
        return "弱转弱"
    return "平"


def extract_t1_features(daily_bars: List[Dict], open_price: float, fmv_yi: float, ltag_wan: float = 0.0) -> Optional[Dict]:
    """
    基于严格 T-1 历史日 K（不含今日）+ 今日开盘价，计算方案 A 全部正交特征。
    """
    if len(daily_bars) < 62 or open_price <= 0:
        return None

    prev = daily_bars[-1]
    prev2 = daily_bars[-2]
    pc = float(prev["close"])
    po = float(prev["open"])
    ph = float(prev["high"])
    pl = float(prev["low"])
    pv = float(prev.get("volume", 0.0) or 0.0)
    prev_pct = float(prev.get("pct_chg", 0.0) or 0.0)
    if pc <= 0:
        return None

    gap_pct = (open_price - pc) / pc * 100.0
    prev_amp = max(ph - pl, 0.001)
    prev_close_pos = (pc - pl) / prev_amp
    prev_is_zt = (prev_pct >= 9.5) and (abs(pc - ph) <= max(0.02, pc * 0.002))

    # 昨日相对前日最高价的跳空幅度与是否不补缺口
    h2 = float(prev2["high"])
    prev_gap_vs_h2 = ((po / h2 - 1.0) * 100.0) if h2 > 0 else -99.0
    gap_no_fill = (prev_gap_vs_h2 >= CFG["p2_gap_up_min_pct"]) and (pl >= h2 * 0.999)

    # 昨日相对前 5 日均量 vr5
    vols_5 = [float(b.get("volume", 0.0) or 0.0) for b in daily_bars[-6:-1]]
    avg_v5 = sum(vols_5) / len(vols_5) if vols_5 else 0.0
    prev_vr5 = (pv / avg_v5) if avg_v5 > 0 else 1.0

    # 昨日换手率 (%)：优先用精确流通股本 ltag_wan，否则用 fmv_yi / pc 反推流通股本(万股)
    eff_ltag_wan = ltag_wan if ltag_wan > 0 else ((fmv_yi * 10000.0 / pc) if (fmv_yi > 0 and pc > 0) else 0.0)
    # 注意：腾讯日 K 成交量单位为手（=100股），换手% = vol_hand / ltag_wan
    prev_turn = (pv / eff_ltag_wan) if eff_ltag_wan > 0 else 4.0

    # 近 20 日日均成交额 (万)
    amts_20 = []
    for b in daily_bars[-20:]:
        bv = float(b.get("volume", 0.0) or 0.0)
        b_avg_p = (float(b["open"]) + float(b["high"]) + float(b["low"]) + float(b["close"])) * 0.25
        amts_20.append(bv * b_avg_p / 100.0)
    avg_amt20_wan = sum(amts_20) / len(amts_20) if amts_20 else 0.0

    # 60日涨幅 / 5日涨幅 / 开盘偏离 MA20 / 距60日高点空间
    c60 = float(daily_bars[-61]["close"])
    g60 = ((pc - c60) / c60 * 100.0) if c60 > 0 else 0.0
    c5 = float(daily_bars[-6]["close"])
    g5 = ((pc - c5) / c5 * 100.0) if c5 > 0 else 0.0
    ma20 = sum(float(b["close"]) for b in daily_bars[-20:]) / 20.0
    bias20 = ((open_price - ma20) / ma20 * 100.0) if ma20 > 0 else 0.0
    hi60 = max(float(b["high"]) for b in daily_bars[-60:])
    space60 = ((hi60 - open_price) / open_price * 100.0) if open_price > 0 else 0.0

    ov05 = calc_ov_band(daily_bars, open_price, band_pct=0.05)

    return {
        "prev_pct": round(prev_pct, 2),
        "prev_close_pos": round(prev_close_pos, 2),
        "prev_is_zt": prev_is_zt,
        "prev_gap_vs_h2": round(prev_gap_vs_h2, 2),
        "gap_no_fill": gap_no_fill,
        "prev_vr5": round(prev_vr5, 2),
        "prev_turn": round(prev_turn, 2),
        "avg_amt20_wan": round(avg_amt20_wan, 0),
        "g60": round(g60, 1),
        "g5": round(g5, 1),
        "bias20": round(bias20, 1),
        "space60": round(space60, 1),
        "ov05": ov05,
        "gap_pct": round(gap_pct, 2),
        "fmv_yi": round(fmv_yi, 1),
    }


def check_plan_a_engines(
    daily_bars: List[Dict],
    open_price: float,
    fmv_yi: float,
    ltag_wan: float = 0.0,
) -> Tuple[List[str], List[str], Optional[Dict]]:
    """
    方案 A 稳健翻倍双引擎严格判定：
      - 引擎 ①：极品 P2 · 跳空双盾（7年盲测 74.4% 胜率 / PF 3.43）
      - 引擎 ②：极品 P3 · 微盘双盾（7年单引擎 +110.6% / 最大回撤 -16.2%）
    返回 (hits_list, reasons_list, feat_dict)
    """
    feat = extract_t1_features(daily_bars, open_price, fmv_yi, ltag_wan=ltag_wan)
    if feat is None:
        return [], [], None

    hits: List[str] = []
    reasons: List[str] = []

    # 通用前置硬闸：开盘价、低开区间、日均流动性、极轻套 ov05<=12%、空间>=4%、昨日非涨停
    if not (CFG["price_min"] <= open_price <= CFG["price_max"]):
        return [], [], feat
    if not (CFG["gap_min"] <= feat["gap_pct"] <= CFG["gap_max"]):
        return [], [], feat
    if feat["avg_amt20_wan"] < CFG["min_avg_amt20_wan"]:
        return [], [], feat
    if feat["ov05"] > CFG["ov05_max_pct"] or feat["space60"] < CFG["space60_min_pct"]:
        return [], [], feat
    if feat["prev_is_zt"]:
        return [], [], feat

    # 引擎 ①：极品 P2 · 跳空双盾
    if (
        feat["gap_no_fill"]
        and feat["prev_close_pos"] >= CFG["p2_close_pos_min"]
        and CFG["fmv_min_yi"] <= fmv_yi <= CFG["p2_fmv_max_yi"]
        and feat["g60"] <= CFG["p2_g60_max"]
        and feat["g5"] < CFG["p2_g5_max"]
        and feat["bias20"] < CFG["p2_bias20_max"]
    ):
        hits.append("极品P2·跳空双盾")
        reasons.append(
            f"昨跳空+{feat['prev_gap_vs_h2']:.1f}%不补缺+强收{feat['prev_close_pos']:.2f}+轻套ov05={feat['ov05']:.1f}%+双盾通过"
        )

    # 引擎 ②：极品 P3 · 微盘双盾
    if (
        CFG["p3_pct_min"] <= feat["prev_pct"] <= CFG["p3_pct_max"]
        and feat["prev_close_pos"] >= CFG["p3_close_pos_min"]
        and CFG["p3_vr5_min"] <= feat["prev_vr5"] <= CFG["p3_vr5_max"]
        and CFG["p3_turn_min"] <= feat["prev_turn"] <= CFG["p3_turn_max"]
        and CFG["fmv_min_yi"] <= fmv_yi <= CFG["p3_fmv_max_yi"]
        and feat["g60"] <= CFG["p3_g60_max"]
        and feat["g5"] < CFG["p3_g5_max"]
        and feat["bias20"] < CFG["p3_bias20_max"]
    ):
        hits.append("极品P3·微盘双盾")
        reasons.append(
            f"昨起势+{feat['prev_pct']:.1f}%+量比{feat['prev_vr5']:.2f}x+换手{feat['prev_turn']:.1f}%+微盘{fmv_yi:.0f}亿+ov05={feat['ov05']:.1f}%"
        )

    return hits, reasons, feat


def score_plan_a(
    hits: List[str],
    feat: Dict,
    temperament: str,
    weibi: float,
    track_score: float = 0.0,
    weekday: Optional[int] = None,
) -> int:
    """
    方案 A 09:25 共振日掐尖综合分（0~99）：
    当多票共振日出现 2~10 只达标票时，结合【引擎纯度 + ov05极轻套 + 微盘优势 + 09:25 实时委比抢筹】挑出前 2 名锁进黄金 1~2 仓！
    """
    if weekday is None:
        weekday = datetime.now(_BJ_TZ).isoweekday()

    score = 62.0
    if len(hits) >= 2:
        score += 14.0  # P2+P3 双响炮极品
    elif "极品P2·跳空双盾" in hits:
        score += 10.0 + (4.0 if weekday in (4, 5) else 0.0)
    elif "极品P3·微盘双盾" in hits:
        score += 11.0

    # 上方套牢越轻越加分 (ov05 ∈ [0, 12])
    ov05 = float(feat.get("ov05", 10.0))
    score += max(0.0, (12.0 - ov05) * 0.9)

    # 市值越轻弹性越强
    fmv = float(feat.get("fmv_yi", 25.0))
    if fmv <= 20.0:
        score += 5.0
    elif fmv <= 30.0:
        score += 3.0

    # 09:25 实时盘口委比与抢筹气质（把我们做的 09:25 竞价能力用在共振掐尖刀刃上！）
    if temperament == "低开抢筹" or weibi >= 70.0:
        score += 8.0
    elif temperament == "低开承接" or weibi >= 40.0:
        score += 4.0
    elif weibi < -30.0:
        score -= 4.0

    score += max(-3.0, min(6.0, track_score * 0.5))
    return int(round(max(1, min(99, score))))


# ================= 以下函数保留向后兼容（供历史回测脚本调用） =================

def check_veto_gates(daily_bars: List[Dict], open_price: float = 0.0) -> Tuple[bool, str]:
    if len(daily_bars) >= 21:
        c20 = float(daily_bars[-21]["close"])
        c_last = float(daily_bars[-1]["close"])
        if c20 > 0 and (c_last - c20) / c20 * 100.0 >= CFG["risk_max_20d_gain"]:
            return False, "硬风控:20日涨>=85%"
    if len(daily_bars) >= 6:
        c5 = float(daily_bars[-6]["close"])
        c_last = float(daily_bars[-1]["close"])
        if c5 > 0 and (c_last - c5) / c5 * 100.0 >= CFG["risk_max_5d_gain"]:
            return False, "防大面盾1:5日涨>=20%"
    if len(daily_bars) >= 20 and open_price > 0:
        ma20 = sum(float(b["close"]) for b in daily_bars[-20:]) / 20.0
        if ma20 > 0 and (open_price - ma20) / ma20 * 100.0 >= CFG["risk_max_bias20"]:
            return False, "防大面盾2:偏离MA20>=20%"
    return True, "通过"


def check_long_leg(daily_bars: List[Dict], gap_pct: float, vol_ratio: float, weibi: float) -> Tuple[bool, str]:
    if len(daily_bars) < 5:
        return False, "日K不足"
    recent = daily_bars[-CFG["ll_active_lookback"]:]
    prev = daily_bars[-1]
    if not any(b["pct_chg"] >= CFG["ll_big_yang_pct"] for b in recent):
        return False, "近期无大阳"
    max_high = max(b["high"] for b in recent)
    pb = (prev["close"] - max_high) / max_high * 100.0 if max_high > 0 else 0.0
    if pb < CFG["ll_pullback_max_depth"]:
        return False, "破位过深"
    if not any(((min(b["open"], b["close"]) - b["low"]) / (b["high"] - b["low"]) >= CFG["ll_lower_shadow_min"])
               for b in daily_bars[-5:] if b["high"] > b["low"]):
        return False, "无长下影"
    if not (CFG["gap_min"] <= gap_pct <= CFG["gap_max"]) or vol_ratio < CFG["ll_vol_ratio_min"]:
        return False, "开盘或量比不达标"
    return True, f"回撤{pb:.1f}%+长下影"


def check_anti_nuke(daily_bars: List[Dict], gap_pct: float, weibi: float, prev_broken_board: bool = False) -> Tuple[bool, str]:
    if len(daily_bars) < 3:
        return False, "日K不足"
    prev, prev2 = daily_bars[-1], daily_bars[-2]
    two_day_drop = prev["pct_chg"] + prev2["pct_chg"]
    gain_20d = ((prev["close"] - daily_bars[-21]["close"]) / daily_bars[-21]["close"] * 100.0) if (len(daily_bars) >= 21 and daily_bars[-21]["close"] > 0) else 0.0
    ok = prev["pct_chg"] <= CFG["an_drop_pct"] or two_day_drop <= -5.5 or prev_broken_board or prev["pct_chg"] >= 7.0 or (gain_20d >= CFG["an_strong_trend_20d"] and prev["pct_chg"] >= CFG["an_strong_yang_pct"])
    if not ok or gap_pct < CFG["an_gap_min"] or gap_pct > CFG["gap_max"] or weibi < CFG["an_weibi_min"]:
        return False, "不满足反核"
    return True, f"分歧低开{gap_pct:.2f}%"


def check_deep_wash(hits: List[str], gap_pct: float, weibi: float, chengjie: float, vol_ratio: float) -> bool:
    return (len(hits) >= 2) and (gap_pct <= CFG["dw_gap_max"]) and (weibi >= CFG["dw_weibi_min"]) and (chengjie >= CFG["dw_chengjie_min"] or vol_ratio >= CFG["dw_vr_min"])


def score_b_pool(hits, temperament, gap_pct, vol_ratio, weibi, market_temp, track_score=0.0, chip_label="中性", vol_ema_active=True) -> int:
    score = CFG["score_base"] + (CFG["score_hit_long_leg"] if "低吸长腿 8" in hits else 0.0) + (CFG["score_hit_anti_nuke"] if "反核标 8" in hits else 0.0)
    score += max(0.0, min(CFG["score_gap_depth_cap"], -gap_pct)) * CFG["score_gap_depth_coef"]
    score += min(14.0, math.log1p(max(0.0, vol_ratio)) * CFG["score_vr_log_coef"])
    if temperament == "低开抢筹":
        score += CFG["score_grab_chip_bonus"]
    return int(round(max(0, min(99, score))))
