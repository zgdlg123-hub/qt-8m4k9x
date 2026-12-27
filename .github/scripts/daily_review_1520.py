#!/usr/bin/env python3
"""
qt-8m4k9x V56.3 交易日 15:20 自动盘后复盘结算引擎 (对齐V56.3 AI大白话复盘 × V3.1提纯 × M1+情绪总闸)
- 纯 Python 标准库，~2 秒完成
- 仅将「✅纯竞价命中」（09:25 一步到位落入买带）计入实盘纪律胜率；盘中回踩标为「⚪盘中回踩(不入场)」
- 腾讯行情升级 https 双节点自动重试 + 正则清洗日期（防指数时间戳格式差异误判非交易日）
- 生成 docs/daily_review_latest.json、docs/daily_review_latest.txt 与 docs/daily_review_history.json 并推送微信
"""

import json
import os
import re
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

TX_HOSTS = (
    "https://qt.gtimg.cn",
    "https://sqt.gtimg.cn",
    "http://qt.gtimg.cn",
)


def bj_now() -> datetime:
    return datetime.now(timezone.utc) + timedelta(hours=8)


def _sf(v, default: float = 0.0) -> float:
    try:
        if v is None or v == "":
            return float(default)
        return float(v)
    except Exception:
        return float(default)


def code_to_tx(code: str) -> str:
    c = str(code).strip()
    if c.startswith(("sh", "sz", "bj")):
        return c
    if c.startswith(("6", "9")):
        return "sh" + c
    if c.startswith(("4", "8")):
        return "bj" + c
    return "sz" + c


def _parse_tx_date(ts_raw: str) -> str:
    digits = re.sub(r"\D", "", str(ts_raw or ""))
    if len(digits) >= 8:
        return f"{digits[0:4]}-{digits[4:6]}-{digits[6:8]}"
    return ""


def fetch_tx_quotes(codes: list[str]) -> dict[str, dict]:
    if not codes:
        return {}
    tx_syms = list(dict.fromkeys(code_to_tx(c) for c in codes if str(c).strip()))
    out: dict[str, dict] = {}
    for i in range(0, len(tx_syms), 40):
        batch = tx_syms[i : i + 40]
        raw = ""
        for host in TX_HOSTS:
            url = f"{host}/q=" + ",".join(batch)
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            try:
                with urllib.request.urlopen(req, timeout=10) as resp:
                    raw = resp.read().decode("gbk", errors="replace")
                if raw and '="' in raw:
                    break
            except Exception as exc:
                print(f"[warn] 腾讯行情拉取异常({host}): {exc}", flush=True)
                time.sleep(0.4)
        for line in raw.splitlines():
            if '="' not in line:
                continue
            lhs, rhs = line.split('="', 1)
            parts = rhs.rstrip('"; \r\n').split("~")
            if len(parts) < 35:
                continue
            sym = lhs.replace("v_", "").strip()
            code6 = parts[2].strip() or sym[2:]
            try:
                price = float(parts[3] or 0)
                prev_close = float(parts[4] or 0)
                open_px = float(parts[5] or 0)
                pct = float(parts[32] or 0)
                high_px = float(parts[33] or 0)
                low_px = float(parts[34] or 0)
            except Exception:
                continue
            ts_raw = parts[30].strip()
            qdate = _parse_tx_date(ts_raw)
            rec = {
                "code": code6,
                "name": parts[1].strip(),
                "close": price,
                "prev_close": prev_close,
                "open": open_px if open_px > 0 else price,
                "high": high_px if high_px > 0 else price,
                "low": low_px if low_px > 0 else price,
                "pct": pct,
                "date": qdate,
            }
            out[code6] = rec
            out[sym] = rec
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


def line_meta(line_key: str) -> tuple[str, float, float]:
    return {
        "P1_ZT_LOW": ("P1首板回踩", -2.5, -1.0),
        "P2_GAP_K3": ("P2跳空强势", -3.5, 0.0),
        "P4_QUAD_K3": ("P3起势", -3.5, -1.0),
    }.get(line_key, ("策略观察", -3.5, -1.0))


