#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
qt-8m4k9x V55.6 · 盈利影子·双击起爆 + 竞价双核实盘模拟擂台引擎
（全面取代旧6流派，严格按 6 年全主板穷举冠军参数执行）

核心架构（零拍脑袋，100%对齐6年实证）：
1. 唯一正式模拟开仓战线：
   - 💥 双击起爆（BIAS买入 + 低位g60<=20% + 量多头，次日开盘[-0.5%,+5%)）
   - 卖出纪律采用 288 组穷举冠军：盘中-6.5%核损 / 14:55收破-3.0%砍 / 冲+10%全清(涨停顺延) / 满3日清(不看MA5) / 触发诱多或兑现避雷提前逃
   - 仓位纪律：3仓33%/席现金守恒 + M1+情绪总闸 + 往返0.80%摩擦成本
2. 两大观察池（IS熊市期未过双正门禁，只展示候选观察、严禁盲目模拟开仓）：
   - 👻 幽灵吸筹（低位g60<=20% + Ep10>0 + Ep3>0 + BIAS买入/蓄水点火）
   - 🧲 逢低关注（量多头 + BIAS买入 + 低阻力ε<=1.0 + 稳守MA20）
3. 三大避雷红牌榜（6年OOS实证排雷准度 67.9%~70.6%，供选股红牌过滤 & 持仓盯盘逃命提醒）：
   - 🪤 诱多陷阱（涨>=4%+ε>=1.5+Cp<1.0 或 涨停+ε>=1.5+BOLL/BIAS卖）
   - ⚠️ 高位兑现（g20>=20%+高换>=2x+MACD/KDJ/RSI卖）
   - 🐸 温水煮蛙（10日横盘+Ep3<0+量空头/近3日卖灯>=2+破MA5）
