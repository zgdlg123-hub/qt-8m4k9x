"""选股策略实现（参数与 libgojni.so DefaultParams 完全对齐）。"""
import pandas as pd
from .indicators import add_ma, add_macd, to_weekly


def market_grade(score: float) -> str:
    """7 档大盘评分（与 computePreScore 常量完全对齐）。"""
    if score >= 85:
        return "极强"
    if score >= 75:
        return "强势"
    if score >= 65:
        return "偏强"
    if score >= 55:
        return "中性"
    if score >= 45:
        return "走弱"
    if score >= 35:
        return "偏弱"
    return "超跌"


def base_filter(code: str, df: pd.DataFrame, p: dict) -> bool:
    """基础股票池过滤。"""
    if df is None or len(df) < p["min_bars"]:
        return False
    if not p["include_star"] and code.startswith(("688", "689")):
        return False
    if not p["include_bj"] and code.startswith(("8", "4", "92")):
        return False
    last_close = float(df["close"].iloc[-1])
    if last_close < p["min_price"]:
        return False
    return True


def screen_strong(df: pd.DataFrame, p: dict) -> dict | None:
    """趋势跟踪 · 强趋势。"""
    df = add_macd(add_ma(df, (5, 10, 30, 60)))
    if len(df) < max(p["st_newhigh_win"], 65):
        return None
    cur, prev = df.iloc[-1], df.iloc[-2]

    # MA5/10/30/60 四线全向上 + MA5 > MA10 多头排列
    ma_up = all(cur[f"ma{w}"] > prev[f"ma{w}"] for w in (5, 10, 30, 60))
    if not (ma_up and cur["ma5"] > cur["ma10"]):
        return None
    if p["st_strict"] and not (cur["ma10"] > cur["ma30"] > cur["ma60"]):
        return None

    # MACD 在水上
    if not (cur["dif"] > 0 and cur["dea"] > 0):
        return None

    # 创 N 日新高
    win = p["st_newhigh_win"]
    win_high = df["high"].iloc[-win:].max()
    if cur["close"] < win_high * 0.995:
        return None

    # 回撤 <= st_retrace_cap
    retrace = (win_high - cur["close"]) / win_high if win_high > 0 else 1.0
    if retrace > p["st_retrace_cap"]:
        return None

    return {"close": round(float(cur["close"]), 2), "retrace": round(retrace * 100, 2)}


def screen_steady(df: pd.DataFrame, p: dict) -> dict | None:
    """趋势跟踪 · 稳健趋势（二浪回调末端形态）。"""
    win = p["window"]
    if len(df) < max(win, 60):
        return None
    sub = df.iloc[-win:].reset_index(drop=True)
    peak_idx = int(sub["high"].idxmax())
    days_from_peak = len(sub) - 1 - peak_idx
    if days_from_peak < p["sb_min_days"]:
        return None

    pre = sub.iloc[: peak_idx + 1]
    if len(pre) < p["wave1_min"]:
        return None
    low_val = float(pre["low"].min())
    peak_val = float(sub.loc[peak_idx, "high"])
    if low_val <= 0:
        return None

    gain_pct = (peak_val - low_val) / low_val * 100
    if gain_pct < p["sb_gain_min"]:
        return None

    cur_close = float(sub.iloc[-1]["close"])
    pb_low = float(sub.iloc[peak_idx:]["low"].min())
    wave_range = peak_val - low_val
    retrace_pct = (peak_val - pb_low) / wave_range * 100 if wave_range > 0 else 0.0
    if not (p["sb_retrace_lo"] <= retrace_pct <= p["sb_retrace_hi"]):
        return None

    # 当日收盘突破昨日最高
    if cur_close <= float(sub.iloc[-2]["high"]):
        return None

    return {
        "close": round(cur_close, 2),
        "gain_pct": round(gain_pct, 2),
        "retrace_pct": round(retrace_pct, 2),
        "days_from_peak": days_from_peak,
    }


def screen_yaogu(df: pd.DataFrame, p: dict) -> dict | None:
    """妖股探测（底部放量爆发，0~8 标签）。"""
    if len(df) < p["yg_break_days"] + 20:
        return None
    recent = df.iloc[-p["yg_recent_days"]:]
    base_vol = float(df["volume"].iloc[-60:-p["yg_recent_days"]].mean())
    if base_vol <= 0:
        return None

    max_vol = float(recent["volume"].max())
    vol_mult = max_vol / base_vol
    if vol_mult < p["yg_vol_mult"]:
        return None

    hist_low = float(df["low"].iloc[-120:].min())
    hist_high = float(df["high"].iloc[-120:].max())
    cur_close = float(df["close"].iloc[-1])
    pos = (cur_close - hist_low) / (hist_high - hist_low) if hist_high > hist_low else 1.0
    if pos > p["yg_max_pos"]:
        return None

    low_recent = float(recent["low"].min())
    surge = (cur_close - low_recent) / low_recent if low_recent > 0 else 0.0
    if not (p["yg_min_surge"] <= surge <= p["yg_max_surge"]):
        return None

    tags = []
    if pos <= 0.3:
        tags.append("深度低位")
    if vol_mult >= p["yg_vol_mult"] * 1.5:
        tags.append("巨量启动")
    elif vol_mult >= p["yg_vol_mult"]:
        tags.append("显著放量")
    if cur_close >= float(df["high"].iloc[-p["yg_break_days"]:-1].max()):
        tags.append("平台突破")
    w = to_weekly(df)
    if len(w) >= 3 and w["dif"].iloc[-1] > w["dea"].iloc[-1]:
        tags.append("周线共振" if w["dif"].iloc[-1] > 0 else "周线改善")

    return {
        "close": round(cur_close, 2),
        "vol_mult": round(vol_mult, 2),
        "pos": round(pos, 2),
        "surge_pct": round(surge * 100, 2),
        "tags": tags,
        "score": len(tags),
    }


def weekly_rs_metrics(df: pd.DataFrame) -> dict | None:
    """计算单只股票的 26 周涨幅与近 2 周回撤，供全市场分位排名使用。"""
    w = to_weekly(df)
    if len(w) < 27:
        return None
    c_now = float(w["close"].iloc[-1])
    c_prev = float(w["close"].iloc[-2])
    c_26w = float(w["close"].iloc[-27])
    if c_26w <= 0:
        return None
    ret_26w = (c_now - c_26w) / c_26w * 100
    h_2w = float(w["high"].iloc[-2:].max())
    pb_2w = (h_2w - c_now) / h_2w * 100 if h_2w > 0 else 0.0
    return {
        "ret_26w": ret_26w,
        "pb_2w": pb_2w,
        "turn_up": c_now > c_prev,
        "close": round(c_now, 2),
    }