def run_daily_review() -> int:
    now_dt = bj_now()
    today_str = now_dt.strftime("%Y-%m-%d")
    now_str = now_dt.strftime("%Y-%m-%d %H:%M:%S CST")
    event_name = os.environ.get("GITHUB_EVENT_NAME", "workflow_dispatch")
    is_schedule = event_name == "schedule"

    panel = load_json_safe(Path("user_control_panel.json"), {})
    if is_schedule and (panel.get("switches") or {}).get("daily_review_enabled", True) is False:
        print("[skip] Google 表格控盘台已关闭 15:20 自动复盘开关，静默退出。", flush=True)
        return 0

    data = load_json_safe(Path("docs/data.json"), {})
    rows = data.get("rows") or []
    if not rows:
        print("[warn] docs/data.json 为空，跳过今日复盘结算。", flush=True)
        return 0

    idx_q = fetch_tx_quotes(["sh000001"])
    sh_q = idx_q.get("sh000001") or {}
    data_td = str(data.get("trade_date") or "").strip()[:10]
    sh_date = str(sh_q.get("date") or "").strip()[:10]
    eff_mkt_date = sh_date or data_td or today_str
    if is_schedule and eff_mkt_date and eff_mkt_date != today_str:
        print(f"[skip] 今日 {today_str} 非交易日（上证最新行情日={eff_mkt_date}），静默跳过。", flush=True)
        return 0

    review_date = eff_mkt_date
    e3_gate = data.get("e3_emotion_gate") if isinstance(data.get("e3_emotion_gate"), dict) else {}
    e3_regime = str(e3_gate.get("regime") or "NORMAL")
    e3_allow = bool(e3_gate.get("allow_buy", True))

    t1_rows = []
    seen_codes = set()
    for r in rows:
        code = str(r.get("code") or "").strip()
        if not code or code in seen_codes:
            continue
        fl = r.get("four_lines") or {}
        primary = str(fl.get("primary") or "")
        if primary not in ("P1_ZT_LOW", "P2_GAP_K3", "P4_QUAD_K3"):
            continue
        cohort = str(r.get("pool_cohort") or "")
        sig_date = str(r.get("fl_signal_date") or r.get("added_date") or "").strip()[:10]
        exec_date = str(r.get("exec_date") or "").strip()[:10]
        if cohort == "YESTERDAY_T1" or exec_date == review_date or (sig_date and sig_date < review_date):
            t1_rows.append(r)
            seen_codes.add(code)

    # 兜底：若 docs/data.json 经盘后刷新已清理部分昨选，再从 stock_pool.json 补齐 exec_date==review_date 的标的
    pool_raw = load_json_safe(Path("stock_pool.json"), [])
    if isinstance(pool_raw, list):
        for p_item in pool_raw:
            if not isinstance(p_item, dict):
                continue
            code = str(p_item.get("code") or "").strip()
            if not code or code in seen_codes:
                continue
            fl_line = str(p_item.get("fl_line") or "").strip()
            if fl_line not in ("P1_ZT_LOW", "P2_GAP_K3", "P4_QUAD_K3"):
                continue
            sig_d = str(p_item.get("fl_signal_date") or p_item.get("added_date") or "").strip()[:10]
            ex_d = str(p_item.get("exec_date") or "").strip()[:10]
            if ex_d == review_date or str(p_item.get("pool_cohort") or "") == "YESTERDAY_T1" or (sig_d and sig_d < review_date):
                t1_rows.append({
                    "code": code,
                    "name": str(p_item.get("name") or code),
                    "fl_signal_date": sig_d,
                    "added_date": sig_d,
                    "prev_close": p_item.get("fl_signal_close") or 0,
                    "four_lines": {"primary": fl_line, "plan": {"ref_close": p_item.get("fl_signal_close") or 0}},
                })
                seen_codes.add(code)

    live_quotes = fetch_tx_quotes([str(r.get("code", "")) for r in t1_rows])

    sheet_rows = []
    hit_pnls = []
    hit_wins = 0
    for r in t1_rows:
        code = str(r.get("code", ""))
        name = str(r.get("name", ""))
        fl = r.get("four_lines") or {}
        primary = str(fl.get("primary") or "")
        badge, lo_pct, hi_pct = line_meta(primary)
        sig_date = str(r.get("fl_signal_date") or r.get("added_date") or "")

        q = live_quotes.get(code)
        use_live = bool(q and q.get("date") == review_date and q.get("prev_close", 0) > 0)
        if use_live:
            prev_c = float(q["prev_close"])
            open_px = float(q["open"])
            high_px = float(q["high"])
            low_px = float(q["low"])
            close_px = float(q["close"])
        else:
            prev_c = float(r.get("prev_close") or (fl.get("plan") or {}).get("ref_close") or 0)
            open_px = float(r.get("day_open") or prev_c)
            high_px = float(r.get("day_high") or prev_c)
            low_px = float(r.get("day_low") or prev_c)
            close_px = float(r.get("price") or prev_c)

        if prev_c <= 0:
            continue

        open_pct = round((open_px - prev_c) / prev_c * 100.0, 2)
        high_pct = round((high_px - prev_c) / prev_c * 100.0, 2)
        buy_lo = round(prev_c * (1.0 + lo_pct / 100.0), 2)
        buy_hi = round(prev_c * (1.0 + hi_pct / 100.0), 2)

        entry_px = None
        if not e3_allow:
            hit_label = f"🛑M1+停买({e3_regime})"
            note = "今日触发M1+情绪总闸，按纪律空仓观望"
        elif open_pct > 0.5:
            hit_label = "🚫高开弃买"
            note = f"开盘{open_pct:+.2f}%超红线，按纪律弃买"
        elif open_pct < lo_pct:
            hit_label = "⛔低开破带弃买"
            note = f"深水低开{open_pct:+.2f}%破下沿，按纪律避险"
        elif lo_pct <= open_pct <= hi_pct:
            hit_label = "✅纯竞价命中"
            entry_px = open_px
        elif low_px <= buy_hi and low_px >= buy_lo * 0.995:
            hit_label = "⚪盘中回踩(不入场)"
            note = f"开盘{open_pct:+.2f}%未进带，盘中回踩已降级不入场"
        else:
            hit_label = "⚪未触买带"
            note = f"开盘{open_pct:+.2f}%未落入{buy_lo:.2f}~{buy_hi:.2f}"

        est_pnl = 0.0
        if entry_px is not None and entry_px > 0:
            est_pnl = round((close_px - entry_px) / entry_px * 100.0, 2)
            max_from_entry = round((high_px - entry_px) / entry_px * 100.0, 2)
            hit_pnls.append(est_pnl)
            if est_pnl > 0:
                hit_wins += 1
            if max_from_entry >= 4.0:
                note = f"⚡纯竞价入场·盘中最高{max_from_entry:+.2f}%(次日盯+4.0%卖半)"
            elif est_pnl > 0:
                note = f"纯竞价低吸收阳({est_pnl:+.2f}%)"
            elif est_pnl <= -3.0:
                note = f"纯竞价水下偏弱({est_pnl:+.2f}%·次日盯ATR自适应防线)"
            else:
                note = f"纯竞价震荡持有({est_pnl:+.2f}%)"

        sheet_rows.append(
            {
                "review_date": review_date,
                "signal_date": sig_date,
                "strategy_line": badge,
                "code": code,
                "name": name,
                "prev_close": round(prev_c, 2),
                "open_px": round(open_px, 2),
                "open_pct": open_pct,
                "low_px": round(low_px, 2),
                "hit_label": hit_label,
                "high_px": round(high_px, 2),
                "high_pct": high_pct,
                "close_px": round(close_px, 2),
                "est_pnl_pct": est_pnl if entry_px is not None else "",
                "review_note": note,
                "v525_tier": str(r.get("v525_tier") or "UNKNOWN"),
                "v525_is_s": bool(r.get("v525_is_s", False)),
            }
        )

    hit_cnt = len(hit_pnls)
    win_rate = round(hit_wins / hit_cnt * 100.0, 1) if hit_cnt > 0 else 0.0
    avg_pnl = round(sum(hit_pnls) / hit_cnt, 2) if hit_cnt > 0 else 0.0
    sum_pnl = round(sum(hit_pnls), 2) if hit_cnt > 0 else 0.0

    # V51.8 阶段二增量复盘追踪：🌊浅水低开金矿 + ⚡09:25竞价双核(高亮区 vs 灰显区对照) + 微观盘口30日静默快照
    p2_shallow_rows = []
    p2_dc_clean_rows = []
    p2_dc_gray_rows = []
    p2_ob_snapshots = []
    try:
        sg_pool = data.get("shallow_gold_pool") or []
        dc_obj = data.get("auction_dual_core") or (load_json_safe(Path("docs/shadow_arena_state.json"), {}).get("auction_dual_core") or {})
        dc_items = dc_obj.get("items") or []
        extra_codes = list(dict.fromkeys(
            [str(x.get("code") or "").strip().zfill(6) for x in sg_pool if str(x.get("code") or "").strip()]
            + [str(x.get("code") or "").strip().zfill(6) for x in dc_items if str(x.get("code") or "").strip()]
        ))
        extra_q = fetch_tx_quotes(extra_codes) if extra_codes else {}
        is_m1_retreat_dr = (not e3_allow) or (e3_regime.upper() in ("RETREAT", "FREEZE", "ICE", "BEAR", "WEAK_RETREAT"))

        for it in sg_pool:
            c = str(it.get("code") or "").strip().zfill(6)
            q = extra_q.get(c)
            if not q or float(q.get("prev_close") or 0) <= 0:
                continue
            pc = float(q["prev_close"])
            op = float(q.get("open") or 0)
            cl = float(q.get("close") or 0)
            op_pct = round((op - pc) / pc * 100.0, 2) if op > 0 else 0.0
            if -3.0 <= op_pct < -0.3 and op > 0 and cl > 0:
                pnl = round((cl - op) / op * 100.0, 2)
                p2_shallow_rows.append({
                    "code": c, "name": str(it.get("name") or q.get("name") or c),
                    "open_pct": op_pct, "close_px": round(cl, 2), "est_pnl_pct": pnl,
                    "float_mv": it.get("float_mv"), "ov05": it.get("ov05"),
                    "bid_ask_ratio_5": it.get("bid_ask_ratio_5"), "auc_amt_wan": it.get("auc_amt_wan"),
                })

        dc_matched_dr = []
        for it in dc_items:
            c = str(it.get("code") or "").strip().zfill(6)
            q = extra_q.get(c)
            if not q or float(q.get("prev_close") or 0) <= 0:
                continue
            pc = float(q["prev_close"])
            op = float(q.get("open") or 0)
            cl = float(q.get("close") or 0)
            if op <= 0 or cl <= 0:
                continue
            op_pct = round((op - pc) / pc * 100.0, 2)
            tks = [str(x) for x in (it.get("tier_keys") or [])]
            in_abv = (("ABOVE_CHAMP" in tks) or ("ABOVE_ALLROUND" in tks)) and (1.5 <= op_pct <= 5.5)
            in_und = (("UNDER_CHAMP" in tks) or ("UNDER_RUNNER" in tks)) and (-7.0 <= op_pct <= -3.0)
            if not (in_abv or in_und):
                continue
            dc_matched_dr.append((it, c, q, op, cl, op_pct, in_abv))

        day_dc_cnt_dr = len(dc_matched_dr)
        for it, c, q, op, cl, op_pct, in_abv in dc_matched_dr:
            pnl = round((cl - op) / op * 100.0, 2)
            gr = list(it.get("gray_reasons") or [])
            if is_m1_retreat_dr and "[灰·弱市退潮]" not in gr:
                gr.insert(0, "[灰·弱市退潮]")
            if float(it.get("g60") or 0.0) > 35.0 and "[灰·高位g60>35%]" not in gr:
                gr.append("[灰·高位g60>35%]")
            gr = [("[灰·信号日炸板]" if g == "[灰·昨炸板套牢]" else g) for g in gr]
            if bool(it.get("yest_bomb", False)) and "[灰·信号日炸板]" not in gr:
                gr.append("[灰·信号日炸板]")
            _dc_mv_dr = float(it.get("dyn_mv_yi") or it.get("float_mv") or 0.0)
            if _dc_mv_dr > 80.0 and "[灰·重盘>80亿]" not in gr:
                gr.append("[灰·重盘>80亿]")
            _is_rwall_dr = bool(it.get("is_resonance_wall", False)) or (
                str(it.get("res1_type") or "").strip() in ("MULTI", "多源共振强墙")
                and 0.0 < float(it.get("dist_res_atr") if it.get("dist_res_atr") is not None else 99.0) < 1.0
            )
            if _is_rwall_dr and "[灰·共振强墙<1ATR]" not in gr:
                gr.append("[灰·共振强墙<1ATR]")
            if day_dc_cnt_dr <= 3 and "[灰·孤立日<=3只]" not in gr:
                gr.append("[灰·孤立日<=3只]")
            is_gr = len(gr) > 0
            rec_dc = {
                "code": c, "name": str(it.get("name") or q.get("name") or c),
                "side": "ABOVE" if in_abv else "UNDER",
                "open_pct": op_pct, "close_px": round(cl, 2), "est_pnl_pct": pnl,
                "is_gray": is_gr, "gray_reasons": gr,
                "bid_ask_ratio_5": it.get("bid_ask_ratio_5"), "auc_amt_wan": it.get("auc_amt_wan"),
            }
            if is_gr:
                p2_dc_gray_rows.append(rec_dc)
            else:
                p2_dc_clean_rows.append(rec_dc)
            p2_ob_snapshots.append({
                "date": review_date, "code": c, "pool": "DUAL_CORE_GRAY" if is_gr else "DUAL_CORE_CLEAN",
                "open_pct": op_pct, "est_pnl_pct": pnl,
                "bid_ask_ratio_5": it.get("bid_ask_ratio_5"), "auc_amt_wan": it.get("auc_amt_wan"),
            })
    except Exception as _p2_dr_err:
        print(f"[warn] 阶段二增量复盘追踪跳过: {_p2_dr_err}", flush=True)

    def _stat_p2(arr):
        n = len(arr)
        if n == 0:
            return {"count": 0, "win_rate_pct": 0.0, "avg_pnl_pct": 0.0}
        w = sum(1 for x in arr if float(x.get("est_pnl_pct") or 0) > 0)
        a = sum(float(x.get("est_pnl_pct") or 0) for x in arr) / n
        return {"count": n, "win_rate_pct": round(w / n * 100.0, 1), "avg_pnl_pct": round(a, 2)}

    _v525_hit_s = [x for x in sheet_rows if x.get("est_pnl_pct") != "" and x.get("v525_tier") == "S"]
    _v525_hit_def = [x for x in sheet_rows if x.get("est_pnl_pct") != "" and x.get("v525_tier") == "DEFENSE"]
    v525_split_tracking = {
        "s_tier": _stat_p2(_v525_hit_s),
        "defense_tier": _stat_p2(_v525_hit_def),
    }

    phase2_tracking = {
        "shallow_gold": {"summary": _stat_p2(p2_shallow_rows), "rows": p2_shallow_rows},
        "dual_core_highlight": {"summary": _stat_p2(p2_dc_clean_rows), "rows": p2_dc_clean_rows},
        "dual_core_gray": {"summary": _stat_p2(p2_dc_gray_rows), "rows": p2_dc_gray_rows},
        "micro_orderbook_snapshots": p2_ob_snapshots,
        "v525_split_tracking": v525_split_tracking,
    }

    payload = {
        "version": "V48.0_PURE_0925_M1_PLUS",
        "review_date": review_date,
        "generated_at": now_str,
        "e3_regime": e3_regime,
        "summary": {
            "total_tracked": len(sheet_rows),
            "hit_count": hit_cnt,
            "win_count": hit_wins,
            "win_rate_pct": win_rate,
            "avg_pnl_pct": avg_pnl,
            "sum_pnl_pct": sum_pnl,
        },
        "rows": sheet_rows,
        "v525_split_tracking": v525_split_tracking,
        "phase2_tracking": phase2_tracking,
    }

    latest_json = Path("docs/daily_review_latest.json")
    latest_json.parent.mkdir(parents=True, exist_ok=True)
    latest_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    hist_path = Path("docs/daily_review_history.json")
    hist = load_json_safe(hist_path, {"records": []})
    existing = [x for x in (hist.get("records") or []) if x.get("review_date") != review_date]
    existing = sheet_rows + existing
    hist["updated_at"] = now_str
    hist["records"] = existing[:400]
    hist_path.write_text(json.dumps(hist, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        f"### 📊 15:20 纯竞价自动复盘结算 ({review_date} · M1+={e3_regime})",
        f"- **结算时间**：{now_str}",
        f"- **昨选纯竞价统计**：共追踪 **{len(sheet_rows)}** 只 ｜ 纯竞价命中 **{hit_cnt}** 只 ｜ 日内收红率 **{win_rate:.1f}%** ｜ 平均 **{avg_pnl:+.2f}%**",
        "",
        "#### 明细清单（已自动准备回写 Google 表格账本）",
    ]
    if sheet_rows:
        for sr in sheet_rows:
            pnl_s = f"{sr['est_pnl_pct']:+.2f}%" if sr["est_pnl_pct"] != "" else "未入场"
            lines.append(
                f"- **{sr['name']} (`{sr['code']}`)** [{sr['strategy_line']}]：{sr['hit_label']} ｜ 开{sr['open_pct']:+.2f}% / 高{sr['high_pct']:+.2f}% / 收{sr['close_px']:.2f} ｜ 当日浮盈 **{pnl_s}**（{sr['review_note']}）"
            )
    else:
        lines.append("- 今日无昨选纯三线标的待结算。")

    sg_st = phase2_tracking["shallow_gold"]["summary"]
    dch_st = phase2_tracking["dual_core_highlight"]["summary"]
    dcg_st = phase2_tracking["dual_core_gray"]["summary"]
    lines.append("")
    lines.append("#### 🌊⚡ 阶段二增量复盘（浅水金矿 & 竞价双核高亮 vs 灰显对照 · 含微观盘口30日静默记录）")
    lines.append(f"- **🌊 浅水低开金矿**：命中 **{sg_st['count']}** 只 ｜ 日内收红率 **{sg_st['win_rate_pct']:.1f}%** ｜ 均盈 **{sg_st['avg_pnl_pct']:+.2f}%**")
    lines.append(f"- **⚡ 竞价双核·高亮区**：命中 **{dch_st['count']}** 只 ｜ 日内收红率 **{dch_st['win_rate_pct']:.1f}%** ｜ 均盈 **{dch_st['avg_pnl_pct']:+.2f}%**")
    lines.append(f"- **⚪ 竞价双核·灰显区**：命中 **{dcg_st['count']}** 只 ｜ 日内收红率 **{dcg_st['win_rate_pct']:.1f}%** ｜ 均盈 **{dcg_st['avg_pnl_pct']:+.2f}%**")
    _s_st = v525_split_tracking["s_tier"]
    _d_st = v525_split_tracking["defense_tier"]
    lines.append(f"- **🔥 V52.5·S级主攻分轨**：命中 **{_s_st['count']}** 只 ｜ 日内收红率 **{_s_st['win_rate_pct']:.1f}%** ｜ 均盈 **{_s_st['avg_pnl_pct']:+.2f}%**")
    lines.append(f"- **⚪ V52.5·防守观望对照**：命中 **{_d_st['count']}** 只 ｜ 日内收红率 **{_d_st['win_rate_pct']:.1f}%** ｜ 均盈 **{_d_st['avg_pnl_pct']:+.2f}%**")

    # 【明日 09:25 全池备战预告】：汇总明日 P1/P2/P3、竞价双核高亮与灰显、浅水金矿前 10 只、水下暗吸
    lines.append("")
    lines.append("#### 🎯 明日 09:25 全池备战预告（收盘真源直出）")
    try:
        tmrw_3l = []
        for r in (rows or []):
            c = str(r.get("code") or "").strip().zfill(6)
            if not c or c == "000000":
                continue
            fl = r.get("four_lines") or {}
            pri = str(fl.get("primary") or "")
            if pri not in ("P1_ZT_LOW", "P2_GAP_K3", "P4_QUAD_K3"):
                continue
            if fl.get("promoted_2b") or (pri == "P1_ZT_LOW" and int(fl.get("board_cnt") or r.get("board_cnt") or 0) >= 2):
                continue
            uv = r.get("unified_verdict") or {}
            if uv.get("is_blocked"):
                continue
            if str((r.get("lw_3layer") or {}).get("tier") or "") == "red":
                continue
            lbl, lo_p, hi_p = line_meta(pri)
            sc = int(round(_sf(uv.get("score_100"), _sf(fl.get("r0_score"), 0.0))))
            px_c = _sf(r.get("price"), 0.0)
            b_lo = round(px_c * (1.0 + lo_p / 100.0), 2) if px_c > 0 else 0.0
            b_hi = round(px_c * (1.0 + hi_p / 100.0), 2) if px_c > 0 else 0.0
            tmrw_3l.append((sc, f"{r.get('name', c)}(`{c}`)[{lbl}·{sc}分·收{px_c:.2f}·带{b_lo:.2f}~{b_hi:.2f}]"))
        tmrw_3l.sort(key=lambda x: x[0], reverse=True)
        if tmrw_3l:
            lines.append(f"- **🔥 明日纯三线备战（P1/P2/P3 共 {len(tmrw_3l)} 只）**：" + " ｜ ".join(x[1] for x in tmrw_3l[:10]))
        else:
            lines.append("- **🔥 明日纯三线备战（P1/P2/P3）**：今日收盘暂无合规纯三线备战标的。")

        dc_obj = data.get("auction_dual_core") or {}
        dc_all = dc_obj.get("items") or []
        dc_clean = [it for it in dc_all if not bool(it.get("is_gray", False))]
        dc_gray = [it for it in dc_all if bool(it.get("is_gray", False))]
        if dc_clean:
            dc_c_str = " ｜ ".join(
                f"{it.get('name', it.get('code'))}(`{str(it.get('code') or '').zfill(6)}`·{'/'.join(it.get('badges') or []) or '双核'}·收{_sf(it.get('price') or it.get('prev_close'), 0):.2f})"
                for it in dc_clean[:10]
            )
            lines.append(f"- **⚡ 明日 09:25 竞价双核·轻盘高亮区（≤80亿·{len(dc_clean)} 只·三线优先余槽给双核）**：{dc_c_str}")
        else:
            lines.append("- **⚡ 明日 09:25 竞价双核·高亮无风险区**：暂无候选。")
        if dc_gray:
            dc_g_str = " ｜ ".join(
                f"{it.get('name', it.get('code'))}(`{str(it.get('code') or '').zfill(6)}`·{''.join(it.get('gray_reasons') or ['灰显'])})"
                for it in dc_gray[:6]
            )
            lines.append(f"- **⚪ 明日竞价双核·灰显避险区（{len(dc_gray)} 只）**：{dc_g_str}")

        sg_all = data.get("shallow_gold_pool") or []
        if sg_all:
            def _dr_v526_tag(it_x):
                db_x = _sf(it_x.get("d_break"), 0.0)
                b1_s = "·B1止跌" if it_x.get("b1_stop") else ""
                ir_s = "·🔴铁板灰" if (it_x.get("d_break_is_iron") or db_x > 1.8) else (f"·Db{db_x:.2f}" if db_x > 0 else "")
                q_s = f"·{it_x.get('q_cn')}" if it_x.get("q_cn") else ""
                return f"{ir_s}{b1_s}{q_s}"
            def _sg_band_str(it_x):
                px_x = _sf(it_x.get("price"), 0.0)
                lo_x = _sf(it_x.get("buy_lo_px"), 0.0)
                hi_x = _sf(it_x.get("buy_hi_px"), 0.0)
                if px_x > 0 and (lo_x <= 0 or hi_x <= 0 or hi_x > px_x * 1.002 or lo_x > hi_x):
                    lo_x = round(px_x * 0.970, 2)
                    hi_x = round(px_x * 0.997, 2)
                return f"{lo_x:.2f}~{hi_x:.2f}"
            sg_str = " ｜ ".join(
                f"{it.get('name', it.get('code'))}(`{str(it.get('code') or '').zfill(6)}`·收{_sf(it.get('price'), 0):.2f}·带{_sg_band_str(it)}{_dr_v526_tag(it)})"
                for it in sg_all[:10]
            )
            lines.append(f"- **🌊 明日浅水低开金矿（前 {min(len(sg_all), 10)}/{len(sg_all)} 只 · -3.0%~-0.3% · 含B1止跌闸）**：{sg_str}")
        else:
            lines.append("- **🌊 明日浅水低开金矿**：暂无合规标的。")

        dk_all = data.get("dark_inflow_pool") or []
        if dk_all:
            dk_str = " ｜ ".join(
                f"{it.get('name', it.get('code'))}(`{str(it.get('code') or '').zfill(6)}`·收{_sf(it.get('price'), 0):.2f}·净入{_sf(it.get('total_inflow_wan'), 0):+.0f}万·Db{_sf(it.get('d_break'), 0):.2f}{'·B1' if it.get('b1_stop') else ''}{'·🔴铁板灰' if (it.get('d_break_is_iron') or _sf(it.get('d_break'), 0) > 1.8) else ''})"
                for it in dk_all[:8]
            )
            lines.append(f"- **🧲 明日水下暗吸优选（前 {min(len(dk_all), 8)}/{len(dk_all)} 只）**：{dk_str}")
        else:
            lines.append("- **🧲 明日水下暗吸优选**：暂无合规标的。")

        kw_all = data.get("kw_resonance_pool") or []
        if kw_all:
            kw_str = " ｜ ".join(
                f"{it.get('name', it.get('code'))}(`{str(it.get('code') or '').zfill(6)}`·收{_sf(it.get('price'), 0):.2f}·带{_sf(it.get('price'), 0)*0.950:.2f}~{_sf(it.get('price'), 0)*0.985:.2f}{'·⚪防守' if it.get('is_gray') else ''})"
                for it in kw_all[:8]
            )
            lines.append(f"- **🔑 明日关键词共振·真低开提纯（{len(kw_all)} 只 · -5.0%~-1.5%）**：{kw_str}")
        else:
            lines.append("- **🔑 明日关键词共振·真低开提纯**：暂无合规标的。")

        anll_all = data.get("anti_nuke_longleg_pool") or []
        if anll_all:
            anll_str = " ｜ ".join(
                f"{it.get('name', it.get('code'))}(`{str(it.get('code') or '').zfill(6)}`·{it.get('track_label', '反核/长腿')}·收{_sf(it.get('price'), 0):.2f}{'·⚪防守' if it.get('is_gray') else ''})"
                for it in anll_all[:8]
            )
            lines.append(f"- **💥🦵 明日急跌反核 & 低吸大长腿（{len(anll_all)} 只 · 强市-5%~+1% / 普市-5%~-1.5%）**：{anll_str}")
        else:
            lines.append("- **💥🦵 明日急跌反核 & 低吸大长腿**：暂无合规标的。")

        xs_all = data.get("xushi_tail_pool") or []
        xs_meta = data.get("xushi_tail_meta") if isinstance(data.get("xushi_tail_meta"), dict) else {}
        if xs_all:
            xs_mode = str(xs_meta.get("active_mode") or xs_all[0].get("active_mode") or "3模式")
            xs_str = " ｜ ".join(
                f"{it.get('name', it.get('code'))}(`{str(it.get('code') or '').zfill(6)}`·收{_sf(it.get('price'), 0):.2f}·底{_sf(it.get('low_px'), 0):.2f}{'·🛡️M3防守' if it.get('is_gray') else ''})"
                for it in xs_all[:6]
            )
            lines.append(f"- **🌊 14:50 尾盘蓄势 [{xs_mode}]（{len(xs_all)} 只 · 📌T+1未大涨不破底→拿至T+2高抛）**：{xs_str}")
        else:
            lines.append("- **🌊 14:50 尾盘蓄势（3模式）**：今日空仓/暂无合规标的。")

        # V56.3 Gemini 时效净噪公告排雷 × 15:20大白话盘后总复盘与明日剧本
        try:
            _root_dir = str(Path(__file__).resolve().parents[2])
            if _root_dir not in sys.path:
                sys.path.insert(0, _root_dir)
            import gemini_news_intel as _gni
            _gni.enrich_state_with_gemini_intel(data, force=(event_name != "push"), ttl_minutes=120)
            _gni_imap = data.get("gemini_intel_map") or {}
            _h_for_brief = load_json_safe(Path("holdings.json"), {})
            _ai_brief = _gni.generate_daily_ai_evening_brief(
                data,
                review_summary=payload.get("summary"),
                intel_map=_gni_imap,
                holdings_obj=_h_for_brief if isinstance(_h_for_brief, dict) else {},
            )
            if isinstance(_ai_brief, dict) and _ai_brief.get("brief_text"):
                payload["ai_evening_brief"] = _ai_brief
                try:
                    latest_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                except Exception:
                    pass
                _b_src = f"`{_ai_brief.get('model', 'Gemini')}`" if _ai_brief.get("source") == "gemini_api" else "`规则摘要`"
                _brief_block = (
                    f"\n#### 🤖 AI 15:20 大白话盘后复盘 & 明日剧本 ({_b_src})\n"
                    f"{_ai_brief['brief_text']}\n"
                    f"> 🎯 **明日09:25盯盘口令**：{_ai_brief.get('tomorrow_mantra', '')}"
                )
                lines.insert(3, _brief_block)
            _gni_md = _gni.format_gemini_intel_wechat_md(_gni_imap, max_lines=10)
            if _gni_md:
                lines.append("")
                lines.append(_gni_md)
        except Exception as _gni_e:
            lines.append(f"- ⚠️ Gemini 资讯排雷跳过: {_gni_e}")
    except Exception as _tmrw_err:
        lines.append(f"- ⚠️ 明日全池备战预告组装跳过: {_tmrw_err}")

    lines.append("\n> 👉 几分钟内中枢将自动把今日明细追加写入云盘《qt-8m4k9x 控盘台与自动复盘账本》并刷新累计胜率曲线。")
    report_md = "\n".join(lines) + "\n"
    Path("docs/daily_review_latest.txt").write_text(report_md, encoding="utf-8")
    print(report_md, flush=True)

    raw_token = os.environ.get("PUSHPLUS_TOKEN", "").strip()
    if raw_token and event_name != "push":
        title = f"📊 15:20纯竞价复盘({review_date})：命中{hit_cnt}只 胜率{win_rate:.0f}% 均{avg_pnl:+.2f}%"
        for tok in [t.strip() for t in raw_token.replace(";", ",").split(",") if t.strip()]:
            send_pushplus(tok, title, report_md)
    else:
        print("[info] 静默写入本地复盘报告（或未配置 PUSHPLUS_TOKEN）。", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(run_daily_review())