4. 全景详情字典 `phase_panorama`：输出 盈利影子·双击起爆 + 竞价双核 + 17技术信号(当日实框/近3日虚框) + 6阶段趋势 + 月周日共振 + 资金评分/支撑压力位，直供前端详情页渲染。
"""

import argparse
import json
import os
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.rcParams["axes.unicode_minus"] = False
for _f in ["WenQuanYi Zen Hei", "WenQuanYi Micro Hei", "Noto Sans CJK SC", "SimHei", "DejaVu Sans"]:
    try:
        plt.rcParams["font.sans-serif"] = [_f, "DejaVu Sans"]
        break
    except Exception:
        pass


def bj_now_str() -> str:
    return (datetime.now(timezone.utc) + timedelta(hours=8)).strftime("%Y-%m-%d %H:%M:%S CST")


def send_pushplus(title: str, content: str) -> str:
    token = (os.environ.get("PUSHPLUS_TOKEN_PERSONAL") or os.environ.get("PUSHPLUS_TOKEN") or "").strip()
    if not token:
        return "SKIP(no token)"
    try:
        body = json.dumps({"token": token, "title": title, "content": content, "template": "markdown"}, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            "https://www.pushplus.plus/send",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as r:
            res = json.loads(r.read().decode("utf-8", errors="ignore"))
            return f"OK({res.get('code')})"
    except Exception as e:
        return f"ERR({str(e)[:60]})"


def calc_sar_bull(h: np.ndarray, l: np.ndarray, af_step: float = 0.02, af_max: float = 0.20) -> np.ndarray:
    n = len(h)
    bull = np.ones(n, dtype=bool)
    if n < 5:
        return bull
    is_bull = True
    ep, sar, af = h[0], l[0], af_step
    for i in range(1, n):
        sar_next = sar + af * (ep - sar)
        if is_bull:
            sar_next = min(sar_next, l[i - 1], l[i - 2]) if i >= 2 else min(sar_next, l[i - 1])
            if l[i] < sar_next:
                is_bull, sar, ep, af = False, ep, l[i], af_step
            else:
                sar = sar_next
                if h[i] > ep:
                    ep, af = h[i], min(af + af_step, af_max)
        else:
            sar_next = max(sar_next, h[i - 1], h[i - 2]) if i >= 2 else max(sar_next, h[i - 1])
            if h[i] > sar_next:
                is_bull, sar, ep, af = True, ep, h[i], af_step
            else:
                sar = sar_next
                if l[i] < ep:
                    ep, af = l[i], min(af + af_step, af_max)
        bull[i] = is_bull
    return bull


def load_vault_recent(vault_dir: Path, start_date: str):
    """读取最近两年日线、指标、行业、广度与股名映射。"""
    yr_start = max(2021, int(start_date[:4]) - 1)
    k_files = sorted(
        p for p in vault_dir.glob("kline_*.parquet")
        if (not p.name.startswith("kline_5m_")) and p.stem.split("_")[-1].isdigit() and int(p.stem.split("_")[-1]) >= yr_start
    )
    if not k_files:
        raise FileNotFoundError(f"未找到 kline_*.parquet: {vault_dir}")

    k_frames = []
    for f in k_files:
        tmp = pd.read_parquet(f)
        k_frames.append(tmp)
    kdf = pd.concat(k_frames, ignore_index=True)
    kdf["code"] = kdf["code"].astype(str).str.strip().str.zfill(6)
    kdf["date"] = kdf["date"].astype(str).str.slice(0, 10)
    kdf = kdf[kdf["code"].str.startswith(("000", "001", "002", "003", "600", "601", "603", "605"))]
    kdf = kdf.sort_values(["code", "date"]).drop_duplicates(["code", "date"], keep="last").reset_index(drop=True)

    ind_files = sorted(
        p for p in vault_dir.glob("indicators_*_H*.parquet")
        if len(p.stem.split("_")) >= 2 and p.stem.split("_")[1].isdigit() and int(p.stem.split("_")[1]) >= yr_start
    )
    ind_cols = ["code", "date", "ma5", "gain60", "turn_pct", "ov05", "r0_score", "eff_res_dist"]
    if ind_files:
        idf_list = []
        for f in ind_files:
            tmp = pd.read_parquet(f)
            keep = [c for c in ind_cols if c in tmp.columns]
            idf_list.append(tmp[keep])
        idf = pd.concat(idf_list, ignore_index=True)
        idf["code"] = idf["code"].astype(str).str.strip().str.zfill(6)
        idf["date"] = idf["date"].astype(str).str.slice(0, 10)
        idf = idf.drop_duplicates(["code", "date"], keep="last")
        df = kdf.merge(idf, on=["code", "date"], how="left")
    else:
        df = kdf

    name_map, ind_map = {}, {}
    fp = vault_dir / "stock_fundamentals.parquet"
    if fp.exists():
        fdf = pd.read_parquet(fp)
        fdf["code"] = fdf["code"].astype(str).str.strip().str.zfill(6)
        fdf = fdf.drop_duplicates("code", keep="last")
        if "name" in fdf.columns:
            name_map = dict(zip(fdf["code"], fdf["name"].fillna("").astype(str)))
        if "industry" in fdf.columns:
            ind_map = dict(zip(fdf["code"], fdf["industry"].fillna("").astype(str)))

    df["industry"] = df["code"].map(ind_map).fillna("")
    df["name"] = df["code"].map(name_map).fillna(df["code"])

    # M1+ 情绪总闸：连续 3 日高潮第 3 天禁开新仓
    blocked_dates = set()
    bp = vault_dir / "market_breadth_6y.parquet"
    if bp.exists():
        bdf = pd.read_parquet(bp)
        bdf["date"] = bdf["date"].astype(str).str.slice(0, 10)
        bdf = bdf.sort_values("date").drop_duplicates("date", keep="last").reset_index(drop=True)
        up_col = next((c for c in ["up_ratio", "breadth_up_pct", "adv_ratio"] if c in bdf.columns), None)
        zt_col = next((c for c in ["zt_cnt", "zt_count", "limit_up_cnt"] if c in bdf.columns), None)
        climax_streak = 0
        for _, row in bdf.iterrows():
            up_v = float(row[up_col]) if up_col and pd.notna(row[up_col]) else 50.0
            if up_v <= 1.0:
                up_v *= 100.0
            zt_v = float(row[zt_col]) if zt_col and pd.notna(row[zt_col]) else 30.0
            climax_streak = climax_streak + 1 if (up_v >= 58.0 and zt_v >= 60.0) else 0
            if climax_streak >= 3:
                blocked_dates.add(str(row["date"]))

    pos_amt = df["amount"][df["amount"] > 0] if "amount" in df.columns else pd.Series(dtype=float)
    amt_scale = 1e4 if (len(pos_amt) > 0 and float(pos_amt.median()) < 1e6) else 1.0
    if "amount" in df.columns:
        df["amt_yuan"] = df["amount"].fillna(0.0).astype(np.float64) * amt_scale
    else:
        vcol = "vol" if "vol" in df.columns else "volume"
        ccol = "close_qfq" if "close_qfq" in df.columns else "close"
        df["amt_yuan"] = df[vcol].fillna(0.0).astype(np.float64) * df[ccol].fillna(0.0).astype(np.float64)
    return df, name_map, blocked_dates


def build_phase_signals_and_panorama(df: pd.DataFrame, start_date: str):
    """
    为全市场主板计算 6大资金相态 + 17技术信号(当日实框/近3日虚框) + 趋势全景，
    返回: (active_dates, all_dates, daily_bars, burst_signals_by_date, latest_phase_lists, phase_panorama)
    """
    all_dates = sorted(df["date"].unique().tolist())
    active_dates = [d for d in all_dates if d >= start_date]
    last_date = all_dates[-1]
    date_to_ord = {d: i for i, d in enumerate(all_dates)}

    daily_bars = {}          # (code, date) -> dict(o, h, l, c, prev_c, ma5, is_zt, is_dt, is_yizi, avoid_escape, phase)
    burst_signals_by_date = {}  # date -> list of burst candidates
    auction_dual_items = []
    latest_phase_lists = {
        "burst": [], "ghost": [], "dip": [],
        "trap": [], "cashout": [], "frog": [],
    }
    phase_panorama = {}      # code -> latest-date panorama dict

    for code, g in df.groupby("code", sort=False):
        if len(g) < 30:
            continue
        dates = g["date"].to_numpy()
        o = (g["open_qfq"] if "open_qfq" in g.columns else g["open"]).to_numpy(dtype=np.float64)
        h = (g["high_qfq"] if "high_qfq" in g.columns else g["high"]).to_numpy(dtype=np.float64)
        l = (g["low_qfq"] if "low_qfq" in g.columns else g["low"]).to_numpy(dtype=np.float64)
        c = (g["close_qfq"] if "close_qfq" in g.columns else g["close"]).to_numpy(dtype=np.float64)
        c_raw = (g["close_raw"] if "close_raw" in g.columns else (g["close_qfq"] if "close_qfq" in g.columns else g["close"])).to_numpy(dtype=np.float64)
        vol = (g["vol"] if "vol" in g.columns else g["volume"]).to_numpy(dtype=np.float64)
        amt = g["amt_yuan"].to_numpy(dtype=np.float64)
        turn = g["turn_pct"].to_numpy(dtype=np.float64) if "turn_pct" in g.columns else np.full(len(g), np.nan)
        g60 = g["gain60"].to_numpy(dtype=np.float64) if "gain60" in g.columns else np.full(len(g), np.nan)
        is_st_arr = g["is_st_day"].fillna(False).to_numpy(dtype=bool) if "is_st_day" in g.columns else np.zeros(len(g), dtype=bool)
        name = str(g["name"].iloc[-1] or code)
        ind = str(g["industry"].iloc[-1] or "")
        n = len(c)

        s_c = pd.Series(c)
        s_v = pd.Series(vol)
        prev_c = s_c.shift(1).to_numpy()
        pct = (c / np.where(prev_c > 0, prev_c, np.nan) - 1.0) * 100.0

        ma5 = s_c.rolling(5, min_periods=5).mean().to_numpy()
        ma10 = s_c.rolling(10, min_periods=10).mean().to_numpy()
        ma20 = s_c.rolling(20, min_periods=15).mean().to_numpy()
        ma60 = s_c.rolling(60, min_periods=20).mean().to_numpy()
        std20 = s_c.rolling(20, min_periods=15).std().to_numpy()

        v_ma5 = s_v.rolling(5, min_periods=3).mean().to_numpy()
        v_ma10 = s_v.rolling(10, min_periods=5).mean().to_numpy()
        v_ma20 = s_v.rolling(20, min_periods=10).mean().to_numpy()
        v_ratio = vol / np.where(v_ma20 > 0, v_ma20, np.nan)

        # 17 项标准技术信号
        sig_bull_align = (c > ma5) & (ma5 > ma10) & (ma10 > ma20)
        sig_vol_bull = (v_ma5 > v_ma10) & (vol > v_ma5)
        sig_vol_bear = (v_ma5 < v_ma10) & (vol < v_ma5)

        ma6 = s_c.rolling(6, min_periods=5).mean().to_numpy()
        bias6 = (c - ma6) / np.where(ma6 > 0, ma6, np.nan) * 100.0
        bias6_prev = pd.Series(bias6).shift(1).to_numpy()
        sig_bias_buy = (bias6_prev < -3.0) & (bias6 > bias6_prev) & (pct > 0)
        sig_bias_sell = (bias6 > 6.5) & (bias6 < bias6_prev + 1.0)

        boll_up = ma20 + 2.0 * std20
        boll_dn = ma20 - 2.0 * std20
        sig_boll_buy = (l < boll_dn) & (c > boll_dn) & (pct > 0)
        sig_boll_sell = (h > boll_up) & (c < boll_up * 0.995)

        ema12 = s_c.ewm(span=12, adjust=False).mean().to_numpy()
        ema26 = s_c.ewm(span=26, adjust=False).mean().to_numpy()
        dif = ema12 - ema26
        dea = pd.Series(dif).ewm(span=9, adjust=False).mean().to_numpy()
        dif_p, dea_p = pd.Series(dif).shift(1).to_numpy(), pd.Series(dea).shift(1).to_numpy()
        sig_macd_buy = (dif_p <= dea_p) & (dif > dea)
        sig_macd_sell = (dif_p >= dea_p) & (dif < dea)

        low9 = pd.Series(l).rolling(9, min_periods=5).min().to_numpy()
        high9 = pd.Series(h).rolling(9, min_periods=5).max().to_numpy()
        rsv = (c - low9) / np.where(high9 - low9 > 1e-6, high9 - low9, np.nan) * 100.0
        k_val = pd.Series(rsv).ewm(alpha=1 / 3, adjust=False).mean().to_numpy()
        d_val = pd.Series(k_val).ewm(alpha=1 / 3, adjust=False).mean().to_numpy()
        k_p, d_p = pd.Series(k_val).shift(1).to_numpy(), pd.Series(d_val).shift(1).to_numpy()
        sig_kdj_buy = (k_p <= d_p) & (k_val > d_val) & (k_val < 35.0)
        sig_kdj_sell = (k_p >= d_p) & (k_val < d_val) & (k_val > 65.0)

        dc = s_c.diff().to_numpy()
        up_m = pd.Series(np.where(dc > 0, dc, 0.0)).ewm(alpha=1 / 6, adjust=False).mean().to_numpy()
        dn_m = pd.Series(np.where(dc < 0, -dc, 0.0)).ewm(alpha=1 / 6, adjust=False).mean().to_numpy()
        rsi6 = up_m / np.where(up_m + dn_m > 1e-9, up_m + dn_m, np.nan) * 100.0
        rsi6_p = pd.Series(rsi6).shift(1).to_numpy()
        sig_rsi_buy = (rsi6_p < 25.0) & (rsi6 > rsi6_p)
        sig_rsi_sell = (rsi6 > 78.0) & (rsi6_p > 75.0)

        tp = (h + l + c) / 3.0
        tp_ma14 = pd.Series(tp).rolling(14, min_periods=10).mean().to_numpy()
        tp_md14 = pd.Series(np.abs(tp - tp_ma14)).rolling(14, min_periods=10).mean().to_numpy()
        cci = (tp - tp_ma14) / np.where(tp_md14 > 1e-6, 0.015 * tp_md14, np.nan)
        cci_p = pd.Series(cci).shift(1).to_numpy()
        sig_cci_buy = (cci_p < -100.0) & (cci >= -100.0)
        sig_cci_sell = (cci_p > 100.0) & (cci <= 100.0)

        sar_bull = calc_sar_bull(h, l)
        sar_p = pd.Series(sar_bull).shift(1).fillna(True).to_numpy()
        sig_sar_buy = (~sar_p) & sar_bull
        sig_sar_sell = sar_p & (~sar_bull)

        sig_ma_buy = (pd.Series(c).shift(1).to_numpy() <= pd.Series(ma5).shift(1).to_numpy()) & (c > ma5) & (ma5 >= ma10 * 0.99)
        exp12 = s_c.ewm(span=12, adjust=False).mean().to_numpy()
        exp50 = s_c.ewm(span=50, adjust=False).mean().to_numpy()
        sig_expma_buy = (pd.Series(exp12).shift(1).to_numpy() <= pd.Series(exp50).shift(1).to_numpy()) & (exp12 > exp50)
        red_bar = (c > o) & (pct > 0.5)
        sig_red3 = red_bar & pd.Series(red_bar).shift(1).fillna(False).to_numpy() & pd.Series(red_bar).shift(2).fillna(False).to_numpy()

        # 4维代理资金引擎
        rng = np.maximum(h - l, 1e-6)
        clv = (2.0 * c - h - l) / rng
        signed_amt = clv * amt
        amt_ma20 = pd.Series(amt).rolling(20, min_periods=10).mean().to_numpy()
        ep3 = pd.Series(signed_amt).rolling(3, min_periods=3).sum().to_numpy() / np.where(amt_ma20 > 0, 3.0 * amt_ma20, np.nan)
        ep10 = pd.Series(signed_amt).rolling(10, min_periods=8).sum().to_numpy() / np.where(amt_ma20 > 0, 10.0 * amt_ma20, np.nan)
        eps_i = v_ratio / np.maximum(np.abs(pct) / 3.0, 0.35)
        cp = (c - l) / np.maximum(h - c, rng * 0.12)

        t_ma20 = pd.Series(turn).rolling(20, min_periods=10).mean().to_numpy()
        t_ratio = turn / np.where(t_ma20 > 0, t_ma20, np.nan)
        g20 = (c / np.where(s_c.shift(20).to_numpy() > 0, s_c.shift(20).to_numpy(), np.nan) - 1.0) * 100.0
        g10 = (c / np.where(s_c.shift(10).to_numpy() > 0, s_c.shift(10).to_numpy(), np.nan) - 1.0) * 100.0
        if np.isnan(g60).all():
            g60 = (c / np.where(s_c.shift(60).to_numpy() > 0, s_c.shift(60).to_numpy(), np.nan) - 1.0) * 100.0

        zt_px = np.round(prev_c * 1.10 + 1e-8, 2)
        dt_px = np.round(prev_c * 0.90 + 1e-8, 2)
        is_zt = (prev_c > 0) & (c >= zt_px - 0.01) & (pct >= 9.4)
        is_dt = (prev_c > 0) & (c <= dt_px + 0.01) & (pct <= -9.4)
        is_yizi = is_zt & (np.abs(h - l) < 1e-6)

        # 6 大资金相态掩码
        m_trap = ((pct >= 4.0) & (eps_i >= 1.5) & (cp < 1.0)) | (is_zt & (eps_i >= 1.5) & (sig_boll_sell | sig_bias_sell))
        m_cashout = (g20 >= 20.0) & (t_ratio >= 2.0) & (sig_macd_sell | sig_kdj_sell | sig_rsi_sell)
        sell_any = sig_boll_sell | sig_bias_sell | sig_cci_sell | sig_macd_sell | sig_kdj_sell | sig_rsi_sell | sig_sar_sell
        sell_3d_cnt = pd.Series(sell_any.astype(int)).rolling(3, min_periods=1).sum().to_numpy()
        m_frog = (g10 >= -3.0) & (g10 <= 6.0) & (ep3 < 0.0) & (sig_vol_bear | (sell_3d_cnt >= 2)) & (c < ma5)

        m_burst = (pct >= 3.0) & sig_bias_buy & (g60 <= 20.0) & sig_vol_bull & (~m_trap) & (~m_cashout)
        m_dip = (pct >= -4.0) & (pct <= 4.5) & (c >= ma20 * 0.96) & sig_vol_bull & sig_bias_buy & (eps_i <= 1.0) & (~m_trap) & (~m_cashout)
        m_ghost = (g10 >= -4.0) & (g10 <= 12.0) & (ep10 > 0) & (pct >= 1.5) & (pct <= 7.0) & (g60 <= 20.0) & (ep3 > 0) & sig_bias_buy & (~m_trap) & (~m_cashout)

        ords = np.array([date_to_ord.get(d, -1) for d in dates], dtype=np.int32)
        gap_days = np.diff(ords, prepend=ords[0] - 1)
        is_st_nm = ("ST" in name.upper()) or ("退" in name)
        dyn_mv_yi = np.where((turn > 0.05) & (amt > 0.0), (amt / (turn / 100.0)) / 1e8, 0.0)
        clean = (~is_st_arr) & (not is_st_nm) & (c_raw >= 3.0) & (amt >= 6e7) & (~is_yizi) & (gap_days <= 5) & np.isfinite(ma20) & np.isfinite(ep10)

        # 仅保留 start_date 之后的 bar 供模拟撮合
        for idx in range(n):
            d_str = str(dates[idx])
            if d_str < start_date:
                continue
            av_esc = bool(m_trap[idx] or m_cashout[idx])
            daily_bars[(code, d_str)] = {
                "o": float(o[idx]), "h": float(h[idx]), "l": float(l[idx]), "c": float(c[idx]),
                "c_raw": float(c_raw[idx]), "prev_c": float(prev_c[idx]) if np.isfinite(prev_c[idx]) else float(c[idx]),
                "ma5": float(ma5[idx]) if np.isfinite(ma5[idx]) else 0.0,
                "is_zt": bool(is_zt[idx]), "is_dt": bool(is_dt[idx]), "is_yizi": bool(is_yizi[idx]),
                "avoid_escape": av_esc,
            }
            if clean[idx] and m_burst[idx] and ((dyn_mv_yi[idx] <= 0.0) or (dyn_mv_yi[idx] <= 80.0)):
                # 评分：量比适中 + 低位 + 资金正加速 + 无卖灯
                sc = 70.0 + min(max(float(ep3[idx]) * 40.0, -10.0), 15.0) + max(0.0, (20.0 - float(g60[idx])) * 0.4)
                burst_signals_by_date.setdefault(d_str, []).append({
                    "code": code, "name": name, "industry": ind,
                    "track": "BURST_CHAMP", "score": round(sc, 2),
                    "prev_close": round(float(c_raw[idx]), 2),
                    "op_lo": -0.5, "op_hi": 5.0,
                    "buy_lo_px": round(float(c_raw[idx]) * 0.995, 2),
                    "buy_hi_px": round(float(c_raw[idx]) * 1.050, 2),
                    "buy_band": "-0.5%~+5.0%(优先高开+1~5%)",
                    "pct": round(float(pct[idx]), 2),
                    "g60": round(float(g60[idx]), 1) if np.isfinite(g60[idx]) else 0.0,
                    "ep3": round(float(ep3[idx]), 3) if np.isfinite(ep3[idx]) else 0.0,
                    "eps_i": round(float(eps_i[idx]), 2) if np.isfinite(eps_i[idx]) else 1.0,
                })

        # 最后一天生成 6 相态榜单 + 个股全景卡片数据
        if str(dates[-1]) != last_date or (not clean[-1]):
            continue
        i = n - 1
        sig_defs = [
            ("多头排列", sig_bull_align, "buy"),
            ("量多头", sig_vol_bull, "buy"),
            ("BIAS买入", sig_bias_buy, "buy"),
            ("MACD买入", sig_macd_buy, "buy"),
            ("KDJ买入", sig_kdj_buy, "buy"),
            ("RSI买入", sig_rsi_buy, "buy"),
            ("CCI买入", sig_cci_buy, "buy"),
            ("BOLL买入", sig_boll_buy, "buy"),
            ("SAR买入", sig_sar_buy, "buy"),
            ("MA买入", sig_ma_buy, "buy"),
            ("EXPMA买入", sig_expma_buy, "buy"),
            ("红三兵", sig_red3, "buy"),
            ("量空头", sig_vol_bear, "sell"),
            ("BIAS卖出", sig_bias_sell, "sell"),
            ("BOLL卖出", sig_boll_sell, "sell"),
            ("CCI卖出", sig_cci_sell, "sell"),
            ("MACD卖出", sig_macd_sell, "sell"),
            ("KDJ卖出", sig_kdj_sell, "sell"),
            ("RSI卖出", sig_rsi_sell, "sell"),
            ("SAR卖出", sig_sar_sell, "sell"),
        ]
        sigs_today = []
        sigs_3d = []
        for sname, sarr, stype in sig_defs:
            if bool(sarr[i]):
                sigs_today.append({"t": sname, "k": stype})
            else:
                for lag in (1, 2, 3):
                    if i - lag >= 0 and bool(sarr[i - lag]):
                        sigs_3d.append({"t": f"{sname} {lag}D", "k": stype})
                        break

        # 确定主相态（避雷优先级最高，防误买）
        if bool(m_trap[i]):
            ph_id, ph_lbl, ph_type = "trap", "🪤 诱多陷阱", "avoid"
            av_reason = f"放量滞涨/阻力偏高(ε={eps_i[i]:.2f}, Cp={cp[i]:.2f})，6年OOS 5日下跌率70.6%"
        elif bool(m_cashout[i]):
            ph_id, ph_lbl, ph_type = "cashout", "⚠️ 高位兑现", "avoid"
            av_reason = f"20日已涨{g20[i]:.1f}%且高换手({t_ratio[i]:.1f}x)+卖灯亮起，6年OOS 5日下跌率67.9%"
        elif bool(m_burst[i]):
            ph_id, ph_lbl, ph_type = "burst", "💥 双击起爆", "buy"
            av_reason = ""
        elif bool(m_dip[i]):
            ph_id, ph_lbl, ph_type = "dip", "🧲 逢低关注", "observe"
            av_reason = ""
        elif bool(m_ghost[i]):
            ph_id, ph_lbl, ph_type = "ghost", "👻 幽灵吸筹", "observe"
            av_reason = ""
        elif bool(m_frog[i]):
            ph_id, ph_lbl, ph_type = "frog", "🐸 温水煮蛙", "avoid"
            av_reason = f"横盘阴跌(Ep3={ep3[i]:+.3f})且破5日线，弱势耗时间"
        else:
            ph_id, ph_lbl, ph_type = "neutral", "⚪ 中性观察", "neutral"
            av_reason = ""

        # 资金评分 0.5 ~ 5.0
        ep3_v = float(ep3[i]) if np.isfinite(ep3[i]) else 0.0
        ep10_v = float(ep10[i]) if np.isfinite(ep10[i]) else 0.0
        f_score = round(float(np.clip(2.5 + ep3_v * 5.0 + ep10_v * 6.0 - (1.0 if ph_type == "avoid" else 0.0), 0.5, 5.0)), 1)
        ctrl_lvl = "高度" if f_score >= 3.6 else ("中度" if f_score >= 2.2 else "低度")

        # 6 阶段趋势
        if ph_id == "trap":
            t_stage = "④派落"
        elif ph_id == "cashout":
            t_stage = "③兑现"
        elif ph_id == "burst":
            t_stage = "②上涨"
        elif ph_id == "ghost":
            t_stage = "①吸拉"
        elif ph_id == "dip":
            t_stage = "⑥关注"
        elif c[i] < ma20[i]:
            t_stage = "⑤下跌"
        else:
            t_stage = "②上涨" if c[i] > ma5[i] else "⑥关注"

        sup_px = round(float(np.nanmin(l[max(0, i - 19):i + 1]) * (c_raw[i] / max(c[i], 1e-6))), 2)
        res_px = round(float(np.nanmax(h[max(0, i - 19):i + 1]) * (c_raw[i] / max(c[i], 1e-6))), 2)
        d_dir = "多" if (np.isfinite(ma5[i]) and c[i] >= ma5[i]) else "空"
        w_dir = "多" if (np.isfinite(ma20[i]) and c[i] >= ma20[i]) else "空"
        m_dir = "多" if (np.isfinite(ma60[i]) and c[i] >= ma60[i]) else "空"

        pano = {
            "code": code, "name": name, "industry": ind,
            "close": round(float(c_raw[i]), 2), "pct": round(float(pct[i]), 2),
            "phase_id": ph_id, "phase": ph_lbl, "phase_type": ph_type,
            "fund_score": f_score, "control_lvl": ctrl_lvl, "trend_stage": t_stage,
            "support": sup_px, "resistance": res_px,
            "mtf": f"月{m_dir} 周{w_dir} 日{d_dir}",
            "ep3": round(ep3_v, 3), "ep10": round(ep10_v, 3),
            "eps_i": round(float(eps_i[i]), 2) if np.isfinite(eps_i[i]) else 1.0,
            "cp": round(float(cp[i]), 2) if np.isfinite(cp[i]) else 1.0,
            "g20": round(float(g20[i]), 1) if np.isfinite(g20[i]) else 0.0,
            "g60": round(float(g60[i]), 1) if np.isfinite(g60[i]) else 0.0,
            "signals_today": sigs_today[:6],
            "signals_3d": sigs_3d[:6],
            "avoid_reason": av_reason,
        }

        if ph_id in latest_phase_lists:
            item = {
                "code": code, "name": name, "industry": ind,
                "track": ph_id.upper(), "phase": ph_lbl, "phase_type": ph_type,
                "prev_close": round(float(c_raw[i]), 2), "pct": round(float(pct[i]), 2),
                "op_lo": -0.5 if ph_id == "burst" else -2.0,
                "op_hi": 5.0 if ph_id == "burst" else 3.0,
                "buy_lo_px": round(float(c_raw[i]) * (0.995 if ph_id == "burst" else 0.98), 2),
                "buy_hi_px": round(float(c_raw[i]) * (1.050 if ph_id == "burst" else 1.03), 2),
                "buy_band": "-0.5%~+5.0%(仅模拟测试·暂勿实盘)" if ph_id == "burst" else ("👀 只看不买·观察池" if ph_type == "observe" else "🚫 绝对禁买·避雷红牌"),
                "fund_score": f_score, "trend_stage": t_stage, "mtf": pano["mtf"],
                "ep3": pano["ep3"], "eps_i": pano["eps_i"], "g60": pano["g60"],
                "signals_today": [x["t"] for x in sigs_today[:4]],
                "avoid_reason": av_reason,
                "score": round(f_score * 20.0 + (float(eps_i[i]) * 10.0 if ph_type == "avoid" else max(0.0, 20.0 - pano["g60"])), 2),
            }
            latest_phase_lists[ph_id].append(item)
            phase_panorama[code] = pano
        elif float(amt[i]) >= 5e8:
            # 顺带收录大成交活跃股全景（方便详情页查大多数热门主板股）
            phase_panorama[code] = pano

        # === 09:25 竞价双核 + 全能评价正负因子底座（6年199万笔全谱系实测） ===
        bias_3d_i = bool(np.any(sig_bias_buy[max(0, i - 3):i + 1]))
        rsi_s3_i = bool(np.any(sig_rsi_sell[max(0, i - 3):i + 1]))
        kdj_s3_i = bool(np.any(sig_kdj_sell[max(0, i - 3):i + 1]))
        cci_s3_i = bool(np.any(sig_cci_sell[max(0, i - 3):i + 1]))
        under_veto = bool(m_cashout[i] or m_trap[i] or sig_expma_buy[i] or rsi_s3_i or m_frog[i])
        above_veto = bool(
            (np.isfinite(g60[i]) and g60[i] > 40.0) or m_trap[i] or sig_boll_buy[i]
            or kdj_s3_i or cci_s3_i or (np.isfinite(eps_i[i]) and eps_i[i] >= 1.5)
        )
        m_above_champ = (not above_veto) and bool(sig_vol_bull[i]) and bool(sig_kdj_buy[i]) and bool(sig_cci_buy[i])
        m_above_allround = (not above_veto) and bool(sig_vol_bull[i]) and (float(pct[i]) >= 3.0) and bool(sig_kdj_buy[i])
        m_under_champ = (not under_veto) and bool(sig_sar_buy[i]) and bias_3d_i
        m_under_runner = (not under_veto) and bias_3d_i and bool(sig_macd_buy[i])

        alpha_tags, risk_tags = [], []
        eval_delta = 0
        if m_above_champ:
            alpha_tags.append("ABOVE_CHAMP"); eval_delta += 14
        if m_above_allround:
            alpha_tags.append("ABOVE_ALLROUND"); eval_delta += 12
        if m_under_champ:
            alpha_tags.append("UNDER_CHAMP"); eval_delta += 12
        if m_under_runner:
            alpha_tags.append("UNDER_RUNNER"); eval_delta += 9
        if ph_id == "burst":
            alpha_tags.append("BURST"); eval_delta += 8
        if bool(sig_sar_buy[i]):
            alpha_tags.append("SAR_BUY"); eval_delta += 6
        if bias_3d_i:
            alpha_tags.append("BIAS_3D"); eval_delta += 4
        if np.isfinite(eps_i[i]) and eps_i[i] <= 1.0:
            alpha_tags.append("LOW_EPS"); eval_delta += 4

        if bool(m_cashout[i]):
            risk_tags.append("CASHOUT"); eval_delta -= 18
        if bool(m_trap[i]):
            risk_tags.append("TRAP"); eval_delta -= 16
        if bool(m_frog[i]):
            risk_tags.append("FROG"); eval_delta -= 10
        if bool(sig_expma_buy[i]):
            risk_tags.append("EXPMA_UNDER_TRAP"); eval_delta -= 6
        if bool(sig_boll_buy[i]):
            risk_tags.append("BOLL_ABOVE_TRAP"); eval_delta -= 6
        if rsi_s3_i:
            risk_tags.append("RSI_SELL_3D"); eval_delta -= 7
        if kdj_s3_i:
            risk_tags.append("KDJ_SELL_3D"); eval_delta -= 6
        if cci_s3_i:
            risk_tags.append("CCI_SELL_3D"); eval_delta -= 6
        if np.isfinite(g60[i]) and g60[i] > 40.0:
            risk_tags.append("HIGH_G60"); eval_delta -= 8
        if np.isfinite(eps_i[i]) and eps_i[i] >= 1.5:
            risk_tags.append("HIGH_EPS"); eval_delta -= 5

        pano["alpha_tags"] = alpha_tags
        pano["risk_tags"] = risk_tags
        pano["eval_delta"] = int(max(-28, min(18, eval_delta)))
        if (alpha_tags or risk_tags) and float(amt[i]) >= 1.5e8:
            phase_panorama[code] = pano

        if (float(turn[i]) <= 12.0) and (m_above_champ or m_above_allround or m_under_champ or m_under_runner):
            t_keys, badges, sells, benches, sig_hits = [], [], [], [], []
            pri = 0.0
            if m_above_champ:
                t_keys.append("ABOVE_CHAMP")
                badges.append("🔥水上冠军·量+KDJ+CCI(+10%)")
                sells.append("+10%搏板(硬-6.5%/收-3%/涨停延)")
                benches.append("OOS 67.2%/PF3.24 · Q4 84.0%")
                sig_hits.append("量多头+KDJ买+CCI买")
                pri = max(pri, 100.0)
            if m_above_allround:
                t_keys.append("ABOVE_ALLROUND")
                badges.append("🔥水上全能·量+阳3+KDJ(SW3/T+1)")
                sells.append("SW3卖半 或 T+1快刀")
                benches.append("OOS 70.7%/PF2.35 · Q4 81.6%")
                sig_hits.append("量多头+阳≥3%+KDJ买")
                pri = max(pri, 95.0)
            if m_under_champ:
                t_keys.append("UNDER_CHAMP")
                badges.append("🌊水下冠军·SAR+BIAS(+10%)")
                badges.append("🌊水下稳健·SAR+BIAS(SW3)")
                sells.append("+10%搏板 或 SW3卖半")
                benches.append("OOS 54.4~59.7%/PF1.69 · Q4 75.9%")
                sig_hits.append("SAR买+BIAS买(3D)")
                pri = max(pri, 90.0)
            if m_under_runner:
                t_keys.append("UNDER_RUNNER")
                badges.append("🌊水下亚军·BIAS+MACD(+10%)")
                sells.append("+10%搏板")
                benches.append("OOS 53.0%/PF1.67 · Q4 71.2%")
                sig_hits.append("BIAS买(3D)+MACD买")
                pri = max(pri, 85.0)

            has_above = m_above_champ or m_above_allround
            has_under = m_under_champ or m_under_runner
            side = "both" if (has_above and has_under) else ("above" if has_above else "under")
            op_lo = 1.5 if side == "above" else -7.0
            op_hi = 5.5 if side == "above" else -3.0
            buy_band = "+1.5%~+5.5%" if side == "above" else ("-7.0%~-3.0%" if side == "under" else "水下-7~-3% / 水上+1.5~+5.5%")
            pc_v = round(float(c_raw[i]), 2)
            _prev_c_i = float(c[i - 1]) if i > 0 and np.isfinite(c[i - 1]) and c[i - 1] > 0 else 0.0
            _prev_c_raw_i = float(c_raw[i - 1]) if i > 0 and np.isfinite(c_raw[i - 1]) and c_raw[i - 1] > 0 else 0.0
            _h_pct_i = ((float(h[i]) / _prev_c_i) - 1.0) * 100.0 if _prev_c_i > 0 else 0.0
            if _prev_c_raw_i > 0:
                _zt_px_i = round(_prev_c_raw_i * 1.10, 2)
                _est_h_raw_i = round(_prev_c_raw_i * (1.0 + _h_pct_i / 100.0), 2)
                _yest_bomb_i = bool(_est_h_raw_i >= _zt_px_i - 0.01 and float(c_raw[i]) < _zt_px_i - 0.01)
            else:
                _yest_bomb_i = bool(_h_pct_i >= 9.85 and float(pct[i]) < 9.85)
            _dyn_mv_i = float(dyn_mv_yi[i]) if np.isfinite(dyn_mv_yi[i]) else 0.0
            _gray_reasons_i = []
            if float(pano["g60"]) > 35.0:
                _gray_reasons_i.append("[灰·高位g60>35%]")
            if _yest_bomb_i:
                _gray_reasons_i.append("[灰·信号日炸板]")
            if _dyn_mv_i > 80.0:
                _gray_reasons_i.append("[灰·重盘>80亿]")
            auction_dual_items.append({
                "code": code, "name": name, "industry": ind,
                "float_mv": round(_dyn_mv_i, 2),
                "dyn_mv_yi": round(_dyn_mv_i, 2),
                "prev_close": pc_v, "pct": round(float(pct[i]), 2),
                "yest_high_pct": round(_h_pct_i, 2),
                "yest_bomb": _yest_bomb_i,
                "is_gray": len(_gray_reasons_i) > 0,
                "gray_reasons": _gray_reasons_i,
                "side": side, "tier_keys": t_keys, "badges": badges,
                "op_lo": op_lo, "op_hi": op_hi,
                "buy_lo_px": round(pc_v * (1.0 + op_lo / 100.0), 2),
                "buy_hi_px": round(pc_v * (1.0 + op_hi / 100.0), 2),
                "buy_band": buy_band,
                "sell_rule": " ｜ ".join(dict.fromkeys(sells)),
                "bench_txt": benches[0],
                "signals_hit": " + ".join(dict.fromkeys(sig_hits)),
                "fund_score": f_score, "g60": pano["g60"], "eps_i": pano["eps_i"], "mtf": pano["mtf"],
                "score": round(pri + f_score * 2.0 + (2.0 if len(t_keys) >= 2 else 0.0), 2),
            })
            phase_panorama[code] = pano

    # 排序并裁剪每榜 Top 30
    for k in latest_phase_lists:
        latest_phase_lists[k].sort(key=lambda x: x["score"], reverse=True)
        latest_phase_lists[k] = latest_phase_lists[k][:30]
    for d in burst_signals_by_date:
        burst_signals_by_date[d].sort(key=lambda x: x["score"], reverse=True)

    auction_dual_items.sort(key=lambda x: (1 if x.get("is_gray") else 0, -float(x.get("score") or 0.0)))
    auction_dual_items = auction_dual_items[:60]
    return active_dates, all_dates, daily_bars, burst_signals_by_date, latest_phase_lists, phase_panorama, auction_dual_items


def simulate_burst_champion_account(active_dates: list, daily_bars: dict, burst_signals: dict, blocked_dates: set):
    """
    💥 双击起爆 · 实盘模拟主账户
    卖出铁律（288组全量穷举冠军）：
    - 3仓 33%/席现金守恒 + M1+总闸 + 往返0.80%摩擦成本
    - 盘中硬损 -6.5% / 14:55收破 -3.0% 砍 / 冲 +10% 机械全清(涨停顺延) / 满3日尾盘清(不看MA5) / 触发诱多或兑现避雷提前逃
    """
    init_cash = 100000.0
    cash = init_cash
    positions = []
    closed_trades = []
    eq_curve = []
    sm = 0.997
    fee_r = 0.002

    for d_idx, dt in enumerate(active_dates):
        # 1) 先处理持仓卖出
        still_open = []
        for pos in positions:
            bar = daily_bars.get((pos["code"], dt))
            if not bar:
                still_open.append(pos)
                continue
            pos["hold_days"] += 1
            o, h, l, c = bar["o"], bar["h"], bar["l"], bar["c"]
            entry = pos["entry_qfq"]
            is_zt, is_dt = bar["is_zt"], bar["is_dt"]
            locked_dt = is_dt and abs(h - l) < 1e-6

            sell_px, reason = None, ""
            if not locked_dt:
                hard_stop = entry * 0.935
                tp10 = entry * 1.100
                if l <= hard_stop:
                    sell_px = min(o, hard_stop)
                    reason = "盘中-6.5%核损"
                elif (not is_zt) and h >= tp10:
                    sell_px = max(o, tp10)
                    reason = "冲+10%全清落袋"
                elif not is_zt:
                    if c <= entry * 0.970:
                        sell_px = c
                        reason = "尾盘收破-3%砍"
                    elif bar["avoid_escape"]:
                        sell_px = c
                        reason = "触发诱多/兑现避雷逃命"
                    elif pos["hold_days"] >= pos["max_hold"]:
                        sell_px = c
                        reason = "满3日清仓腾槽"
                elif is_zt and pos["hold_days"] >= pos["max_hold"]:
                    pos["max_hold"] += 1  # 涨停顺延

            if sell_px is not None:
                net_ret = (sell_px * sm / entry - 1.0) - fee_r
                proceeds = pos["alloc"] * (1.0 + net_ret)
                cash += proceeds
                closed_trades.append({
                    "code": pos["code"], "name": pos["name"], "track": "BURST_CHAMP",
                    "buy_date": pos["buy_date"], "sell_date": dt,
                    "buy_px": round(pos["buy_raw"], 2),
                    "sell_px": round(pos["buy_raw"] * (sell_px / entry), 2),
                    "hold_days": pos["hold_days"],
                    "net_pct": round(net_ret * 100.0, 2),
                    "pnl": round(proceeds - pos["alloc"], 2),
                    "reason": reason,
                })
            else:
                pos["last_qfq"] = c
                still_open.append(pos)
        positions = still_open

        # 2) 再按昨日收盘信号、今日09:25开盘价触发买入
        if d_idx >= 1 and (dt not in blocked_dates) and len(positions) < 3:
            prev_dt = active_dates[d_idx - 1]
            cands = burst_signals.get(prev_dt, [])
            held_codes = {p["code"] for p in positions}
            # 优先高开[+1,+5)再平开[-0.5,+1)
            scored = []
            for cd in cands:
                if cd["code"] in held_codes:
                    continue
                bar = daily_bars.get((cd["code"], dt))
                if not bar or bar["is_yizi"] or bar["prev_c"] <= 0:
                    continue
                op_pct = (bar["o"] / bar["prev_c"] - 1.0) * 100.0
                if -0.5 <= op_pct < 5.0:
                    prio_boost = 20.0 if op_pct >= 1.0 else 0.0
                    scored.append((cd["score"] + prio_boost, op_pct, cd, bar))
            scored.sort(key=lambda x: x[0], reverse=True)

            for _, op_pct, cd, bar in scored:
                if len(positions) >= 3:
                    break
                cur_eq = cash + sum(p["alloc"] * (p["last_qfq"] / p["entry_qfq"]) for p in positions)
                alloc = min(cash, cur_eq / 3.0)
                if alloc < 1000.0:
                    break
                cash -= alloc
                entry_qfq = bar["o"] * 1.003
                ratio_raw = bar["c_raw"] / max(bar["c"], 1e-6)
                positions.append({
                    "code": cd["code"], "name": cd["name"], "industry": cd["industry"],
                    "buy_date": dt, "entry_qfq": entry_qfq, "last_qfq": bar["c"],
                    "buy_raw": entry_qfq * ratio_raw, "alloc": alloc,
                    "hold_days": 0, "max_hold": 3, "open_pct": round(op_pct, 2),
                })

        # 3) 日终估值
        eq = cash + sum(p["alloc"] * (p["last_qfq"] / p["entry_qfq"]) for p in positions)
        eq_curve.append({
            "date": dt, "equity": round(eq, 2),
            "ret_pct": round((eq / init_cash - 1.0) * 100.0, 2),
            "pos_cnt": len(positions),
        })

    # 汇总统计
    eqs = np.array([e["equity"] for e in eq_curve], dtype=float)
    peaks = np.maximum.accumulate(eqs) if len(eqs) else np.array([init_cash])
    dds = (eqs / peaks - 1.0) * 100.0 if len(eqs) else np.array([0.0])
    rets = np.array([t["net_pct"] for t in closed_trades], dtype=float)
    win_r = float((rets > 0).mean() * 100.0) if len(rets) else 0.0
    pos_s = float(rets[rets > 0].sum()) if len(rets) else 0.0
    neg_s = float(-rets[rets < 0].sum()) if len(rets) else 0.0
    pf = round(pos_s / neg_s, 2) if neg_s > 1e-6 else (9.99 if pos_s > 0 else 0.0)

    open_out = [
        {
            "code": p["code"], "name": p["name"], "industry": p["industry"],
            "buy_date": p["buy_date"], "buy_px": round(p["buy_raw"], 2),
            "cur_px": round(p["buy_raw"] * (p["last_qfq"] / p["entry_qfq"]), 2),
            "pnl_pct": round((p["last_qfq"] / p["entry_qfq"] - 1.0) * 100.0, 2),
            "hold_days": p["hold_days"],
        }
        for p in positions
    ]
    summary = {
        "start_date": active_dates[0] if active_dates else "",
        "last_date": active_dates[-1] if active_dates else "",
        "days": len(active_dates),
        "equity": round(float(eqs[-1]), 2) if len(eqs) else init_cash,
        "tot_ret_pct": round((float(eqs[-1]) / init_cash - 1.0) * 100.0, 2) if len(eqs) else 0.0,
        "max_dd_pct": round(float(dds.min()), 2),
        "closed_trades": len(closed_trades),
        "win_rate_pct": round(win_r, 1),
        "pf": pf,
        "avg_ret_pct": round(float(rets.mean()), 2) if len(rets) else 0.0,
    }
    return summary, open_out, closed_trades[-15:][::-1], len(closed_trades), eq_curve


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault-dir", default="market_data_vault")
    ap.add_argument("--start-date", default="2026-09-21")
    ap.add_argument("--out-json", default="docs/shadow_arena_state.json")
    ap.add_argument("--out-report", default="docs/shadow_arena_report.txt")
    ap.add_argument("--out-chart", default="docs/shadow_arena_chart.png")
    args = ap.parse_args()

    t0 = time.time()
    print(f"⚔️ 启动 盈利影子·双击起爆 + 竞价双核模拟擂台 ({bj_now_str()})", flush=True)
    df, _, blocked_dates = load_vault_recent(Path(args.vault_dir), args.start_date)
    active_dates, all_dates, daily_bars, burst_signals, latest_lists, phase_panorama, auction_dual_items = build_phase_signals_and_panorama(df, args.start_date)

    b_sum, b_open, b_closed, b_cnt, b_eq = simulate_burst_champion_account(active_dates, daily_bars, burst_signals, blocked_dates)

    accounts = [
        {
            "name": "💥 双击起爆",
            "phase_id": "burst",
            "mode": "live_paper",
            "badge": "🏆 实证盈利模拟主仓（288组冠军 · 配合主战共振）",
            "desc": "BIAS买入+低位g60≤20%+量多头 | 次日[-0.5%,+5%) | 卖法：硬-6.5%/收-3%/+10%全清(涨停延)/3日+避雷逃",
            "summary": b_sum,
            "open_positions": b_open,
            "recent_closed": b_closed,
            "all_closed_count": b_cnt,
            "tomorrow_watchlist": latest_lists["burst"],
            "eq_curve": b_eq,
        },
    ]

    state_obj = {
        "version": "V51.4_PROFIT_SHADOW_EVAL_BASE",
        "generated_at": bj_now_str(),
        "start_date": active_dates[0] if active_dates else args.start_date,
        "last_date": all_dates[-1] if all_dates else "",
        "trading_days": len(active_dates),
        "discipline": "影子精简铁律：仅保留实证盈利双引擎（💥双击起爆 + ⚡09:25竞价双核）；全部避雷与假买点预警已迁入股票评价系统与可点击红牌标签。",
        "accounts": accounts,
        "phase_panorama": phase_panorama,
        "auction_dual_core": {
            "signal_date": all_dates[-1] if all_dates else "",
            "counts": {
                "total": len(auction_dual_items),
                "ABOVE_CHAMP": sum(1 for x in auction_dual_items if "ABOVE_CHAMP" in x["tier_keys"]),
                "ABOVE_ALLROUND": sum(1 for x in auction_dual_items if "ABOVE_ALLROUND" in x["tier_keys"]),
                "UNDER_CHAMP": sum(1 for x in auction_dual_items if "UNDER_CHAMP" in x["tier_keys"]),
                "UNDER_RUNNER": sum(1 for x in auction_dual_items if "UNDER_RUNNER" in x["tier_keys"]),
            },
            "items": auction_dual_items,
        },
    }

    Path(args.out_json).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out_json).write_text(json.dumps(state_obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # 文本日报
    lines = [
        f"# ⚔️ qt-8m4k9x V55.6 · 盈利影子·双击起爆 + 竞价双核模拟日报 ({state_obj['last_date']})",
        f"- 生成时间：{state_obj['generated_at']} ｜ 区间：`{state_obj['start_date']} ~ {state_obj['last_date']}`（{state_obj['trading_days']} 交易日）",
        f"- 纪律：{state_obj['discipline']}",
        "",
        "## 一、💥 双击起爆（唯一实盘模拟主仓）战绩",
        f"- 净值：**{b_sum['equity']:,.2f}**（累计 **{b_sum['tot_ret_pct']:+.2f}%** ｜ 最大回撤 {b_sum['max_dd_pct']:.2f}%）",
        f"- 交易：**{b_sum['closed_trades']} 笔** ｜ 胜率 **{b_sum['win_rate_pct']:.1f}%** ｜ 盈亏比 **{b_sum['pf']:.2f}** ｜ 均盈 **{b_sum['avg_ret_pct']:+.2f}%**",
        f"- 当前在持：{len(b_open)} 只 ｜ 明日候选：{len(latest_lists['burst'])} 只",
        "",
        "## 二、今日盈利影子·双击起爆 + 竞价双核快照（Top 候选/避雷）",
    ]
    for acc in accounts:
        wl = acc["tomorrow_watchlist"]
        top_str = "、".join(f"{x['name']}({x['code']},{x['pct']:+.1f}%)" for x in wl[:6]) if wl else "无"
        lines.append(f"- **{acc['name']}** [{acc['badge']}]（共 {len(wl)} 只）：{top_str}")
    lines.append(f"\n- 全景详情覆盖：{len(phase_panorama)} 只活跃/相态主板股 ｜ 耗时：{time.time() - t0:.1f}s")
    report_txt = "\n".join(lines)
    Path(args.out_report).write_text(report_txt, encoding="utf-8")

    # 高清2x2战报图
    fig, axes = plt.subplots(2, 2, figsize=(15, 9), facecolor="#0d1117")
    fig.suptitle(f"盈利影子·双击起爆 + 竞价双核模拟战报 ({state_obj['start_date']}~{state_obj['last_date']})", color="#f8cf5c", fontsize=13, fontweight="bold")
    for ax in axes.flat:
        ax.set_facecolor("#161b22")
        ax.tick_params(colors="#cbd5e1", labelsize=8.5)
        for sp in ax.spines.values():
            sp.set_color("#30363d")

    # (0,0) 净值曲线
    ax = axes[0, 0]
    if b_eq:
        xs = np.arange(len(b_eq))
        ys = [e["ret_pct"] for e in b_eq]
        ax.plot(xs, ys, color="#38bdf8", lw=2, label=f"💥双击起爆 ({b_sum['tot_ret_pct']:+.2f}%)")
        ax.axhline(0, color="#475569", ls="--", lw=1)
        ax.legend(facecolor="#0d1117", edgecolor="#30363d", labelcolor="#e2e8f0")
    ax.set_title("💥 双击起爆 · 累计收益率曲线 (%)", color="#e2e8f0")

    # (0,1) 最近已平仓单笔收益分布
    ax = axes[0, 1]
    if b_closed:
        rc = list(reversed(b_closed[:12]))
        vals = [t["net_pct"] for t in rc]
        lbls = [f"{t['name'][:4]}\n{t['sell_date'][5:]}" for t in rc]
        ax.bar(lbls, vals, color=["#22c55e" if v > 0 else "#ef4444" for v in vals])
        ax.axhline(0, color="#475569", lw=1)
    ax.set_title("最近12笔平仓单净收益 (%)", color="#e2e8f0")

    # (1,0) 盈利影子·双击起爆 + 竞价双核今日命中数
    ax = axes[1, 0]
    lbls = [a["name"] for a in accounts]
    cnts = [len(a["tomorrow_watchlist"]) for a in accounts]
    cols = ["#38bdf8", "#a855f7", "#22c55e", "#ef4444", "#f59e0b", "#64748b"]
    bars = ax.barh(lbls[::-1], cnts[::-1], color=cols[::-1])
    for b, v in zip(bars, cnts[::-1]):
        ax.text(b.get_width() + 0.3, b.get_y() + b.get_height() / 2, str(v), va="center", color="#e2e8f0", fontsize=9)
    ax.set_title(f"今日({state_obj['last_date']}) 盈利影子·双击起爆 + 竞价双核触发数量", color="#e2e8f0")

    # (1,1) 核心指标摘要卡
    ax = axes[1, 1]
    ax.axis("off")
    txt_box = (
        f"💥 双击起爆 · 288组卖出冠军铁律\n"
        f"────────────────────────\n"
        f"累计收益：{b_sum['tot_ret_pct']:+.2f}%   最大回撤：{b_sum['max_dd_pct']:.2f}%\n"
        f"已平仓数：{b_sum['closed_trades']} 笔     胜率：{b_sum['win_rate_pct']:.1f}%\n"
        f"盈亏比 PF：{b_sum['pf']:.2f}      单笔均盈：{b_sum['avg_ret_pct']:+.2f}%\n"
        f"────────────────────────\n"
        f"🪤 诱多陷阱：{len(latest_lists['trap'])} 只（5日跌70.6%）\n"
        f"⚠️ 高位兑现：{len(latest_lists['cashout'])} 只（5日跌67.9%）\n"
        f"🐸 温水煮蛙：{len(latest_lists['frog'])} 只（慢跌预警）"
    )
    ax.text(0.06, 0.5, txt_box, color="#e2e8f0", fontsize=11, va="center", family="sans-serif")

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    plt.savefig(args.out_chart, dpi=140, facecolor="#0d1117")
    plt.close(fig)

    # 微信精简播报：直接列股票名字 + 简短介绍，不写任何网址
    pp_lines = [f"### ⚔️ 明日精选候选 ({state_obj['last_date']})"]
    has_cand = False
    for acc in accounts:
        wl = acc["tomorrow_watchlist"]
        if not wl:
            continue
        has_cand = True
        pp_lines.append(f"\n**{acc['name']}**（共 {len(wl)} 只）：")
        for x in wl[:6]:
            pp_lines.append(f"- **{x['name']}（{x['code']}）**：当日 {x['pct']:+.1f}%，命中「{acc['name']}」形态，明日竞价留意承接。")
    if not has_cand:
        pp_lines.append("\n今日无达标候选，空仓等待。")
    pp_msg = "\n".join(pp_lines)
    pp = send_pushplus(f"⚔️ 每日精选候选 ({state_obj['last_date']})", pp_msg[:3500])
    print(f"✅ 完成: {args.out_json} ({Path(args.out_json).stat().st_size} B) | PushPlus={pp}", flush=True)


if __name__ == "__main__":
    main()
