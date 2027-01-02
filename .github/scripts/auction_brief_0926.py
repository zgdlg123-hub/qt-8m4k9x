#!/usr/bin/env python3
"""
qt-8m4k9x V56.2 交易日 09:26 竞价微信秒报 (纯09:25竞价主战 × M1+情绪总闸 × Gemini终审掐尖1/2/3仓 × 五档压单墙体检)
- 纯 Python 标准库，0 外部依赖，~2 秒完成
- 1) 对齐 V51.2 统一作战 SSOT：纯 09:25 竞价低吸直入带为主战，暖市/强市同步开放 P1 合法高开接力窗（+1%~+5.5%）
- 2) 接入 M1+ 科学情绪总闸（仅拦连续 3 日高潮第 3 天与跌停>=30 家极端股灾，弱市分歧照常低吸）
- 3) 解析腾讯实时五档买卖盘与竞价成交额，自动体检「竞价量比占比」与「卖一二压单巨墙」
- 4) 对齐 V3.1 提纯新规（默认 3 仓 33%/席、ov05<=15% 轻套优选、低中位档位）与 09:26~09:29 限价单口诀
- 5) 内置 PushPlus 3 次自动退避重试（支持 001 选股群直推）
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

WEAK_IND_KEYWORDS = ("机械", "电子器件")


def calc_v523_exit_pcts_0926(atr_pct=None, ssot_rules: dict | None = None) -> tuple[float, float, float]:
    """V52.3 稳健派退出尺 (hard_nuke_pct, close_stop_pct, split_half_pct)"""
    c523 = ((ssot_rules or {}).get("v523_atr_exit_ssot") or {}) if isinstance(ssot_rules, dict) else {}
    fb_nuke = float(c523.get("fallback_nuke_pct", -6.5))
    fb_close = float(c523.get("fallback_close_pct", -3.0))
    split_h = float(c523.get("split_half_pct", 4.0))
    try:
        av = float(atr_pct) if (atr_pct is not None and str(atr_pct).strip() != "") else 0.0
    except Exception:
        av = 0.0
    if bool(c523.get("enabled", True)) and av > 0.1:
        nk = -round(min(float(c523.get("nuke_max_pct", 8.5)), max(float(c523.get("nuke_min_pct", 5.0)), av * float(c523.get("nuke_atr_mult", 1.8)))), 2)
        cs = -round(min(float(c523.get("close_max_pct", 4.5)), max(float(c523.get("close_min_pct", 2.5)), av * float(c523.get("close_atr_mult", 0.9)))), 2)
        return nk, cs, split_h
    return fb_nuke, fb_close, split_h


def bj_now() -> datetime:
    return datetime.now(timezone.utc) + timedelta(hours=8)


def code_to_tx(code: str) -> str:
    c = str(code).strip()
    if c.startswith(("sh", "sz", "bj")):
        return c
    if c.startswith(("6", "9")):
        return "sh" + c
    if c.startswith(("4", "8")):
        return "bj" + c
    return "sz" + c


def _sf(val, default: float = 0.0) -> float:
    try:
        if val in (None, "", "--"):
            return default
        return float(val)
    except Exception:
        return default


def parse_tx_quote_line(line: str) -> dict | None:
    if '="' not in line:
        return None
    lhs, rhs = line.split('="', 1)
    rhs = rhs.rstrip('"; \r\n')
    parts = rhs.split("~")
    if len(parts) < 38:
        return None
    sym = lhs.replace("v_", "").strip()
    code6 = parts[2].strip() or sym[2:]
    name = parts[1].strip()
    price = _sf(parts[3], 0.0)
    prev_close = _sf(parts[4], 0.0)
    open_px = _sf(parts[5], 0.0)
    vol_hands = _sf(parts[6], 0.0)
    outer_vol = _sf(parts[7], 0.0)
    inner_vol = _sf(parts[8], 0.0)
    # 腾讯五档：买1~买5 价/手 = parts[9..18]，卖1~卖5 价/手 = parts[19..28]
    bid_pxs = [_sf(parts[idx], 0.0) for idx in (9, 11, 13, 15, 17)]
    bid_vols = [_sf(parts[idx], 0.0) for idx in (10, 12, 14, 16, 18)]
    ask_pxs = [_sf(parts[idx], 0.0) for idx in (19, 21, 23, 25, 27)]
    ask_vols = [_sf(parts[idx], 0.0) for idx in (20, 22, 24, 26, 28)]
    ts_raw = parts[30].strip()
    pct = _sf(parts[32], 0.0)
    high_px = _sf(parts[33], 0.0)
    low_px = _sf(parts[34], 0.0)
    amt_wan = _sf(parts[37], 0.0)
    vol_ratio = _sf(parts[49], 0.0) if len(parts) > 49 else 0.0
    tot_oi = outer_vol + inner_vol
    outer_ratio = round(outer_vol / tot_oi * 100.0, 1) if tot_oi > 0 else 50.0
    eff_open = open_px if open_px > 0 else price
    eff_high = high_px if high_px > 0 else price
    eff_low = low_px if low_px > 0 else price
    if vol_hands > 0 and amt_wan > 0:
        vwap = (amt_wan * 10000.0) / (vol_hands * 100.0)
        if vwap < eff_low * 0.985 or vwap > eff_high * 1.015:
            vwap = (eff_open + eff_high + eff_low + price) / 4.0
    else:
        vwap = (eff_open + eff_high + eff_low + price) / 4.0
    qdate = f"{ts_raw[0:4]}-{ts_raw[4:6]}-{ts_raw[6:8]}" if len(ts_raw) >= 8 else ""
    return {
        "sym": sym,
        "code": code6,
        "name": name,
        "price": price,
        "prev_close": prev_close,
        "open": eff_open,
        "high": eff_high,
        "low": eff_low,
        "pct": pct,
        "vol_hands": vol_hands,
        "amt_wan": amt_wan,
        "outer_vol": outer_vol,
        "inner_vol": inner_vol,
        "outer_ratio": outer_ratio,
        "vol_ratio": vol_ratio,
        "vwap": round(vwap, 4),
        "bid1_px": bid_pxs[0],
        "bid2_px": bid_pxs[1],
        "bid3_px": bid_pxs[2],
        "ask1_px": ask_pxs[0],
        "ask2_px": ask_pxs[1],
        "bid1_vol": bid_vols[0],
        "bid2_vol": bid_vols[1],
        "bid3_vol": bid_vols[2],
        "bid5_vol": sum(bid_vols),
        "ask1_vol": ask_vols[0],
        "ask2_vol": ask_vols[1],
        "ask5_vol": sum(ask_vols),
        "bids": list(zip(bid_pxs, bid_vols)),
        "asks": list(zip(ask_pxs, ask_vols)),
        "date": qdate,
        "ts": ts_raw,
    }


def _http_get_json_stdlib(url: str, headers: dict | None = None, timeout: float = 4.0) -> dict:
    """V49.7: 100%纯标准库 urllib.request JSON 拉取，彻底零外部依赖零崩溃"""
    hdrs = {"User-Agent": "Mozilla/5.0"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
    return json.loads(raw)


def format_ob5_buy_ladder_0926(q: dict | None, target_px: float = 0.0) -> str:
    """V49.7: 五档买单阶梯价 + 防误成交护栏"""
    if not q:
        return "五档读取中"
    b1 = _sf(q.get("bid1_px"), 0.0)
    a1 = _sf(q.get("ask1_px"), 0.0)
    a2 = _sf(q.get("ask2_px"), 0.0)
    a1v = int(_sf(q.get("ask1_vol"), 0.0))
    a2v = int(_sf(q.get("ask2_vol"), 0.0))
    px = _sf(q.get("open") or q.get("price"), 0.0)
    q_px = b1 if b1 > 0 else px
    if a1 > 0:
        # 优先卖二若滑点<=0.3%，否则卖一
        fast_px = a2 if (a2 > 0 and ((a2 - a1) / a1 * 100.0) <= 0.30) else a1
    else:
        fast_px = round(px * 1.002, 2) if px > 0 else 0.0
    ask12_vol = a1v + a2v
    base = f"买一排队价(零滑) **{q_px:.2f}** ｜ 卖一/二极速成交价 **{fast_px:.2f}** (卖1~2共{ask12_vol}手·滑≤0.3%)"
    if target_px > 0 and a1 > 0 and target_px > a1 + 0.005:
        base += f" ｜ ⚠️目标价{target_px:.2f}>现卖一{a1:.2f}，**勿挂普通限价单，请用条件单或等触价**"
    return base


def calc_ths_limit_buy_order(
    q: dict | None,
    buy_hi_px: float,
    cur_px: float = 0.0,
    open_px: float = 0.0,
    waiting_pullback: bool = False,
    today_str: str = "",
) -> tuple[float, str]:
    """
    计算并格式化「同花顺直接填限价买单」（与前端 calcThsCeilingBuyOrderV52 100% 同源）：
    - 校验行情日期：q.get("date") != today_str 时禁止混用昨日收盘卖二价，杜绝挂单价低于开盘价倒挂
    - 已落入买带（直接买）：ceiling_px = min(max(open_px, ask2_or_buf), buy_hi_px)，严格保证 >= open_px 且 <= buy_hi_px
    - 价格在买带上方（等回踩）：埋伏限价买 = buy_hi_px - 0.01
    """
    q_d = q or {}
    q_date = str(q_d.get("date") or "").strip()[:10]
    is_today_q = (not today_str) or (not q_date) or (q_date == today_str)
    eff_cur = cur_px if cur_px > 0 else _sf(q_d.get("price"), _sf(q_d.get("open"), 0.0))
    eff_open = open_px if open_px > 0 else _sf(q_d.get("open"), eff_cur)
    if eff_open <= 0:
        eff_open = eff_cur
    ask2 = _sf(q_d.get("ask2_px"), 0.0) if is_today_q else 0.0
    hi_px = round(float(buy_hi_px), 2) if buy_hi_px and buy_hi_px > 0 else 0.0

    is_above_band = waiting_pullback or (hi_px > 0 and eff_cur > hi_px + 0.005)
    if is_above_band and hi_px > 0:
        ambush_px = round(max(0.01, hi_px - 0.01), 2)
        return (
            ambush_px,
            f"埋伏限价买：【{ambush_px:.2f}】元",
        )

    ask2_or_buf = ask2 if (ask2 > 0 and ask2 >= eff_open) else (round(eff_open * 1.004, 2) if eff_open > 0 else hi_px)
    raw_cap = max(eff_open, ask2_or_buf)
    if hi_px > 0 and raw_cap > 0:
        ceil_px = round(min(raw_cap, hi_px), 2)
        if eff_open > 0 and eff_open <= hi_px and ceil_px < eff_open:
            ceil_px = round(eff_open, 2)
    else:
        ceil_px = round(max(raw_cap, hi_px), 2)
    ceil_px = max(0.01, ceil_px)
    return (
        ceil_px,
        f"限价买：【{ceil_px:.2f}】元",
    )


def fetch_tx_quotes(codes: list[str]) -> dict[str, dict]:
    if not codes:
        return {}
    tx_syms = list(dict.fromkeys(code_to_tx(c) for c in codes if str(c).strip()))
    out: dict[str, dict] = {}
    for i in range(0, len(tx_syms), 40):
        batch = tx_syms[i : i + 40]
        url = "http://qt.gtimg.cn/q=" + ",".join(batch)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                raw = resp.read().decode("gbk", errors="replace")
            for line in raw.splitlines():
                rec = parse_tx_quote_line(line)
                if rec:
                    out[rec["code"]] = rec
                    out[rec["sym"]] = rec
        except Exception as exc:
            print(f"[warn] 腾讯行情拉取异常: {exc}")
    return out


def _send_pushplus_single(token: str, title: str, content: str, topic: str = "") -> bool:
    url = "https://www.pushplus.plus/send"
    body_obj = {"token": token.strip(), "title": title[:95], "content": content, "template": "markdown"}
    ch_lbl = f"001选股群(topic={topic})" if topic else "个人微信(保底)"
    if topic:
        body_obj["topic"] = str(topic).strip()
    payload = json.dumps(body_obj, ensure_ascii=False).encode("utf-8")
    for att in range(3):
        req = urllib.request.Request(
            url, data=payload, headers={"Content-Type": "application/json; charset=utf-8"}, method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                res = json.loads(resp.read().decode("utf-8", errors="replace"))
            code = res.get("code")
            print(f"[PushPlus][{ch_lbl}] att={att + 1}/3 code={code} msg={res.get('msg', '')}", flush=True)
            if code == 200:
                return True
            if att < 2:
                time.sleep(38)
        except Exception as exc:
            print(f"[PushPlus][{ch_lbl}] att={att + 1}/3 发送异常: {exc}", flush=True)
            if att < 2:
                time.sleep(20)
    return False


def send_pushplus(token: str, title: str, content: str, topic: str = "001") -> bool:
    t_val = str(topic or "").strip()
    if t_val:
        ok_group = _send_pushplus_single(token, title, content, topic=t_val)
        time.sleep(1.5)
        ok_personal = _send_pushplus_single(token, title, content, topic="")
        print(
            f"[PushPlus][双通道回执] 群组(topic={t_val})={'✅成功' if ok_group else '❌失败'} | 个人微信={'✅成功' if ok_personal else '❌失败'}",
            flush=True,
        )
        return bool(ok_group or ok_personal)
    return _send_pushplus_single(token, title, content, topic="")


def load_json_safe(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def get_line_band_pct(line_key: str, overrides: dict) -> tuple[float, float, str]:
    if line_key == "P1_ZT_LOW":
        lo = float(overrides.get("p1_buy_low_pct", -2.5))
        hi = float(overrides.get("p1_buy_high_pct", -1.0))
        lock_hm = str(overrides.get("p1_clock_lock_time", "10:15"))
        return lo, hi, lock_hm
    if line_key == "P2_GAP_K3":
        lock_hm = str(overrides.get("p2_p4_clock_lock_time", "10:30"))
        return -3.5, 0.0, lock_hm
    lock_hm = str(overrides.get("p2_p4_clock_lock_time", "10:30"))
    return -3.5, -1.0, lock_hm


def line_display_name(line_key: str) -> str:
    return {
        "P1_ZT_LOW": "P1首板(高开接力/水下试错)",
        "P2_GAP_K3": "P2跳空·黄金主战",
        "P4_QUAD_K3": "P3起势(3~4灯轻套)",
    }.get(line_key, "自选观察")


def is_weak_industry(ind: str) -> bool:
    s = str(ind or "").strip()
    return any(k in s for k in WEAK_IND_KEYWORDS)


def norm_industry_key_0926(ind: str) -> str:
    """归一化细分行业名称，用于同板块最多占 1 仓防撞去重"""
    s = re.sub(r"\(精准\)|（精准）|\s+", "", str(ind or "")).strip()
    if s.endswith("行业") and len(s) > 2:
        s = s[:-2].strip()
    if s in {"", "主板", "沪深主板", "深市主板", "沪市主板", "未知", "待识别", "精准宽基", "其他", "-", "--"}:
        return ""
    return s


def check_v50_vol_break_vwap_lock(
    q: dict | None,
    now_dt: datetime,
    lock_cfg: dict | None = None,
) -> tuple[bool, str]:
    """
    V50.0 09:32 放量破均出货锁：
    量比 >= 1.8 且 现价 < 分时均价 * 0.996 且 主动外盘 < 50%，直接锁死禁接（6年被拦样本大面25.8%/PF0.33）
    """
    if not q:
        return False, ""
    cfg = lock_cfg or {}
    eff_hm = str(cfg.get("effective_from", "09:32"))
    now_hm = now_dt.strftime("%H:%M")
    force_chk = os.environ.get("FORCE_V50_LOCK_CHECK", "").strip() == "1"
    if not force_chk and not (eff_hm <= now_hm < "15:00"):
        return False, ""
    vr_min = _sf(cfg.get("vol_ratio_min"), 1.8)
    vwap_mult = _sf(cfg.get("vwap_break_mult"), 0.996)
    outer_max = _sf(cfg.get("outer_ratio_max_exclusive"), 50.0)
    vr = _sf(q.get("vol_ratio"), 0.0)
    px = _sf(q.get("price"), 0.0)
    vwap = _sf(q.get("vwap"), 0.0)
    outer = _sf(q.get("outer_ratio"), 50.0)
    if vr >= vr_min and vwap > 0 and px > 0 and px < vwap * vwap_mult and outer < outer_max:
        return True, (
            f"🔴触发V50放量破均出货锁(量比{vr:.2f}>={vr_min:.1f}/现价{px:.2f}<均价{vwap:.2f}×{vwap_mult:.3f}/"
            f"外盘{outer:.0f}%<{outer_max:.0f}%·6年大面25.8%/PF0.33禁接)"
        )
    return False, ""


def resolve_e3_emotion_gate(data: dict) -> dict:
    """读取 docs/data.json 的 E3 情绪总闸；若尚未生成则从 breadth_history + market_breadth + g3_gate 实时推算"""
    saved = data.get("e3_emotion_gate") or ((data.get("g3_gate") or {}).get("e3_emotion_gate"))
    if isinstance(saved, dict) and saved.get("regime"):
        return saved

    mb = data.get("market_breadth") or {}
    g3 = data.get("g3_gate") or {}
    bh = [x for x in (data.get("breadth_history") or []) if isinstance(x, dict) and x.get("date")]
    bh.sort(key=lambda x: str(x.get("date")))

    dt_cnt = int(_sf(g3.get("dt_cnt", mb.get("dt_cnt", 0)), 0))
    up_ratio = _sf(g3.get("up_ratio", mb.get("up_ratio", 50.0)), 50.0)
    zt_cnt = int(_sf(mb.get("zt_cnt"), len(mb.get("zt_codes") or [])))

    def _is_hot_day(rec: dict) -> bool:
        ur = _sf(rec.get("up_ratio"), 50.0)
        zn = int(_sf(rec.get("zt_cnt"), len(rec.get("zt_codes") or [])))
        return ur >= 58.0 or zn >= 60

    is_climax3 = bool(len(bh) >= 3 and _is_hot_day(bh[-1]) and _is_hot_day(bh[-2]) and _is_hot_day(bh[-3]))
    had_recent_ice = False
    for prev in bh[:-1][-3:]:
        p_ur = _sf(prev.get("up_ratio"), 50.0)
        p_dt = int(_sf(prev.get("dt_cnt"), 0))
        if p_ur <= 32.0 or p_dt >= 20 or bool(prev.get("is_ice_point", False)):
            had_recent_ice = True
            break
    is_ice_break = bool(had_recent_ice and up_ratio >= 45.0 and dt_cnt < 15)
    is_retreat = bool(dt_cnt >= 15 or up_ratio < 35.0)

    if is_climax3:
        regime, allow_buy = "CLIMAX3", False
        banner = f"🔴 **E3情绪总闸拦截【高潮第3天】**（连续3日普涨/涨停潮 · 6年盲测PF仅0.42）：**今日全线停买防接最后一棒！**"
    elif is_ice_break:
        regime, allow_buy = "ICE_BREAK", True
        banner = f"🔥 **E3黄金窗口【冰点次日破局】**（昨涨{up_ratio:.1f}% / 跌停{dt_cnt}家 · 6年严苛滑点6/6全红）：**优先主战出击！**"
    elif is_retreat:
        _mg48_a = ((data.get("strategy_rules") or {}).get("macro_gate_v48") or {}); _dt_hs_a = bool(_mg48_a.get("crash_dt_hard_stop", False)); _dt_wm_a = int(_mg48_a.get("crash_dt_warn_min", 30)); _dt_rm_a = int(_mg48_a.get("crash_dt_red_min", 999)); regime, allow_buy = (("CRASH_DT30", False) if (_dt_hs_a and dt_cnt >= _dt_rm_a) else (("ICE_WARN30", True) if dt_cnt >= _dt_wm_a else ("RETREAT", not bool(_mg48_a.get("retreat_hard_stop", False)))))
        banner = (f"🔴 **M1+情绪总闸拦截【极端股灾】**（跌停{dt_cnt}家）：**今日全线停买避险！**" if not allow_buy else f"🟡 **M1+弱市分歧低吸窗**（昨涨{up_ratio:.1f}% / 跌停{dt_cnt}家）：**废除冰点一刀切停手，严选前排09:25水下低吸照常执行！**")
    else:
        regime, allow_buy = "NORMAL", True
        banner = f"🟢 **M1+情绪正常暖盘**（昨涨{up_ratio:.1f}% / 跌停{dt_cnt}家 / 涨停{zt_cnt}家）：按V48.0纯09:25竞价纪律执行。"

    return {
        "regime": regime,
        "allow_buy": allow_buy,
        "dt_cnt": dt_cnt,
        "up_ratio": round(up_ratio, 1),
        "zt_cnt": zt_cnt,
        "banner": banner,
    }


def diagnose_auction_orderbook(q: dict | None, prev_amt_wan: float) -> tuple[str, bool]:
    """
    体检 09:25 竞价盘口：
    1) 竞价成交额占比（对比昨日全天成交额）：3%~10% 温和 / >15% 绿开爆量踩踏 / <1% 无量死水
    2) 五档委比与卖一二巨墙：卖一二压单 >= 2000手且 >= 买一二 3 倍 -> 亮红警
    返回: (体检摘要文案, 是否触盘口红警)
    """
    if not q:
        return "盘口待刷新", False

    tags = []
    red_flag = False

    auc_amt = _sf(q.get("amt_wan"), 0.0)
    if prev_amt_wan > 100.0 and auc_amt > 0.0:
        ratio_pct = auc_amt / prev_amt_wan * 100.0
        if ratio_pct > 15.0:
            tags.append(f"🔴爆量砸盘({ratio_pct:.1f}%·慎接)")
            red_flag = True
        elif ratio_pct >= 10.0:
            tags.append(f"🟡量比偏大({ratio_pct:.1f}%)")
        elif ratio_pct >= 3.0:
            tags.append(f"🟢温和换手({ratio_pct:.1f}%)")
        elif ratio_pct >= 1.0:
            tags.append(f"🟡量能偏轻({ratio_pct:.1f}%)")
        else:
            tags.append(f"⚪无量死水({ratio_pct:.1f}%)")
    elif auc_amt > 0.0:
        tags.append(f"竞价额{auc_amt:.0f}万")

    b12 = _sf(q.get("bid1_vol"), 0.0) + _sf(q.get("bid2_vol"), 0.0)
    a12 = _sf(q.get("ask1_vol"), 0.0) + _sf(q.get("ask2_vol"), 0.0)
    b5 = _sf(q.get("bid5_vol"), 0.0)
    a5 = _sf(q.get("ask5_vol"), 0.0)
    tot5 = b5 + a5
    if tot5 > 0:
        weibi = (b5 - a5) / tot5 * 100.0
        wall_ratio = a12 / max(b12, 1.0)
        if a12 >= 2000.0 and wall_ratio >= 3.0:
            tags.append(f"🔴卖一二巨墙({wall_ratio:.1f}倍压单·防秒砸)")
            red_flag = True
        elif weibi <= -40.0:
            tags.append(f"🟠卖盘偏重(委比{weibi:+.0f}%)")
        elif weibi >= 20.0:
            tags.append(f"🟢买盘扎实(委比{weibi:+.0f}%)")
        else:
            tags.append(f"🟡五档均衡(委比{weibi:+.0f}%)")

    return (" ｜ ".join(tags) if tags else "五档待撮合"), red_flag



def fetch_em_auction_candidates_0925(max_n: int = 80) -> list[dict]:
    """拉取 09:25 沪深主板非ST竞价活跃前排（东财，带超时降级）"""
    url = (
        "https://push2.eastmoney.com/api/qt/clist/get?"
        "pn=1&pz=120&po=1&np=1&fltt=2&invt=2&fid=f3"
        "&fs=m:0+t:6,m:0+t:13,m:1+t:2"
        "&fields=f12,f14,f2,f3,f5,f6,f8,f10,f15,f16,f17,f18,f100"
    )
    out: list[dict] = []
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0", "Referer": "https://quote.eastmoney.com/"},
        )
        with urllib.request.urlopen(req, timeout=4.5) as resp:
            js = json.loads(resp.read().decode("utf-8", errors="ignore"))
        diffs = (js.get("data") or {}).get("diff") or []
        for d in diffs:
            code = str(d.get("f12", "")).zfill(6)
            name = str(d.get("f14", "")).strip()
            if not (code.startswith(("000", "001", "002", "003", "600", "601", "603", "605"))):
                continue
            if "ST" in name.upper() or "退" in name:
                continue
            open_px = _sf(d.get("f17"), _sf(d.get("f2"), 0.0))
            prev_c = _sf(d.get("f18"), 0.0)
            if open_px <= 1.5 or prev_c <= 0:
                continue
            open_pct = (open_px / prev_c - 1.0) * 100.0
            if open_pct < 0.8 or open_pct > 8.6:
                continue
            out.append({
                "code": code,
                "name": name,
                "open_px": open_px,
                "prev_c": prev_c,
                "open_pct": open_pct,
                "amt_wan": _sf(d.get("f6"), 0.0) / 10000.0,
                "vr": _sf(d.get("f10"), 1.0),
                "ind": str(d.get("f100", "")).strip(),
            })
            if len(out) >= max_n:
                break
    except Exception:
        pass
    return out



_V496_STOCK_HARD_NEG_RE = re.compile(
    r"立案|调查|退市|风险警示|\*ST|财务造假|实控人被留置|实控人被采取强制措施|"
    r"清仓减持|大额减持|业绩暴雷|巨亏|预亏|涉嫌违法违规|被证监会|停产|违约|被列为失信"
)
_V496_IND_HARD_NEG_RE = re.compile(
    r"集采大幅降价|出口管制|加征关税|全面整顿|监管叫停|限产停工|反倾销裁定|行业严监管|暂停审批"
)
_V496_POS_CATALYST_RE = re.compile(
    r"业绩预增|净利润同比增长|大额回购|回购股份|增持计划|中标|重大合同|政策利好|"
    r"产品涨价|提价|获批上市|订单饱满|景气度回升|扭亏为盈"
)


def fetch_realtime_telegraph_0926(max_items: int = 80) -> list[dict]:
    """V49.7: 纯标准库抓取财联社 7x24 + 东财 7x24 实时电报（运行前必扫）"""
    items: list[dict] = []
    try:
        js = _http_get_json_stdlib(
            "https://www.cls.cn/nodeapi/updateTelegraphList?app=CailianpressWeb&os=web&rn=45",
            headers={"Referer": "https://www.cls.cn/"},
            timeout=3.5,
        )
        for x in (((js or {}).get("data") or {}).get("roll_data") or []):
            title = str(x.get("title") or "").strip()
            content = str(x.get("content") or x.get("brief") or "").strip()
            txt = (title + " " + content).strip()
            if txt:
                items.append({"src": "财联社", "title": title or content[:42], "text": txt[:320], "ctime": x.get("ctime", 0)})
    except Exception:
        pass
    try:
        js2 = _http_get_json_stdlib(
            "https://np-listapi.eastmoney.com/comm/web/getNewsByColumns"
            "?client=web&biz=web_news_col&column=350&order=1&needInteractData=0&page_index=1&page_size=45",
            headers={"Referer": "https://kuaixun.eastmoney.com/"},
            timeout=3.5,
        )
        for x in (((js2 or {}).get("data") or {}).get("list") or []):
            title = str(x.get("title") or "").strip()
            summary = str(x.get("summary") or "").strip()
            txt = (title + " " + summary).strip()
            if txt:
                items.append({"src": "东财7x24", "title": title or summary[:42], "text": txt[:320], "ctime": x.get("showTime", "")})
    except Exception:
        pass
    return items[:max_items]


def eval_news_for_stock_0926(code: str, name: str, ind: str, telegraphs: list[dict]) -> dict:
    """判定个股黑天鹅 / 行业一级重磅利空 / 利好催化"""
    res = {"hard_neg": False, "neg_badge": "", "neg_title": "", "pos_hit": False, "pos_badge": "", "pos_title": ""}
    if not telegraphs:
        return res
    nm = str(name or "").replace("*", "").replace("ST", "").strip()
    ind_clean = re.sub(r"\(.*?\)|（.*?）", "", str(ind or "")).strip()
    for it in telegraphs:
        txt = it.get("text", "")
        hit_stock = (code and code in txt) or (len(nm) >= 2 and nm in txt)
        hit_ind = (len(ind_clean) >= 2 and ind_clean in txt)
        if not (hit_stock or hit_ind):
            continue
        if hit_stock and _V496_STOCK_HARD_NEG_RE.search(txt):
            res["hard_neg"] = True
            res["neg_badge"] = "🚨个股黑天鹅"
            res["neg_title"] = it.get("title", "")[:46]
            return res
        if hit_ind and _V496_IND_HARD_NEG_RE.search(txt):
            res["hard_neg"] = True
            res["neg_badge"] = f"🚨行业利空({ind_clean})"
            res["neg_title"] = it.get("title", "")[:46]
            return res
        if (not res["pos_hit"]) and _V496_POS_CATALYST_RE.search(txt):
            res["pos_hit"] = True
            res["pos_badge"] = "🔥利好催化"
            res["pos_title"] = it.get("title", "")[:42]
    return res


def fetch_eastmoney_lhb_mines_0926() -> dict[str, dict]:
    """V49.7: 纯标准库拉取东财龙虎榜主榜 + 机构席位，识别净卖<0 或 机构净卖<-2000万排雷红标"""
    mines: dict[str, dict] = {}
    headers = {"Referer": "https://data.eastmoney.com/"}
    try:
        url = (
            "https://datacenter-web.eastmoney.com/api/data/v1/get"
            "?sortColumns=TRADE_DATE,SECURITY_CODE&sortTypes=-1,1&pageSize=120&pageNumber=1"
            "&reportName=RPT_DAILYBILLBOARD_DETAILSNEW"
            "&columns=SECURITY_CODE,SECURITY_NAME_ABBR,TRADE_DATE,BILLBOARD_NET_AMT"
        )
        js = _http_get_json_stdlib(url, headers=headers, timeout=4.0)
        rows = (((js or {}).get("result") or {}).get("data") or [])
        latest_dt = str(rows[0].get("TRADE_DATE", ""))[:10] if rows else ""
        for x in rows:
            dt = str(x.get("TRADE_DATE", ""))[:10]
            if latest_dt and dt != latest_dt:
                continue
            c = str(x.get("SECURITY_CODE") or "").strip()[:6]
            net_wan = _sf(x.get("BILLBOARD_NET_AMT"), 0.0) / 10000.0
            if c and net_wan < 0:
                mines[c] = {
                    "date": dt, "net_wan": round(net_wan, 1), "org_net_wan": 0.0,
                    "badge": f"⚠️龙虎榜净卖排雷({net_wan:+.0f}万)",
                }
    except Exception:
        pass
    try:
        url2 = (
            "https://datacenter-web.eastmoney.com/api/data/v1/get"
            "?sortColumns=TRADE_DATE,SECURITY_CODE&sortTypes=-1,1&pageSize=120&pageNumber=1"
            "&reportName=RPT_ORGANIZATION_TRADE_DETAILS"
            "&columns=SECURITY_CODE,TRADE_DATE,NET_BUY_AMT"
        )
        js2 = _http_get_json_stdlib(url2, headers=headers, timeout=4.0)
        rows2 = (((js2 or {}).get("result") or {}).get("data") or [])
        latest_dt2 = str(rows2[0].get("TRADE_DATE", ""))[:10] if rows2 else ""
        org_sum: dict[str, float] = {}
        for x in rows2:
            dt = str(x.get("TRADE_DATE", ""))[:10]
            if latest_dt2 and dt != latest_dt2:
                continue
            c = str(x.get("SECURITY_CODE") or "").strip()[:6]
            if c:
                org_sum[c] = org_sum.get(c, 0.0) + _sf(x.get("NET_BUY_AMT"), 0.0) / 10000.0
        for c, onet in org_sum.items():
            if onet < -2000.0:
                cur = mines.get(c) or {"date": latest_dt2, "net_wan": 0.0, "org_net_wan": 0.0, "badge": ""}
                cur["org_net_wan"] = round(onet, 1)
                cur["badge"] = f"⚠️龙虎榜净卖排雷(机构{onet:+.0f}万)"
                mines[c] = cur
    except Exception:
        pass
    if not mines:
        # V58.43 在线抓空自动回退读 docs/risk_facts.json 或 docs/data.json 的 lhb_mines_map
        for _fb_p, _mkey in ((Path("docs/risk_facts.json"), "_lhb_mines_map"), (Path("docs/data.json"), "lhb_mines_map")):
            _fb_obj = load_json_safe(_fb_p, {})
            if not isinstance(_fb_obj, dict):
                continue
            _lm = _fb_obj.get(_mkey)
            if isinstance(_lm, dict) and _lm:
                for _c, _v in _lm.items():
                    _c6 = str(_c or "").strip().zfill(6)[:6]
                    if _c6 and isinstance(_v, dict):
                        mines[_c6] = _v
            elif _mkey == "_lhb_mines_map":
                for _c, _v in _fb_obj.items():
                    if len(str(_c)) == 6 and str(_c).isdigit() and isinstance(_v, dict) and isinstance(_v.get("lhb_mine"), dict):
                        mines[str(_c)] = _v["lhb_mine"]
            if mines:
                print(f"[auction_brief][info] 龙虎榜在线抓空，已回退 {_fb_p} 命中 {len(mines)} 只", flush=True)
                break
    return mines


def fetch_industry_rank_top50_0926() -> set[str]:
    """纯标准库拉取东财行业涨幅榜前50%行业集合（供低位大阴反包 S 级配方过滤）"""
    top50: set[str] = set()
    try:
        url = (
            "https://push2.eastmoney.com/api/qt/clist/get"
            "?pn=1&pz=100&po=1&np=1&fltt=2&invt=2&fid=f3&fs=m:90+t:2+f:!50&fields=f14,f3"
        )
        js = _http_get_json_stdlib(url, timeout=3.5)
        diff = (((js or {}).get("data") or {}).get("diff") or [])
        half = max(1, len(diff) // 2)
        for d in diff[:half]:
            nm = str(d.get("f14") or "").strip()
            if nm:
                top50.add(nm)
    except Exception:
        pass
    return top50


def scan_independent_hunters_0925(
    sh_open_pct: float,
    e3_gate: dict,
    data_obj: dict | None = None,
    telegraphs: list[dict] | None = None,
    lhb_mines: dict[str, dict] | None = None,
) -> list[str]:
    """
    V49.7 下半栏：独立猎手 09:25 竞价秒单（仅推 6年 IS+OOS 双段 S/A 级真买点 + 龙虎榜与新闻排雷 + 五档阶梯价）
      1) 👑温热/强市·低位深水错杀支撑直吸 (V49.7 新S级 · SW3 · 冰点自动关闸)
      2) 👑低位大阴反包 (S级 · FAST_T1)
      3) 🔥强市首板抢筹 / ⚡强市炸板反核 (仅昨涨停>=60&涨家>=50%开启 · SW2)
      4) ✅首板回踩5日线 (A级盘中盯MA5承接 · SW3)
    """
    if not e3_gate.get("allow_buy", True):
        return []
    anchor_obj = load_json_safe(Path("docs/daily_anchor_lite.json"), {})
    anc_map = anchor_obj.get("map") if isinstance(anchor_obj, dict) else {}
    fields = anchor_obj.get("fields") if isinstance(anchor_obj, dict) else []
    if not isinstance(anc_map, dict) or not anc_map or not isinstance(fields, list):
        return []
    fidx = {k: i for i, k in enumerate(fields)}

    def _af(arr, key, default=0.0):
        idx = fidx.get(key)
        if idx is None or idx >= len(arr):
            return default
        return _sf(arr[idx], default)

    mb = (data_obj or {}).get("market_breadth") or {}
    prev_zt = int(_sf(mb.get("zt_cnt", mb.get("limit_up_cnt", mb.get("zt", 0))), 0))
    prev_dt = int(_sf(mb.get("dt_cnt", mb.get("limit_down_cnt", mb.get("dt", 0))), 0))
    prev_up = _sf(mb.get("up_cnt", mb.get("up", 0)), 0.0)
    prev_dn = _sf(mb.get("down_cnt", mb.get("down", 0)), 0.0)
    up_ratio = (prev_up / (prev_up + prev_dn) * 100.0) if (prev_up + prev_dn) > 0 else _sf(mb.get("up_ratio", 0.0), 0.0)

    is_ice_mkt = (0 < up_ratio < 35.0) or (prev_dt >= 15)
    is_warm_mkt = (not is_ice_mkt) and (prev_zt >= 45) and (prev_dt < 15)
    is_strong_emotion = (prev_zt >= 60) and (up_ratio >= 50.0)

    telegraphs = telegraphs if telegraphs is not None else []
    lhb_mines = lhb_mines if lhb_mines is not None else {}
    top50_inds = fetch_industry_rank_top50_0926()

    # V49.8: 彻底摆脱东财 push2 熔断依赖！优先直读 docs/daily_anchor_lite.json 0ms 筛低位轻套活跃主板种子，
    # 分批并发走 100% 畅通的腾讯 qt（纯标准库 urllib.request）拿全量真实竞价与五档盘口！
    cands_map: dict[str, dict] = {}
    seed_codes = []
    for ac, arr in anc_map.items():
        if not isinstance(arr, list) or len(ac) != 6 or not (ac.startswith("60") or ac.startswith("00")):
            continue
        if _af(arr, "g60", 99.0) < 45.0 and _af(arr, "ov05", 99.0) <= 20.0 and _af(arr, "amt20", 0.0) >= 6000.0:
            seed_codes.append((_af(arr, "amt20", 0.0), ac))
    seed_codes.sort(reverse=True)
    qmap = fetch_tx_quotes([x[1] for x in seed_codes[:300]])
    cands = []
    for _, ac in seed_codes[:300]:
        q = qmap.get(ac)
        if not q or q["prev_close"] <= 0 or q["open"] <= 0:
            continue
        nm_q = str(q.get("name") or "")
        if "ST" in nm_q.upper() or "退" in nm_q:
            continue
        op_pct = (q["open"] - q["prev_close"]) / q["prev_close"] * 100.0
        if (-5.2 <= op_pct <= -2.0 and is_warm_mkt) or (-2.0 <= op_pct <= 3.2):
            arr = anc_map.get(ac) or []
            ind_s = str(arr[fidx["ind"]]) if "ind" in fidx and len(arr) > fidx["ind"] else ""
            cands_map[ac] = {
                "code": ac, "name": nm_q or ac, "ind": ind_s,
                "price": q["price"], "open": q["open"], "open_px": q["open"],
                "prev_close": q["prev_close"], "prev_c": q["prev_close"],
                "open_pct": round(op_pct, 2), "vr": _sf(q.get("vr"), 0.0), "tx_q": q,
            }
            cands.append(cands_map[ac])
    # 东财 push2 仅作可选补充（即使全面熔断也绝不影响全市场 300 只高活跃主板种子扫描）
    try:
        for x in fetch_em_auction_candidates_0925(max_n=40):
            if x["code"] not in cands_map:
                x.setdefault("open_px", _sf(x.get("open"), 0.0))
                x.setdefault("prev_c", _sf(x.get("prev_close"), 0.0))
                x.setdefault("vr", 0.0)
                cands_map[x["code"]] = x
                cands.append(x)
    except Exception:
        pass

    if not cands:
        return []

    need_tx = [x["code"] for x in cands[:140] if x["code"] not in qmap]
    tx_map = dict(qmap)
    if need_tx:
        tx_map.update(fetch_tx_quotes(need_tx))
    hits: list[tuple[float, str]] = []

    for it in cands[:140]:
        code = it["code"]
        arr = anc_map.get(code)
        if not isinstance(arr, list):
            continue
        g60 = _af(arr, "g60", 50.0)
        ov05 = _af(arr, "ov05", 25.0)
        scr = _af(arr, "scr", 0.0)
        amt20 = _af(arr, "amt20", 0.0)
        ma5 = _af(arr, "ma5", 0.0)
        ma10 = _af(arr, "ma10", 0.0)
        ma20 = _af(arr, "ma20", 0.0)
        prev_c = _sf(it.get("prev_c"), _sf(it.get("prev_close"), 0.0))
        open_px = _sf(it.get("open_px"), _sf(it.get("open"), 0.0))
        open_pct = _sf(it.get("open_pct"), ((open_px - prev_c) / prev_c * 100.0) if (prev_c > 0 and open_px > 0) else 0.0)
        if prev_c <= 0 or open_px <= 0:
            continue
        ind_str = str(it.get("ind") or (arr[fidx["ind"]] if "ind" in fidx and len(arr) > fidx["ind"] else ""))

        if g60 >= 15.0 or amt20 < 6000 or open_pct > 3.5 or open_pct < -5.2:
            continue

        nv = eval_news_for_stock_0926(code, it["name"], ind_str, telegraphs)
        if nv["hard_neg"]:
            continue
        if code in lhb_mines:
            continue

        b5 = ((prev_c / ma5 - 1.0) * 100.0) if ma5 > 0 else 0.0
        recipe = ""
        exit_tip = ""
        pf_score = 0.0
        target_buy_px = open_px

        # 检测是否砸在 MA5 / MA10 / MA20 均线支撑 ±3% 内
        near_ma_sup = False
        sup_label = ""
        for m_name, m_val in (("MA5", ma5), ("MA10", ma10), ("MA20", ma20)):
            if m_val > 0 and abs((open_px - m_val) / m_val) * 100.0 <= 3.0:
                near_ma_sup = True
                sup_label = f"{m_name}({m_val:.2f})"
                break

        # ① 👑温热/强市·低位深水错杀支撑直吸 (V3.1实证冠军 × V52轻盘<=80亿 · SW3 · 冰点自动关闸)
        _mv_yi_h = _af(arr, "mv", 0.0)
        if is_warm_mkt and (-5.0 <= open_pct <= -2.0) and ov05 <= 15.0 and amt20 >= 8000.0 and (_mv_yi_h <= 0 or _mv_yi_h <= 80.0) and near_ma_sup:
            mkt_lbl = "强市" if is_strong_emotion else "温热市"
            recipe = f"👑{mkt_lbl}·低位深水错杀支撑直吸(V3.1实证冠军·SW3)"
            exit_tip = f"砸中{sup_label}支撑直吸 · 退出尺: V55.6(+4.0%卖半抬+0.3%保本/余半不封顶回撤6.5%止盈/ATR止损)"
            pf_score = 2.45 if is_strong_emotion else 2.15
        # ② ✅首板回踩5日线 (A级盘中盯MA5承接 · SW3；V3.1已物理清除禁用的打板抢筹/炸板反核/大阴反包)
        elif b5 >= 4.5 and scr >= 14.0 and ov05 <= 15.0 and -2.0 <= open_pct <= 2.5 and ma5 > 0:
            recipe = "✅首板回踩5日线(A级盘中·盯MA5承接)"
            exit_tip = f"盯MA5({ma5:.2f})承接 · 退出尺: V55.6(+4.0%卖半抬+0.3%保本/余半不封顶回撤4.5%止盈/ATR止损)"
            pf_score = 1.27
            target_buy_px = ma5

        if not recipe:
            continue

        q = tx_map.get(code)
        ob_diag, ob_red = diagnose_auction_orderbook(q, max(amt20, 6000.0))
        if ob_red:
            continue
        _h_band_hi = round(prev_c * 0.98, 2) if open_pct < 0 else round(max(target_buy_px, open_px * 1.004), 2)
        _today_h = bj_now().strftime("%Y-%m-%d")
        ceil_h, _ = calc_ths_limit_buy_order(q, buy_hi_px=_h_band_hi, cur_px=open_px, open_px=open_px, today_str=_today_h)
        rec_item = {
            "code": code,
            "name": str(it["name"]),
            "open_px": open_px,
            "open_pct": open_pct,
            "metric": f"猎手·{recipe[:8]}",
            "ceil_px": ceil_h,
            "pos_tip": "建议33%仓",
            "stop_px": round(open_px * (1.0 + calc_v523_exit_pcts_0926(it.get("atr_pct"))[1] / 100.0), 2),
            "split_px": round(open_px * 1.04, 2),
            "is_ambush": False,
        }
        hits.append((pf_score + (0.12 if nv["pos_hit"] else 0.0), norm_industry_key_0926(ind_str), rec_item))

    hits.sort(key=lambda x: x[0], reverse=True)
    deduped_lines: list[str] = []
    seen_ind_h: set[str] = set()
    for _, ik_h, ln_h in hits:
        if ik_h and ik_h in seen_ind_h:
            continue
        if ik_h:
            seen_ind_h.add(ik_h)
        deduped_lines.append(ln_h)
        if len(deduped_lines) >= 8:
            break
    return deduped_lines



def scan_auction_dual_core_0926(
    lhb_mines: dict | None = None,
    telegraphs: list[dict] | None = None,
    state_path: Path | None = None,
    is_m1_retreat: bool = False,
    data_obj: dict | None = None,
) -> tuple[list[str], list[str], int, bool]:
    """
    09:25 竞价双核实时扫描（阶段二 SSOT：100% 留存不删票 + 三项实证灰显置底 + 多票共振日点亮）
    - 灰显规则：M1+弱势退潮日 / g60>35% / 昨炸板未封（命中任意一条推入底部灰显区并标注理由）
    - 多票共振日：无风险高亮区 >= 4 只点亮 🔥 多票共振日（OOS胜率80.5%）
    - 微观盘口：仅展示 09:25 五档委比与竞价额供参考，不入评分权重
    返回：(高亮实战行列表, 灰显避险行列表, 高亮洁净数, 是否多票共振日)
    """
    dc = (data_obj.get("auction_dual_core") if isinstance(data_obj, dict) else None) or {}
    items = dc.get("items") if isinstance(dc, dict) else None
    if not items:
        st_path = state_path or Path("docs/shadow_arena_state.json")
        state = load_json_safe(st_path, {})
        dc = state.get("auction_dual_core") if isinstance(state, dict) else None
        items = dc.get("items") if isinstance(dc, dict) else None
    if not items or not isinstance(items, list):
        return [], [], 0, False

    codes = [str(it.get("code") or "").strip().zfill(6) for it in items if str(it.get("code") or "").strip()]
    if not codes:
        return [], [], 0, False
    q_map = fetch_tx_quotes(codes)
    lhb_map = lhb_mines if isinstance(lhb_mines, dict) else {}
    teles = telegraphs if isinstance(telegraphs, list) else []

    matched_entries = []
    for it in items:
        code = str(it.get("code") or "").strip().zfill(6)
        q = q_map.get(code)
        if not q:
            continue
        pc = _sf(q.get("prev_close"), _sf(it.get("prev_close"), 0.0))
        op_px = _sf(q.get("open") or q.get("price"), 0.0)
        if pc <= 0 or op_px <= 0:
            continue
        open_pct = (op_px - pc) / pc * 100.0

        t_keys = [str(x) for x in (it.get("tier_keys") or [])]
        raw_badges = [str(x) for x in (it.get("badges") or [])]
        has_above = ("ABOVE_CHAMP" in t_keys) or ("ABOVE_ALLROUND" in t_keys)
        has_under = ("UNDER_CHAMP" in t_keys) or ("UNDER_RUNNER" in t_keys)

        in_above = has_above and (1.5 <= open_pct <= 5.5)
        in_under = has_under and (-7.0 <= open_pct <= -3.0)
        if not (in_above or in_under):
            continue
        matched_entries.append((it, code, q, pc, op_px, open_pct, raw_badges, in_above))

    # V52.2 G6 严格零前视 09:25 同池命中家数：<=3只即孤立日全池亮灰
    day_dc_cnt = len(matched_entries)
    clean_rows = []
    gray_rows = []
    for it, code, q, pc, op_px, open_pct, raw_badges, in_above in matched_entries:
        if in_above:
            active_badges = [b for b in raw_badges if ("水上" in b)] or raw_badges
            side_tag = "🔥水上双核"
            band_txt = "+1.5%~+5.5%"
        else:
            active_badges = [b for b in raw_badges if ("水下" in b)] or raw_badges
            side_tag = "🌊水下双核"
            band_txt = "-7.0%~-3.0%"

        name = str(it.get("name") or q.get("name") or code)
        ind = str(it.get("industry") or "")
        sig_txt = str(it.get("signals_hit") or "")
        sell_txt = str(it.get("sell_rule") or "")
        bench_txt = str(it.get("bench_txt") or "")
        score = _sf(it.get("score"), 0.0)
        g60_v = _sf(it.get("g60"), 0.0)
        yest_bomb = bool(it.get("yest_bomb", False))
        if not yest_bomb:
            yh_pct = _sf(it.get("yest_high_pct"), 0.0)
            yc_pct = _sf(it.get("pct"), 0.0)
            if yh_pct >= 9.85 and yc_pct < 9.85:
                yest_bomb = True

        # V52.2 G6 六项实证灰显判定（100% 留存，仅推入底部灰显避险区）
        gray_reasons = [("[灰·信号日炸板]" if g == "[灰·昨炸板套牢]" else g) for g in list(it.get("gray_reasons") or [])]
        if is_m1_retreat and "[灰·弱市退潮]" not in gray_reasons:
            gray_reasons.insert(0, "[灰·弱市退潮]")
        if g60_v > 35.0 and "[灰·高位g60>35%]" not in gray_reasons:
            gray_reasons.append("[灰·高位g60>35%]")
        if yest_bomb and "[灰·信号日炸板]" not in gray_reasons:
            gray_reasons.append("[灰·信号日炸板]")
        _dc_mv_v = _sf(it.get("dyn_mv_yi") or it.get("float_mv") or q.get("float_mv"), 0.0)
        if _dc_mv_v > 80.0 and "[灰·重盘>80亿]" not in gray_reasons:
            gray_reasons.append("[灰·重盘>80亿]")
        _is_rwall = bool(it.get("is_resonance_wall", False)) or (
            str(it.get("res1_type") or "").strip() in ("MULTI", "多源共振强墙")
            and 0.0 < _sf(it.get("dist_res_atr"), 99.0) < 1.0
        )
        if _is_rwall and "[灰·共振强墙<1ATR]" not in gray_reasons:
            gray_reasons.append("[灰·共振强墙<1ATR]")
        if day_dc_cnt <= 3 and "[灰·孤立日<=3只]" not in gray_reasons:
            gray_reasons.append("[灰·孤立日<=3只]")
        if bool(it.get("d_break_is_iron")) and not any("贴身巨套" in str(g) for g in gray_reasons):
            gray_reasons.append(f"[灰·贴身巨套ov05={_sf(it.get('ov05_v2'), 0):.1f}%]")
        is_gray = len(gray_reasons) > 0

        ob_diag, ob_red = diagnose_auction_orderbook(q, 0.0)
        ob5_ladder = format_ob5_buy_ladder_0926(q, 0.0)
        b5 = _sf(q.get("bid5_vol"), 0.0)
        a5 = _sf(q.get("ask5_vol"), 0.0)
        tot5 = b5 + a5
        weibi_str = f"委比 `{(b5 - a5) / tot5 * 100.0:+.1f}%`" if tot5 > 0 else "委比待刷新"
        auc_amt_w = _sf(q.get("amt_wan"), 0.0)
        auc_amt_str = f"竞价额 `{auc_amt_w:.0f}万`" if auc_amt_w > 0 else "竞价额待刷"

        mine_tags = []
        lhb_info = lhb_map.get(code)
        lhb_hit = False
        if lhb_info:
            lhb_hit = True
            mine_tags.append(f"💣龙虎榜净卖({lhb_info if isinstance(lhb_info, str) else '预警'})")
        news_eval = eval_news_for_stock_0926(code, name, ind, teles) if teles else {}
        news_red = bool(news_eval.get("hard_neg"))
        if news_red:
            mine_tags.append(f"📰负面快讯({str(news_eval.get('neg_title') or news_eval.get('neg_badge') or '核查')[:24]})")

        is_warn = bool(ob_red or lhb_hit or news_red)
        badge_str = " / ".join(active_badges)
        warn_suffix = (" ｜ " + " ".join(mine_tags)) if mine_tags else ""
        today_ymd = bj_now().strftime("%Y-%m-%d")
        if is_gray:
            short_reasons = []
            for gr in gray_reasons:
                s_gr = str(gr).replace("[灰·", "").replace("]", "").strip()
                if "弱市" in s_gr or "退潮" in s_gr:
                    short_reasons.append("大盘退潮")
                elif "高位" in s_gr:
                    short_reasons.append("高位g60>35%")
                elif "炸板" in s_gr:
                    short_reasons.append("信号日炸板")
                elif "重盘" in s_gr:
                    short_reasons.append("重盘>80亿")
                elif "强墙" in s_gr:
                    short_reasons.append("共振强墙<1ATR")
                elif "孤立日" in s_gr:
                    short_reasons.append("孤立日<=3只")
                else:
                    short_reasons.append(s_gr)
            reason_txt = ("仅" + short_reasons[0]) if len(short_reasons) == 1 else "+".join(short_reasons)
            row_md = f"- {name} `{code}` ｜ 开 {op_px:.2f} ({open_pct:+.2f}%) ｜ 原因：{reason_txt}"
            # 灰显严格按：风险原因条数升序 -> 原评分降序（与软件灰显区100%同序）
            gray_rows.append((len(gray_reasons), -score, row_md))
        else:
            dc_hi_px = round(pc * (1.055 if in_above else 0.97), 2)
            ceil_px, _ = calc_ths_limit_buy_order(
                q, buy_hi_px=dc_hi_px, cur_px=op_px, open_px=op_px, today_str=today_ymd
            )
            _nk_dc, _cs_dc, _sh_dc = calc_v523_exit_pcts_0926(it.get("atr_pct"))
            stop_px = round(op_px * (1.0 + _cs_dc / 100.0), 2)
            split_px = round(op_px * (1.0 + _sh_dc / 100.0), 2)
            pos_tip = "轻仓" if is_warn else "建议33%仓"
            core_metric = f"双核{score:.0f}分·{'水上' if in_above else '水下'}"
            clean_rows.append((
                -score,
                {
                    "code": code,
                    "name": name,
                    "open_px": op_px,
                    "open_pct": open_pct,
                    "metric": core_metric,
                    "ceil_px": ceil_px,
                    "pos_tip": pos_tip,
                    "stop_px": stop_px,
                    "split_px": split_px,
                    "is_ambush": False,
                },
            ))

    # 严格按软件同源序：高亮按原评分降序；灰显按风险条数升序 -> 原评分降序（最多取前3）
    clean_rows.sort(key=lambda x: x[0])
    gray_rows.sort(key=lambda x: (x[0], x[1]))
    clean_cnt = len(clean_rows)
    is_multi_res = bool(clean_cnt >= 4)
    return [x[1] for x in clean_rows[:16]], [x[2] for x in gray_rows[:3]], clean_cnt, is_multi_res


def _collect_eligible_final_pick_cands(
    t1_list: list[dict],
    t2_list: list[dict],
    v525_code_map: dict[str, dict],
    max_cands: int = 5,
) -> list[dict]:
    """V56.2: 仅收集真正落带、非灰显、非埋伏、非防守观望、非硬雷拦截的 Top 3~5 候选票"""
    out: list[dict] = []
    seen: set[str] = set()
    for tier_lbl, arr in (("T1首选", t1_list), ("T2主力", t2_list)):
        for it in arr or []:
            if not isinstance(it, dict):
                continue
            if it.get("is_ambush"):
                continue
            c = str(it.get("code") or "").strip().zfill(6)
            if not c or len(c) != 6 or c in seen:
                continue
            v5 = v525_code_map.get(c)
            if v5 and (not v5.get("v525_is_s") or v5.get("v525_is_gray")):
                continue
            seen.add(c)
            rec = dict(it)
            rec["code"] = c
            rec["tier_lbl"] = tier_lbl
            out.append(rec)
            if len(out) >= max_cands:
                return out
    return out


def _enrich_final_pick_candidates(
    cands: list[dict],
    data_obj: dict | None,
    base_quotes: dict[str, dict] | None,
    intel_map: dict[str, dict] | None,
    telegraphs: list[dict] | None,
    sec_zt_map: dict[str, int] | None = None,
) -> list[dict]:
    """为 Top 3~5 候选票统一补齐实时五档委比、卖一二压单墙、筹码 Db/ov05 与新闻摘要"""
    if not cands:
        return []
    q_map = dict(base_quotes or {})
    need_q = [str(x.get("code") or "").strip().zfill(6) for x in cands if str(x.get("code") or "").strip().zfill(6) not in q_map]
    if need_q:
        try:
            q_map.update(fetch_tx_quotes(need_q))
        except Exception:
            pass

    state_meta: dict[str, dict] = {}
    if isinstance(data_obj, dict):
        for pool_arr in (
            data_obj.get("rows") or [],
            (data_obj.get("auction_dual_core") or {}).get("items") or [],
            
            data_obj.get("kw_resonance_pool") or [],
            data_obj.get("anti_nuke_longleg_pool") or [],
            data_obj.get("xushi_tail_pool") or [],
        ):
            for it in pool_arr or []:
                if not isinstance(it, dict):
                    continue
                c6 = str(it.get("code") or "").strip().zfill(6)
                if not c6:
                    continue
                cur = state_meta.setdefault(c6, {})
                for k_src, k_dst in (
                    ("d_break", "d_break"),
                    ("ov05", "ov05"),
                    ("ov05_pct", "ov05"),
                    ("ov05_v2", "ov05"),
                    ("gain60", "g60"),
                    ("g60", "g60"),
                    ("dyn_mv_yi", "float_mv"),
                    ("float_mv", "float_mv"),
                    ("real_industry", "ind"),
                    ("ind", "ind"),
                    ("industry", "ind"),
                    ("hy_name", "ind"),
                    ("sector_zt_cnt", "sector_zt_cnt"),
                    ("raw_amt_wan", "prev_amt_wan"),
                    ("amt_wan", "prev_amt_wan"),
                ):
                    v = it.get(k_src)
                    if v not in (None, "", 0, 0.0) and k_dst not in cur:
                        cur[k_dst] = v
                da = it.get("deep_audit") if isinstance(it.get("deep_audit"), dict) else {}
                if da.get("ov_0_5_pct") not in (None, "") and "ov05" not in cur:
                    cur["ov05"] = da.get("ov_0_5_pct")

    anchor_obj = load_json_safe(Path("docs/daily_anchor_lite.json"), {})
    anc_map = anchor_obj.get("map") if isinstance(anchor_obj, dict) else {}
    anc_fields = anchor_obj.get("fields") if isinstance(anchor_obj, dict) else []
    fidx = {k: i for i, k in enumerate(anc_fields)} if isinstance(anc_fields, list) else {}

    def _anc_val(arr, key, default=None):
        idx = fidx.get(key)
        if not isinstance(arr, list) or idx is None or idx >= len(arr):
            return default
        return arr[idx]

    imap = intel_map if isinstance(intel_map, dict) else {}
    szt_map = sec_zt_map if isinstance(sec_zt_map, dict) else {}
    teles = telegraphs if isinstance(telegraphs, list) else []
    rf_disk = load_json_safe(Path("docs/risk_facts.json"), {})
    if not isinstance(rf_disk, dict):
        rf_disk = {}

    enriched: list[dict] = []
    for raw in cands:
        c = str(raw.get("code") or "").strip().zfill(6)
        q = q_map.get(c) or {}
        sm = state_meta.get(c) or {}
        anc = anc_map.get(c) if isinstance(anc_map, dict) else None
        nm = str(raw.get("name") or q.get("name") or c).strip()
        ind = str(raw.get("ind") or raw.get("industry") or sm.get("ind") or _anc_val(anc, "ind", "") or "").strip()

        b5 = _sf(q.get("bid5_vol"), 0.0)
        a5 = _sf(q.get("ask5_vol"), 0.0)
        weibi_pct = round((b5 - a5) / (b5 + a5) * 100.0, 1) if (b5 + a5) > 0 else None
        bid12 = int(_sf(q.get("bid1_vol"), 0.0) + _sf(q.get("bid2_vol"), 0.0))
        ask12 = int(_sf(q.get("ask1_vol"), 0.0) + _sf(q.get("ask2_vol"), 0.0))
        wall_ratio = round(ask12 / max(bid12, 1), 2) if (ask12 > 0 or bid12 > 0) else 0.0
        prev_amt_wan = _sf(sm.get("prev_amt_wan"), _sf(_anc_val(anc, "amt20", 0.0), 0.0))
        ob_diag, ob_red = diagnose_auction_orderbook(q if q else None, prev_amt_wan)
        if ask12 >= 2000 and wall_ratio >= 3.0:
            wall_tag = f"卖1~2巨墙({ask12}手/{wall_ratio:.1f}倍)"
        elif ask12 >= 1000 and wall_ratio >= 2.0:
            wall_tag = f"卖盘偏重({ask12}手/{wall_ratio:.1f}倍)"
        elif bid12 > 0 or ask12 > 0:
            wall_tag = f"无压墙(买1~2:{bid12}手/卖1~2:{ask12}手)"
        else:
            wall_tag = "盘口待撮合"

        d_break = _sf(raw.get("d_break"), _sf(sm.get("d_break"), _sf(_anc_val(anc, "d_brk", 0.0), 0.0)))
        ov05 = _sf(raw.get("ov05"), _sf(sm.get("ov05"), _sf(_anc_val(anc, "ov05", 0.0), 0.0)))
        g60 = _sf(raw.get("g60"), _sf(sm.get("g60"), _sf(_anc_val(anc, "g60", 0.0), 0.0)))
        float_mv = _sf(raw.get("float_mv"), _sf(sm.get("float_mv"), _sf(_anc_val(anc, "mv", 0.0), 0.0)))
        sec_zt = int(_sf(sm.get("sector_zt_cnt"), szt_map.get(ind, 0)))

        gi = imap.get(c) if isinstance(imap.get(c), dict) else {}
        rf_c = rf_disk.get(c) if isinstance(rf_disk.get(c), dict) else {}
        nv = eval_news_for_stock_0926(c, nm, ind, teles) if teles else {}
        news_verdict = str(gi.get("verdict") or "NEUTRAL")
        data_warning = str(gi.get("data_warning") or sm.get("ann_data_warning") or raw.get("ann_data_warning") or "").strip()
        ex_div_warn = str(rf_c.get("ex_div_warn") or sm.get("ex_div_warn") or raw.get("ex_div_warn") or "").strip()
        unlock_30d = str(rf_c.get("unlock_30d") or sm.get("unlock_30d_info") or raw.get("unlock_30d_info") or "").strip()
        risk_ann_15d = str(rf_c.get("risk_ann_15d") or rf_c.get("earnings_loss_15d") or sm.get("risk_ann_hit") or "").strip()
        cb_risk = str(rf_c.get("cb_risk") or sm.get("cb_risk_info") or "").strip()
        matched_themes = list(gi.get("matched_themes") or sm.get("matched_themes") or raw.get("matched_themes") or [])[:3]

        local_risk_facts = {}
        if unlock_30d:
            local_risk_facts["unlock_30d"] = unlock_30d
        if risk_ann_15d:
            local_risk_facts["risk_ann_15d"] = risk_ann_15d
        if cb_risk:
            local_risk_facts["cb_risk"] = cb_risk
        if ex_div_warn:
            local_risk_facts["ex_div_warn"] = ex_div_warn

        news_badge = str(gi.get("badge") or (nv.get("pos_badge") if nv.get("pos_hit") else "⚪无重大雷"))
        if data_warning == "ANN_BOTH_FAILED":
            news_badge = "⚠️公告未核验(请手查)"
        elif ex_div_warn and "除权待核" not in news_badge:
            news_badge = f"{news_badge}·⚠️除权待核"
        news_summary = str(gi.get("summary") or (nv.get("pos_title") if nv.get("pos_hit") else ("公告双源异常未核验，严禁当无雷处理" if data_warning == "ANN_BOTH_FAILED" else "近端公告与电报未见硬雷"))).strip()
        theme_core = str(gi.get("theme_core") or ("真主线" if (sec_zt >= 4 or bool(matched_themes)) else ("分支" if sec_zt >= 2 else "常规")))
        catalyst_stage = str(gi.get("catalyst_stage") or "无")

        rec = dict(raw)
        rec.update(
            {
                "code": c,
                "name": nm,
                "ind": ind,
                "sector_zt_cnt": sec_zt,
                "weibi_pct": weibi_pct,
                "bid12_vol": bid12,
                "ask12_vol": ask12,
                "wall_ratio": wall_ratio,
                "wall_tag": wall_tag,
                "ob_diag": ob_diag,
                "ob_red": bool(ob_red),
                "auc_amt_wan": round(_sf(q.get("amt_wan"), 0.0), 1),
                "d_break": round(d_break, 2),
                "ov05": round(ov05, 1),
                "g60": round(g60, 1),
                "float_mv": round(float_mv, 1),
                "news_verdict": news_verdict,
                "news_badge": news_badge,
                "news_summary": news_summary[:72],
                "theme_core": theme_core,
                "catalyst_stage": catalyst_stage,
                "news_risks": list(gi.get("risks") or [])[:2],
                "news_catalysts": list(gi.get("catalysts") or [])[:2],
                "matched_themes": matched_themes,
                "data_warning": data_warning,
                "ex_div_warn": ex_div_warn,
                "risk_facts": local_risk_facts,
            }
        )
        enriched.append(rec)
    return enriched


def _fallback_rank_0925_picks(cands: list[dict], max_slots: int = 3) -> dict:
    """无 API Key 或接口超时时的确定性极速兜底掐尖排序（零阻塞 09:25 秒报）"""
    tier_bonus = {"T1首选": 18.0, "T2主力": 10.0, "T3浅水金矿": 4.0}
    scored: list[tuple[float, int, dict]] = []
    for idx, it in enumerate(cands):
        sc = tier_bonus.get(str(it.get("tier_lbl") or ""), 6.0)
        wb = it.get("weibi_pct")
        if wb is not None:
            sc += max(-15.0, min(20.0, float(wb) * 0.25))
        if it.get("ob_red") or (int(it.get("ask12_vol") or 0) >= 2000 and float(it.get("wall_ratio") or 0.0) >= 3.0):
            sc -= 25.0
        elif int(it.get("ask12_vol") or 0) >= 1000 and float(it.get("wall_ratio") or 0.0) >= 2.0:
            sc -= 8.0
        else:
            sc += 6.0
        db = float(it.get("d_break") or 0.0)
        if 0.0 < db <= 0.6:
            sc += 14.0
        elif 0.6 < db <= 1.0:
            sc += 8.0
        elif db > 1.4:
            sc -= 6.0
        nv = str(it.get("news_verdict") or "NEUTRAL")
        if nv == "GOLD_CATALYST":
            sc += 14.0
        elif nv == "YELLOW_CAUTION":
            sc -= 12.0
        tc = str(it.get("theme_core") or "")
        if tc == "真主线":
            sc += 8.0
        elif tc == "分支":
            sc += 3.0
        scored.append((sc, -idx, it))

    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    # 轻度同板块分散：优先不同行业，不删票
    chosen: list[dict] = []
    used_inds: set[str] = set()
    deferred: list[dict] = []
    for _, _, it in scored:
        ik = norm_industry_key_0926(it.get("ind") or "")
        if ik and ik in used_inds and len(scored) > max_slots:
            deferred.append(it)
            continue
        if ik:
            used_inds.add(ik)
        chosen.append(it)
        if len(chosen) >= max_slots:
            break
    for it in deferred:
        if len(chosen) >= max_slots:
            break
        chosen.append(it)

    picks = []
    for slot_i, it in enumerate(chosen, 1):
        wb = it.get("weibi_pct")
        wb_s = f"委比{wb:+.0f}%" if wb is not None else "盘口平稳"
        wall_s = "警惕压墙" if (it.get("ob_red") or (int(it.get("ask12_vol") or 0) >= 2000 and float(it.get("wall_ratio") or 0.0) >= 3.0)) else "无巨压墙"
        db = float(it.get("d_break") or 0.0)
        db_s = f"Db{db:.2f}天" if db > 0 else "筹码达标"
        nb = str(it.get("news_badge") or "无硬雷")
        picks.append(
            {
                "slot": slot_i,
                "code": it["code"],
                "name": it["name"],
                "reason": f"{it.get('tier_lbl', '')}·{wb_s}且{wall_s}，{db_s}轻阻力，资讯{nb}"[:42],
            }
        )
    return {
        "picks": picks,
        "source": "local_fallback",
        "model": "local_rule",
        "elapsed_s": 0.0,
        "overall_tip": "按1/2/3仓顺序挂限价单，避开开盘砸破下沿标的",
    }


def run_gemini_0925_final_pick(
    cands: list[dict],
    market_context: dict | None = None,
    market_one_line: str = "",
    max_slots: int = 3,
    timeout_sec: float = 12.0,
) -> dict:
    """
    V56.2 Gemini 09:25 竞价终审掐尖模块：
    仅对真正落带且非灰显的 Top 3~5 候选票，结合竞价委比、压单墙、筹码 Db 与新闻摘要做 1 次极速排序，
    输出推荐 1/2/3 仓与一句话理由；任何异常/超时自动秒退本地规则排序，绝不阻塞 09:25 微信秒报。
    """
    if not cands:
        return {"picks": [], "source": "skip", "model": "", "elapsed_s": 0.0, "overall_tip": ""}

    top_cands = cands[:5]
    want_n = min(max(1, int(max_slots)), len(top_cands))
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return _fallback_rank_0925_picks(top_cands, max_slots=want_n)

    t0 = time.time()
    cand_map = {str(x["code"]).zfill(6): x for x in top_cands}
    compact_cands = []
    for idx, it in enumerate(top_cands, 1):
        compact_cands.append(
            {
                "orig_rank": idx,
                "code": it["code"],
                "name": it["name"],
                "tier": it.get("tier_lbl", ""),
                "industry": it.get("ind", ""),
                "sector_zt_cnt": int(it.get("sector_zt_cnt") or 0),
                "open_pct": round(float(it.get("open_pct") or 0.0), 2),
                "ceil_px": round(float(it.get("ceil_px") or 0.0), 2),
                "metric": str(it.get("metric") or ""),
                "weibi_pct": it.get("weibi_pct"),
                "bid12_vol": int(it.get("bid12_vol") or 0),
                "ask12_vol": int(it.get("ask12_vol") or 0),
                "wall_ratio": float(it.get("wall_ratio") or 0.0),
                "ob_diag": str(it.get("ob_diag") or ""),
                "ob_red": bool(it.get("ob_red", False)),
                "d_break": float(it.get("d_break") or 0.0),
                "ov05": float(it.get("ov05") or 0.0),
                "g60": float(it.get("g60") or 0.0),
                "float_mv": float(it.get("float_mv") or 0.0),
                "news_verdict": str(it.get("news_verdict") or "NEUTRAL"),
                "news_badge": str(it.get("news_badge") or ""),
                "theme_core": str(it.get("theme_core") or ""),
                "catalyst_stage": str(it.get("catalyst_stage") or "无"),
                "news_summary": str(it.get("news_summary") or ""),
                "news_risks": it.get("news_risks") or [],
                "news_catalysts": it.get("news_catalysts") or [],
                "matched_themes": list(it.get("matched_themes") or [])[:3],
                "data_warning": str(it.get("data_warning") or ""),
                "risk_facts": it.get("risk_facts") if isinstance(it.get("risk_facts"), dict) else {},
            }
        )

    mkt_brief = {
        "market_status": market_one_line,
        "up_ratio": (market_context or {}).get("up_ratio"),
        "zt_cnt": (market_context or {}).get("zt_cnt"),
        "dt_cnt": (market_context or {}).get("dt_cnt"),
        "hot_sectors": ((market_context or {}).get("hot_sectors") or [])[:6],
        "hot_themes": ((market_context or {}).get("hot_themes") or [])[:8],
    }

    schema = {
        "type": "object",
        "properties": {
            "picks": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "slot": {"type": "integer", "description": "推荐仓位序号 1/2/3"},
                        "code": {"type": "string", "description": "6位A股代码，必须严格来自输入候选"},
                        "reason": {"type": "string", "description": "一句话极简排序理由(18~36字)，点明委比/压单墙/筹码Db与新闻核心优势"},
                    },
                    "required": ["slot", "code", "reason"],
                },
            },
            "overall_tip": {"type": "string", "description": "一句09:25挂单执行总提醒(≤26字)"},
        },
        "required": ["picks", "overall_tip"],
    }

    system_inst = (
        "你是A股主板09:25集合竞价终审掐尖官，负责对已通过量化落带与非灰显门禁的Top 3~5候选票做1次极速实战排序。\n"
        "排序核心四维标准：\n"
        "1. 竞价委比(weibi_pct)：正委比越高、买盘越扎实越优；负委比或盘口红警(ob_red=true)降权。\n"
        "2. 压单墙(ask12_vol/wall_ratio)：无巨额压单优先；卖1~2≥2000手且wall_ratio≥3倍属于重压墙，显著降权。\n"
        "3. 筹码阻力(d_break/ov05)：Db越小(如≤0.6天)、浅套ov05越轻，拉升阻力越小越优先。\n"
        "4. 跨行业主线与排雷底线：结合 market.hot_themes 与个股 matched_themes 识别跨行业真主线，GOLD_CATALYST硬催化或真主线优先；若候选触发 data_warning=ANN_BOTH_FAILED（公告双源未核验）或 risk_facts 含30日解禁/除权偏差/巨潮硬雷，显著降权并在理由中显式提醒手查，严禁当无雷推荐；质量接近时分散不同行业防团灭。\n"
        "铁律：只能从输入候选的code中选出前" + str(want_n) + "只排为1/2/3仓，严禁编造代码或未提供的消息，用大白话极简输出JSON。"
    )
    user_prompt = (
        f"当前时间：{bj_now().strftime('%Y-%m-%d %H:%M:%S CST')}。\n"
        f"请从以下 {len(compact_cands)} 只真正落带且非灰显的候选票中，掐尖排序出推荐 1~{want_n} 仓，并为每只给出1句核心理由(18~36字)。\n"
        + json.dumps({"market": mkt_brief, "candidates": compact_cands}, ensure_ascii=False)
    )

    models_try = ("gemini-3.5-flash-lite", "gemini-helium", "gemini-3.1-flash-lite")
    endpoint = "https://generativelanguage.googleapis.com/v1/interactions"

    for m_name in models_try:
        body = {
            "model": m_name,
            "system_instruction": system_inst,
            "input": user_prompt,
            "store": False,
            "generation_config": {"thinking_level": "minimal"},
            "response_format": {
                "type": "text",
                "mime_type": "application/json",
                "schema": schema,
            },
        }
        req = urllib.request.Request(
            endpoint,
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                resp_obj = json.loads(resp.read().decode("utf-8", errors="replace"))
            texts: list[str] = []
            for st in resp_obj.get("steps") or []:
                if isinstance(st, dict) and st.get("type") == "model_output":
                    for part in st.get("content") or []:
                        if isinstance(part, dict) and part.get("type") == "text" and part.get("text"):
                            texts.append(str(part["text"]))
            raw_txt = "\n".join(texts).strip() or str(resp_obj.get("output_text") or "").strip()
            cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_txt, flags=re.S)
            parsed = None
            try:
                parsed = json.loads(cleaned)
            except Exception:
                jm = re.search(r"\{[\s\S]*\}", cleaned)
                if jm:
                    parsed = json.loads(jm.group(0))
            if not isinstance(parsed, dict) or not isinstance(parsed.get("picks"), list):
                continue

            valid_picks: list[dict] = []
            seen_c: set[str] = set()
            for item in parsed.get("picks") or []:
                if not isinstance(item, dict):
                    continue
                c6 = re.sub(r"\D", "", str(item.get("code") or ""))[-6:]
                if c6 in cand_map and c6 not in seen_c:
                    seen_c.add(c6)
                    valid_picks.append(
                        {
                            "slot": len(valid_picks) + 1,
                            "code": c6,
                            "name": cand_map[c6]["name"],
                            "reason": str(item.get("reason") or "综合竞价委比、筹码与资讯占优").strip()[:48],
                        }
                    )
                if len(valid_picks) >= want_n:
                    break

            if valid_picks:
                elapsed = round(time.time() - t0, 1)
                print(
                    f"[auction_brief][V56.2 Gemini终审掐尖] 完成({len(top_cands)}选{len(valid_picks)} · model={m_name} · {elapsed:.1f}s)",
                    flush=True,
                )
                return {
                    "picks": valid_picks,
                    "source": "gemini_api",
                    "model": m_name,
                    "elapsed_s": elapsed,
                    "overall_tip": str(parsed.get("overall_tip") or "").strip()[:36],
                }
        except urllib.error.HTTPError as he:
            print(f"[auction_brief][warn] V56.2 终审掐尖 HTTP_{he.code}({m_name})", flush=True)
            if he.code in (401, 403):
                break
        except Exception as exc:
            print(f"[auction_brief][warn] V56.2 终审掐尖异常({m_name}): {str(exc)[:80]}", flush=True)

    return _fallback_rank_0925_picks(top_cands, max_slots=want_n)


def format_gemini_0925_final_pick_md(final_pick: dict, cands: list[dict]) -> str:
    """将 Gemini 09:25 竞价终审掐尖结果格式化为微信秒报置顶推荐 1/2/3 仓模块"""
    picks = (final_pick or {}).get("picks") or []
    if not picks:
        return ""
    cmap = {str(x.get("code") or "").zfill(6): x for x in cands}
    slot_icons = {1: "🥇 1仓首选", 2: "🥈 2仓次选", 3: "🥉 3仓备选"}
    src_lbl = (
        f"`{final_pick.get('model') or 'Gemini'}·{float(final_pick.get('elapsed_s') or 0.0):.1f}s`"
        if final_pick.get("source") == "gemini_api"
        else "`量化兜底排序`"
    )
    lines = [
        f"#### 🤖 Gemini 09:25 竞价终审掐尖（入围{len(cands)}只→推荐{len(picks)}仓 · {src_lbl}）"
    ]
    for p in picks:
        c = str(p.get("code") or "").zfill(6)
        it = cmap.get(c) or {}
        s_tag = slot_icons.get(int(p.get("slot") or 0), f"🎯 {p.get('slot')}仓")
        wb = it.get("weibi_pct")
        wb_s = f"委比{wb:+.0f}%" if wb is not None else "委比--"
        db = float(it.get("d_break") or 0.0)
        db_s = f"Db{db:.2f}天" if db > 0 else "Db--"
        wall_s = (
            f"压墙{float(it.get('wall_ratio') or 0.0):.1f}x"
            if (int(it.get("ask12_vol") or 0) >= 1000 and float(it.get("wall_ratio") or 0.0) >= 2.0)
            else "无压墙"
        )
        nb = str(it.get("news_badge") or "⚪无雷")
        if str(it.get("data_warning") or "") == "ANN_BOTH_FAILED" and "公告未核验" not in nb:
            nb = f"{nb} ⚠️公告未核验(请手查)"
        if str(it.get("ex_div_warn") or "") and "除权待核" not in nb:
            nb = f"{nb} ⚠️除权待核"
        ceil_px = float(it.get("ceil_px") or it.get("open_px") or 0.0)
        lines.append(
            f"{p.get('slot')}. **{s_tag}：{p.get('name') or it.get('name') or c} (`{c}`)**"
            f" [{it.get('tier_lbl', '')}] ｜ 限价买 【{ceil_px:.2f}】 ｜ {wb_s}·{wall_s}·{db_s}·{nb}"
        )
        lines.append(f"   👉 理由：{p.get('reason', '')}")
    tip = str(final_pick.get("overall_tip") or "").strip()
    if tip:
        lines.append(f"> 💡 终审提示：{tip}")
    return "\n".join(lines)


def run_auction_brief() -> int:
    now_dt = bj_now()
    today_str = now_dt.strftime("%Y-%m-%d")
    now_str = now_dt.strftime("%Y-%m-%d %H:%M:%S CST")
    event_name = os.environ.get("GITHUB_EVENT_NAME", "workflow_dispatch")
    is_schedule = event_name == "schedule"

    panel = load_json_safe(Path("user_control_panel.json"), {})
    switches = panel.get("switches", {})
    now_hm_ab = now_dt.strftime("%H:%M")
    if is_schedule and not ("09:10" <= now_hm_ab <= "10:30"):
        print(f"[skip] 当前北京时间 {now_hm_ab} 超出 09:25 竞价秒报窗口(09:10~10:30)，拦截延迟触发。")
        return 0
    if is_schedule and switches.get("auction_brief_enabled", True) is False:
        print("[skip] Google 表格控盘台已关闭 09:26 竞价秒报开关，静默退出。")
        return 0

    data = load_json_safe(Path("docs/data.json"), {})
    rows = data.get("rows") or []
    if not rows:
        print("[info] docs/data.json 三线 rows 为空，继续扫描竞价双核/关键词共振/急跌反核与大长腿/独立猎手/在持股简报。", flush=True)

    blacklist = {str(x.get("code", "")).strip() for x in (panel.get("blacklist") or []) if x.get("code")}
    custom_watch = {str(x.get("code", "")).strip() for x in (panel.get("custom_watch") or []) if x.get("code")}
    overrides = panel.get("param_overrides") or {}
    max_open_gap = float(overrides.get("max_open_gap_pct", 0.5))

    telegraphs = fetch_realtime_telegraph_0926(max_items=80)
    lhb_mines = fetch_eastmoney_lhb_mines_0926()
    idx_quotes = fetch_tx_quotes(["sh000001", "sh000852"])
    sh_q = idx_quotes.get("sh000001") or {}
    if is_schedule and sh_q.get("date") and sh_q.get("date") != today_str:
        print(f"[skip] 今日 {today_str} 非A股交易日（上证最新行情日={sh_q.get('date')}），静默跳过。")
        return 0

    data_date = str(data.get("trade_date") or (data.get("market_clock") or {}).get("data_date") or "")
    time_phase = str(data.get("time_phase") or "").upper()
    if data_date == today_str and time_phase != "AFTER_HOURS" and (now_dt.hour, now_dt.minute) < (15, 0):
        target_cohort = "YESTERDAY_T1"
    else:
        target_cohort = "TODAY_T0"

    candidates = []
    for r in rows:
        code = str(r.get("code", "")).strip()
        if not code or code in blacklist:
            continue
        fl = r.get("four_lines") or {}
        primary = str(fl.get("primary") or "")
        if primary not in ("P1_ZT_LOW", "P2_GAP_K3", "P4_QUAD_K3") and code not in custom_watch:
            continue
        if fl.get("promoted_2b") or (primary == "P1_ZT_LOW" and int(fl.get("board_cnt") or r.get("board_cnt") or 0) >= 2):
            continue
        cohort = str(r.get("pool_cohort") or "")
        row_exec = str(r.get("exec_date") or "").strip()[:10]
        if row_exec:
            if row_exec != today_str and cohort != "T2_WASH_BACKUP" and code not in custom_watch:
                continue
        elif cohort not in (target_cohort, "T2_WASH_BACKUP") and code not in custom_watch:
            continue
        uv = r.get("unified_verdict") or {}
        if uv.get("is_blocked") and code not in custom_watch:
            continue
        lw_tier = str((r.get("lw_3layer") or {}).get("tier") or "")
        if lw_tier == "red":
            continue
        candidates.append(r)

    radar_cfg = load_json_safe(Path("radar_rules_v1.json"), {})
    v50_lock_cfg = ((radar_cfg.get("v500_vol_break_vwap_lock_6y_ssot") or {}).get("lock_rule")) or {}
    sr_cfg = (data.get("strategy_rules") if isinstance(data.get("strategy_rules"), dict) else None) or load_json_safe(Path("strategy_rules.json"), {})
    us43 = (sr_cfg.get("unified_scoring_v43") or {}) if isinstance(sr_cfg, dict) else {}
    v51_ssot = (sr_cfg.get("v51_unified_combat_ssot") or {}) if isinstance(sr_cfg, dict) else {}
    v31_ssot = (sr_cfg.get("v31_purification_ssot") or {}) if isinstance(sr_cfg, dict) else {}
    _low_g60_lim = _sf(v51_ssot.get("pos_tier_low_max_g60"), 15.0)
    _mid_g60_lim = _sf(v51_ssot.get("pos_tier_mid_max_g60"), 35.0)
    _p3_ban_g60 = _sf(v51_ssot.get("p3_high_pos_ban_g60"), 35.0)
    _p1_zt_min = int(_sf(v51_ssot.get("p1_warm_zt_min"), 45))
    _p1_dt_max = int(_sf(v51_ssot.get("p1_warm_dt_max"), 15))
    _p1_ho_min = _sf(v51_ssot.get("p1_high_open_min_pct"), 1.0)
    _p1_ho_max = _sf(v51_ssot.get("p1_high_open_max_pct"), 5.5)
    _p1_cf_mult = _sf(v51_ssot.get("p1_confirm_mult"), 1.015)
    _p1_cf_max_chg = _sf(v51_ssot.get("p1_confirm_max_chg_pct"), 6.2)
    _ho_outer_min = _sf(v51_ssot.get("high_open_outer_min"), 52.0)
    _ho_hsl_max = _sf(v51_ssot.get("high_open_hsl_max"), 10.0)
    _p2_tail_start = str(v51_ssot.get("p2_tail_start_hm") or "14:45")
    _plan_b_end = str(v51_ssot.get("plan_b_golden_end_hm") or "09:45")
    golden_ov05_max = _sf(overrides.get("golden_slot_ov05_max", v51_ssot.get("ov05_light_max", us43.get("golden_slot_ov05_max"))), 15.0)
    max_per_ind = max(1, int(_sf(overrides.get("golden_slot_max_per_industry", us43.get("golden_slot_max_per_industry")), 1)))

    candidates.sort(
        key=lambda x: (
            1 if _sf((x.get("deep_audit") or {}).get("ov_0_5_pct"), _sf(x.get("ov05_pct"), 99.0)) <= golden_ov05_max else 0,
            float((x.get("four_lines") or {}).get("r0_score") or 0),
        ),
        reverse=True,
    )
    candidates = [r for r in candidates if str((r.get("four_lines") or {}).get("primary") or "") != "P1_ZT_LOW"][:10]

    live_quotes = fetch_tx_quotes([str(r.get("code", "")) for r in candidates])
    e3_gate = resolve_e3_emotion_gate(data)
    g3 = data.get("g3_gate") or {}
    gate_level = str(g3.get("gate_level") or "GREEN").upper()

    sh_open_pct = 0.0
    if sh_q.get("prev_close", 0) > 0:
        sh_open_pct = (sh_q["open"] - sh_q["prev_close"]) / sh_q["prev_close"] * 100.0

    t1_p1p2_hits: list[dict] = []
    t2_main_hits: list[dict] = []
    green_hits = []
    p1_relay_hits = []
    pullback_demoted = []
    banned_list = []
    seen_green_inds: dict[str, int] = {}
    seen_relay_inds: dict[str, int] = {}

    # V51.2 P1 高开合法接力口市场前提（直读 v51_unified_combat_ssot）
    _relay_wds = set(int(w) for w in (v51_ssot.get("p1_relay_weekdays") or [1, 2, 3, 4]))
    is_mon_thu = ((now_dt.weekday() + 1) in _relay_wds)
    p1_relay_mkt_ok = bool(
        is_mon_thu
        and e3_gate.get("allow_buy", True)
        and int(e3_gate.get("zt_cnt", 0)) >= _p1_zt_min
        and int(e3_gate.get("dt_cnt", 0)) < _p1_dt_max
    )

    for r in candidates:
        code = str(r.get("code", ""))
        name = str(r.get("name", ""))
        fl = r.get("four_lines") or {}
        primary = str(fl.get("primary") or "")
        plan = fl.get("plan") or {}
        lo_pct, hi_pct, lock_hm = get_line_band_pct(primary, overrides)
        badge = line_display_name(primary)

        q = live_quotes.get(code)
        prev_c = _sf((q or {}).get("prev_close"), _sf(plan.get("ref_close"), _sf(r.get("price"), 0.0)))
        if prev_c <= 0:
            continue
        open_px = _sf((q or {}).get("open"), prev_c)
        open_pct = (open_px - prev_c) / prev_c * 100.0
        buy_lo = round(prev_c * (1.0 + lo_pct / 100.0), 2)
        buy_hi = round(prev_c * (1.0 + hi_pct / 100.0), 2)
        ref_buy = open_px if (lo_pct <= open_pct <= hi_pct) else buy_hi
        _nk_3l, _cs_3l, _sh_3l = calc_v523_exit_pcts_0926(r.get("atr_pct"), sr_cfg)
        stop_px = round(ref_buy * (1.0 + _cs_3l / 100.0), 2)
        nuke_px = round(ref_buy * (1.0 + _nk_3l / 100.0), 2)
        split_px = round(ref_buy * (1.0 + _sh_3l / 100.0), 2)
        full_tp_px = round(ref_buy * 1.07, 2)

        score = int(round(_sf((r.get("unified_verdict") or {}).get("score_100"), _sf(fl.get("r0_score"), 0.0))))
        ind = str(r.get("real_industry") or "").strip()
        ov05 = _sf((r.get("deep_audit") or {}).get("ov_0_5_pct"), _sf(r.get("ov05_pct"), 99.0))
        prev_amt_wan = _sf(r.get("raw_amt_wan"), _sf(r.get("amt_wan"), 0.0))

        ob_diag, ob_red = diagnose_auction_orderbook(q, prev_amt_wan)

        tags = []
        if ov05 <= 15.0 and score >= 52:
            tags.append(f"💎轻套优选(ov{ov05:.0f}%)")
        if is_weak_industry(ind):
            tags.append(f"⚠️弱势行业({ind}·慎/减半)")
        nv_3l = eval_news_for_stock_0926(code, name, ind, telegraphs)
        if nv_3l["hard_neg"] and (code not in custom_watch):
            banned_list.append(f"- 🚫 **{name} (`{code}`)** [{badge}]：命中{nv_3l['neg_badge']}（{nv_3l['neg_title']}），**自动排除不入选**")
            continue
        if nv_3l["hard_neg"] and (code in custom_watch):
            tags.append(f"{nv_3l['neg_badge']}")
        if nv_3l["pos_hit"]:
            tags.append(nv_3l["pos_badge"])
        lhb_m = lhb_mines.get(code)
        if lhb_m:
            tags.append(lhb_m["badge"])
        if r.get("is_loss"):
            tags.append("⚠️财报亏")
        g60_v = _sf(r.get("gain60"), _sf((r.get("deep_audit") or {}).get("gain60"), 0.0))
        _pos_bdg = "🟢低位" if g60_v < _low_g60_lim else ("🟡中位" if g60_v < _mid_g60_lim else "🔴高位")
        tags.append(f"{_pos_bdg}({g60_v:.0f}%)")
        if g60_v >= 45.0:
            tags.append(f"⚠️高位警戒(60日+{g60_v:.0f}%)")
        ma5_v = _sf(r.get("ma5"), 0.0)
        ma10_v = _sf(r.get("ma10"), 0.0)
        b5_v = ((prev_c / ma5_v - 1.0) * 100.0) if ma5_v > 0 else 0.0
        b10_v = ((prev_c / ma10_v - 1.0) * 100.0) if ma10_v > 0 else 0.0
        if b5_v >= 7.0 or b10_v >= 9.0:
            tags.append(f"⚠️高乖离(5日{b5_v:+.1f}%/10日{b10_v:+.1f}%)")
        tag_str = (" " + " ".join(tags)) if tags else ""

        ob5_ladder = format_ob5_buy_ladder_0926(q, target_px=ref_buy)
        ceil_3l, ths_order_3l = calc_ths_limit_buy_order(
            q, buy_hi_px=buy_hi, cur_px=open_px, open_px=open_px, waiting_pullback=(open_pct > hi_pct), today_str=today_str
        )
        is_dual_p1p2_3l = bool(r.get("is_p1p2_dual") and primary in ("P1_ZT_LOW", "P2_GAP_K3"))
        lights_n = int(_sf(r.get("lights"), 0))
        p2_micro_note = " ｜ 🟡P2微绿平开(-1.0%~+0.5%)控仓可选(6年大面仅7%)" if (primary == "P2_GAP_K3" and -1.0 <= open_pct <= 0.5) else ""
        p1_dip_note = " ｜ 🟡P1水下仅轻仓试错(6年水下OOS 49.4%，P1主战看温热高开+1.5%)" if primary == "P1_ZT_LOW" else ""
        item_line = (
            f"**{name} (`{code}`)** [{badge} · {score}分]{tag_str}{p2_micro_note}{p1_dip_note}\n"
            f"  - 竞价开盘：**{open_px:.2f}** ({open_pct:+.2f}%) ｜ 昨收 {prev_c:.2f} ｜ 纯竞价带 **{buy_lo:.2f}~{buy_hi:.2f}**\n"
            f"  - {ths_order_3l}\n"
            f"  - 挂单阶梯：{ob5_ladder}\n"
            f"  - 盘口体检：{ob_diag}\n"
            f"  - 纪律尺：挂限价买 **{ref_buy:.2f}** ｜ 次日卖半 **{split_px:.2f}**(+{_sh_3l:.1f}%) ｜ 机械全清 **{full_tp_px:.2f}**(+7%) ｜ 低开<-3%破开盘-0.5%提前砍 ｜ 尾盘ATR损 **{stop_px:.2f}**({_cs_3l:.1f}%) ｜ ATR核损 {nuke_px:.2f}({_nk_3l:.1f}%)"
        )

        # V51.2 P1 纯首板高开合法接力口判定（全参数直读 v51_unified_combat_ssot）
        p1_relay_eligible = bool(
            primary == "P1_ZT_LOW"
            and p1_relay_mkt_ok
            and g60_v < _low_g60_lim
            and ov05 <= golden_ov05_max
            and (not lhb_m)
            and (not ob_red)
            and (not nv_3l["hard_neg"])
            and (_p1_ho_min <= open_pct <= _p1_ho_max)
        )

        if p1_relay_eligible:
            ind_key_r = norm_industry_key_0926(ind)
            if ind_key_r and seen_relay_inds.get(ind_key_r, 0) >= max_per_ind:
                pullback_demoted.append(
                    f"- ⚠️ **{name} (`{code}`)** [{badge} · {score}分]：⚠️同行业防撞顺延（【{ind_key_r}】已有更高分高开接力仓，每日同板块最多占{max_per_ind}仓防团灭）"
                )
                continue
            if ind_key_r:
                seen_relay_inds[ind_key_r] = seen_relay_inds.get(ind_key_r, 0) + 1
            confirm_px = round(open_px * _p1_cf_mult, 2)
            max_chase_px = round(prev_c * (1.0 + _p1_cf_max_chg / 100.0), 2)
            _cf_pct_s = f"+{(_p1_cf_mult - 1.0) * 100:.1f}%"
            ob5_relay = format_ob5_buy_ladder_0926(q, target_px=confirm_px)
            p1_rec = {
                "code": code,
                "name": name,
                "open_px": open_px,
                "open_pct": open_pct,
                "metric": f"P1高开接力·综合{score}分",
                "ceil_px": confirm_px,
                "pos_tip": "09:35确认33%仓",
                "stop_px": round(confirm_px * (1.0 + _cs_3l / 100.0), 2),
                "split_px": round(confirm_px * (1.0 + _sh_3l / 100.0), 2),
                "is_ambush": False,
            }
            p1_relay_hits.append(p1_rec)
            (t1_p1p2_hits if is_dual_p1p2_3l else t2_main_hits).append(p1_rec)
        elif primary == "P1_ZT_LOW" and g60_v >= _mid_g60_lim and (code not in custom_watch):
            banned_list.append(
                f"- 🚫 **{name} (`{code}`)** [{badge}]：近60日涨幅 **{g60_v:.1f}%** ≥{_mid_g60_lim:.0f}%，**6年高位首板大面率32.2%/PF仅0.76，按新条件直接弃买**"
            )
        elif primary == "P4_QUAD_K3" and g60_v >= _p3_ban_g60 and (code not in custom_watch):
            banned_list.append(
                f"- 🚫 **{name} (`{code}`)** [{badge}]：P3高位(g60 **{g60_v:.1f}%** ≥{_p3_ban_g60:.0f}%)，**6年实测大面率28.0%/IS PF仅0.97，纪律弃买**"
            )
        elif primary == "P4_QUAD_K3" and lights_n >= 5 and (code not in custom_watch):
            banned_list.append(
                f"- ⚪ **{name} (`{code}`)** [{badge}]：亮 **{lights_n}灯** 过热（6年5~6灯OOS PF仅0.81/大面20.6%），**按新条件仅做3~4灯起势，满灯弃买**"
            )
        elif open_pct > max_open_gap:
            banned_list.append(
                f"- 🚫 **{name} (`{code}`)** [{badge}]：开盘 **{open_pct:+.2f}%** > +{max_open_gap:.1f}%，**🔴红开纪律放弃，严禁盘中跳水接刀(6年P3 PF仅0.38)**"
            )
        elif open_pct < lo_pct:
            p2_tail_tip = f" ｜ ⏳P2未进带可等 {_p2_tail_start} 尾盘缩量守MA10云端提醒(6年OOS胜69.6%/PF2.88/大面仅3.4%)" if primary == "P2_GAP_K3" else ""
            banned_list.append(f"- ⛔ **{name} (`{code}`)** [{badge}]：开盘 **{open_pct:+.2f}%** < {lo_pct:+.1f}% 下沿，**低开破带弃买**{p2_tail_tip}")
        elif lo_pct <= open_pct <= hi_pct:
            v50_locked, v50_reason = check_v50_vol_break_vwap_lock(q, now_dt, v50_lock_cfg)
            ind_key_g = norm_industry_key_0926(ind)
            if lhb_m:
                pullback_demoted.append(f"- ⚠️ **{name} (`{code}`)** [{badge}]：命中{lhb_m['badge']}，**已从直入带降级拦截防追高**")
            elif v50_locked:
                pullback_demoted.append(f"- 🚫 **{name} (`{code}`)** [{badge} · {score}分]：{v50_reason}")
            elif ov05 > golden_ov05_max and (code not in custom_watch):
                pullback_demoted.append(
                    f"- ⚠️ **{name} (`{code}`)** [{badge} · {score}分]：⚠️近套ov05={ov05:.1f}% > {golden_ov05_max:.0f}%黄金仓轻套硬门槛，已降级观察（防套牢盘压顶）"
                )
            elif ind_key_g and seen_green_inds.get(ind_key_g, 0) >= max_per_ind and (code not in custom_watch):
                pullback_demoted.append(
                    f"- ⚠️ **{name} (`{code}`)** [{badge} · {score}分]：⚠️同行业防撞顺延（【{ind_key_g}】已有更高分主战仓，每日同板块最多占{max_per_ind}仓防团灭）"
                )
            else:
                if ind_key_g:
                    seen_green_inds[ind_key_g] = seen_green_inds.get(ind_key_g, 0) + 1
                prefix = "- 🟠 [盘口红警慎接] " if ob_red else "- 🟢 "
                green_hits.append(prefix + item_line)
                line_short = "💎P1+P2双响" if is_dual_p1p2_3l else ("P2" if primary == "P2_GAP_K3" else ("P3" if primary == "P4_QUAD_K3" else "P1"))
                rec_3l = {
                    "code": code,
                    "name": name,
                    "open_px": open_px,
                    "open_pct": open_pct,
                    "metric": f"{line_short}·综合{score}分",
                    "ceil_px": ceil_3l,
                    "pos_tip": "轻仓慎接" if ob_red else "建议33%仓",
                    "stop_px": stop_px,
                    "split_px": split_px,
                    "is_ambush": False,
                }
                (t1_p1p2_hits if is_dual_p1p2_3l else t2_main_hits).append(rec_3l)
        else:
            if primary == "P2_GAP_K3" and -1.0 <= open_pct <= 0.5:
                if lhb_m:
                    pullback_demoted.append(f"- ⚠️ **{name} (`{code}`)** [{badge}]：命中{lhb_m['badge']}，已拦截")
                else:
                    pullback_demoted.append(
                        f"- 🟡 **[P2微绿平开控仓可选·6年大面仅7%]** {item_line}\n"
                        f"  - ⏳若早盘未进带，可静候 **14:45 尾盘缩量守MA10云端提醒**（6年SW3 OOS胜63.4%/PF1.96/大面仅3.0%）"
                    )
            else:
                p2_tail_tip = " ｜ ⏳P2可等 14:45 尾盘缩量守MA10云端提醒" if primary == "P2_GAP_K3" else " → **待回踩落带（开盘≤+0.5%合规）**"
                pullback_demoted.append(
                    f"- ⚪ **{name} (`{code}`)** [{badge} · {score}分]：开盘 **{open_pct:+.2f}%**（未一步到位落进 {lo_pct:+.1f}%~{hi_pct:+.1f}%）"
                    f" ｜ 盘口：{ob_diag}{p2_tail_tip}\n"
                    f"  - {ths_order_3l}"
                )

    # 扫描独立猎手、09:25 竞价双核、浅水低开金矿（严格同源排序）
    indep_hits = scan_independent_hunters_0925(sh_open_pct, e3_gate, data_obj=data, telegraphs=telegraphs, lhb_mines=lhb_mines)
    is_m1_retreat = (not bool(e3_gate.get("allow_buy", True))) or (
        str(e3_gate.get("regime") or "").upper() in ("RETREAT", "FREEZE", "ICE", "BEAR", "WEAK_RETREAT")
    )
    dual_clean_hits, dual_gray_hits, dual_good_cnt, dual_is_res = scan_auction_dual_core_0926(
        lhb_mines=lhb_mines, telegraphs=telegraphs, is_m1_retreat=is_m1_retreat, data_obj=data
    )

    # 全面覆盖现役主战池：🔑 关键词共振 (-5.0%~-1.5%) & 💥🦵 急跌反核/低吸大长腿 (强市-5%~+1% / 普市-5%~-1.5%)
    active_extra_hits = []
    _extra_pool_items = []
    for _it in (data.get("kw_resonance_pool") or []):
        if isinstance(_it, dict) and _it.get("code"):
            _extra_pool_items.append(("🔑关键词共振", _it, -5.0, -1.5))
    for _it in (data.get("anti_nuke_longleg_pool") or []):
        if isinstance(_it, dict) and _it.get("code"):
            _lbl_an = "🦵低吸大长腿" if str(_it.get("track_key") or "") in ("LL_LONG_LEG", "DW_BOTH") else "💥急跌反核"
            _lo_an = float(_it.get("buy_low_pct") if _it.get("buy_low_pct") is not None else -5.0)
            _hi_an = float(_it.get("buy_high_pct") if _it.get("buy_high_pct") is not None else (-1.5 if is_m1_retreat else 1.0))
            _extra_pool_items.append((_lbl_an, _it, _lo_an, _hi_an))
    _extra_codes_need = [
        str(_it.get("code")).strip().zfill(6)
        for _, _it, _, _ in _extra_pool_items
        if str(_it.get("code")).strip().zfill(6) not in live_quotes
    ]
    if _extra_codes_need:
        live_quotes.update(fetch_tx_quotes(list(dict.fromkeys(_extra_codes_need))))
    for _pl_tag, _it, _lo_p, _hi_p in _extra_pool_items:
        _c6 = str(_it.get("code") or "").strip().zfill(6)
        if not _c6 or _c6 in blacklist:
            continue
        _q = live_quotes.get(_c6) or {}
        _pc = _sf(_q.get("prev_close") or _it.get("price"), 0.0)
        _op = _sf(_q.get("open") or _q.get("price"), 0.0)
        if _pc <= 0 or _op <= 0:
            continue
        _op_pct = round((_op - _pc) / _pc * 100.0, 2)
        if not (_lo_p <= _op_pct <= _hi_p):
            continue
        if _c6 in lhb_mines:
            dual_gray_hits.append(f"- ⚠️ {_it.get('name', _c6)} `{_c6}`（{_pl_tag} · 龙虎榜防追高拦截）")
            continue
        _nm_e = str(_it.get("name") or _q.get("name") or _c6)
        if bool(_it.get("is_gray")) or bool(_it.get("v525_is_gray")) or bool(_it.get("d_break_is_iron")) or float(_it.get("d_break") or 0.0) > 1.8:
            dual_gray_hits.append(f"- ⚪ {_nm_e} `{_c6}`（{_pl_tag} · 开{_op_pct:+.2f}% · 防守观望）")
            continue
        _ceil_px = round(_pc * (1.0 + _hi_p / 100.0), 2)
        _stop_px = round(_op * 0.96, 2)
        _split_px = round(_op * 1.04, 2)
        active_extra_hits.append({
            "code": _c6,
            "name": _nm_e,
            "ind": str(_it.get("industry") or _it.get("ind") or ""),
            "open_px": round(_op, 2),
            "open_pct": _op_pct,
            "metric": f"{_pl_tag}·买带{_lo_p:+.1f}%~{_hi_p:+.1f}%",
            "ceil_px": _ceil_px,
            "pos_tip": "建议33%仓",
            "stop_px": _stop_px,
            "split_px": _split_px,
            "is_ambush": False,
        })

    # 盘前/昨收串天校验：任何拉取行情日期 != 今日，标题明确标注 [昨收预览·非今日竞价]
    is_prev_close_preview = bool(sh_q.get("date") and str(sh_q.get("date"))[:10] != today_str)
    if not is_prev_close_preview and live_quotes:
        for _qv in live_quotes.values():
            if isinstance(_qv, dict) and _qv.get("date") and str(_qv.get("date"))[:10] != today_str:
                is_prev_close_preview = True
                break
    if is_schedule and is_prev_close_preview:
        print(f"[skip] 定时触发检测到行情仍为昨收({sh_q.get('date')})，非今日实时竞价，跳过推送防刷屏。")
        return 0

    # 合并大盘状态为 1 句话（彻底消除 E3 与 M1+ 矛盾双行）
    dt_cnt = int(e3_gate.get("dt_cnt", 0))
    if gate_level == "RED" or not e3_gate.get("allow_buy", True):
        market_one_line = f"大盘：🔴 极端退潮/高潮停买（昨跌停{dt_cnt}家 · 严格空仓管住手）"
    elif is_m1_retreat or dt_cnt >= 15:
        market_one_line = f"大盘：🟡 弱市退潮（昨跌停{dt_cnt}家 · 轻仓控手）"
    else:
        market_one_line = f"大盘：🟢 暖市正常（可按{int(v31_ssot.get('default_slots', 3))}仓执行）"

    # 按软件同源梯队组装高亮可买区：T1·首选 -> T2·主力（全覆盖 P2/P3 + 关键词共振 + 急跌反核/大长腿 + 独立猎手）
    t1_list = list(dual_clean_hits) + [x for x in t1_p1p2_hits if x["code"] not in {d["code"] for d in dual_clean_hits}]
    seen_codes = {x["code"] for x in t1_list}
    t2_list = []
    for x in (list(t2_main_hits) + list(active_extra_hits) + list(indep_hits)):
        if x["code"] not in seen_codes:
            seen_codes.add(x["code"])
            t2_list.append(x)

    total_buyable = len(t1_list) + len(t2_list)
    preview_tag = " [昨收预览·非今日竞价]" if is_prev_close_preview else ("" if is_schedule else " [手动预览]")

    _v525_sum = data.get("v525_s_tier_summary") if isinstance(data, dict) else None
    _v525_code_map = {}
    if isinstance(data, dict):
        for _src_lst in (
            data.get("rows") or [],
            (data.get("auction_dual_core") or {}).get("items") or [],
            data.get("kw_resonance_pool") or [],
            data.get("anti_nuke_longleg_pool") or [],
            data.get("xushi_tail_pool") or [],
        ):
            for _sr_it in _src_lst:
                if isinstance(_sr_it, dict) and _sr_it.get("code") and _sr_it.get("v525_tier"):
                    _v525_code_map[str(_sr_it["code"]).strip().zfill(6)] = _sr_it

    # V52.5 皇冠与主推位归 S 级主攻专属：非 S 级自动移出 T1/T2 主推，归入防守观望对照区
    v525_defense_demoted = []
    def _split_s_tier_only(arr_in: list[dict]) -> list[dict]:
        kept = []
        for _x in arr_in:
            _v5x = _v525_code_map.get(str(_x.get("code") or "").strip().zfill(6))
            if _v5x and (_v5x.get("v525_is_gray") or _v5x.get("d_break_is_iron") or float(_v5x.get("d_break") or 0.0) > 1.8):
                _rsn = "/".join(list(_v5x.get("v525_reasons") or [])[:2]) or "非S级观望"
                v525_defense_demoted.append(f"- ⚪ {_x['name']} `{_x['code']}`（开{_x['open_pct']:+.2f}% · 防守:{_rsn}）")
            else:
                kept.append(_x)
        return kept
    t1_list = _split_s_tier_only(t1_list)
    t2_list = _split_s_tier_only(t2_list)
    total_buyable = len(t1_list) + len(t2_list)
    if v525_defense_demoted:
        dual_gray_hits = v525_defense_demoted + list(dual_gray_hits)

    # V56.1 前置 Gemini 硬雷拦截：对 RED_BLACK_SWAN 标的自动从可买梯队剥离、去皇冠、严禁给限价买单（绝不删票）
    _gni_imap_pre: dict[str, dict] = {}
    _mkt_ctx_0926: dict = {}
    _gemini_red_map: dict[str, dict] = {}
    gemini_red_blocked: list[dict] = []
    try:
        _root_dir_pre = str(Path(__file__).resolve().parents[2])
        if _root_dir_pre not in sys.path:
            sys.path.insert(0, _root_dir_pre)
        import gemini_news_intel as _gni_pre
        _mkt_ctx_0926 = _gni_pre.extract_market_theme_context(data if isinstance(data, dict) else None)
        _pre_state_map: dict[str, dict] = {}
        if isinstance(data, dict):
            for _st_it in _gni_pre.collect_active_stocks_from_state(data):
                _sc = str(_st_it.get("code") or "").strip().zfill(6)
                if _sc:
                    _pre_state_map[_sc] = _st_it
        _pre_focus: dict[str, dict] = {}

        def _add_pre_focus(c_raw, nm_raw="", ind_raw="", pool_raw="09:25入带", px_raw=0, is_gray_raw=False):
            _fc = re.sub(r"\D", "", str(c_raw or ""))[-6:]
            if not _fc:
                return
            _ref = _pre_state_map.get(_fc) or {}
            _ind_val = str(ind_raw or _ref.get("ind") or "").strip()
            _pool_val = str(pool_raw or "").strip() or ("/".join(_ref.get("pools") or []) if _ref.get("pools") else "09:25入带")
            if _fc not in _pre_focus:
                _pre_focus[_fc] = {
                    "code": _fc,
                    "name": str(nm_raw or _ref.get("name") or _fc),
                    "ind": _ind_val,
                    "pools": [_pool_val],
                    "price": px_raw or _ref.get("price") or 0,
                    "is_gray": bool(is_gray_raw),
                }
            else:
                if _pool_val not in _pre_focus[_fc]["pools"]:
                    _pre_focus[_fc]["pools"].append(_pool_val)
                if not _pre_focus[_fc]["ind"] and _ind_val:
                    _pre_focus[_fc]["ind"] = _ind_val
                if not is_gray_raw:
                    _pre_focus[_fc]["is_gray"] = False

        for _pl_lbl, _pl_arr in (("T1首选", t1_list), ("T2主力", t2_list)):
            for _it_p in _pl_arr:
                if isinstance(_it_p, dict) and _it_p.get("code"):
                    _add_pre_focus(
                        _it_p.get("code"),
                        _it_p.get("name") or _it_p.get("code"),
                        _it_p.get("ind") or _it_p.get("industry") or "",
                        _pl_lbl,
                        _it_p.get("open_px") or _it_p.get("price") or 0,
                        is_gray_raw=False,
                    )
        _h_pre = load_json_safe(Path("holdings.json"), {})
        if isinstance(_h_pre, dict):
            for _hc, _hv in _h_pre.items():
                if isinstance(_hv, dict) and not _hv.get("sold"):
                    _add_pre_focus(_hv.get("code") or _hc, _hv.get("name") or _hc, _hv.get("ind") or "", "实盘持仓", _hv.get("hold_cost") or 0, is_gray_raw=False)
        for _sc, _sit in _pre_state_map.items():
            if len(_pre_focus) >= 24:
                break
            if _sc not in _pre_focus:
                _add_pre_focus(_sc, _sit.get("name") or _sc, _sit.get("ind") or "", "灰显观察", _sit.get("price") or 0, is_gray_raw=bool(_sit.get("is_gray", True)))
        if _pre_focus:
            _gni_imap_pre, _ = _gni_pre.analyze_stocks_intel(list(_pre_focus.values()), force=False, ttl_minutes=45, market_context=_mkt_ctx_0926)
    except Exception as _pre_gni_e:
        print(f"[auction_brief][warn] V56.1 前置 Gemini 复扫降级读缓存: {_pre_gni_e}", flush=True)

    # 合并本地缓存与 data.json 中的 Gemini 排雷结果（防晚间扫雷结果被网络抖动漏掉）
    _gni_disk = load_json_safe(Path("docs/gemini_news_intel.json"), {})
    for _src_imap in (_gni_disk.get("items") if isinstance(_gni_disk, dict) else None, data.get("gemini_intel_map") if isinstance(data, dict) else None):
        if isinstance(_src_imap, dict):
            for _gc, _gv in _src_imap.items():
                _gc6 = re.sub(r"\D", "", str(_gc or ""))[-6:]
                if _gc6 and isinstance(_gv, dict) and _gc6 not in _gni_imap_pre:
                    _gni_imap_pre[_gc6] = _gv
    for _gc, _gv in _gni_imap_pre.items():
        if isinstance(_gv, dict) and str(_gv.get("verdict") or "") == "RED_BLACK_SWAN":
            _gemini_red_map[_gc] = _gv

    if _gemini_red_map:
        def _strip_gemini_red(arr_in: list[dict], tier_lbl: str) -> list[dict]:
            kept_clean = []
            for _x in arr_in:
                _xc = str(_x.get("code") or "").strip().zfill(6)
                _rv = _gemini_red_map.get(_xc)
                if _rv:
                    gemini_red_blocked.append({
                        "code": _xc,
                        "name": str(_x.get("name") or _rv.get("name") or _xc),
                        "open_px": float(_x.get("open_px") or 0.0),
                        "open_pct": float(_x.get("open_pct") or 0.0),
                        "tier": tier_lbl,
                        "badge": str(_rv.get("badge") or "硬雷拦截"),
                        "summary": str(_rv.get("summary") or "命中Gemini硬黑天鹅风险"),
                        "action_hint": str(_rv.get("action_hint") or "严禁开仓，已持仓优先反抽避险"),
                    })
                else:
                    kept_clean.append(_x)
            return kept_clean
        t1_list = _strip_gemini_red(t1_list, "T1")
        t2_list = _strip_gemini_red(t2_list, "T2")
        total_buyable = len(t1_list) + len(t2_list)
        dual_is_res = bool(dual_is_res and len(t1_list) >= 4)

    # V56.2 Gemini 09:25 竞价终审掐尖：仅对真正落带且非灰显的 Top 3~5 候选票做 1 次极速排序（输出推荐 1/2/3 仓）
    gemini_final_pick_md = ""
    if bool(e3_gate.get("allow_buy", True)) and gate_level != "RED" and total_buyable > 0:
        try:
            _fp_raw_cands = _collect_eligible_final_pick_cands(t1_list, t2_list, _v525_code_map, max_cands=5)
            if _fp_raw_cands:
                _fp_enriched = _enrich_final_pick_candidates(
                    _fp_raw_cands,
                    data_obj=data if isinstance(data, dict) else None,
                    base_quotes=live_quotes,
                    intel_map=_gni_imap_pre,
                    telegraphs=telegraphs,
                    sec_zt_map=(_mkt_ctx_0926.get("sector_zt_map") if isinstance(_mkt_ctx_0926, dict) else None),
                )
                if isinstance(_mkt_ctx_0926, dict) and not _mkt_ctx_0926.get("hot_themes"):
                    _ht_src = data.get("hot_themes") if isinstance(data, dict) else None
                    if (not _ht_src) and isinstance(_gni_disk, dict):
                        _ht_src = (_gni_disk.get("market_context") or {}).get("hot_themes")
                    if isinstance(_ht_src, list) and _ht_src:
                        _mkt_ctx_0926["hot_themes"] = _ht_src[:8]
                _fp_slots = min(3, max(1, int(v31_ssot.get("default_slots", 3))))
                _fp_res = run_gemini_0925_final_pick(
                    _fp_enriched,
                    market_context=_mkt_ctx_0926,
                    market_one_line=market_one_line,
                    max_slots=_fp_slots,
                    timeout_sec=12.0,
                )
                gemini_final_pick_md = format_gemini_0925_final_pick_md(_fp_res, _fp_enriched)
        except Exception as _fp_err:
            print(f"[auction_brief][warn] V56.2 竞价终审掐尖跳过: {_fp_err}", flush=True)

    _rf_brief_map = load_json_safe(Path("docs/risk_facts.json"), {})
    if not isinstance(_rf_brief_map, dict):
        _rf_brief_map = {}

    def _fmt_2line_items(arr: list[dict], start_idx: int = 1) -> list[str]:
        out_l = []
        for i_row, it_r in enumerate(arr, start_idx):
            px_lbl = "埋伏限价买" if it_r.get("is_ambush") else "限价买"
            _c6_r = str(it_r.get("code") or "").strip().zfill(6)
            _v5 = _v525_code_map.get(_c6_r)
            _v5_tag = ""
            _is_def_v5 = False
            if _v5:
                if _v5.get("v525_is_s"):
                    _v5_tag = " 【👑S级主攻】"
                else:
                    _is_def_v5 = True
                    _v5_rsn = "/".join(list(_v5.get("v525_reasons") or [])[:2]) or "非S级观望"
                    _v5_tag = f" 【⚪防守:{_v5_rsn}】"
            _gi_r = _gni_imap_pre.get(_c6_r) if isinstance(_gni_imap_pre.get(_c6_r), dict) else {}
            _rf_r = _rf_brief_map.get(_c6_r) if isinstance(_rf_brief_map.get(_c6_r), dict) else {}
            _warn_tags = []
            if str(_gi_r.get("data_warning") or "") == "ANN_BOTH_FAILED":
                _warn_tags.append("⚠️公告未核验(请手查)")
            if str(_rf_r.get("ex_div_warn") or "").strip():
                _warn_tags.append("⚠️除权待核")
            _warn_sfx = (" " + " ".join(_warn_tags)) if _warn_tags else ""
            out_l.append(f"{i_row}. {it_r['name']} `{it_r['code']}`{_v5_tag}{_warn_sfx} ｜ 开 {it_r['open_px']:.2f} ({it_r['open_pct']:+.2f}%) ｜ {it_r['metric']}")
            if _is_def_v5:
                out_l.append(f"   👉 ⏸️ 防守观望（暂不挂买单｜参考止损 {it_r['stop_px']:.2f}）")
            else:
                out_l.append(f"   👉 {px_lbl}：【{it_r['ceil_px']:.2f}】（{it_r['pos_tip']}）｜ 止损 {it_r['stop_px']:.2f} / 卖半 {it_r['split_px']:.2f}")
        return out_l

    if total_buyable == 0 and not dual_gray_hits and not gemini_red_blocked:
        title = f"☕ 09:25空仓：今日无合规买点{preview_tag}"
        md_parts = [f"☕ 09:25空仓：今日无合规买点，管住手", market_one_line]
    else:
        res_t = "🔥共振" if dual_is_res else ""
        title_segs = []
        if t1_list:
            title_segs.append(f"T1:{len(t1_list)}{res_t}")
        if t2_list:
            title_segs.append(f"T2:{len(t2_list)}")
        if not title_segs and gemini_red_blocked:
            title_segs.append(f"🔴硬雷拦截建议空仓(拦{len(gemini_red_blocked)}只)")
        elif not title_segs and dual_gray_hits:
            title_segs.append(f"🛡️防守日建议空仓(观望/灰显{len(dual_gray_hits)}只)")
        title = f"⏰ 09:25竞价秒报：{' / '.join(title_segs)}{preview_tag}"

        _v525_line = str((_v525_sum or {}).get("defense_banner") or "").strip()
        md_parts = [
            f"### {title}",
            f"{market_one_line} ｜ {now_dt.strftime('%H:%M')}",
            *([_v525_line] if _v525_line else []),
            "",
        ]
        if gemini_final_pick_md:
            md_parts.append(gemini_final_pick_md)
            md_parts.append("")
        seq_no = 1
        if t1_list:
            res_hdr = " · 🔥多票共振日" if dual_is_res else ""
            md_parts.append(f"#### 🥇 T1·首选（{len(t1_list)}只{res_hdr}）")
            md_parts.extend(_fmt_2line_items(t1_list, seq_no))
            seq_no += len(t1_list)
            md_parts.append("")
        if t2_list:
            md_parts.append(f"#### 🥈 T2·主力（{len(t2_list)}只）")
            md_parts.extend(_fmt_2line_items(t2_list, seq_no))
            seq_no += len(t2_list)
            md_parts.append("")
        if dual_gray_hits:
            md_parts.append(f"#### ⚪ 灰显对照（前{len(dual_gray_hits)} · 勿重仓）")
            md_parts.extend(dual_gray_hits[:3])
            md_parts.append("")

    # 末尾保留精简 1 行/只的在持开盘盈亏速报
    try:
        h_obj = load_json_safe(Path("holdings.json"), {})
        if isinstance(h_obj, dict) and h_obj:
            h_codes = [c for c, v in h_obj.items() if isinstance(v, dict) and _sf(v.get("hold_cost"), 0) > 0]
            if h_codes:
                hq_map = fetch_tx_quotes(h_codes)
                md_parts.append("#### 💼 在持速报")
                for hc in h_codes:
                    hv = h_obj[hc]
                    hq = hq_map.get(hc) or {}
                    hc_cost = _sf(hv.get("hold_cost"), 0.0)
                    hc_op = _sf(hq.get("open") or hq.get("price"), 0.0)
                    hc_pnl = ((hc_op - hc_cost) / hc_cost * 100.0) if (hc_cost > 0 and hc_op > 0) else 0.0
                    hc_nm = str(hv.get("name") or hq.get("name") or hc)
                    md_parts.append(f"- {hc_nm} `{hc}` ｜ 开 {hc_op:.2f} ｜ 浮盈 {hc_pnl:+.2f}% (成本 {hc_cost:.2f})" + (f" ｜ 🚨Gemini硬雷({_gemini_red_map[str(hc).strip().zfill(6)].get('badge', '黑天鹅')}·优先反抽避险)" if str(hc).strip().zfill(6) in _gemini_red_map else ""))
                md_parts.append("")
    except Exception:
        pass

    # V56.0 09:25 隔夜突发公告与新闻 Gemini 极速复扫（针对当日命中池 + 在持股 + 灰显观察票）
    try:
        _root_dir = str(Path(__file__).resolve().parents[2])
        if _root_dir not in sys.path:
            sys.path.insert(0, _root_dir)
        import gemini_news_intel as _gni
        _d_tmp = load_json_safe(Path("docs/data.json"), {})
        _state_stock_map: dict[str, dict] = {}
        if isinstance(_d_tmp, dict):
            for _st_it in _gni.collect_active_stocks_from_state(_d_tmp):
                _sc = str(_st_it.get("code") or "").strip().zfill(6)
                if _sc:
                    _state_stock_map[_sc] = _st_it

        _focus_map: dict[str, dict] = {}

        def _add_focus(c_raw, nm_raw="", ind_raw="", pool_raw="09:25入带", px_raw=0):
            _fc = re.sub(r"\D", "", str(c_raw or ""))[-6:]
            if not _fc:
                return
            _ref = _state_stock_map.get(_fc) or {}
            _ind_val = str(ind_raw or _ref.get("ind") or "").strip()
            _pool_val = str(pool_raw or "").strip() or (
                "/".join(_ref.get("pools") or []) if _ref.get("pools") else "09:25入带"
            )
            if _fc not in _focus_map:
                _focus_map[_fc] = {
                    "code": _fc,
                    "name": str(nm_raw or _ref.get("name") or _fc),
                    "ind": _ind_val,
                    "pools": [_pool_val],
                    "price": px_raw or _ref.get("price") or 0,
                }
            else:
                if _pool_val not in _focus_map[_fc]["pools"]:
                    _focus_map[_fc]["pools"].append(_pool_val)
                if not _focus_map[_fc]["ind"] and _ind_val:
                    _focus_map[_fc]["ind"] = _ind_val

        for _pool_lbl, _lst in (
            ("T1首选", t1_list if "t1_list" in locals() else []),
            ("T2主力", t2_list if "t2_list" in locals() else []),
        ):
            for _it in (_lst or []):
                if isinstance(_it, dict) and _it.get("code"):
                    _add_focus(
                        _it.get("code"),
                        _it.get("name") or _it.get("code"),
                        _it.get("ind") or _it.get("industry") or "",
                        _it.get("pool") or _pool_lbl,
                        _it.get("open_px") or _it.get("open") or _it.get("price") or 0,
                    )
        # 补齐 holdings.json 在持股
        _h_tmp = load_json_safe(Path("holdings.json"), {})
        if isinstance(_h_tmp, dict):
            for _hc, _hv in _h_tmp.items():
                if isinstance(_hv, dict) and not _hv.get("sold"):
                    _add_focus(_hv.get("code") or _hc, _hv.get("name") or _hc, _hv.get("ind") or "", "实盘持仓", _hv.get("hold_cost") or 0)
        # 补齐灰显观察票（不超过 24 只总上限）
        for _sc, _sit in _state_stock_map.items():
            if len(_focus_map) >= 24:
                break
            if _sc not in _focus_map and (_sit.get("is_gray") or not _focus_map):
                _add_focus(_sc, _sit.get("name") or _sc, _sit.get("ind") or "", "灰显观察", _sit.get("price") or 0)
        if not _focus_map and _state_stock_map:
            for _sc, _sit in list(_state_stock_map.items())[:12]:
                _add_focus(_sc, _sit.get("name") or _sc, _sit.get("ind") or "", "/".join(_sit.get("pools") or ["备战观察"]), _sit.get("price") or 0)

        _focus_stocks = list(_focus_map.values())
        if gemini_red_blocked:
            md_parts.append("#### 🔴 Gemini硬雷自动拦截（不删票 · 已去皇冠 · 禁挂限价买单）")
            for _rb in gemini_red_blocked:
                md_parts.append(
                    f"- 🚫 **{_rb['name']} (`{_rb['code']}`)** 【{_rb['badge']}】｜ 开 {_rb['open_px']:.2f} ({_rb['open_pct']:+.2f}%) ｜ {_rb['summary']}"
                )
                md_parts.append(f"  👉 ⛔ 硬雷拦截：严禁挂限价买单（{_rb['action_hint']}）")
            md_parts.append("")
        _imap_final = _gni_imap_pre if _gni_imap_pre else {}
        if not _imap_final and _focus_stocks:
            _imap_final, _ = _gni.analyze_stocks_intel(_focus_stocks, force=False, ttl_minutes=45, market_context=_mkt_ctx_0926)
        if _imap_final:
            _gmd_v561 = _gni.format_gemini_intel_wechat_md(_imap_final, [x["code"] for x in _focus_stocks] or list(_imap_final.keys()), max_lines=8)
            if _gmd_v561:
                md_parts.append(_gmd_v561)
                md_parts.append("")
    except Exception as _ab_gni_e:
        print(f"[auction_brief][warn] Gemini 隔夜复扫跳过: {_ab_gni_e}", flush=True)

    report_md = "\n".join(md_parts) + "\n"

    dry_run = os.environ.get("AUCTION_DRY_RUN", "").strip().lower() in ("1", "true", "yes")
    if dry_run:
        print(report_md)
        print("[dry-run] AUCTION_DRY_RUN=1：已跳过写入 docs/auction_brief_0926_latest.txt 与微信推送。")
        return 0

    out_path = Path("docs/auction_brief_0926_latest.txt")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(report_md, encoding="utf-8")
    print(report_md)

    raw_token = os.environ.get("PUSHPLUS_TOKEN", "").strip()
    if raw_token:
        for tok in [t.strip() for t in raw_token.replace(";", ",").split(",") if t.strip()]:
            send_pushplus(tok, title, report_md)
    else:
        print("[warn] 未配置 PUSHPLUS_TOKEN，仅写入本地报告。")
    return 0




# ==============================================================================
# V51.9 双接力早盘实时哨兵：09:25 准点秒报 + 09:30~10:30 落入买入带 15 秒级实时秒推
# ==============================================================================
INTRADAY_ALERT_STATE_PATH = Path("docs/intraday_buy_alert_state.json")


def _load_intraday_alert_state(today_str: str) -> dict:
    obj = load_json_safe(INTRADAY_ALERT_STATE_PATH, {})
    if not isinstance(obj, dict) or str(obj.get("date") or "") != today_str:
        return {"date": today_str, "alerted": {}}
    if not isinstance(obj.get("alerted"), dict):
        obj["alerted"] = {}
    return obj


def _save_intraday_alert_state(state: dict) -> None:
    try:
        INTRADAY_ALERT_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        INTRADAY_ALERT_STATE_PATH.write_text(
            json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    except Exception as exc:
        print(f"[warn] 写入盘中落带去重状态失败: {exc}", flush=True)


def _wait_until_bj_hms(target_h: int, target_m: int, target_s: int = 0, label: str = "") -> None:
    last_log = 0.0
    while True:
        now_dt = bj_now()
        target_dt = now_dt.replace(hour=target_h, minute=target_m, second=target_s, microsecond=0)
        rem = (target_dt - now_dt).total_seconds()
        if rem <= 0:
            break
        if time.time() - last_log >= 45.0:
            print(
                f"[wait] {label or '等待目标时刻'}：当前 {now_dt.strftime('%H:%M:%S')} CST，距 {target_h:02d}:{target_m:02d}:{target_s:02d} 还有 {int(rem)} 秒",
                flush=True,
            )
            last_log = time.time()
        time.sleep(min(5.0, max(0.5, rem)))


def _collect_intraday_watch_universe(data: dict, panel: dict, today_str: str) -> list[dict]:
    """收集当日全部合规备战标的：P1(至10:15) / P2&P3(至10:30) / 竞价双核高亮 / 浅水金矿 / 猎手"""
    blacklist = {str(x.get("code", "")).strip().zfill(6) for x in (panel.get("blacklist") or []) if x.get("code")}
    custom_watch = {str(x.get("code", "")).strip().zfill(6) for x in (panel.get("custom_watch") or []) if x.get("code")}
    overrides = panel.get("param_overrides") or {}
    e3_gate = resolve_e3_emotion_gate(data)
    is_m1_retreat = (not bool(e3_gate.get("allow_buy", True))) or (
        str(e3_gate.get("regime") or "").upper() in ("RETREAT", "FREEZE", "ICE", "BEAR", "WEAK_RETREAT")
    )

    items_by_code: dict[str, dict] = {}

    # 1) 纯三线 P1 / P2 / P3
    data_date = str(data.get("trade_date") or (data.get("market_clock") or {}).get("data_date") or "")
    time_phase = str(data.get("time_phase") or "").upper()
    now_dt = bj_now()
    target_cohort = "YESTERDAY_T1" if (data_date == today_str and time_phase != "AFTER_HOURS" and (now_dt.hour, now_dt.minute) < (15, 0)) else "TODAY_T0"

    for r in (data.get("rows") or []):
        code = str(r.get("code") or "").strip().zfill(6)
        if not code or code == "000000" or code in blacklist:
            continue
        fl = r.get("four_lines") or {}
        primary = str(fl.get("primary") or "")
        if primary not in ("P1_ZT_LOW", "P2_GAP_K3", "P4_QUAD_K3") and code not in custom_watch:
            continue
        if fl.get("promoted_2b") or (primary == "P1_ZT_LOW" and int(fl.get("board_cnt") or r.get("board_cnt") or 0) >= 2):
            continue
        cohort = str(r.get("pool_cohort") or "")
        row_exec = str(r.get("exec_date") or "").strip()[:10]
        if row_exec:
            if row_exec != today_str and cohort != "T2_WASH_BACKUP" and code not in custom_watch:
                continue
        elif cohort not in (target_cohort, "T2_WASH_BACKUP") and code not in custom_watch:
            continue
        uv = r.get("unified_verdict") or {}
        if uv.get("is_blocked") and code not in custom_watch:
            continue
        if str((r.get("lw_3layer") or {}).get("tier") or "") == "red":
            continue
        lo_pct, hi_pct, lock_hm = get_line_band_pct(primary, overrides)
        items_by_code[code] = {
            "code": code,
            "name": str(r.get("name") or code),
            "pool": line_display_name(primary),
            "lo_pct": lo_pct,
            "hi_pct": hi_pct,
            "strict_lt_hi": False,
            "cutoff_hm": "10:15" if primary == "P1_ZT_LOW" else (lock_hm or "10:30"),
            "exit_tip": "V55.6(+4.0%卖半抬+0.3%保本/余半不封顶回撤4.5%止盈/ATR自适应止损)",
        }

    # 2) 09:25 竞价双核（高亮无风险区）
    dc_items = ((data.get("auction_dual_core") or {}).get("items")) or []
    for it in dc_items:
        code = str(it.get("code") or "").strip().zfill(6)
        if not code or code == "000000" or code in blacklist or code in items_by_code:
            continue
        g60_v = _sf(it.get("g60"), 0.0)
        yest_bomb = bool(it.get("yest_bomb", False))
        _dc_mv_s = _sf(it.get("dyn_mv_yi") or it.get("float_mv"), 0.0)
        _is_rw_s = bool(it.get("is_resonance_wall", False)) or (
            str(it.get("res1_type") or "").strip() in ("MULTI", "多源共振强墙")
            and 0.0 < _sf(it.get("dist_res_atr"), 99.0) < 1.0
        )
        gray_reasons = list(it.get("gray_reasons") or [])
        if is_m1_retreat or g60_v > 35.0 or yest_bomb or _dc_mv_s > 80.0 or _is_rw_s or bool(it.get("d_break_is_iron")) or float(it.get("d_break") or 0.0) > 1.8 or len(dc_items) <= 3 or len(gray_reasons) > 0:
            continue
        t_keys = [str(x) for x in (it.get("tier_keys") or [])]
        has_under = ("UNDER_CHAMP" in t_keys) or ("UNDER_RUNNER" in t_keys)
        if not has_under:
            continue
        items_by_code[code] = {
            "code": code,
            "name": str(it.get("name") or code),
            "pool": "⚡竞价双核·水下高亮",
            "lo_pct": -7.0,
            "hi_pct": -3.0,
            "strict_lt_hi": False,
            "cutoff_hm": "10:30",
            "exit_tip": str(it.get("sell_rule") or "SW3机械退出"),
        }

    # 3) 🔑 关键词共振（[-5.0%, -1.5%] · 仅追踪S级主攻，过滤灰显/防守）
    for it in (data.get("kw_resonance_pool") or []):
        if not isinstance(it, dict):
            continue
        code = str(it.get("code") or "").strip().zfill(6)
        if not code or code == "000000" or code in blacklist or code in items_by_code:
            continue
        if bool(it.get("is_gray")) or bool(it.get("v525_is_gray")) or bool(it.get("d_break_is_iron")) or float(it.get("d_break") or 0.0) > 1.8:
            continue
        items_by_code[code] = {
            "code": code,
            "name": str(it.get("name") or code),
            "pool": "🔑关键词共振",
            "lo_pct": -5.0,
            "hi_pct": -1.5,
            "strict_lt_hi": False,
            "cutoff_hm": "10:30",
            "exit_tip": "V55.6(+4.0%卖半抬+0.3%保本/余半不封顶回撤4.5%止盈/ATR自适应止损)",
        }

    # 3b) 💥 急跌反核 & 🦵 低吸大长腿（强市[-5.0%, +1.0%] / 普市[-5.0%, -1.5%] · 仅追踪S级主攻）
    for it in (data.get("anti_nuke_longleg_pool") or []):
        if not isinstance(it, dict):
            continue
        code = str(it.get("code") or "").strip().zfill(6)
        if not code or code == "000000" or code in blacklist or code in items_by_code:
            continue
        if bool(it.get("is_gray")) or bool(it.get("v525_is_gray")) or bool(it.get("d_break_is_iron")) or float(it.get("d_break") or 0.0) > 1.8:
            continue
        lbl_an = "🦵低吸大长腿" if str(it.get("track_key") or "") in ("LL_LONG_LEG", "DW_BOTH") else "💥急跌反核"
        lo_an = float(it.get("buy_low_pct") if it.get("buy_low_pct") is not None else -5.0)
        hi_an = float(it.get("buy_high_pct") if it.get("buy_high_pct") is not None else (-1.5 if is_m1_retreat else 1.0))
        items_by_code[code] = {
            "code": code,
            "name": str(it.get("name") or code),
            "pool": lbl_an,
            "lo_pct": lo_an,
            "hi_pct": hi_an,
            "strict_lt_hi": False,
            "cutoff_hm": "10:30",
            "exit_tip": "V55.6(+4.0%卖半抬+0.3%保本/余半不封顶回撤4.5%止盈/ATR自适应止损)",
        }

    # 4) 👑 独立猎手（温热深水错杀支撑 [-5.0%, -2.0%]）
    hunter_cands = []
    for k_h in ("hunter_pool", "independent_hunters", "radar_hunters"):
        arr_h = data.get(k_h)
        if isinstance(arr_h, list):
            hunter_cands.extend(arr_h)
    for it in hunter_cands:
        if not isinstance(it, dict):
            continue
        code = str(it.get("code") or "").strip().zfill(6)
        if not code or code == "000000" or code in blacklist or code in items_by_code:
            continue
        items_by_code[code] = {
            "code": code,
            "name": str(it.get("name") or code),
            "pool": "🎯猎手·深水错杀",
            "lo_pct": -5.0,
            "hi_pct": -2.0,
            "strict_lt_hi": False,
            "cutoff_hm": "10:30",
            "exit_tip": "V55.6(+4.0%卖半抬+0.3%保本/余半不封顶回撤4.5%止盈/ATR自适应止损)",
        }

    return [v for v in items_by_code.values() if "P1" not in str(v.get("pool") or "")]


def run_intraday_buy_zone_sentinel(end_hm: str = "09:45", interval_sec: int = 15, shift_name: str = "第一班") -> int:
    now_dt = bj_now()
    today_str = now_dt.strftime("%Y-%m-%d")
    event_name = os.environ.get("GITHUB_EVENT_NAME", "workflow_dispatch")
    is_schedule = event_name == "schedule"

    panel = load_json_safe(Path("user_control_panel.json"), {})
    if is_schedule and (panel.get("switches") or {}).get("auction_brief_enabled", True) is False:
        print(f"[skip] 控盘台已关闭早盘推送开关，{shift_name}哨兵静默退出。", flush=True)
        return 0

    data = load_json_safe(Path("docs/data.json"), {})
    e3_gate = resolve_e3_emotion_gate(data)
    if not e3_gate.get("allow_buy", True):
        print(f"[skip] 今日触发 M1+ 情绪总闸停买，{shift_name}实时落带哨兵自动静默。", flush=True)
        return 0

    overrides = panel.get("param_overrides") or {}
    max_open_gap = float(overrides.get("max_open_gap_pct", 0.5))
    radar_cfg = load_json_safe(Path("radar_rules_v1.json"), {})
    v50_lock_cfg = ((radar_cfg.get("v500_vol_break_vwap_lock_6y_ssot") or {}).get("lock_rule")) or {}

    universe = _collect_intraday_watch_universe(data, panel, today_str)
    if not universe:
        print(f"[info] {shift_name}哨兵：今日无合规监测标的，结束驻留。", flush=True)
        return 0

    # 交易日核验
    sh_q = fetch_tx_quotes(["sh000001"]).get("sh000001") or {}
    if is_schedule and sh_q.get("date") and sh_q.get("date") != today_str:
        print(f"[skip] {today_str} 非交易日（上证最新日={sh_q.get('date')}），{shift_name}哨兵退出。", flush=True)
        return 0

    state = _load_intraday_alert_state(today_str)
    alerted_mem: set[str] = set(state.get("alerted", {}).keys())
    gemini_red_set: set[str] = set()
    ann_unverified_set: set[str] = set()
    ex_div_warn_set: set[str] = set()
    _gni_s_disk = load_json_safe(Path("docs/gemini_news_intel.json"), {})
    _rf_s_disk = load_json_safe(Path("docs/risk_facts.json"), {})
    if isinstance(_rf_s_disk, dict):
        for _rc, _rv in _rf_s_disk.items():
            if len(str(_rc)) == 6 and str(_rc).isdigit() and isinstance(_rv, dict) and str(_rv.get("ex_div_warn") or "").strip():
                ex_div_warn_set.add(str(_rc))
    for _src_m in (_gni_s_disk.get("items") if isinstance(_gni_s_disk, dict) else None, data.get("gemini_intel_map") if isinstance(data, dict) else None):
        if isinstance(_src_m, dict):
            for _gc, _gv in _src_m.items():
                if isinstance(_gv, dict):
                    _gc6 = re.sub(r"\D", "", str(_gc or ""))[-6:]
                    if not _gc6:
                        continue
                    if str(_gv.get("verdict") or "") == "RED_BLACK_SWAN":
                        gemini_red_set.add(_gc6)
                    if str(_gv.get("data_warning") or "") == "ANN_BOTH_FAILED":
                        ann_unverified_set.add(_gc6)
    raw_token = os.environ.get("PUSHPLUS_TOKEN", "").strip()
    dry_run = os.environ.get("AUCTION_DRY_RUN", "").strip().lower() in ("1", "true", "yes")
    codes = [u["code"] for u in universe]
    print(
        f"[sentinel] {shift_name}启动：监测 {len(universe)} 只合规标的，每 {interval_sec}s 轮询至 {end_hm}（已去重 {len(alerted_mem)} 只）",
        flush=True,
    )

    tick_no = 0
    while True:
        now_dt = bj_now()
        now_hm = now_dt.strftime("%H:%M")
        if now_hm >= end_hm:
            print(f"[sentinel] {shift_name}已达截止时刻 {end_hm}，正常结束驻留（累计今日已推 {len(alerted_mem)} 只）。", flush=True)
            break

        tick_no += 1
        active_items = [u for u in universe if u["code"] not in alerted_mem and now_hm <= u["cutoff_hm"]]
        if not active_items:
            print(f"[sentinel] {shift_name}所有有效窗口内标的均已触发或关窗，提前结束驻留。", flush=True)
            break

        q_map = fetch_tx_quotes([u["code"] for u in active_items])
        new_hits_md = []
        new_hit_names = []

        for u in active_items:
            code = u["code"]
            q = q_map.get(code)
            if not q:
                continue
            prev_c = _sf(q.get("prev_close"), 0.0)
            op_px = _sf(q.get("open"), 0.0)
            cur_px = _sf(q.get("price"), op_px)
            if prev_c <= 0 or op_px <= 0 or cur_px <= 0:
                continue
            open_pct = (op_px - prev_c) / prev_c * 100.0
            cur_pct = (cur_px - prev_c) / prev_c * 100.0

            # 硬闸①：严禁红开超 +0.5% 后砸绿接刀
            if open_pct > max_open_gap:
                continue
            # 硬闸②：实时价落入对应买入带
            in_band = (u["lo_pct"] <= cur_pct < u["hi_pct"]) if u["strict_lt_hi"] else (u["lo_pct"] <= cur_pct <= u["hi_pct"])
            if not in_band:
                continue
            # 硬闸③：09:32 起放量破均出货锁拦截
            v50_locked, _ = check_v50_vol_break_vwap_lock(q, now_dt, v50_lock_cfg)
            if v50_locked:
                continue
            # 硬闸④：V56.1 Gemini RED_BLACK_SWAN 硬雷自动拦截，严禁推送限价买单
            if code in gemini_red_set:
                continue

            # 浅水低开金矿需满足实时五档正委比 (>0%)
            if "浅水" in str(u.get("pool") or ""):
                _b5s = _sf(q.get("bid5_vol"), 0.0)
                _a5s = _sf(q.get("ask5_vol"), 0.0)
                if (_b5s + _a5s) <= 0 or (_b5s - _a5s) <= 0:
                    continue

            buy_lo_px = round(prev_c * (1.0 + u["lo_pct"] / 100.0), 2)
            buy_hi_px = round(prev_c * (1.0 + u["hi_pct"] / 100.0), 2)
            ceil_px, _ = calc_ths_limit_buy_order(
                q, buy_hi_px=buy_hi_px, cur_px=cur_px, open_px=op_px, today_str=today_str
            )
            _nk_rt, _cs_rt, _sh_rt = calc_v523_exit_pcts_0926(u.get("atr_pct"))
            stop_px = round(cur_px * (1.0 + _cs_rt / 100.0), 2)
            split_px = round(cur_px * (1.0 + _sh_rt / 100.0), 2)
            nm = str(u["name"] or q.get("name") or code)
            _sent_warns = []
            if code in ann_unverified_set:
                _sent_warns.append("⚠️公告未核验(请手查)")
            if code in ex_div_warn_set:
                _sent_warns.append("⚠️除权待核")
            _sent_warn_s = (" " + " ".join(_sent_warns)) if _sent_warns else ""
            new_hit_names.append(f"{nm}({code}) 限价买{ceil_px:.2f}")
            new_hits_md.append(
                f"**{nm}({code})** [{u['pool']}]{_sent_warn_s} ｜ 现价 **{cur_px:.2f}** ({cur_pct:+.2f}%) ｜ 买带 {buy_lo_px:.2f}~{buy_hi_px:.2f}\n"
                f"👉 **限价买：【{ceil_px:.2f}元】**\n"
                f"止损 {stop_px:.2f} ({_cs_rt:.1f}%) ｜ 卖半 {split_px:.2f} (+{_sh_rt:.1f}%)"
            )
            alerted_mem.add(code)
            state["alerted"][code] = {
                "name": nm,
                "pool": u["pool"],
                "hit_time": now_dt.strftime("%H:%M:%S"),
                "price": cur_px,
                "pct": round(cur_pct, 2),
                "open_pct": round(open_pct, 2),
                "limit_px": ceil_px,
            }

        if new_hits_md:
            _save_intraday_alert_state(state)
            hit_title = f"🎯 落入买带：{new_hit_names[0]}" + (f" 等{len(new_hit_names)}只" if len(new_hit_names) > 1 else "")
            hit_md = "\n\n".join(new_hits_md) + "\n"

            print(hit_md, flush=True)
            if (not dry_run) and raw_token:
                for tok in [t.strip() for t in raw_token.replace(";", ",").split(",") if t.strip()]:
                    send_pushplus(tok, hit_title, hit_md, topic="001")
        elif tick_no % 8 == 1:
            print(
                f"[sentinel][{now_dt.strftime('%H:%M:%S')}] {shift_name} 第{tick_no}轮巡检完成（监控{len(active_items)}只，本轮0触发）",
                flush=True,
            )

        time.sleep(interval_sec)
    return 0


def run_cli_main() -> int:
    parser = argparse.ArgumentParser(description="qt-8m4k9x 09:25 准点竞价秒报 + 09:30~10:30 实时落带哨兵")
    parser.add_argument(
        "--mode",
        choices=("brief_now", "sentinel_shift1", "sentinel_shift2"),
        default="brief_now",
        help="brief_now=立即执行一次竞价秒报; sentinel_shift1=09:15起等待09:25:05秒报并驻留至09:45(15s); sentinel_shift2=09:45接班驻留至10:30(20s)",
    )
    args = parser.parse_args()
    if args.mode == "brief_now":
        return run_auction_brief()
    if args.mode == "sentinel_shift1":
        _wait_until_bj_hms(9, 25, 5, label="第一班冷启动等待09:25:05竞价落定")
        run_auction_brief()
        _wait_until_bj_hms(9, 30, 2, label="第一班等待09:30开盘实时哨兵")
        return run_intraday_buy_zone_sentinel(end_hm="09:45", interval_sec=15, shift_name="第一班(09:25~09:45)")
    if args.mode == "sentinel_shift2":
        _wait_until_bj_hms(9, 45, 0, label="第二班冷启动等待09:45无缝接班")
        return run_intraday_buy_zone_sentinel(end_hm="10:30", interval_sec=20, shift_name="第二班(09:45~10:30)")
    return 0


if __name__ == "__main__":
    sys.exit(run_cli_main())

