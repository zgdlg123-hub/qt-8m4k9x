import datetime
import time
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.request

import core_v98 as v98
try:
    import requests
except Exception:
    requests = None
import laowang_engine as lw_eng
# V52.3 净仓自洁白名单（历史废弃旧文件已于 Phase 1 物理清零，严禁包含任何受保护个人数据文件与 .github/ 目录）
DEPRECATED_REPO_FILES = ()
PROTECTED_DATA_FILES = frozenset({
    "stock_pool.json", "holdings.json", "trade_ledger.json",
    "holdings_journal.json", "forward_5d_watch.json", "laowang_history.json",
    "hold_alert_state.json", "strategy_rules.json", "app_custom_icon.json", "docs/custom_app_icon.json", "docs/data.json", "docs/charts.json", "docs/daily_anchor_lite.json",
})


def purge_deprecated_repo_files() -> list:
    """V41.0 云端运行时自动清理已废弃的旧僵尸代码与旧账本（配合 system.yml git add -u 一键同步净仓）"""
    removed = []
    for rel_p in DEPRECATED_REPO_FILES:
        if (not rel_p) or rel_p.startswith(".github") or (".." in rel_p) or (rel_p in PROTECTED_DATA_FILES):
            continue
        if os.path.isfile(rel_p):
            try:
                os.remove(rel_p)
                removed.append(rel_p)
            except Exception as _rm_err:
                print(f"ℹ️ 跳过清理 {rel_p}: {_rm_err}", flush=True)
    if removed:
        print(f"🧹 [V41.0 自动净仓] 已物理清理 {len(removed)} 个历史废弃文件: {', '.join(removed)}", flush=True)
    return removed


def _get_s2_cfg_parts(_mod=None):
    r_s2 = v98.get_pool_rule("S2")
    p1_scr = (((v98.STRATEGY_RULES.get("four_lines") or {}).get("lines") or {}).get("P1_ZT_LOW") or {}).get("screener") or {}
    s2_g = {
        "min_price": float(p1_scr.get("min_price", 2.5)),
        "min_amt_wan": float(p1_scr.get("min_amt_wan", 5000.0)),
    }
    s2_c5 = {
        "default_exit_mode": str(r_s2.get("default_exit_mode", "M4")),
        "turnover_max": float(p1_scr.get("turn_max", 10.0)),
    }
    return {}, s2_g, s2_c5


def _is_mainboard_safe(code_str):
    c = str(code_str or "").strip()
    return len(c) == 6 and c.startswith(("600", "601", "603", "605", "000", "001", "002", "003"))



def _builtin_is_f05_report_mine_date(date_str: str) -> bool:
    s = str(date_str or "").strip()
    if len(s) < 10:
        return False
    md = s[5:10]
    return ("04-15" <= md <= "04-30") or ("08-20" <= md <= "08-31") or ("10-20" <= md <= "10-31")


def _builtin_eval_f05_lock(df_ohlcv, code, name, float_mv=0.0, free_turnover_pct=None, sh_bull20=True, sh_ma60_safe=True, mkt_up_ok=True, nuke_safe=True, f05_exit_mode="M4"):
    """V41.0 原生首板纯锁 F05 引擎（零外部僵尸模块依赖，100%读取 strategy_rules.json 单一真源）"""
    if df_ohlcv is None or len(df_ohlcv) < 65:
        return []
    c = df_ohlcv["close"].to_numpy(dtype=float)
    h = df_ohlcv["high"].to_numpy(dtype=float)
    l = df_ohlcv["low"].to_numpy(dtype=float)
    v = df_ohlcv["vol"].to_numpy(dtype=float)
    a = df_ohlcv["amount"].to_numpy(dtype=float)
    ci, hi, li, prev_c = float(c[-1]), float(h[-1]), float(l[-1]), float(c[-2])
    if prev_c <= 0 or ci <= 0:
        return []
    zt_px = int(prev_c * 1.1 * 100.0 + 0.5 + 1e-8) / 100.0
    is_zt = (ci >= zt_px - 1e-4) and (abs(ci - hi) < 1e-4)
    is_flat = abs(hi - li) <= max(0.01, ci * 0.001)
    if (not is_zt) or is_flat:
        return []
    if len(c) >= 3 and c[-3] > 0:
        prev_zt = int(c[-3] * 1.1 * 100.0 + 0.5 + 1e-8) / 100.0
        prev_pct_v = (c[-2] - c[-3]) / max(c[-3], 1e-6) * 100.0
        if (c[-2] >= prev_zt - 1e-4 and abs(c[-2] - h[-2]) < 1e-4) or prev_pct_v >= 9.5:
            return []
    if len(c) >= 4 and c[-4] > 0:
        p2_pct_v = (c[-3] - c[-4]) / max(c[-4], 1e-6) * 100.0
        if p2_pct_v >= 9.5 and abs(c[-3] - h[-3]) <= max(0.02, c[-3] * 0.002):
            return []
    d_last = str(df_ohlcv["date"].iloc[-1]) if "date" in df_ohlcv.columns else ""
    if _builtin_is_f05_report_mine_date(d_last):
        return []
    amt_wan = float(a[-1]) / 10000.0
    _p1_min_a = float((((v98.STRATEGY_RULES.get('four_lines') or {}).get('lines') or {}).get('P1_ZT_LOW') or {}).get('screener', {}).get('min_amt_wan', 4000.0))
    if amt_wan < _p1_min_a or (float_mv > 0 and float_mv < 16.0):
        return []
    ma20 = float(c[-20:].mean())
    if ci < ma20:
        return []
    hi250 = float(h[-250:].max()) if len(h) >= 60 else hi
    lo250 = float(l[-250:].min()) if len(l) >= 60 else li
    p250 = (ci - lo250) / max(hi250 - lo250, 0.01) * 100.0
    llv60 = float(l[-60:].min()) if len(l) >= 60 else li
    g60 = ((ci - llv60) / max(llv60, 0.01) * 100.0)
    tn = float(free_turnover_pct) if (free_turnover_pct is not None and float(free_turnover_pct) > 0) else 5.0
    if not (float((((v98.STRATEGY_RULES.get("four_lines") or {}).get("lines") or {}).get("P1_ZT_LOW") or {}).get("screener", {}).get("turn_min", 3.0)) <= tn <= float((((v98.STRATEGY_RULES.get("four_lines") or {}).get("lines") or {}).get("P1_ZT_LOW") or {}).get("screener", {}).get("turn_max", 10.0)) and p250 <= 68.0 and g60 <= float((((v98.STRATEGY_RULES.get("four_lines") or {}).get("lines") or {}).get("P1_ZT_LOW") or {}).get("screener", {}).get("gain60_max", 25.0))):
        return []
    up_v = [float(v[k]) for k in range(len(c) - 10, len(c)) if c[k] >= c[k - 1]]
    dn_v = [float(v[k]) for k in range(len(c) - 10, len(c)) if c[k] < c[k - 1]]
    udv10 = (sum(up_v) / len(up_v)) / max((sum(dn_v) / len(dn_v)) if dn_v else 1.0, 1.0) if up_v else 1.0
    if udv10 < 1.25:
        return []
    score = round(min(96.0, max(82.0, 86.0 + (3.0 if 6.0 < tn <= 10.0 else 1.5) + min(udv10 - 1.0, 1.5) * 3.0 - max(0.0, p250 - 45.0) * 0.12)), 1)
    r_s2 = v98.get_pool_rule("S2")
    lim_px = round(ci * v98._pct_to_ratio(r_s2["limit_buy_pct"]), 2)
    stop_px = round(lim_px * v98._pct_to_ratio(r_s2["stop_pct"]), 2)
    return [{
        "cond_id": "COND_F05_LOCK",
        "code": str(code).strip(),
        "name": str(name or code),
        "close": round(ci, 2),
        "score": score,
        "final_score": score,
        "sub_tag": "F05_LOCK_BUILTIN",
        "turnover_pct": round(tn, 2),
        "pos_250": round(p250, 1),
        "gain60": round(g60, 1),
        "udv10": round(udv10, 2),
        "stop_hard_px": stop_px,
        "exit_mode": f05_exit_mode,
    }]


def _s2_eval_two_conditions(**kwargs):
    return _builtin_eval_f05_lock(
        df_ohlcv=kwargs.get("df_ohlcv"),
        code=kwargs.get("code"),
        name=kwargs.get("name"),
        float_mv=float(kwargs.get("float_mv") or 0.0),
        free_turnover_pct=kwargs.get("free_turnover_pct"),
        sh_bull20=bool(kwargs.get("sh_bull20", True)),
        sh_ma60_safe=bool(kwargs.get("sh_ma60_safe", True)),
        mkt_up_ok=bool(kwargs.get("mkt_up_ok", True)),
        nuke_safe=bool(kwargs.get("nuke_safe", True)),
        f05_exit_mode=str(kwargs.get("f05_exit_mode") or F05_EXIT_MODE),
    )


def _s2_eval_hist_dark_3d(cond_id, recent3):
    return {"passed": True, "summary": "暗盘历史无异常", "days": len(recent3 or [])}


def _s2_rank_candidates(hits_list):
    arr = list(hits_list or [])
    arr.sort(key=lambda h: float((h or {}).get("final_score") or (h or {}).get("score") or 0.0), reverse=True)
    return arr


def _s2_get_manifest():
    r_s2 = v98.get_pool_rule("S2")
    return {
        "strategy_id": "sys2_v193",
        "room_name": "🔷 首板纯锁",
        "room_short": "首板纯锁",
        "room_desc": f"V41.0 首板纯锁狙击（次日09:25挂{r_s2['limit_buy_pct']:.1f}%深水低吸）",
        "quick_guide": [f"仅做非一字首板；次日09:25挂{r_s2['limit_buy_pct']:.1f}%低吸，高开>{r_s2['chase_ban_pct']:+.1f}%或低开<{r_s2['buy_floor_pct']:.1f}%弃；破{r_s2['stop_pct']:.1f}%硬损。"],
        "chart_kind": "sys2_4charts",
    }


def _builtin_build_sys2_card(df_ohlcv, q, saved_hits=None, is_t1_watch=False, sig_close=0.0, is_holding=False, hold_info=None, sys2_gate=None):
    cur_px = float((q or {}).get("close") or (q or {}).get("price") or 0.0)
    hits = list(saved_hits or [])
    if (not hits) and (not is_t1_watch) and df_ohlcv is not None and len(df_ohlcv) >= 65:
        hits = _builtin_eval_f05_lock(
            df_ohlcv=df_ohlcv,
            code=str((q or {}).get("code") or ""),
            name=str((q or {}).get("name") or ""),
            float_mv=float((q or {}).get("float_mv") or (q or {}).get("mv") or 0.0),
            free_turnover_pct=(float(q.get("turnover")) if (q and float(q.get("turnover") or 0) > 0) else None),
        )
    matched = bool(hits)
    best = hits[0] if matched else {}
    sc = float(best.get("final_score") or best.get("score") or 0.0) if matched else 0.0
    ref_c = float(sig_close) if (is_t1_watch and float(sig_close or 0) > 0) else cur_px
    r_s2 = v98.get_pool_rule("S2")
    b_flr = round(ref_c * v98._pct_to_ratio(r_s2["buy_floor_pct"]), 2) if ref_c > 0 else 0.0
    b_lim = round(ref_c * v98._pct_to_ratio(r_s2["limit_buy_pct"]), 2) if ref_c > 0 else 0.0
    b_ban = round(ref_c * v98._pct_to_ratio(r_s2["chase_ban_pct"]), 2) if ref_c > 0 else 0.0
    stp = round(b_lim * v98._pct_to_ratio(r_s2["stop_pct"]), 2) if b_lim > 0 else 0.0
    s_lo = round(b_lim * v98._pct_to_ratio(r_s2["be_arm_pct"]), 2) if b_lim > 0 else 0.0
    s_hi = round(b_lim * v98._pct_to_ratio(r_s2["tp_cap_pct"]), 2) if b_lim > 0 else 0.0
    ruler = {
        "mode": "holding" if is_holding else ("t1_buy" if is_t1_watch else "t0_plan"),
        "title": f"🔷 首板纯锁价格尺（基准 {ref_c:.2f} · 现价 {cur_px:.2f}）",
        "stage": f"🎯 首板纯锁命中 · 挂{r_s2['limit_buy_pct']:.1f}%深吸" if matched else "🔎 未命中首板纯锁",
        "cur_px": cur_px, "stop_line": stp, "buy_lo": b_flr, "buy_hi": b_lim,
        "target_buy_px": b_lim, "sell_lo": s_lo, "sell_hi": s_hi,
        "items": [
            {"key": "stop", "label": f"🔴 硬止损({r_s2['stop_pct']:.1f}%)", "price": stp, "copy": f"{stp:.2f}", "tone": "bad"},
            {"key": "dip_lo", "label": f"🟢 深水挂吸({r_s2['limit_buy_pct']:.1f}%)", "price": b_lim, "copy": f"{b_lim:.2f}", "tone": "good"},
            {"key": "dip_hi", "label": f"🚫 高开弃买({r_s2['chase_ban_pct']:+.1f}%)", "price": b_ban, "copy": f"{b_ban:.2f}", "tone": "warn"},
            {"key": "tp", "label": f"🎯 保本/高抛(+{r_s2['be_arm_pct']:.1f}%)", "price": s_lo, "copy": f"{s_lo:.2f}", "tone": "hi"},
        ],
    }
    g_lvl = str((sys2_gate or {}).get("f05_gate_level") or "GREEN").upper()
    if not matched:
        st, tone, hl, pos = "NO_MATCH", "wait", "🔎 暂未触发首板纯锁信号", 0
        act = "当前非低位首板纯锁形态，切回四线作战台查看。"
    elif g_lvl == "RED":
        st, tone, hl, pos = "MACRO_LOCK", "stop", "🔴 首板大盘红锁停手", 0
        act = "个股触发首板纯锁，但大盘总闸亮红锁，严格停手。"
    else:
        pos = 10 if g_lvl == "YELLOW" else int(r_s2.get("pos_pct_default", 20))
        st = "T1_WAIT_DIP" if is_t1_watch else "T0_READY"
        tone = "warn" if g_lvl == "YELLOW" else "wait"
        _day_lbl = "今日09:25" if is_t1_watch else "明09:25"
        hl = f"🔷 首板纯锁过关 · {_day_lbl}挂{r_s2['limit_buy_pct']:.1f}%({b_lim:.2f})深吸({pos}%仓)"
        act = f"{_day_lbl}挂 {b_lim:.2f}({r_s2['limit_buy_pct']:.1f}%) 深水低吸，高开>{b_ban:.2f}或破{b_flr:.2f}弃买，破{stp:.2f}硬损。"
    return {
        "strategy_id": "sys2_v193", "room_name": "🔷 首板纯锁",
        "tier_icon": "🔷", "tier_cn": "首板纯锁·F05" if matched else "未命中首板",
        "priority": 2 if matched else 9, "matched": matched, "cond_id": "COND_F05_LOCK" if matched else "",
        "score": sc, "status": st, "tone": tone, "allow_buy": bool(matched and is_t1_watch and g_lvl != "RED"),
        "show_position": bool(matched and pos > 0), "suggested_pos_pct": pos,
        "headline": hl, "ruler": ruler, "sys2_hits": hits, "sys2_chart": {},
        "plain_diag": {"status_line": hl, "money_line": "按明暗盘实时排雷", "action_line": act},
    }


def _s2_analyze_card(**kwargs):
    return _builtin_build_sys2_card(
        df_ohlcv=kwargs.get("df_ohlcv"),
        q=kwargs.get("q"),
        saved_hits=kwargs.get("saved_hits"),
        is_t1_watch=bool(kwargs.get("is_t1_watch", False)),
        sig_close=float(kwargs.get("sig_close") or 0.0),
        is_holding=bool(kwargs.get("is_holding", False)),
        hold_info=kwargs.get("hold_info"),
        sys2_gate=kwargs.get("sys2_gate"),
    )

# ==============================================================================
# V19.3 插件式双引擎同步调度底盘 (watch_dashboard.py)
# 20人顶级实战投研委员会工程定案（彻底解耦、绝不打架、零写死策略阈值）：
# 1) 共享单次拉取：全主板行情快照与日K线只拉一次，同时喂给「🏆四核波段」与「🔷首板与起爆」
# 2) 插件自描述：两套策略各自独立生成裁决卡片、专属5图数据、专属价格标尺与专属退出规则
# 3) 老王全周期统筹：自动持久化 laowang_history.json，为四核输出三层透视、为V19.3输出3日暗盘与分钟差分
# 4) 严禁自动删票：两套元数据物理隔离，所有清理完全由用户手动控制（卖出平仓由前端原子化移出）
# ==============================================================================

POOL_FILE = "stock_pool.json"
HOLDINGS_FILE = "holdings.json"
LEDGER_FILE = "trade_ledger.json"
LW_HISTORY_FILE = lw_eng.HISTORY_FILE
DIAG_REQ_FILE = "diag_req.json"
HTML_OUT = "docs/index.html"
DATA_OUT = "docs/data.json"
CHARTS_OUT = "docs/charts.json"
DAILY_ANCHOR_LITE_OUT = "docs/daily_anchor_lite.json"
XUSHI_401_BASE_OUT = "docs/xushi_401_base.json"
TEMPLATE_FILE = "dashboard_template.html"

GITHUB_REPO = os.environ.get("GITHUB_REPOSITORY", "").strip()
EVENT_NAME = os.environ.get("GITHUB_EVENT_NAME", "manual").strip()
RUN_MODE = os.environ.get("RUN_MODE", "watch_only").strip() or "watch_only"
SINGLE_CODE_RAW = os.environ.get("SINGLE_CODE", "").strip()
FORCE_FULL_RECALC = v98.env_flag("FORCE_FULL_RECALC", False)
CLEAR_OLD_AUTO = v98.env_flag("CLEAR_OLD_AUTO", True)
USE_SYS1 = v98.env_flag("USE_SYS1", True)
# P1首板回踩/首板纯锁已下架停用
USE_SYS2 = False
USE_SYS3 = v98.env_flag("USE_SYS3", True)
V19_RISK_MODE = os.environ.get("RISK_MODE", os.environ.get("V19_RISK_MODE", "conservative")).strip().lower()
F05_EXIT_MODE = (os.environ.get("F05_EXIT_MODE") or _get_s2_cfg_parts()[2]["default_exit_mode"] or "M4").strip().upper()

FATAL_RISK_CODES = {1, 2, 3, 4, 5, 6, 7, 8, 13, 14, 26}
V14_MIN_TECH_SCORE = 30
# V26.2 6年453万根日线实测定版：全量纳入四核1~4级(低灯/底转启 · 正交高频启 · 强突深水 · 封神纯启)，永久淘汰0期望GONG_6L
V19_TIER1_POOLS = ("LOW_QI", "DI_TO_QI", "ORTHO_QI", "TU_DEEP", "TU_6L", "PRIME_QI")
V19_VALID_POOLS = ("LOW_QI", "DI_TO_QI", "ORTHO_QI", "TU_DEEP", "TU_6L", "PRIME_QI", "GAP_SANCTUARY")
V19_MIN_TOTAL_SCORE = {
    "LOW_QI": 48, "DI_TO_QI": 48, "ORTHO_QI": 50, "TU_DEEP": 48, "TU_6L": 48, "PRIME_QI": 48,
    "KW_RES": 60, "BOX_BREAK": 60, "COIL_PREP": 46, "GAP_SANCTUARY": 52,
}

# V26.2 UI 全面去“老王”净化器（仅净化展示文案字符串，绝不改字典键名与内部接口名）
_UI_LW_REPL_PAIRS = [
    ("尚未验证老王明暗盘", "尚未刷新明暗盘资金"),
    ("尚未验老王明暗盘", "尚未刷新明暗盘资金"),
    ("未验老王，绝不定好坏", "未刷明暗盘，绝不定好坏"),
    ("未验老王", "未刷明暗盘"),
    ("尚未验老王", "尚未刷明暗盘"),
    ("待验老王", "待刷明暗盘"),
    ("先点⚡验老王", "先点⚡一键刷新暗盘"),
    ("点⚡验老王", "点⚡刷新暗盘"),
    ("一键更新老王", "一键刷新暗盘"),
    ("复验老王", "复刷暗盘"),
    ("验老王", "刷暗盘"),
    ("查老王明暗盘", "刷新明暗盘"),
    ("老王明暗盘", "明暗盘资金"),
    ("老王暗盘", "暗盘资金"),
    ("老王定量诊断", "明暗盘定量诊断"),
    ("老王资金", "明暗盘资金"),
    ("老王主力", "明暗盘主力"),
    ("老王异常出逃", "暗盘异常出逃"),
    ("老王出逃", "暗盘出逃"),
    ("老王暂弱", "明暗盘暂弱"),
    ("老王偏弱", "明暗盘偏弱"),
    ("老王健康", "明暗盘健康"),
    ("老王翻红", "暗盘翻红"),
    ("老王正常洗盘", "明暗盘正常洗盘"),
    ("老王净流入", "明暗盘净流入"),
    ("老王已验", "明暗盘已刷"),
    ("老王验资", "明暗盘验资"),
    ("待查老王", "待刷暗盘"),
    ("以老王为准", "以明暗盘为准"),
    ("老王", "明暗盘"),
]

def scrub_ui_laowang_text_py(s: str) -> str:
    if not isinstance(s, str) or "老王" not in s:
        return s
    out = s
    for a, b in _UI_LW_REPL_PAIRS:
        if a in out:
            out = out.replace(a, b)
    return out

def scrub_ui_laowang_deep_py(obj):
    if isinstance(obj, str):
        return scrub_ui_laowang_text_py(obj)
    if isinstance(obj, list):
        return [scrub_ui_laowang_deep_py(x) for x in obj]
    if isinstance(obj, dict):
        return {k: scrub_ui_laowang_deep_py(v) for k, v in obj.items()}
    return obj


def build_three_system_priority_meta_py(res: dict, sys1_card: dict, sys2_card: dict, diag_6d: dict, turn_val=None) -> dict:
    """V26.2 三大选股体系统一优先级分级 + 6年实测胜率与回撤率标签"""
    pt = str((res or {}).get("pool_type") or (res or {}).get("pool") or "DIAG")
    # 1) V27.5 485万根实测四核 1~4 级
    s1_map = {
        "LOW_QI":   {"rank": 1, "badge": "🥇四核1级·精锐", "win": "55.4~60.3%", "dd": "6年+104% · 回撤-6.6%", "pf": "2.35"},
        "DI_TO_QI": {"rank": 1, "badge": "🥇四核1级·精锐", "win": "60.0%", "dd": "单笔+1.75% · PF2.36", "pf": "2.36"},
        "ORTHO_QI": {"rank": 2, "badge": "🥈四核2级·正交启", "win": "42.3~48.6%", "dd": "6年+111.8% · 4日撑压", "pf": "1.13"},
        "TU_DEEP":  {"rank": 3, "badge": "🥉四核3级·强突", "win": "51.4%", "dd": "回撤-4.6% · PF1.60", "pf": "1.60"},
        "TU_6L":    {"rank": 3, "badge": "🥉四核3级·强突", "win": "51.4%", "dd": "回撤-4.6% · PF1.60", "pf": "1.60"},
        "PRIME_QI": {"rank": 4, "badge": "🏅四核4级·补位", "win": "55.8%", "dd": "回撤-6.6%", "pf": "1.90"},
    }
    s1_p = s1_map.get(pt)

    # 2) 超短圣杯 1~3 级
    d6 = diag_6d or {}
    pre3 = int(d6.get("pre_total") or 0)
    is_zmb = bool(d6.get("is_zombie", False))
    is_loss = bool((res or {}).get("is_loss", False))
    s3_p = None
    if (not is_zmb) and pre3 >= 80:
        if pre3 >= 84:
            s3_p = {"rank": 3, "badge": "⚠️圣杯3级·死水警戒", "win": "48.8%", "dd": "期望-0.16% · 禁重仓", "pf": "0.87"}
        elif bool(d6.get("is_stable")):
            s3_p = {"rank": 1, "badge": "🥇圣杯1级·最强", "win": "61.9%~67.5%", "dd": "回撤-5.7% · 卡玛3.88", "pf": "3.29"}
        else:
            s3_p = {"rank": 2, "badge": "🥈圣杯2级·次强", "win": "55.7%~67.3%", "dd": "回撤-11.2% · 轻仓弹性", "pf": "1.81"}

    # 3) V27.5 485万根实测首板纯锁 1~3 级（修正：6~10%活跃换手6/6年正·PF3.95为头号强龙！）
    s2_p = None
    if isinstance(sys2_card, dict) and sys2_card.get("matched"):
        sc2 = float(sys2_card.get("score") or 0.0)
        tn = v98.to_float(turn_val, v98.to_float((res or {}).get("turn"), 5.0))
        if sc2 >= 93.0 or (0.0 < tn < 3.0):
            s2_p = {"rank": 3, "badge": "⚠️首板3级·过热避坑", "win": "20.0%", "dd": "过热>=93分均亏-0.96%", "pf": "0.56"}
        elif 6.0 < tn <= 10.0 and sc2 >= 85.0:
            s2_p = {"rank": 1, "badge": "🥇首板1级·活跃强龙", "win": "54.2%", "dd": "均+3.76% · PF3.95 · 6/6正", "pf": "3.95"}
        elif 3.0 <= tn <= 6.0 and sc2 >= 85.0:
            s2_p = {"rank": 1, "badge": "🥇首板1级·低换稳健", "win": "52.4%", "dd": "挂-2.5%深吸 · 回撤-3.3% · 6/6正", "pf": "2.69"}
        else:
            s2_p = {"rank": 2, "badge": "🥈首板2级·补位(轻仓)", "win": "47.9%", "dd": "挂-2.5%深吸 · 轻仓20%", "pf": "2.04"}

    return {"s1": s1_p, "s2": s2_p, "s3": s3_p}

SECTOR_ALIAS_GROUPS = [
    ("房地产", "房地产开发", "房地产服务"),
    ("白酒", "酿酒行业", "酿酒"),
    ("煤炭", "煤炭开采", "煤炭开采加工", "煤炭行业", "焦炭"),
    ("电池", "能源金属", "锂电池", "新能源"),
    ("元件", "电子元件", "消费电子", "光学光电子", "半导体", "电子"),
    ("电力", "电力行业", "公用事业", "电网设备"),
    ("银行", "国有大型银行", "股份制银行", "城商行"),
    ("工业金属", "小金属", "有色金属", "贵金属", "金属新材料"),
    ("通信设备", "通信服务", "通讯行业", "通信"),
    ("计算机设备", "计算机应用", "IT服务", "软件开发", "互联网服务"),
    ("文化传媒", "影视院线", "传媒", "游戏", "广告营销"),
    ("证券", "多元金融", "保险", "券商"),
    ("医疗服务", "医药商业", "化学制药", "生物制品", "中药", "医疗器械"),
    ("通用设备", "专用设备", "机械设备", "自动化设备", "工程机械"),
    ("汽车整车", "汽车零部件", "汽车服务", "交运设备"),
    ("化学制品", "化学原料", "农化制品", "塑料", "化工"),
    ("油气开采", "石油行业", "石油石化", "燃气"),
    ("军工", "航天航空", "国防军工", "船舶制造"),
]

INVALID_IND_SET = {"", "主板", "沪深主板", "深市主板", "沪市主板", "待识别", "未知", "精准宽基", "其他", "-", "--"}


def _clean_sec_name(s):
    return re.sub(r"[ⅠⅡ\s]", "", str(s or "")).replace("行业", "").strip()


def _match_sector_name(ind_name, sec_name):
    a = _clean_sec_name(ind_name)
    b = _clean_sec_name(sec_name)
    if len(a) < 2 or len(b) < 2:
        return False
    if a == b or (a in b) or (b in a):
        return True
    for grp in SECTOR_ALIAS_GROUPS:
        ha = any((_clean_sec_name(k) == a or _clean_sec_name(k) in a or a in _clean_sec_name(k)) for k in grp)
        hb = any((_clean_sec_name(k) == b or _clean_sec_name(k) in b or b in _clean_sec_name(k)) for k in grp)
        if ha and hb:
            return True
    return False


def calc_sh_macro_lines(idx_map, sh_close, market_breadth=None, now_bj=None):
    """独立计算系统二 V19.3 所需的全部大盘与情绪总闸"""
    dates = sorted(idx_map.keys())
    closes = [float(idx_map[d][4]) for d in dates if float(idx_map[d][4] or 0) > 0]
    cur_c = float(sh_close or (closes[-1] if closes else 0.0))
    if len(closes) < 20:
        sh_ma20, sh_bull20, sh_ma60, sh_above60, ma20_slope = cur_c, True, cur_c, True, 0.0
    else:
        sh_ma20 = sum(closes[-20:]) / 20.0
        sh_bull20 = bool(cur_c >= sh_ma20)
        if len(closes) >= 25:
            prev5 = sum(closes[-25:-5]) / 20.0
            ma20_slope = ((sh_ma20 - prev5) / prev5 * 100.0) if prev5 > 0 else 0.0
        else:
            ma20_slope = 0.0
        if len(closes) >= 60:
            sh_ma60 = sum(closes[-60:]) / 60.0
            sh_above60 = bool(cur_c >= sh_ma60)
        else:
            sh_ma60 = sh_ma20
            sh_above60 = sh_bull20

    sh_ma60_safe = bool(sh_above60 and (ma20_slope >= -0.40))
    mb = market_breadth or {}
    up_r = v98.to_float(mb.get("up_ratio"), 50.0)
    ma3_r = v98.to_float(mb.get("ma3_up_ratio"), up_r)
    dt_cnt = int(mb.get("dt_cnt_nonst") if mb.get("dt_cnt_nonst") is not None else (mb.get("dt_cnt") or 0))
    # V26.2 分策略独立星期闸：首板避周一买(-0.68%)，四核避周五买(42.1%)，超短圣杯不禁周五(周四PF4.08/周五PF4.16)！
    if now_bj is not None:
        _hm = now_bj.hour * 60 + now_bj.minute
        _wd = now_bj.weekday()
        is_mon_buy_block = (_wd == 0 and _hm < 15 * 60) or (_wd == 4 and _hm >= 15 * 60) or (_wd in (5, 6))
    else:
        is_mon_buy_block = False
    is_hard_freeze = bool((bool(mb.get("is_freeze", False)) and up_r < 35.0) or (up_r < 30.0))
    _sg2 = v98.STRATEGY_RULES.get("sentiment_gate") or {}
    _dt_red_s2 = int(_sg2.get("dt_cnt_red_min", 21))
    _dt_yel_s2 = int(_sg2.get("dt_cnt_yellow_min", 9))
    _zp_yel_s2 = float(_sg2.get("zt_prem_yellow_min", -1.0))
    _zp_val_s2 = v98.to_float(mb.get("zt_prev_prem"), 0.0) if mb.get("zt_prev_prem") is not None else None
    nuke_safe = bool(dt_cnt < _dt_red_s2)
    mkt_up_ok = bool((up_r >= 45.0) and (ma3_r >= 45.0) and (not is_mon_buy_block))
    s3_mkt_up_ok = bool((not is_hard_freeze) and (up_r >= 40.0))

    # V26.4 两档分色首板总闸：🔴红锁(破20日线/冰点/跌停>=25) vs 🟡黄灯(未站60日线/广度30~45%/周一限行，减半仓可做)
    f05_hard = []
    if not sh_bull20:
        f05_hard.append("上证跌破20日线") if bool((v98.STRATEGY_RULES.get("macro_gate_v48") or {}).get("require_index_ma20", False)) else None
    if is_hard_freeze:
        f05_hard.append(f"市场冰点普跌(仅涨{up_r:.1f}%)") if bool((v98.STRATEGY_RULES.get("macro_gate_v48") or {}).get("freeze_hard_stop", False)) else None
    if not nuke_safe:
        f05_hard.append(f"跌停达{dt_cnt}家情绪崩盘")
    f05_warn = []
    if sh_bull20 and (not sh_above60):
        f05_warn.append("上证未站稳60日线")
    if (not is_hard_freeze) and (up_r < 45.0 or ma3_r < 45.0):
        f05_warn.append(f"广度略低于45%(当前涨{up_r:.1f}%)")
    if nuke_safe and dt_cnt >= _dt_yel_s2:
        f05_warn.append(f"跌停{dt_cnt}家退潮警戒(建议半仓)")
    if (_zp_val_s2 is not None) and (_zp_val_s2 < _zp_yel_s2):
        f05_warn.append(f"昨涨停溢价{_zp_val_s2:+.1f}%接力偏弱(建议半仓)")
    if is_mon_buy_block:
        f05_warn.append("周一首板接力偏弱(建议半仓)")
    f05_level = "RED" if f05_hard else ("YELLOW" if f05_warn else "GREEN")
    f05_allow = (f05_level != "RED")

    sh_ret20 = round((cur_c / closes[-21] - 1.0) * 100.0, 2) if len(closes) >= 21 and closes[-21] > 0 else 0.0
    sh_ret60 = round((cur_c / closes[-61] - 1.0) * 100.0, 2) if len(closes) >= 61 and closes[-61] > 0 else 0.0
    return {
        "sh_ma20": round(sh_ma20, 2),
        "sh_bull20": sh_bull20,
        "sh_ma60": round(sh_ma60, 2),
        "sh_above60": sh_above60,
        "sh_ma20_slope_pct": round(ma20_slope, 2),
        "sh_ma60_safe": sh_ma60_safe,
        "sh_ret20": sh_ret20,
        "sh_ret60": sh_ret60,
        "mkt_up_ok": mkt_up_ok,
        "s3_mkt_up_ok": s3_mkt_up_ok,
        "is_mon_buy_block": is_mon_buy_block,
        "nuke_safe": nuke_safe,
        "f05_gate_level": f05_level,
        "f05_hard_reasons": f05_hard,
        "f05_warn_reasons": f05_warn,
        "f05_caution": (f05_level == "YELLOW"),
        "f05_gate_ok": f05_allow,
        "f01_gate_ok": False,
    }


WEAK_IND_KEYWORDS_V476 = ("机械", "电子器件")


def is_weak_industry_v476_py(ind: str) -> bool:
    s = str(ind or "").strip()
    return any(k in s for k in WEAK_IND_KEYWORDS_V476)


def eval_e3_emotion_gate_py(trade_date: str, market_breadth: dict, br_hist: list) -> dict:
    """
    V47.6+ E3 情绪总闸（6年384组全主板样本外盲测总冠军 C2_V0_H0_E3 · 6/6年全红 · MaxDD -16.6%）：
    - 优先读取 market_data_vault/market_breadth_6y.parquet 补齐近5日完整宽度序列
    - CLIMAX3（连续3日上涨>=58%或涨停>=60）：停买防接最后一棒（6年盲测PF仅0.42）
    - ICE_BREAK（前1~3日曾现冰点/跌停>=20/涨比<=32% 且今日转暖涨比>=45%&跌停<15）：优先重拳出击
    - RETREAT（跌停>=15或涨比<35% 且非冰点破局）：退潮期空仓防守
    """
    hist_map = {}
    try:
        v_bp = os.path.join(os.environ.get("DWL_VAULT_DIR", "market_data_vault"), "market_breadth_6y.parquet")
        if os.path.isfile(v_bp):
            _bdf = v98.pd.read_parquet(v_bp)
            if _bdf is not None and len(_bdf) > 0:
                _bdf = _bdf.sort_values("date").tail(10)
                for _r in _bdf.to_dict(orient="records"):
                    _d = str(_r.get("date") or "")[:10]
                    if _d:
                        hist_map[_d] = {
                            "date": _d,
                            "up_ratio": v98.to_float(_r.get("up_ratio"), 50.0),
                            "dt_cnt": int(v98.to_float(_r.get("dt_cnt"), 0.0)),
                            "zt_cnt": int(v98.to_float(_r.get("zt_cnt"), 0.0)),
                            "is_ice_point": bool(_r.get("is_ice_point", False)),
                        }
    except Exception:
        pass

    for _b in (br_hist or []):
        if isinstance(_b, dict) and _b.get("date"):
            _d = str(_b["date"])[:10]
            _old = hist_map.get(_d) or {}
            hist_map[_d] = {
                "date": _d,
                "up_ratio": v98.to_float(_b.get("up_ratio"), _old.get("up_ratio", 50.0)),
                "dt_cnt": int(v98.to_float(_b.get("dt_cnt"), _old.get("dt_cnt", 0.0))),
                "zt_cnt": int(v98.to_float(_b.get("zt_cnt"), len(_b.get("zt_codes") or []) or _old.get("zt_cnt", 0))),
                "is_ice_point": bool(_b.get("is_ice_point", _old.get("is_ice_point", False))),
            }

    mb = market_breadth or {}
    td = str(trade_date or "")[:10]
    if td and mb.get("up_ratio") is not None:
        _old = hist_map.get(td) or {}
        _ur_now = v98.to_float(mb.get("up_ratio"), 50.0)
        _dt_now = int(v98.to_float(mb.get("dt_cnt"), _old.get("dt_cnt", 0.0)))
        _zt_now = int(v98.to_float(mb.get("zt_cnt"), len(mb.get("zt_codes") or []) or _old.get("zt_cnt", 0)))
        hist_map[td] = {
            "date": td,
            "up_ratio": _ur_now,
            "dt_cnt": _dt_now,
            "zt_cnt": _zt_now,
            "is_ice_point": bool(mb.get("is_freeze") or _dt_now >= 25 or _ur_now <= 30.0),
        }

    ordered = [hist_map[k] for k in sorted(hist_map.keys()) if (not td or k <= td)][-6:]
    cur = ordered[-1] if ordered else {"up_ratio": 50.0, "dt_cnt": 0, "zt_cnt": 0, "is_ice_point": False}
    up_r = float(cur["up_ratio"])
    dt_c = int(cur["dt_cnt"])
    zt_c = int(cur["zt_cnt"])

    def _is_hot(x):
        return float(x.get("up_ratio", 50.0)) >= 58.0 or int(x.get("zt_cnt", 0)) >= 60

    prev_dt_c = int(ordered[-2].get("dt_cnt", 0)) if len(ordered) >= 2 else 0
    is_climax3 = bool(len(ordered) >= 3 and _is_hot(ordered[-1]) and _is_hot(ordered[-2]) and _is_hot(ordered[-3]))
    had_recent_ice = any(
        bool(p.get("is_ice_point") or int(p.get("dt_cnt", 0)) >= 20 or float(p.get("up_ratio", 50.0)) <= 32.0)
        for p in ordered[:-1][-3:]
    )
    is_ice_break = bool(had_recent_ice and up_r >= 45.0 and dt_c < 15)
    # V58.13 6年实证三档情绪分层：红盘>=50%且跌停15~24家但涨停>=2×跌停且跌停较昨日显著回落(<=0.7x) → 修复分歧(不判硬退潮全灭)
    is_repair_diverge = bool(
        up_r >= 50.0 and 15 <= dt_c < 25 and zt_c >= 2 * dt_c and (prev_dt_c == 0 or dt_c <= prev_dt_c * 0.7)
    )
    is_retreat = bool((dt_c >= 15 and not is_repair_diverge) or up_r < 35.0)

    if is_climax3:
        regime, allow_buy = "CLIMAX3", False
        label = "🔴高潮第3天·停买防接棒"
        banner = f"🔴 **E3情绪总闸拦截【高潮第3天】**（连续3日普涨/涨停潮 · 6年盲测PF仅0.42）：**今日全线停买防接最后一棒！**"
    elif is_ice_break:
        regime, allow_buy = "ICE_BREAK", True
        label = "🔥冰点次日破局·6/6全红窗"
        banner = f"🔥 **E3黄金窗口【冰点次日破局】**（昨涨{up_r:.1f}% / 跌停{dt_c}家 · 6年严苛滑点6/6全红）：**优先主战出击！**"
    elif is_repair_diverge:
        regime, allow_buy = "REPAIR_DIVERGE", True
        label = "🟡修复分歧·严选前排轻仓低吸"
        banner = f"🟡 **M1+冰点修复分歧窗**（昨涨{up_r:.1f}% / 涨停{zt_c}家 / 跌停{prev_dt_c}→{dt_c}家大幅退潮）：**不判硬退潮全灭，剔除硬伤后严选前排轻仓水下低吸、不追高！**"
    elif is_retreat:
        _mg48_w = (v98.STRATEGY_RULES.get("macro_gate_v48") or {}); _dt_hs_w = bool(_mg48_w.get("crash_dt_hard_stop", False)); _dt_wm_w = int(_mg48_w.get("crash_dt_warn_min", 30)); _dt_rm_w = int(_mg48_w.get("crash_dt_red_min", 999)); regime, allow_buy = (("CRASH_DT30", False) if (_dt_hs_w and dt_c >= _dt_rm_w) else (("ICE_WARN30", True) if dt_c >= _dt_wm_w else ("RETREAT", not bool(_mg48_w.get("retreat_hard_stop", False)))))
        label = (f"🔴极端股灾(跌停{dt_c}家)·停买避险" if not allow_buy else "🟡弱市分歧·水下低吸照常开火")
        banner = (f"🔴 **M1+情绪总闸拦截【极端系统性股灾】**（跌停达{dt_c}家）：**全线停买避险！**" if not allow_buy else f"🟡 **M1+弱市分歧低吸窗**（昨涨{up_r:.1f}% / 跌停{dt_c}家）：**废除冰点一刀切停手，严选前排09:25水下低吸照常执行！**")
    else:
        regime, allow_buy = "NORMAL", True
        label = "🟢常规暖盘·纯09:25竞价主战"
        banner = f"🟢 **E3情绪正常暖盘**（昨涨{up_r:.1f}% / 跌停{dt_c}家 / 涨停{zt_c}家）：严守纯 09:25 竞价直入带纪律。"

    return {
        "version": "M1_PLUS_V480_CHAMPION",
        "regime": regime,
        "allow_buy": allow_buy,
        "label": (f"⚠️冰点防炸(跌停{dt_c}家)·亮色放行" if regime == "ICE_WARN30" else label),
        "banner": (f"⚠️ **M1冰点防炸警示窗**（昨涨{up_r:.1f}% / 跌停{dt_c}家 ≥30家）：**按6年实测不拦票亮色放行！09:25水下低吸严守-3%/-6.5%止损与控仓防炸！**" if regime == "ICE_WARN30" else banner), "crash_dt_warn": bool(dt_c >= int((v98.STRATEGY_RULES.get("macro_gate_v48") or {}).get("crash_dt_warn_min", 30))),
        "up_ratio": round(up_r, 1),
        "dt_cnt": dt_c,
        "zt_cnt": zt_c,
        "is_climax3": is_climax3,
        "is_ice_break": is_ice_break,
        "is_retreat": is_retreat,
        "history_days_used": len(ordered),
    }


def calc_next_trade_date_py(base_date_str: str, idx_map: dict = None) -> str:
    """给定交易日(YYYY-MM-DD)，返回下一可执行交易日(优先查idx_map真实日历，否则跳过周末)"""
    s = str(base_date_str or "").strip()[:10]
    if not s:
        return ""
    if isinstance(idx_map, dict) and idx_map:
        after = sorted(d for d in idx_map.keys() if str(d)[:10] > s)
        if after:
            return str(after[0])[:10]
    try:
        dt = datetime.date.fromisoformat(s) + datetime.timedelta(days=1)
        while dt.isoweekday() >= 6:
            dt += datetime.timedelta(days=1)
        return dt.strftime("%Y-%m-%d")
    except Exception:
        return s


def calc_prev_trade_date_py(base_date_str: str, idx_map: dict = None) -> str:
    """给定交易日(YYYY-MM-DD)，返回上一交易日"""
    s = str(base_date_str or "").strip()[:10]
    if not s:
        return ""
    if isinstance(idx_map, dict) and idx_map:
        before = sorted(d for d in idx_map.keys() if str(d)[:10] < s)
        if before:
            return str(before[-1])[:10]
    try:
        dt = datetime.date.fromisoformat(s) - datetime.timedelta(days=1)
        while dt.isoweekday() >= 6:
            dt -= datetime.timedelta(days=1)
        return dt.strftime("%Y-%m-%d")
    except Exception:
        return s


def resolve_item_exec_date_py(item: dict, idx_map: dict = None) -> str:
    """唯一绝对执行日真源：优先读 item.exec_date，老数据自动按 signal_date 下一交易日无损迁移"""
    if not isinstance(item, dict):
        return ""
    ex_d = str(item.get("exec_date") or "").strip()[:10]
    if len(ex_d) == 10 and ex_d[4:5] == "-":
        return ex_d
    sig_d = str(
        item.get("fl_signal_date")
        or item.get("signal_date")
        or item.get("sys2_signal_date")
        or item.get("added_date")
        or ""
    ).strip()[:10]
    if len(sig_d) == 10 and sig_d[4:5] == "-":
        return calc_next_trade_date_py(sig_d, idx_map)
    return ""


def calc_dual_cutoff_clock_v476_py(trade_date: str, now_bj=None, idx_map=None) -> dict:
    """V47.6+ A股双切点(09:15/15:00) + 绝对执行日(active_exec_date) 唯一时间状态机"""
    import datetime as _dt
    if now_bj is None:
        now_bj = v98.get_bj_now()
    wd_cn_map = {1: "周一", 2: "周二", 3: "周三", 4: "周四", 5: "周五", 6: "周六", 7: "周日"}
    today_str = now_bj.strftime("%Y-%m-%d")
    hm = now_bj.hour * 60 + now_bj.minute
    td_str = str(trade_date or today_str)[:10]
    try:
        td_obj = _dt.date.fromisoformat(td_str)
    except Exception:
        td_obj = now_bj.date()
    data_wd = td_obj.isoweekday()
    now_wd = now_bj.isoweekday()

    is_cal_workday = bool(1 <= now_wd <= 5)
    is_holiday_closed = bool(is_cal_workday and hm >= 9 * 60 + 28 and td_str < today_str)
    is_workday = bool(is_cal_workday and not is_holiday_closed)
    is_virtual_auction = bool(is_workday and (9 * 60 + 15 <= hm < 9 * 60 + 25))
    is_live_session = bool(is_workday and td_str == today_str and (9 * 60 + 25 <= hm < 15 * 60))
    is_rest_prep = bool((not is_live_session) and (not is_virtual_auction))
    session_state = "LIVE_COMBAT" if is_live_session else ("VIRTUAL_AUCTION" if is_virtual_auction else "REST_PREP")

    if is_live_session or is_virtual_auction:
        tgt_obj = now_bj.date()
    elif is_cal_workday and hm < 9 * 60 + 15 and td_str < today_str:
        tgt_obj = now_bj.date()
    else:
        base_d = max(td_obj, now_bj.date())
        tgt_obj = base_d + _dt.timedelta(days=1) if (base_d == td_obj or now_wd >= 6 or hm >= 15 * 60 or is_holiday_closed) else base_d
        while tgt_obj.isoweekday() >= 6:
            tgt_obj += _dt.timedelta(days=1)

    tgt_wd = tgt_obj.isoweekday()
    tgt_str = tgt_obj.strftime("%Y-%m-%d")
    next_exec_str = calc_next_trade_date_py(tgt_str, idx_map)
    return {
        "session_state": session_state,
        "active_exec_date": tgt_str,
        "next_exec_date": next_exec_str,
        "data_date": td_str,
        "data_wd": data_wd,
        "data_wd_cn": wd_cn_map.get(data_wd, ""),
        "data_label": f"{td_str[5:]}({wd_cn_map.get(data_wd, '')}{'盘中' if is_live_session else '收盘'})",
        "target_date": tgt_str,
        "target_wd": tgt_wd,
        "target_wd_cn": wd_cn_map.get(tgt_wd, ""),
        "target_label": ("今日盘中实时" if is_live_session else (f"虚拟竞价({wd_cn_map.get(tgt_wd, '')} {tgt_str[5:]}) 09:15~09:24" if is_virtual_auction else f"{wd_cn_map.get(tgt_wd, '')}({tgt_str[5:]}) 09:25")),
        "is_rest_prep": is_rest_prep,
        "is_virtual_auction": is_virtual_auction,
        "is_live_session": is_live_session,
        "is_pre_open_today": is_virtual_auction,
        "is_holiday_closed": is_holiday_closed,
    }


def count_trade_days_between(d_old, d_new, idx_map):
    if not d_old or not d_new or d_old >= d_new:
        return 0
    if isinstance(idx_map, dict) and idx_map:
        cnt = sum(1 for d in idx_map.keys() if d_old < d <= d_new)
        if cnt > 0:
            return cnt
    try:
        gap = (datetime.date.fromisoformat(d_new[:10]) - datetime.date.fromisoformat(d_old[:10])).days
        return 1 if gap <= 4 else 2
    except Exception:
        return 2


def calc_hub_delta_py(code, real_industry, lw_hub, gain60=0.0, pos_250=50.0, pct=0.0):
    if not isinstance(lw_hub, dict):
        return 0, False
    delta = 0
    is_hot_nuke = False
    ind = str(real_industry or "").strip()
    top_list = lw_hub.get("top") if isinstance(lw_hub.get("top"), list) else []
    bot_list = lw_hub.get("bot") if isinstance(lw_hub.get("bot"), list) else []
    hot_list = lw_hub.get("hot") if isinstance(lw_hub.get("hot"), list) else []
    if ind:
        if any(isinstance(s, dict) and _match_sector_name(ind, s.get("n", "")) for s in top_list):
            delta += 5
        elif any(isinstance(s, dict) and _match_sector_name(ind, s.get("n", "")) for s in bot_list):
            delta -= 8
    c_str = str(code or "").strip()
    for item in hot_list:
        if not isinstance(item, dict) or str(item.get("c", "")).strip() != c_str:
            continue
        p_val = v98.to_float(item.get("p"), v98.to_float(pct, 0.0))
        nf_raw = item.get("nf")
        nf_val = v98.to_float(nf_raw, -1.0) if nf_raw is not None else -1.0
        g60 = v98.to_float(gain60, 0.0)
        p250 = v98.to_float(pos_250, 50.0)
        is_high = (g60 >= 30.0) or (p250 >= 65.0) or (p_val >= 7.0)
        if p_val <= -5.0:
            delta -= 10
            is_hot_nuke = True
        elif nf_val >= 70.0 and is_high:
            delta -= 5
        elif g60 < 38.0 and (nf_val < 0 or nf_val < 70.0):
            delta += 3
        break
    return delta, is_hot_nuke


_CONCEPT_NOISE_RE = re.compile(
    r"板块$|昨日|融资融券|深股通|沪股通|标准普尔|富时罗素|MSCI|转融券|机构重仓|百元股|"
    r"中证500|沪深300|上证180|上证380|创业板|科创板|证金持股|参股券商|预盈预增|预亏预减|"
    r"高送转|破净股|低价股|股权激励|QFII|社保重仓|基金重仓|基金减仓|基金增仓|基金新进|"
    r"定增破发|破发股|高市盈率|低市盈率|高市净率|高估值|低估值|微盘股|高商誉|商誉减值|"
    r"业绩预增|业绩预降|业绩预亏|送转预期|大宗交易|限售解禁|龙虎榜|HS300|深成500|富时概念|标普概念"
)


def _clean_concept_list(raw_list):
    out = []
    for bn in (raw_list or []):
        s = str(bn or "").strip()
        if len(s) < 2 or len(s) > 12:
            continue
        if _CONCEPT_NOISE_RE.search(s):
            continue
        if s not in out:
            out.append(s)
    return out[:18]


def fetch_stock_profile_em(code: str, fallback_ind: str = ""):
    """V27.6 多源级联行业与题材识别器：东财F10 + 同花顺F10 + 新浪板块兜底（解除K线限流连坐）"""
    import requests
    c = str(code or "").strip()
    if not c:
        return None
    mkt = "SH" if c.startswith(("6", "9")) else "SZ"
    hdr = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36", "Referer": "https://emweb.securities.eastmoney.com/"}
    concepts = []
    ind_str = fallback_ind if is_valid_industry_py(fallback_ind) else ""
    main_biz = brief = org_name = province = ""
    highlights = []

    if not v98.is_em_disabled():
        # 源1：东财 F10 核心题材 + 公司概况（与 push2his 独立域名，不受 K 线限流连坐）
        try:
            r1 = requests.get(
                f"https://emweb.securities.eastmoney.com/PC_HSF10/CoreConception/PageAjax?code={mkt}{c}",
                headers=hdr, timeout=1.4
            )
            if r1.ok:
                j1 = r1.json()
                for b in (j1.get("ssbk") or []):
                    bn = str((b or {}).get("BOARD_NAME") or "").strip()
                    if bn:
                        concepts.append(bn)
                for h in (j1.get("hxtc") or [])[:6]:
                    mc = str((h or {}).get("MAINPOINT_CONTENT") or "").strip()
                    kt = str((h or {}).get("KEYWORD") or (h or {}).get("KEY_CLASSIF") or "核心题材").strip()
                    if mc:
                        highlights.append({"t": kt, "c": mc})
        except Exception:
            pass
        try:
            r2 = requests.get(
                f"https://emweb.securities.eastmoney.com/PC_HSF10/CompanySurvey/PageAjax?code={mkt}{c}",
                headers=hdr, timeout=1.4
            )
            if r2.ok:
                j2 = r2.json()
                jb = j2.get("jbzl") or {}
                if isinstance(jb, dict):
                    org_name = str(jb.get("gsmc") or "").strip()
                    province = str(jb.get("qy") or "").strip()
                    sshy = str(jb.get("sshy") or "").strip()
                    if sshy and not is_valid_industry_py(ind_str):
                        cand_ind = sshy.split("-")[-1].strip()
                        if is_valid_industry_py(cand_ind):
                            ind_str = cand_ind
                    main_biz = str(jb.get("zyyw") or "").strip()
                    brief = str(jb.get("gsjj") or "").strip()
        except Exception:
            pass

    # 源2：同花顺 F10 页面兜底（海外节点东财受限时跳过慢速HTML爬虫防卡顿，交由国内前端JSONP秒补）
    if (not v98.is_em_disabled()) and ((not is_valid_industry_py(ind_str)) or (not concepts)):
        try:
            r3 = requests.get(
                f"https://basic.10jqka.com.cn/{c}/",
                headers={"User-Agent": hdr["User-Agent"], "Referer": "https://basic.10jqka.com.cn/"},
                timeout=1.5
            )
            if r3.ok:
                r3.encoding = "gbk"
                txt3 = r3.text or ""
                if not is_valid_industry_py(ind_str):
                    m_ind = re.search(r"所属行业[：:]\s*</span>\s*<span[^>]*>([^<]{2,24})<", txt3)
                    if not m_ind:
                        m_ind = re.search(r"所属行业[：:]\s*([^<\r\n]{2,24})", txt3)
                    if m_ind:
                        cand = re.sub(r"\s+", "", m_ind.group(1)).split("—")[-1].split("-")[-1].strip()
                        if is_valid_industry_py(cand):
                            ind_str = cand
                if not concepts:
                    m_con = re.search(r'涉及概念[：:]\s*</span>\s*<span[^>]*title="([^"]+)"', txt3)
                    if m_con:
                        for x in re.split(r"[,，、;；\s]+", m_con.group(1)):
                            if x.strip():
                                concepts.append(x.strip())
                if not main_biz:
                    m_biz = re.search(r'主营业务[：:]\s*</span>\s*<span[^>]*title="([^"]{4,160})"', txt3)
                    if m_biz:
                        main_biz = m_biz.group(1).strip()
        except Exception:
            pass

    # 源3：新浪个股行业兜底（海外节点东财受限时直返防长尾拖慢）
    if (not v98.is_em_disabled()) and (not is_valid_industry_py(ind_str)):
        try:
            r4 = requests.get(
                f"https://vip.stock.finance.sina.com.cn/corp/go.php/vCI_CorpOtherInfo/stockid/{c}/menu_num/2.phtml",
                headers={"User-Agent": hdr["User-Agent"], "Referer": "https://finance.sina.com.cn/"},
                timeout=1.4
            )
            if r4.ok:
                r4.encoding = "gb2312"
                m_s = re.search(r"所属行业板块[\s\S]{0,200}?<td[^>]*>([^<]{2,20})</td>", r4.text or "")
                if m_s:
                    cand = re.sub(r"\s+", "", m_s.group(1)).strip()
                    if is_valid_industry_py(cand):
                        ind_str = cand
        except Exception:
            pass

    concepts = _clean_concept_list(concepts)
    if (not ind_str) and concepts:
        ind_str = concepts[0]
    if not (brief or main_biz or concepts or highlights or is_valid_industry_py(ind_str)):
        return None
    return {
        "ind": ind_str or "主板",
        "org_name": org_name,
        "province": province,
        "concepts": concepts,
        "main_biz": main_biz,
        "brief": brief,
        "highlights": highlights,
    }


def load_pool():
    try:
        with open(POOL_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def save_pool(pool_list):
    with open(POOL_FILE, "w", encoding="utf-8") as f:
        json.dump(pool_list, f, ensure_ascii=False, indent=2)


def load_holdings_vault():
    if not os.path.exists(HOLDINGS_FILE):
        return {}
    try:
        with open(HOLDINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_holdings_vault(h_map):
    with open(HOLDINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(h_map, f, ensure_ascii=False, indent=2)


def is_valid_industry_py(ind: str) -> bool:
    s = str(ind or "").strip()
    return len(s) >= 2 and (s not in INVALID_IND_SET)


def fetch_em_industry_one(code: str) -> str:
    c = str(code or "").strip()
    if not c:
        return ""
    secid = f"{'1' if c.startswith(('6', '9')) else '0'}.{c}"
    hdr = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Referer": "https://quote.eastmoney.com/"}
    if not v98.is_em_disabled():
        # 源1：东财 push2 f127
        try:
            req = urllib.request.Request(f"https://push2.eastmoney.com/api/qt/stock/get?secid={secid}&fields=f57,f58,f127", headers=hdr)
            with urllib.request.urlopen(req, timeout=1.4) as resp:
                obj = json.loads(resp.read().decode("utf-8", errors="ignore"))
            ind = str((obj.get("data") or {}).get("f127") or "").strip()
            if is_valid_industry_py(ind):
                return ind
        except Exception:
            pass
        # 源2：东财 F10 概况 sshy（与 push2 独立主机）
        try:
            mkt = "SH" if c.startswith(("6", "9")) else "SZ"
            req2 = urllib.request.Request(f"https://emweb.securities.eastmoney.com/PC_HSF10/CompanySurvey/PageAjax?code={mkt}{c}", headers=hdr)
            with urllib.request.urlopen(req2, timeout=1.4) as resp2:
                j2 = json.loads(resp2.read().decode("utf-8", errors="ignore"))
            sshy = str(((j2.get("jbzl") or {}).get("sshy")) or "").strip()
            if sshy:
                cand = sshy.split("-")[-1].strip()
                if is_valid_industry_py(cand):
                    return cand
        except Exception:
            pass
    # 源3：同花顺 F10 所属行业（海外节点已熔断时直返不卡线程，由前端国内直连JSONP毫秒补齐）
    if not v98.is_em_disabled():
        try:
            req3 = urllib.request.Request(f"https://basic.10jqka.com.cn/{c}/", headers={"User-Agent": hdr["User-Agent"]})
            with urllib.request.urlopen(req3, timeout=0.9) as resp3:
                txt3 = resp3.read().decode("gbk", errors="ignore")
            m_ind = re.search(r"所属行业[：:]\s*</span>\s*<span[^>]*>([^<]{2,24})<", txt3)
            if m_ind:
                cand = re.sub(r"\s+", "", m_ind.group(1)).split("—")[-1].split("-")[-1].strip()
                if is_valid_industry_py(cand):
                    return cand
        except Exception:
            pass
    return ""


def fetch_em_industry_batch(codes) -> dict:
    if v98.is_em_disabled():
        return {}
    clean = sorted({str(c or "").strip() for c in (codes or []) if str(c or "").strip()})
    if not clean:
        return {}
    out = {}
    ex = ThreadPoolExecutor(max_workers=24)
    try:
        futs = {ex.submit(fetch_em_industry_one, c): c for c in clean[:48]}
        for fut in as_completed(futs, timeout=1.6):
            c = futs[fut]
            try:
                ind = fut.result(timeout=0.1)
                if is_valid_industry_py(ind):
                    out[c] = ind
            except Exception:
                pass
    except Exception:
        pass
    finally:
        ex.shutdown(wait=False)
    return out


def fetch_em_sector_flow_top_bot():
    if v98.is_em_disabled():
        return [], []
    url = "https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=95&po=1&np=1&fltt=2&invt=2&fid=f62&fs=m:90+t:2&fields=f12,f14,f3,f62"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"})
        with urllib.request.urlopen(req, timeout=1.2) as resp:
            obj = json.loads(resp.read().decode("utf-8", errors="ignore"))
        diff = (obj.get("data") or {}).get("diff") or []
        items = []
        for x in diff:
            nm = str(x.get("f14") or "").strip()
            if not nm:
                continue
            try:
                flow_yi = round(float(x.get("f62") or 0.0) / 1e8, 2)
                pct = round(float(x.get("f3") or 0.0), 2)
            except Exception:
                continue
            items.append({"n": nm, "f": flow_yi, "p": pct, "zt": 0})
        if not items:
            return [], []
        items.sort(key=lambda z: z["f"], reverse=True)
        top8 = [x for x in items[:8] if x["f"] > 0]
        bot5 = [x for x in sorted(items, key=lambda z: z["f"])[:5] if x["f"] < 0]
        return top8, bot5
    except Exception:
        return [], []



def calc_six_dim_diag_score_py(
    df_ohlcv, res: dict, deep_audit: dict, lw_3layer: dict,
    sec_info: dict = None, sh_ret20: float = 0.0, sh_ret60: float = 0.0
) -> dict:
    """
    V43.0 「🩺 机构级真·六维大白话个股体检」全栈唯一 100 分单轨制公式（云端与手机本地 100% 同源 · 零黑话）：
      ① 位置与安全垫 (20分): 年线分位(8) + 近60日涨幅(8) + 距主力成本峰偏离(4) —— 越小越安全，防山顶站岗
      ② 筹码与上方抛压 (20分): 上方套牢盘轻重(8) + 真实盈亏空间比(6) + 300日SCR单峰锁仓度(6，越小越密集!)
      ③ 趋势与均线结构 (15分): 均线/周线多空通道(7) + 相对大盘超额强弱(5) + 近期企稳度(3)
      ④ 量价配合与吸筹 (15分): 近10日涨放量跌缩量比(7) + 量能温和度(5) + 无放量长上影滞涨(3)
      ⑤ 主力资金真伪 (15分): 明暗盘资金 + 盘面量价资金双验（未刷暗盘给客观量价预估分且保持100分制不跳变；暗盘异常出逃封顶<=39分）
      ⑥ 风控排雷与基本面 (15分): 九重走坏红牌排查(6) + 日均成交额流动性(5) + 基本面/ST排雷(4，财报亏损仅醒目提醒不误杀)
    """
    da = deep_audit if isinstance(deep_audit, dict) else {}
    lw = lw_3layer if isinstance(lw_3layer, dict) else {}
    r = res if isinstance(res, dict) else {}
    dcfg = v98.STRATEGY_RULES.get("diag_6dim_v43") or {}
    red_cap = int(dcfg.get("veto_red_cap", 39))
    defect_cap = int(dcfg.get("veto_defect_cap", 49))
    grades_cfg = dcfg.get("grades") or {}
    a_min = int(grades_cfg.get("A_min", 82))
    b_min = int(grades_cfg.get("B_min", 68))
    c_min = int(grades_cfg.get("C_min", 50))

    pos_250 = v98.to_float(r.get("pos_250"), 50.0)
    dev_pk = v98.to_float(da.get("dev_peak_pct"), 0.0)
    gain60 = v98.to_float(r.get("gain60"), 0.0)
    win_v = v98.to_float(r.get("winner"), v98.to_float(da.get("winner"), 50.0))
    scr = v98.to_float(da.get("scr"), v98.to_float(r.get("scr"), 16.0))
    ov = v98.to_float(da.get("ov_2_12_pct"), 18.0)
    ov05 = da.get("ov_0_5_pct")
    ov512 = da.get("ov_5_12_pct")
    sup010 = v98.to_float(da.get("sup_0_10_pct"), 30.0)
    rr = v98.to_float(da.get("rr_space"), 1.2)
    up_space = v98.to_float(da.get("up_space_pct"), 5.0)
    first_res_px = v98.to_float(da.get("first_res_px"), 0.0)
    first_sup_px = v98.to_float(da.get("first_sup_px"), 0.0)
    lcnt = int(r.get("lights") or 0)
    vr5_v = v98.to_float(r.get("vr5"), v98.to_float(r.get("vol_ratio5"), 1.0))
    udv10 = v98.to_float(da.get("up_dn_vol_10d"), v98.to_float(da.get("udv10"), 1.0))

    wk_bull, wk_flat = False, True
    rs_excess = 0.0
    vol_ratio5_20 = 1.0
    vol_today_20 = 1.0
    ret5d = 0.0
    ret10d = 0.0
    upper_shadow = 0.0
    avg_amt20_wan = 0.0
    min_ret20 = 0.0
    ma5_last = ma10_last = ma20_last = 0.0
    c_last_d = v98.to_float(r.get("close"), v98.to_float(r.get("price"), 0.0))
    neg_3d = 0
    try:
        if df_ohlcv is not None and len(df_ohlcv) >= 21:
            closes_d = [float(x) for x in df_ohlcv["close"].tolist()]
            opens_d = [float(x) for x in df_ohlcv["open"].tolist()] if "open" in df_ohlcv.columns else closes_d
            highs_d = [float(x) for x in df_ohlcv["high"].tolist()] if "high" in df_ohlcv.columns else closes_d
            vols_d = [float(x) for x in df_ohlcv["vol"].tolist()] if "vol" in df_ohlcv.columns else (
                [float(x) for x in df_ohlcv["volume"].tolist()] if "volume" in df_ohlcv.columns else []
            )
            amts_d = [float(x) for x in df_ohlcv["amount"].tolist()] if "amount" in df_ohlcv.columns else []
            n_d = len(closes_d)
            c_last_d = closes_d[-1]
            ma5_last = sum(closes_d[-5:]) / 5.0
            ma10_last = sum(closes_d[-10:]) / 10.0
            ma20_last = sum(closes_d[-20:]) / 20.0
            if n_d >= 35:
                wk_c = [closes_d[k] for k in range(n_d - 1, -1, -5) if closes_d[k] > 0][::-1]
                if len(wk_c) >= 10:
                    w5 = sum(wk_c[-5:]) / 5.0
                    w10 = sum(wk_c[-10:]) / 10.0
                    w_now = wk_c[-1]
                    wk_bull = bool(w_now >= w5 and w5 >= w10 * 0.992)
                    wk_flat = bool(w_now >= w10 * 0.97)
            if n_d >= 21 and closes_d[-21] > 0 and c_last_d > 0:
                ret20_s = (c_last_d / closes_d[-21] - 1.0) * 100.0
                if n_d >= 61 and closes_d[-61] > 0:
                    ret60_s = (c_last_d / closes_d[-61] - 1.0) * 100.0
                    rs_excess = round(0.65 * (ret20_s - float(sh_ret20 or 0.0)) + 0.35 * (ret60_s - float(sh_ret60 or 0.0)), 1)
                else:
                    rs_excess = round(ret20_s - float(sh_ret20 or 0.0), 1)
            if n_d >= 6 and closes_d[-6] > 0:
                ret5d = (c_last_d / closes_d[-6] - 1.0) * 100.0
            if n_d >= 11 and closes_d[-11] > 0:
                ret10d = (c_last_d / closes_d[-11] - 1.0) * 100.0
            if n_d >= 4:
                for kb in range(n_d - 3, n_d):
                    if closes_d[kb - 1] > 0 and ((closes_d[kb] / closes_d[kb - 1] - 1.0) * 100.0) < -1.0:
                        neg_3d += 1
            if c_last_d > 0:
                upper_shadow = max(0.0, (highs_d[-1] - max(opens_d[-1], c_last_d)) / c_last_d * 100.0)
            if len(vols_d) >= 20:
                v5 = sum(vols_d[-5:]) / 5.0
                v20 = sum(vols_d[-20:]) / 20.0
                if v20 > 0:
                    vol_ratio5_20 = v5 / v20
                    vol_today_20 = vols_d[-1] / v20
                    if vr5_v == 1.0 and v5 > 0:
                        vr5_v = round(vols_d[-1] / v5, 2)
            if len(amts_d) >= 20 and sum(amts_d[-20:]) > 0:
                avg_amt20_wan = round((sum(amts_d[-20:]) / 20.0) / 10000.0, 1)
            elif len(vols_d) >= 20:
                avg_amt20_wan = round(sum(closes_d[k] * vols_d[k] / 100.0 for k in range(n_d - 20, n_d)) / 20.0, 1)
            rets_20 = [((closes_d[k] / closes_d[k - 1] - 1.0) * 100.0) for k in range(max(1, n_d - 20), n_d) if closes_d[k - 1] > 0]
            if rets_20:
                min_ret20 = round(min(rets_20), 1)
    except Exception:
        pass

    stall_flag = bool(ret5d >= 0.0 and max(vol_ratio5_20, vol_today_20) >= 2.0 and upper_shadow > 3.0)
    is_loss = bool(r.get("is_loss", False))
    bad_red_tags = list(r.get("bad_red_tags") or [])
    has_risk = bool(r.get("has_fatal_risk", False) or len(bad_red_tags) > 0)
    is_hi_hot = bool(pos_250 > 78.0 or gain60 > 48.0)
    is_far_pk = bool(dev_pk >= 16.0)
    is_vr_spike = bool(2.2 < vr5_v <= 3.2)
    is_knife = bool(ret5d <= -6.0 or ret10d <= -10.0)
    is_stable = bool((not is_knife) and (-5.0 <= ret5d <= 6.5) and neg_3d <= 2)
    is_zombie = bool(0.0 < avg_amt20_wan < 3000.0)
    has_crash20 = bool(min_ret20 <= -8.0)

    # ① 位置与安全垫 (20分)
    d1 = (8 if pos_250 <= 35.0 else (6 if pos_250 <= 55.0 else (3 if pos_250 <= 70.0 else 0)))
    d1 += (8 if gain60 <= 5.0 else (6 if gain60 <= 20.0 else (3 if gain60 <= 35.0 else 0)))
    d1 += (4 if dev_pk <= 5.0 else (3 if dev_pk <= 10.0 else (1 if dev_pk < 16.0 else 0)))
    t1 = f"年线位置{round(pos_250)}% · 近60日{gain60:+.1f}% · 距主力成本峰{dev_pk:+.1f}%"

    # ② 筹码与上方抛压 (20分 · 修正SCR：越小代表筹码越密集锁仓，分越高！)
    ov_eff = float(ov05) if ov05 is not None else ov * 0.55
    d2 = (8 if (ov <= 10.0 and ov_eff <= 8.0) else (6 if (ov <= 16.0 and ov_eff <= 13.0) else (3 if ov < 25.0 else 0)))
    d2 += (6 if (rr >= 2.0 and up_space > 4.0) else (4 if (rr >= 1.4 and up_space > 3.0) else (2 if rr >= 1.0 else 0)))
    d2 += (6 if scr <= 11.5 else (4 if scr <= 15.5 else (2 if scr <= 20.0 else 0)))
    _ov_s_t2 = f"近0~5%套牢{float(ov05):.1f}%/远5~12%套牢{float(ov512):.1f}%" if (ov05 is not None and ov512 is not None) else f"上方套牢{ov:.1f}%"
    t2 = f"{_ov_s_t2} · 集中度SCR {scr:.1f}(越小越锁仓) · 盈亏空间比{rr:.1f}:1"

    # ③ 趋势与均线结构 (15分)
    abv_m20 = bool(ma20_last > 0 and c_last_d >= ma20_last * 0.995)
    abv_m10 = bool(ma10_last > 0 and c_last_d >= ma10_last * 0.995)
    d3 = (7 if (abv_m20 and abv_m10 and (wk_bull or wk_flat)) else (5 if (abv_m20 or wk_flat) else (2 if not is_knife else 0)))
    d3 += (5 if rs_excess >= 2.0 else (3 if rs_excess >= -3.0 else 1))
    d3 += (3 if (is_stable and lcnt < 6) else (1 if not is_knife else 0))
    trend_cn = "多头稳健上升" if (abv_m20 and abv_m10) else ("横盘蓄势整理" if abv_m20 or wk_flat else "均线破位偏弱")
    t3 = f"{trend_cn} · 亮{lcnt}灯{'(6灯过热慎追)' if lcnt >= 6 else ''} · 强于大盘{rs_excess:+.1f}%"

    # ④ 量价配合与吸筹 (15分)
    d4 = (7 if udv10 >= 1.25 else (5 if udv10 >= 1.05 else (2 if udv10 >= 0.88 else 0)))
    d4 += (5 if (0.9 <= vr5_v <= 2.2) else (2 if not is_vr_spike else 0))
    d4 += (0 if stall_flag else 3)
    t4 = f"10日涨跌量比{udv10:.2f}倍({'涨放量跌缩量' if udv10 >= 1.1 else '吸筹一般'}) · 5日量比{vr5_v:.1f}x{' · ⚠️放量长上影滞涨' if stall_flag else ''}"

    # ⑤ 主力资金真伪 (15分 · 单轨100分制：未刷暗盘给盘面客观预估分，已刷暗盘融入真实明暗盘)
    has_lw = bool(lw.get("has_lw", False))
    amt_now = v98.to_float(r.get("raw_amt_wan"), v98.to_float(r.get("amt_wan"), avg_amt20_wan))
    mp_w = v98.to_float(lw.get("mp_wan"), 0.0)
    ap_w = v98.to_float(lw.get("ap_wan"), 0.0)
    tot_w = mp_w + ap_w
    mp_pct = round(mp_w / amt_now * 100.0, 2) if amt_now > 0 else 0.0
    ap_pct = round(ap_w / amt_now * 100.0, 2) if amt_now > 0 else 0.0
    tot_pct = round(tot_w / amt_now * 100.0, 2) if amt_now > 0 else 0.0
    div_pct = round(ap_pct - mp_pct, 2)

    lw_sci_level = "pending"
    if has_lw:
        _lw_nf = v98.get_lw_noise_filter()
        _fl_r = (r.get("four_lines") or {}) if isinstance(r.get("four_lines"), dict) else {}
        is_dip_stage_py = bool(
            (not (v98.to_float(r.get("hold_cost"), 0.0) > 0))
            and (
                bool(r.get("is_t1_dip_watch"))
                or bool(r.get("sys2_t1_watch"))
                or str(r.get("pool_cohort") or "") in ("YESTERDAY_T1", "T2_WASH_BACKUP")
                or bool(_fl_r.get("is_t1") or _fl_r.get("is_t2_raw") or _fl_r.get("is_t2_wash"))
            )
        )
        dip_exempt_on = bool(_lw_nf.get("dip_wash_exempt_enabled", True)) and is_dip_stage_py
        t_mp = float(_lw_nf.get("dip_wash_trap_mp_pct", 4.0)) if dip_exempt_on else float(_lw_nf.get("extreme_trap_mp_pct", 5.0))
        t_ap = float(_lw_nf.get("dip_wash_trap_ap_pct", -3.5)) if dip_exempt_on else float(_lw_nf.get("extreme_trap_ap_pct", -4.5))
        t_dv = float(_lw_nf.get("dip_wash_trap_div_pct", -7.5)) if dip_exempt_on else float(_lw_nf.get("extreme_trap_div_pct", -9.0))
        ap_lim = float(_lw_nf.get("dip_wash_max_ap_outflow_pct", -4.5)) if dip_exempt_on else float(_lw_nf.get("extreme_ap_outflow_pct", -5.5))
        tot_lim = float(_lw_nf.get("dip_wash_max_tot_outflow_pct", -5.5)) if dip_exempt_on else float(_lw_nf.get("extreme_outflow_pct", -6.0))
        wan_lim = float(_lw_nf.get("dip_wash_max_tot_outflow_wan", -1800.0)) if dip_exempt_on else -2500.0
        _is_zt_d6 = bool(r.get("is_zt", False))
        is_trap = bool((not _is_zt_d6) and amt_now > 0 and mp_pct >= t_mp and ap_pct <= t_ap and div_pct <= t_dv)
        is_heavy_dump = bool((not _is_zt_d6) and ((amt_now > 0 and (tot_pct <= tot_lim or ap_pct <= ap_lim)) or (amt_now <= 0 and tot_w <= wan_lim)))
        if is_trap or is_heavy_dump:
            d5 = 0
            lw_sci_level = "red"
            lw_diag_cn = f"🔴 主力重度出逃/明拉暗砸（明盘{mp_pct:+.1f}% / 暗盘{ap_pct:+.1f}%），触及风控红线"
        elif dip_exempt_on and ap_w < 0:
            d5 = 9
            lw_sci_level = "dip_wash"
            lw_diag_cn = f"🌊 水下低吸浅绿洗盘（明盘{mp_pct:+.1f}% / 暗盘{ap_pct:+.1f}%，未破{ap_lim:.1f}%出逃线，放行低吸）"
        elif (amt_now > 0 and (ap_pct >= 2.0 or tot_pct >= 2.0)) or (amt_now <= 0 and ap_w >= 300.0):
            d5 = 15
            lw_sci_level = "strong"
            lw_diag_cn = f"🔥 主力真金强吸筹（明盘{mp_pct:+.1f}% / 暗盘{ap_pct:+.1f}% / 净流入{tot_pct:+.1f}%）"
        elif ap_pct >= 0.2 or tot_pct >= 0.0:
            d5 = 12
            lw_sci_level = "good"
            lw_diag_cn = f"🟢 主力温和净承接（明盘{mp_pct:+.1f}% / 暗盘{ap_pct:+.1f}% / 净流入{tot_pct:+.1f}%）"
        else:
            d5 = 8
            lw_sci_level = "wash"
            lw_diag_cn = f"🟡 小幅洗盘分歧（明盘{mp_pct:+.1f}% / 暗盘{ap_pct:+.1f}%），未破异常红线"
        t5 = lw_diag_cn
    else:
        nf_v = v98.to_float(r.get("net_flow_t0"), v98.to_float(r.get("net_flow"), 0.0))
        d5 = 11 if (udv10 >= 1.2 and nf_v >= 0) else (8 if udv10 >= 0.95 else 5)
        lw_diag_cn = f"盘面量价资金预评 {d5}/15分（点「⚡刷暗盘」可补充实时明暗盘精验）"
        t5 = lw_diag_cn

    # ⑥ 风控排雷与基本面 (15分)
    _loss_warn_only = str((v98.STRATEGY_RULES.get("filters") or {}).get("loss_policy") or "warn_only") == "warn_only"
    fin_bad = bool(is_loss and (not _loss_warn_only))
    d6_sc = (0 if has_risk else 6)
    d6_sc += (0 if is_zombie else (5 if avg_amt20_wan >= 8000.0 or avg_amt20_wan == 0.0 else 3))
    d6_sc += (0 if fin_bad else (2 if is_loss else 4))
    t6_parts = []
    if bad_red_tags:
        t6_parts.append(f"🔴出现走坏红牌[{'/'.join(bad_red_tags[:3])}]")
    elif has_risk:
        t6_parts.append("🔴盘面破位风险警示")
    else:
        t6_parts.append("盘面无破位红牌")
    t6_parts.append(f"日均成交{avg_amt20_wan:.0f}万{'(偏冷<3000万)' if is_zombie else '(流动性充足)'}" if avg_amt20_wan > 0 else "流动性正常")
    t6_parts.append("⚠️财报亏损(醒目提醒·控仓)" if is_loss else "财报盈利正常")
    t6 = " · ".join(t6_parts)

    raw_100 = int(round(d1 + d2 + d3 + d4 + d5 + d6_sc))
    pre_total = max(5, min(85, int(round(d1 + d2 + d3 + d4 + d6_sc))))
    total = max(5, min(100, raw_100))

    # V43.0 正相关单调熔断锁：触发任何硬风险红线，总分强制 <= 49 (重度出逃 <= 39)，彻底消灭高分避雷股！
    hard_veto_reasons = []
    if lw_sci_level == "red":
        hard_veto_reasons.append("明暗盘主力重度出逃/明拉暗砸")
        total = min(total, red_cap)
    if has_risk:
        hard_veto_reasons.append(f"触发走坏红牌({'/'.join(bad_red_tags[:2]) or '破位'})")
        total = min(total, defect_cap)
    if is_zombie:
        hard_veto_reasons.append(f"日均成交过冷({avg_amt20_wan:.0f}万<3000万)")
        total = min(total, defect_cap)
    if is_hi_hot and is_far_pk:
        hard_veto_reasons.append("高位偏离主峰获利盘过厚")
        total = min(total, defect_cap)
    if ov >= 28.0:
        hard_veto_reasons.append(f"头顶重套牢墙({ov:.1f}%)")
        total = min(total, defect_cap)
    if fin_bad:
        hard_veto_reasons.append("基本面硬雷")
        total = min(total, 35)

    b_lo = round(max(first_sup_px, c_last_d * 0.975) if first_sup_px > 0 else c_last_d * 0.975, 2) if c_last_d > 0 else 0.0
    b_hi = round(min(c_last_d * 0.996, b_lo * 1.022), 2) if c_last_d > 0 else 0.0
    if b_hi < b_lo:
        b_hi = b_lo
    stop_px = round(min(first_sup_px * 0.978, c_last_d * 0.965) if first_sup_px > 0 else c_last_d * 0.965, 2) if c_last_d > 0 else 0.0

    if hard_veto_reasons or total < c_min:
        power_tier = "🔴 D级·高危避雷"
        tone = "bad"
        grade = f"触发风控红线（{hard_veto_reasons[0] if hard_veto_reasons else '综合结构偏弱'}）· 坚决观望不碰"
    elif up_space < float((v98.STRATEGY_RULES.get("filters") or {}).get("near_res_max_pct", 4.0)) and first_res_px > 0 and ("新高" not in str(da.get("first_res_src") or "")):
        power_tier = "🟠 C+级·临压观望"
        tone = "wait"
        total = min(total, b_min - 1)
        grade = f"距上方强压 {first_res_px:.2f} 仅剩 +{up_space:.1f}% 空间 · 现价勿追，等放量突破或回踩 {b_lo:.2f}~{b_hi:.2f} 再看"
    elif total >= a_min:
        power_tier = "🔥 A级·底厚轻压"
        tone = "good"
        if c_last_d > 0 and c_last_d <= b_hi * 1.008:
            grade = f"现价处于支撑低吸区（{b_lo:.2f}~{b_hi:.2f}）· 底垫充足抛压轻，可分批低吸"
        else:
            grade = f"优质强庄结构，但现价略偏高 · 勿追涨，等回踩 {b_lo:.2f}~{b_hi:.2f} 低吸更稳"
    elif total >= b_min:
        power_tier = "🟢 B级·结构稳健"
        tone = "good" if (c_last_d > 0 and c_last_d <= b_hi * 1.008) else "wait"
        if c_last_d > 0 and c_last_d <= b_hi * 1.008:
            grade = f"形态稳健且贴近支撑区（{b_lo:.2f}~{b_hi:.2f}）· 可轻仓低吸，破 {stop_px:.2f} 止损"
        else:
            grade = f"结构健康 · 建议等回踩支撑区 {b_lo:.2f}~{b_hi:.2f} 再接，现价不追高"
    else:
        power_tier = "🟡 C级·震荡观察"
        tone = "wait"
        grade = f"多空震荡蓄势中 · 仅在回踩硬支撑 {b_lo:.2f} 企稳时观察，破 {stop_px:.2f} 放弃"

    s3_criteria = [
        {"ok": bool(pos_250 <= 55.0 and gain60 <= 25.0 and dev_pk <= 12.0), "name": "位置与安全垫", "rule": "年线位≤55% · 60日涨幅≤25% · 距成本峰≤12%", "val": t1},
        {"ok": bool(ov <= 16.0 and rr >= 1.4 and scr <= 16.5), "name": "筹码锁仓与轻压", "rule": "上方套牢≤16% · SCR≤16.5单峰锁仓 · 盈亏比≥1.4:1", "val": t2},
        {"ok": bool(udv10 >= 1.05 and (not is_vr_spike) and (not stall_flag) and lcnt < 6), "name": "趋势与量价吸筹", "rule": "均线走好 · 10日吸筹量比≥1.05 · 无长上影滞涨/6灯过热", "val": f"{trend_cn} · 吸筹比{udv10:.2f}倍 · 量比{vr5_v:.1f}x"},
        {"ok": bool((not is_zombie) and (not has_risk) and (not fin_bad)), "name": "风控与流动性底线", "rule": "无破位红牌 · 日均成交≥3000万 · 财报亏损醒目提示", "val": t6},
    ]

    cdg_tags = [power_tier]
    if is_stable and total >= b_min:
        cdg_tags.append("🛡️ 底垫企稳")
    if not has_lw:
        cdg_tags.append("⏳ 待验实时暗盘")
    if is_loss:
        cdg_tags.append("⚠️ 财报亏提醒")

    return {
        "total": total,
        "pre_total": pre_total,
        "max_total": 100,
        "has_lw": has_lw,
        "is_zombie": is_zombie,
        "avg_amt20_wan": avg_amt20_wan,
        "has_crash20": has_crash20,
        "min_ret20": min_ret20,
        "rs_excess": rs_excess,
        "is_stable": is_stable,
        "is_knife": is_knife,
        "is_elite82": bool(total >= a_min and not hard_veto_reasons),
        "power_tier": power_tier,
        "cdg_tags": cdg_tags,
        "s3_criteria": s3_criteria,
        "lw_sci_level": lw_sci_level,
        "lw_diag_cn": lw_diag_cn,
        "lw_metrics": {"amt_wan": round(amt_now, 1), "mp_pct": mp_pct, "ap_pct": ap_pct, "tot_pct": tot_pct, "div_pct": div_pct},
        "buy_guide": f"合理低吸区 {b_lo:.2f}~{b_hi:.2f} 元（贴近支撑安全垫，严禁追高；触发红线坚决不碰）" if b_lo > 0 else "按支撑位低吸，严禁追高",
        "sell_guide": f"破位止损线 {stop_px:.2f} 元无条件离场；冲高 +4.0% 可先卖半锁利抬保本，第一强压 {first_res_px:.2f} 元" if stop_px > 0 else "跌破支撑止损，冲高分批锁利",
        "grade": grade,
        "tone": tone,
        "summary": f"{power_tier} · {total}/100分{'(待刷暗盘)' if not has_lw else ''} ｜ {grade}",
        "dims": [
            {"k": "pos",   "name": "① 位置与安全垫",   "sc": d1,    "max": 20, "tip": t1},
            {"k": "chip",  "name": "② 筹码与上方抛压", "sc": d2,    "max": 20, "tip": t2},
            {"k": "trend", "name": "③ 趋势与均线结构", "sc": d3,    "max": 15, "tip": t3},
            {"k": "vol",   "name": "④ 量价配合与吸筹", "sc": d4,    "max": 15, "tip": t4},
            {"k": "lw",    "name": "⑤ 主力资金真伪",   "sc": d5,    "max": 15, "tip": t5, "pending_lw": (not has_lw)},
            {"k": "risk",  "name": "⑥ 风控排雷与基本面", "sc": d6_sc, "max": 15, "tip": t6},
        ],
    }


def calc_continuous_health_score_py(res: dict) -> int:
    """
    V19.4 自选体检基础分（严格硬封顶 <= 45 分，绝不冒充四核主战 65 分底座）：
    - 6灯权重降至最高 12 分（单靠6灯绝不会打出高分）
    - 综合筹码集中度 + 脚下底峰 + 生命线结构 + 超额强弱
    - 加上老王明暗盘(最多+14分)后，无信号自选股总分死守 <= 59 分
    """
    if not isinstance(res, dict):
        return 0
    lights = int(res.get("lights") or 0)
    scr = res.get("scr")
    bs = res.get("bot_support")
    winner = res.get("winner")
    alpha_id = v98.to_float(res.get("alpha_id"), 0.0)
    vwap_hold = bool(res.get("vwap_hold", True))
    is_loss = bool(res.get("is_loss", False))
    has_risk = bool(res.get("has_fatal_risk", False))
    cur_px = v98.to_float(res.get("close"), 0.0)

    sc = min(max(lights, 0), 6) * 2.0  # 6灯最多12分
    ch = res.get("chart") if isinstance(res.get("chart"), dict) else {}
    life_arr = ch.get("life") if isinstance(ch.get("life"), list) else []
    brk_arr = ch.get("brk_line") if isinstance(ch.get("brk_line"), list) else []
    last_life = next((v98.to_float(v, 0.0) for v in reversed(life_arr) if v not in (None, "")), 0.0)
    last_brk = next((v98.to_float(v, 0.0) for v in reversed(brk_arr) if v not in (None, "")), 0.0)
    bbi = last_life if last_life > 0 else last_brk
    if bbi > 0 and cur_px > 0:
        if cur_px >= bbi * 0.998:
            sc += 7.0
        elif cur_px >= bbi * 0.975:
            sc += 3.5
    if scr is not None:
        sv = v98.to_float(scr, 25.0)
        sc += 9.0 if sv <= 11.5 else (6.0 if sv <= 15.0 else (3.0 if sv <= 20.0 else 0.0))
    if bs is not None:
        bv = v98.to_float(bs, 0.0)
        sc += 7.0 if bv >= 35.0 else (4.0 if bv >= 18.0 else (2.0 if bv >= 8.0 else 0.0))
    if vwap_hold:
        sc += 3.0
    if alpha_id > 0:
        sc += min(alpha_id * 1.0, 4.0)
    if winner is not None:
        wv = v98.to_float(winner, 50.0)
        if 35.0 <= wv <= 80.0:
            sc += 3.0
    # V37.3：财报亏损仅提醒不扣分
    out = int(min(max(round(sc), 5), 45))
    return min(out, 20) if has_risk else out

def _is_zero_lw_pair_py(mp_val, ap_val) -> bool:
    mp_w = lw_eng.parse_wan(mp_val)
    ap_w = lw_eng.parse_wan(ap_val)
    if mp_w is None and ap_w is None:
        return False
    return abs(float(mp_w or 0.0)) < 0.01 and abs(float(ap_w or 0.0)) < 0.01


def _fmt_lw_wan_py(v: float) -> str:
    f = float(v or 0.0)
    sg = "+" if f > 0 else ("-" if f < 0 else "")
    af = abs(f)
    return f"{sg}{af / 10000.0:.2f}亿" if af >= 10000.0 else f"{sg}{af:.0f}万"


def _get_last_nonzero_lw_from_hist(lw_hist: dict, code: str):
    """V47.0 隔夜暗盘零时差真源：同时比对 daily 收盘定稿与 intraday 轨迹，严格返回最新时间戳的非零明暗盘"""
    if not isinstance(lw_hist, dict):
        return None, None, ""
    node = (lw_hist.get("stocks") or {}).get(str(code or "").strip())
    if not isinstance(node, dict):
        return None, None, ""
    candidates = []
    intra_d = str(node.get("intraday_date") or "").strip()[:10]
    pts = node.get("intraday") or []
    for pt in reversed(pts):
        if not isinstance(pt, dict):
            continue
        mp = v98.to_float(pt.get("mp"), 0.0)
        ap = v98.to_float(pt.get("ap"), 0.0)
        if abs(mp) >= 0.01 or abs(ap) >= 0.01:
            ts_s = str(pt.get("ts") or "").strip()
            d_key = ts_s[:10] if len(ts_s) >= 10 and ts_s[4:5] == "-" else intra_d
            candidates.append((d_key, ts_s, _fmt_lw_wan_py(mp), _fmt_lw_wan_py(ap), ts_s or d_key))
            break
    daily = node.get("daily") or {}
    for dk in sorted(daily.keys(), reverse=True):
        rec = daily.get(dk) or {}
        if not isinstance(rec, dict):
            continue
        mp = v98.to_float(rec.get("bright_net"), 0.0)
        ap = v98.to_float(rec.get("dark_net"), 0.0)
        if abs(mp) >= 0.01 or abs(ap) >= 0.01:
            dk_s = str(rec.get("date") or dk).strip()[:10]
            ts_s = str(rec.get("ts") or dk_s).strip()
            candidates.append((dk_s, ts_s, _fmt_lw_wan_py(mp), _fmt_lw_wan_py(ap), ts_s))
            break
    if not candidates:
        return None, None, ""
    candidates.sort(key=lambda x: (x[0], x[1]), reverse=True)
    best = candidates[0]
    return best[2], best[3], best[4]


def load_prev_state(trade_date: str, allow_prev_day_lw: bool = True):
    if not os.path.exists(DATA_OUT):
        return {}, "", None, None, {}, [], {}, {}
    try:
        with open(DATA_OUT, "r", encoding="utf-8") as f:
            prev = json.load(f)
        prev_br_hist = prev.get("breadth_history") if isinstance(prev.get("breadth_history"), list) else []
        prev_ind_map = {}
        prev_prof_map = {}
        for r in prev.get("rows", []):
            code = str(r.get("code", "")).strip()
            ind = str(r.get("real_industry") or "").strip()
            if code and ind:
                prev_ind_map[code] = ind
            prof = r.get("profile")
            if code and isinstance(prof, dict) and (prof.get("brief") or prof.get("concepts")):
                prev_prof_map[code] = prof
        prev_lw = {}
        lw_d = str(prev.get("lw_date") or prev.get("trade_date") or "").strip()
        if lw_d and (lw_d >= trade_date or allow_prev_day_lw):
            for r in prev.get("rows", []):
                code = str(r.get("code", "")).strip()
                mp = r.get("lw_mingpan")
                ap = r.get("lw_anpan")
                lw_ts = str(r.get("lw_ts") or "").strip()
                if code and (mp not in (None, "") or ap not in (None, "")) and (not _is_zero_lw_pair_py(mp, ap)):
                    prev_lw[code] = (mp, ap, lw_ts)
        prev_scan_ts = ""
        prev_breadth = None
        prev_td = str(prev.get("trade_date") or "").strip()
        if prev_td and prev_td >= trade_date:
            prev_scan_ts = str(prev.get("scan_ts") or "").strip()
            mb = prev.get("market_breadth")
            if isinstance(mb, dict) and mb.get("total"):
                prev_breadth = mb
        prev_lw_hub = None
        hub_obj = prev.get("lw_hub")
        if isinstance(hub_obj, dict):
            hub_d = str(hub_obj.get("d") or "").strip()
            if (hub_d and hub_d >= trade_date) or (not hub_d and lw_d and lw_d >= trade_date):
                has_hub_val = bool(
                    hub_obj.get("m") or hub_obj.get("z")
                    or (isinstance(hub_obj.get("us"), list) and hub_obj.get("us"))
                    or (isinstance(hub_obj.get("top"), list) and hub_obj.get("top"))
                    or (isinstance(hub_obj.get("bot"), list) and hub_obj.get("bot"))
                    or (isinstance(hub_obj.get("hot"), list) and hub_obj.get("hot"))
                )
                if has_hub_val:
                    prev_lw_hub = hub_obj
        prev_snap_map = {}
        for r in prev.get("rows", []):
            code = str(r.get("code", "")).strip()
            if not code:
                continue
            rk_v = int(v98.to_float(r.get("rank_score"), v98.to_float(r.get("focus_score"), 0)))
            mp_v, ap_v, lts_v = r.get("lw_mingpan"), r.get("lw_anpan"), str(r.get("lw_ts") or "").strip()
            if rk_v > 0 or mp_v not in (None, "") or ap_v not in (None, ""):
                prev_snap_map[code] = {
                    "rank_score": rk_v, "lw_mp": mp_v, "lw_ap": ap_v, "lw_ts": lts_v, "date": lw_d or prev_td,
                }
        return prev_lw, prev_scan_ts, prev_breadth, prev_lw_hub, prev_ind_map, prev_br_hist, prev_prof_map, prev_snap_map
    except Exception:
        return {}, "", None, None, {}, [], {}, {}


def load_prev_rows_and_charts():
    """读取上次生成的 docs/data.json 与 docs/charts.json，用于单票/增量秒算复用老票历史数据"""
    prev_rows_map = {}
    prev_charts_map = {}
    if os.path.exists(DATA_OUT):
        try:
            with open(DATA_OUT, "r", encoding="utf-8") as f:
                d = json.load(f)
            for r in (d.get("rows") or []):
                if isinstance(r, dict) and r.get("code"):
                    prev_rows_map[str(r["code"]).strip()] = r
        except Exception:
            pass
    if os.path.exists(CHARTS_OUT):
        try:
            with open(CHARTS_OUT, "r", encoding="utf-8") as f:
                cm = json.load(f)
            if isinstance(cm, dict):
                prev_charts_map = cm
        except Exception:
            pass
    return prev_rows_map, prev_charts_map


def is_breadth_cache_fresh(mb, trade_date: str, now_bj, is_live_intraday: bool, has_fast_targets: bool, is_scheduled: bool = False) -> bool:
    """盘后同日或盘中15分钟内直接复用广度缓存，避免每次 watch_only 傻扫 3000 只主板股"""
    if not isinstance(mb, dict) or int(mb.get("total") or 0) < 300:
        return False
    ts_str = str(mb.get("ts") or "").strip()
    if has_fast_targets:
        return True
    if is_scheduled:
        return False
    if not is_live_intraday:
        return bool(ts_str.startswith(trade_date)) if ts_str else True
    if not ts_str:
        return False
    dt_prev = v98.parse_bj_datetime(ts_str)
    if dt_prev is None:
        return False
    return abs((now_bj - dt_prev).total_seconds()) <= 900.0


COMPAT_SCHEMA_VERS = ("V51.2", "V48.0")


def can_reuse_cached_row(prev_row, prev_chart, trade_date: str, is_live_intraday: bool, is_target: bool, now_bj=None) -> bool:
    """判断老票是否可直接复用历史280日K线与指标图（零重拉、零重算），仅更新实时现价与持仓态"""
    if FORCE_FULL_RECALC or is_target:
        return False
    if str((prev_row or {}).get("schema_ver") or "") not in COMPAT_SCHEMA_VERS:
        return False
    if not isinstance(prev_row, dict) or not isinstance(prev_chart, dict):
        return False
    if prev_row.get("need_calc"):
        return False
    if not isinstance(prev_row.get("deep_audit"), dict) or not isinstance(prev_row.get("diag_6d"), dict):
        return False
    if prev_row["deep_audit"].get("ov_0_5_pct") is None or prev_row["deep_audit"].get("ov_5_12_pct") is None:
        return False
    if not isinstance(prev_chart.get("chip_profile"), dict):
        return False
    if not isinstance(prev_chart.get("sys2_chart"), dict):
        return False
    if not isinstance(prev_chart.get("l_rows"), list) or len(prev_chart.get("l_rows") or []) != 6:
        return False
    if str(prev_row.get("tech_date") or "") < str(trade_date):
        return False
    if not is_live_intraday:
        return True
    # 盘中10分钟内已算过的老票直接复用，避免连续手动刷新重复拉280日K线
    ts_s = str(prev_row.get("tech_ts") or "").strip()
    if ts_s and now_bj is not None:
        dt_p = v98.parse_bj_datetime(ts_s)
        if dt_p is not None and abs((now_bj - dt_p).total_seconds()) <= 900.0:
            return True
    return False


def apply_black_swan_veto_to_cards(sys1_card, sys2_card, diag_6d_obj, bs_info, is_holding=False, hold_cost=0.0, cur_px=0.0):
    """V21.4 黑天鹅硬预警一票否决联动器：非持仓强制锁死 REJECT 严禁接飞刀，持仓立刻拉响一级避险红警"""
    if not (isinstance(bs_info, dict) and bs_info.get("hit")):
        return
    kw = str(bs_info.get("kw") or "硬雷")
    reason = str(bs_info.get("reason") or f"触发黑天鹅硬预警【{kw}】")
    pnl = ((float(cur_px) - float(hold_cost)) / float(hold_cost) * 100.0) if (is_holding and float(hold_cost or 0) > 0 and float(cur_px or 0) > 0) else 0.0

    for card_obj in (sys1_card, sys2_card):
        if not isinstance(card_obj, dict):
            continue
        card_obj["black_swan"] = bs_info
        pd_obj = dict(card_obj.get("plain_diag") or {})
        if is_holding:
            card_obj["status"] = "HOLD_BLACK_SWAN"
            card_obj["tone"] = "stop"
            card_obj["allow_buy"] = False
            card_obj["show_position"] = False
            card_obj["suggested_pos_pct"] = 0
            card_obj["headline"] = f"🦢 持仓黑天鹅警报({kw} · {pnl:+.1f}%) · 优先反抽避险"
            pd_obj["action_line"] = f"🦢 {reason}！持仓立刻拉响一级风控，优先趁反抽清仓或破分时均价秒走！"
        else:
            card_obj["status"] = "REJECT"
            card_obj["tone"] = "stop"
            card_obj["allow_buy"] = False
            card_obj["show_position"] = False
            card_obj["suggested_pos_pct"] = 0
            if card_obj.get("rank_score") is not None:
                card_obj["rank_score"] = min(int(card_obj.get("rank_score") or 35), 35)
            if card_obj.get("score") is not None and float(card_obj.get("score") or 0) > 0:
                card_obj["score"] = min(float(card_obj.get("score") or 35.0), 35.0)
            card_obj["headline"] = f"🦢 黑天鹅硬否决({kw}) · 严禁低吸"
            pd_obj["action_line"] = f"直接放弃，绝不接飞刀！{reason}。"
        card_obj["plain_diag"] = pd_obj

    if isinstance(diag_6d_obj, dict):
        capped_d = min(int(diag_6d_obj.get("total") or 35), 35)
        diag_6d_obj["total"] = capped_d
        diag_6d_obj["tone"] = "bad"
        diag_6d_obj["grade"] = f"🦢 黑天鹅硬预警({kw})·严禁介入"
        diag_6d_obj["summary"] = f"诊{capped_d}分 · 黑天鹅硬否决"


def refresh_reused_row_with_live(prev_row, rt, item, hold_info, lw_mp, lw_ap, lw_ts, lw_3layer, g3_gate, sh_macro, real_ind, bs_info=None):
    """对复用的老票在 0.001 秒内原地更新实时现价、持仓盈亏、老王差分、黑天鹅联防与最新大盘门控"""
    row = dict(prev_row)
    px = float(row.get("price") or 0.0)
    if rt and float(rt.get("close") or 0.0) > 0:
        px = round(float(rt["close"]), 2)
        prev_c = float(rt.get("prev_close") or 0.0)
        chg = round((px - prev_c) / prev_c * 100.0, 2) if prev_c > 0 else row.get("change_pct")
        row["price"] = px
        row["change_pct"] = chg
        _zt_p = float(rt.get("zt_price") or 0.0)
        _hi_p = float(rt.get("high") or px)
        row["is_zt"] = bool((_zt_p > 0 and px >= _zt_p - 1e-4 and abs(px - _hi_p) <= 1e-4) or (chg is not None and chg >= 9.5 and abs(px - _hi_p) <= max(0.01, px * 0.001)))
        _rt_d = str(rt.get("date") or "").strip()[:10]
        _sig_d = str((item or {}).get("fl_signal_date") or row.get("fl_signal_date") or row.get("signal_date") or row.get("tech_date") or "").strip()[:10]
        _is_stale_t0_snap = bool(_rt_d and _sig_d and _rt_d <= _sig_d and bool(rt.get("is_pre_open")))
        if rt.get("open") and not _is_stale_t0_snap:
            row["day_open"] = round(float(rt["open"]), 2)
            if prev_c > 0:
                row["day_open_pct"] = round((float(rt["open"]) - prev_c) / prev_c * 100.0, 2)
                row["prev_close"] = round(prev_c, 2)
        if rt.get("high"):
            row["day_high"] = round(float(rt["high"]), 2)
        if rt.get("low"):
            row["day_low"] = round(float(rt["low"]), 2)
        if float(rt.get("amount") or 0.0) > 0:
            amt_w = round(float(rt["amount"]) / 10000.0, 1)
            row["raw_amt_wan"] = amt_w
            row["amt_wan"] = amt_w
        if float(rt.get("turnover") or 0.0) > 0:
            row["hsl"] = round(float(rt["turnover"]), 1)
        if isinstance(row.get("sys1_card"), dict):
            row["sys1_card"] = dict(row["sys1_card"])
            if isinstance(row["sys1_card"].get("ruler"), dict):
                row["sys1_card"]["ruler"] = dict(row["sys1_card"]["ruler"])
                row["sys1_card"]["ruler"]["cur_px"] = px
        if isinstance(row.get("sys2_card"), dict):
            row["sys2_card"] = dict(row["sys2_card"])
            if isinstance(row["sys2_card"].get("ruler"), dict):
                row["sys2_card"]["ruler"] = dict(row["sys2_card"]["ruler"])
                row["sys2_card"]["ruler"]["cur_px"] = px

    if real_ind:
        row["real_industry"] = real_ind
    row["hold_cost"] = hold_info["hold_cost"]
    row["hold_peak"] = hold_info["hold_peak"]
    row["hold_dd_pct"] = hold_info["hold_dd_pct"]
    row["hold_half_sell_px"] = hold_info["hold_half_sell_px"]
    row["hold_date"] = hold_info["hold_date"]
    row["hold_trade_days"] = hold_info["hold_trade_days"]
    row["hold_strategy_id"] = hold_info["strategy_id"]
    row["exit_profile"] = hold_info["exit_profile"]
    row["lw_mingpan"] = lw_mp
    row["lw_anpan"] = lw_ap
    row["lw_ts"] = lw_ts
    row["lw_3layer"] = lw_3layer
    row["black_swan"] = bs_info if (isinstance(bs_info, dict) and bs_info.get("hit")) else None
    if row["black_swan"]:
        is_h_r = bool(hold_info.get("hold_cost"))
        if isinstance(row.get("diag_6d"), dict):
            row["diag_6d"] = dict(row["diag_6d"])
        apply_black_swan_veto_to_cards(
            row.get("sys1_card"), row.get("sys2_card"), row.get("diag_6d"),
            row["black_swan"], is_holding=is_h_r, hold_cost=float(hold_info.get("hold_cost") or 0.0), cur_px=px,
        )
        if not is_h_r:
            row["rank_score"] = min(int(row.get("rank_score") or 35), 35)
            row["pos_pct"] = 0
            row["final_pos"] = 0
            row["lw_keep"] = False
            row["is_prime5"] = False
        row["signal"] = (row.get("sys1_card") or {}).get("headline") or f"🦢 黑天鹅警报({row['black_swan'].get('kw', '硬雷')})"
        row["signal_tip"] = row["black_swan"].get("reason", "")
    if isinstance(item, dict):
        if item.get("pool_cohort"):
            row["pool_cohort"] = item["pool_cohort"]
        elif _is_prev_day_t1_item_py(item, str(row.get("tech_date") or ""), {}):
            row["pool_cohort"] = "YESTERDAY_T1"
        row["intraday_status"] = str(item.get("intraday_status") or row.get("intraday_status") or "")
        row["intraday_first_hm"] = str(item.get("intraday_first_hm") or row.get("intraday_first_hm") or "")
        row["intraday_last_hm"] = str(item.get("intraday_last_hm") or row.get("intraday_last_hm") or "")
        row["intraday_dropped_hm"] = str(item.get("intraday_dropped_hm") or "")
        row["intraday_hit_count"] = int(item.get("intraday_hit_count") or row.get("intraday_hit_count") or 0)
        _ex_rr = resolve_item_exec_date_py(item, None)
        if _ex_rr:
            row["exec_date"] = _ex_rr
        if item.get("fl_signal_date"):
            row["fl_signal_date"] = item["fl_signal_date"]
    row["need_calc"] = False
    return row


def pop_diag_req_codes():
    if not os.path.exists(DIAG_REQ_FILE):
        return []
    try:
        with open(DIAG_REQ_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        os.remove(DIAG_REQ_FILE)
        codes = data.get("codes") if isinstance(data, dict) else []
        return [str(c).strip() for c in (codes or []) if str(c).strip()]
    except Exception:
        return []


def normalize_pool_type(res):
    pt = str(res.get("pool_type") or res.get("pool") or "DIAG")
    return pt if pt in V19_VALID_POOLS else "DIAG"


def is_prime5_t1_gold(pt, pct_val, win_val, turn_val) -> bool:
    """
    V21.4 👑 极品5条高亮标（6年3041主板股零水分实测：次日T1动态带胜率80.6% / PF 4.99 / 大亏仅2.6%）：
    ① 3~4灯 低灯启(LOW_QI) 或 底→启(DI_TO_QI)
    ② 信号日当天涨幅克制在 3.6% ~ 5.0%
    ③ 信号日获利盘 <= 65%
    ④ 信号日换手率 <= 5.0%
    ⑤ 次日暖盘 + 落入 -1%~+1% 动态买带 + 老王主力健康时作为头号重仓优先标
    """
    if str(pt or "") == "PRIME_QI":
        return True
    if str(pt or "") not in ("LOW_QI", "DI_TO_QI"):
        return False
    p = v98.to_float(pct_val, -99.0)
    w = v98.to_float(win_val, 99.0)
    t = v98.to_float(turn_val, 99.0)
    return bool((3.6 <= p <= 5.0) and (w <= 65.0) and (0.0 < t <= 5.0))


def extract_hit_summary_py(s_obj, res):
    ln = int((res or {}).get("lights") or 0)
    pt = normalize_pool_type(res or {})
    red_tags = list((res or {}).get("bad_red_tags") or [])
    if s_obj is not None and s_obj.get("n", 0) >= 2:
        ln = int(s_obj["lights"][s_obj["n"] - 1])
    prio_lbl = {
        "LOW_QI": "🥇四核1级·低灯启",
        "DI_TO_QI": "🥇四核1级·底转启",
        "ORTHO_QI": "🥈四核2级·正交启",
        "TU_DEEP": "🥉四核3级·强突深水",
        "TU_6L": "🥉四核3级·强突深水",
        "PRIME_QI": "🏅四核4级·封神纯启",
    }.get(pt)
    if prio_lbl:
        warn_s = f"(⚠️{'/'.join(red_tags)})" if red_tags else ""
        return f"{prio_lbl}{warn_s} · {ln}灯亮"
    if red_tags:
        return f"⚠️红牌[{'/'.join(red_tags)}] · {ln}灯"
    if s_obj is not None and s_obj.get("n", 0) >= 2 and "ortho_qi_mask" in s_obj:
        i = s_obj["n"] - 1
        qm = int(s_obj["ortho_qi_mask"][i])
        if qm in (3, 5, 6, 7):
            cnt_q = 3 if qm == 7 else 2
            return f"{cnt_q}图共振[启] · {ln}灯亮"
    return f"独立四图体检 · {ln}灯亮"


def apply_t1_dip_watch_protection(res, item):
    en_cfg = v98.SYS1_PLUGIN_CONFIG["entry"]
    ex_cfg = v98.SYS1_PLUGIN_CONFIG["exit"]
    sig_pool = str(item.get("signal_pool") or "")
    sig_close = v98.to_float(item.get("signal_close"), 0.0)
    sig_score = int(v98.to_float(item.get("signal_score"), 54))
    sig_date = str(item.get("signal_date") or "")
    sig_word = str(item.get("signal_word") or sig_pool)
    sig_reason = str(item.get("signal_reason") or sig_word)
    ref_c = sig_close if sig_close > 0 else float(res.get("close") or 0.0)
    r_s1a = v98.get_pool_rule("S1A")
    r_s1b = v98.get_pool_rule("S1B")
    is_s1a_t1 = sig_pool in tuple(r_s1a.get("pool_types") or ("LOW_QI", "DI_TO_QI", "TU_DEEP", "TU_6L", "PRIME_QI"))
    rcfg = r_s1a if is_s1a_t1 else r_s1b
    dip_deep_px = round(ref_c * v98._pct_to_ratio(rcfg["buy_floor_pct"]), 2)
    dip_px = round(ref_c * v98._pct_to_ratio(rcfg["limit_buy_pct"]), 2)
    chase_hi = round(ref_c * v98._pct_to_ratio(rcfg["direct_buy_hi_pct"]), 2)
    stop_v = round(dip_px * v98._pct_to_ratio(rcfg["stop_pct"]), 2)
    z_obj = dict(res.get("zones") or {})
    z_obj.update({
        "is_t1_watch": True, "sig_close": ref_c, "dip_px": dip_px, "dip_deep_px": dip_deep_px, "chase_hi": chase_hi,
        "stop_line": stop_v, "buy_lo": dip_deep_px,
        "buy_hi": chase_hi,
        "sell_lo": round(dip_px * v98._pct_to_ratio(rcfg["be_arm_pct"]), 2),
        "sell_hi": round(dip_px * v98._pct_to_ratio(rcfg["tp_cap_pct"]), 2),
    })
    engs = list(res.get("matched_engines") or [])
    if sig_pool and sig_pool not in engs:
        engs.insert(0, sig_pool)
    res["pool"] = sig_pool
    res["pool_type"] = sig_pool
    res["is_t1_dip_watch"] = True
    res["signal_date"] = sig_date
    res["signal_close"] = ref_c
    res["signal_stop"] = stop_v
    res["matched_engines"] = engs
    res["focus_score"] = max(sig_score, int(res.get("focus_score") or 0))
    res["hit_word"] = sig_word
    res["hit_charts"] = f"次日守护｜昨({sig_date[5:]}) {sig_reason}"
    res["v98_tag"] = f"🎯 次日动态买带[{sig_word}]｜{dip_deep_px:.2f}~{chase_hi:.2f}"
    res["zones"] = z_obj
    res["price_xi"] = dip_px
    res["price_xi_deep"] = dip_deep_px
    res["price_stop"] = stop_v
    res["tom_def"] = stop_v
    return res


def _append_live_quote_to_df(df, q):
    if df is None or df.empty or not q:
        return df
    _qd_pre = str(q.get("date") or "").strip()[:10]
    _qt_turn = float(q.get("turnover") or 0.0)
    _qt_amt = float(q.get("amount") or 0.0)
    if q.get("is_pre_open") or float(q.get("vol") or 0.0) <= 0.0 or float(q.get("open") or 0.0) <= 0.0:
        if _qt_turn > 0.0 and (not _qd_pre or _qd_pre == str(df["date"].iloc[-1])[:10]):
            df.iloc[-1, df.columns.get_loc("turn_hist")] = _qt_turn
            if _qt_amt > 0.0:
                df.iloc[-1, df.columns.get_loc("amount")] = _qt_amt
        return df
    qd = q.get("date")
    if not qd:
        return df
    live_row = {
        "date": qd, "open": q["open"], "high": q["high"], "low": q["low"],
        "close": q["close"], "vol": q["vol"], "amount": q["amount"],
        "turn_hist": q["turnover"] if q.get("turnover", 0) > 0 else float("nan"),
    }
    if df["date"].iloc[-1] == qd:
        for k, v in live_row.items():
            df.iloc[-1, df.columns.get_loc(k)] = v
    elif qd > df["date"].iloc[-1]:
        df = v98.pd.concat([df, v98.pd.DataFrame([live_row])], ignore_index=True)
    return df


# ==================== 双引擎并驾齐驱全主板并发扫描（一次拉取，独立评判） ====================
def run_dual_system_screener(idx_map, stock_to_hy, is_live_intraday, from_open, use_flags, sh_macro, lw_hist):
    """
    V40.0 全栈重构 · 四线直通单一真源选股引擎（彻底解绑旧三系 scr<=15 / F05_LOCK Top2 掐脖子死锁）：
    - 一次拉取全主板快照 + 一次拉取 280 日前复权 K 线 + 一次 compute_v10_series() 同步裁决四线真源掩码：
      🥇 P1_ZT_LOW (首板低开四金)
      🥈 P2_GAP_K3 (跳空不补圣杯)
      🏅 P4_QUAD_K3 (四核纯血起势)
    - 所有阈值与配额 100% 直读 strategy_rules.json.four_lines.lines.*.screener，改 1 处全栈自动联动。
    """
    use_box, use_gap, use_dragon, use_kw, use_prep = use_flags
    _now_scr = v98.get_bj_now()
    _hm_scr = _now_scr.hour * 60 + _now_scr.minute
    if (1 <= _now_scr.isoweekday() <= 5) and (9 * 60 + 15 <= _hm_scr < 9 * 60 + 25):
        print("09:15-09:24虚拟竞价态硬锁：禁止跑全主板选股，100%保护原池。", flush=True)
        return [], [], {"auction_skip": True, "abort_merge": True, "market_breadth": None, "scan_ts": ""}
    if is_live_intraday and from_open <= 0:
        print("9:25-9:29集合竞价期跳过全主板扫描，保留原池。", flush=True)
        return [], [], {"auction_skip": True, "market_breadth": None, "scan_ts": ""}

    ratio = v98.expected_vol_ratio(from_open) if is_live_intraday else 1.0
    is_early = is_live_intraday and (0 < from_open < 30)
    all_syms = v98.gen_mainboard_symbols()
    batches = [all_syms[i:i + 100] for i in range(0, len(all_syms), 100)]
    quotes = {}
    failed_batches = []
    with ThreadPoolExecutor(max_workers=24) as ex:
        for b_syms, res in zip(batches, ex.map(lambda b: v98.fetch_qt_batch(b, allow_pre_open=True), batches)):
            if res:
                quotes.update(res)
            else:
                failed_batches.append(b_syms)
    if failed_batches:
        time.sleep(0.35)
        for b_syms in failed_batches:
            res_retry = v98.fetch_qt_batch(b_syms, allow_pre_open=True)
            if res_retry:
                quotes.update(res_retry)

    _valid_mb_quotes = [
        _qv for _qv in quotes.values()
        if _is_mainboard_safe(_qv.get("code"))
        and float(_qv.get("close") or 0.0) > 0.0
        and float(_qv.get("prev_close") or 0.0) > 0.0
        and ("退" not in str(_qv.get("name") or "").upper())
    ]
    if len(_valid_mb_quotes) < 2800:
        print(f"🚨 [选股熔断保护] 全主板有效快照仅 {len(_valid_mb_quotes)} 只 (< 2800)，中止本次选股并100%保护原池！", flush=True)
        return [], [], {"auction_skip": True, "abort_merge": True, "snapshot_incomplete": True, "valid_mb_cnt": len(_valid_mb_quotes), "market_breadth": None, "scan_ts": ""}
    if not is_live_intraday:
        _active_mb_cnt = sum(
            1 for _qv in _valid_mb_quotes
            if (not _qv.get("is_pre_open")) and float(_qv.get("vol") or 0.0) > 0.0 and float(_qv.get("amount") or 0.0) > 0.0
        )
        if _active_mb_cnt < 2500:
            _lv_hyd = v98.get_local_vault()
            _latest_td = max(idx_map.keys()) if isinstance(idx_map, dict) and idx_map else ""
            _lv_max_d = str((_lv_hyd.manifest or {}).get("trade_date_max") or "") if _lv_hyd is not None else ""
            if _lv_hyd is not None and _lv_max_d and (not _latest_td or _lv_max_d >= _latest_td):
                _lv_hyd._ensure_recent_loaded(days=60)
                _hyd_ok = 0
                for _qv in _valid_mb_quotes:
                    if (not _qv.get("is_pre_open")) and float(_qv.get("vol") or 0.0) > 0.0:
                        continue
                    _c_h = str(_qv.get("code") or "").strip()
                    _gdf = _lv_hyd._kline_by_code.get(_c_h)
                    if _gdf is not None and len(_gdf) >= 2:
                        _r1 = _gdf.iloc[-1]
                        _r0 = _gdf.iloc[-2]
                        _c1 = round(float(_r1["close_raw"]), 2)
                        _c0 = round(float(_r0["close_raw"]), 2)
                        _qv["open"] = round(float(_r1["open_raw"]), 2)
                        _qv["high"] = round(float(_r1["high_raw"]), 2)
                        _qv["low"] = round(float(_r1["low_raw"]), 2)
                        _qv["close"] = _c1
                        _qv["prev_close"] = _c0
                        _qv["vol"] = float(_r1["vol"] or 0.0)
                        _qv["amount"] = float(_r1["amount"] or 0.0)
                        _qv["date"] = str(_r1["date"])[:10]
                        _qv["zt_price"] = int(_c0 * 1.10 * 100.0 + 0.5 + 1e-8) / 100.0 if _c0 > 0 else 0.0
                        _qv["dt_price"] = int(_c0 * 0.90 * 100.0 + 0.5 + 1e-8) / 100.0 if _c0 > 0 else 0.0
                        _ind_h = _lv_hyd.latest_indicators_by_code.get(_c_h) or {}
                        _tn_h = float(_ind_h.get("turn_pct") or 0.0)
                        if _tn_h > 0 and float(_qv.get("turnover") or 0.0) <= 0.0:
                            _qv["turnover"] = round(_tn_h, 2)
                        _qv["is_pre_open"] = False
                        _hyd_ok += 1
                print(f"🛡️ [盘前快照自愈] 腾讯盘前清零触发本地库回填：已无损恢复 {_hyd_ok} 只主板收盘快照({_lv_max_d})。", flush=True)
            else:
                print(f"🚨 [盘前熔断保护] 盘前有效成交快照仅 {_active_mb_cnt} 只且本地库({_lv_max_d})非最新({_latest_td})，中止选股保护原池！", flush=True)
                return [], [], {"auction_skip": True, "abort_merge": True, "snapshot_incomplete": True, "valid_mb_cnt": _active_mb_cnt, "market_breadth": None, "scan_ts": ""}
    market_breadth = v98.calc_market_breadth(quotes)
    try:
        _em_mb_scr = v98._fetch_em_full_a_breadth_v568() if hasattr(v98, "_fetch_em_full_a_breadth_v568") else None
        if isinstance(_em_mb_scr, dict) and int(_em_mb_scr.get("total") or 0) >= 3500:
            _em_mb_scr["mainboard_total"] = int(market_breadth.get("total") or 0)
            _em_mb_scr["mainboard_up_ratio"] = market_breadth.get("up_ratio")
            _em_mb_scr["mainboard_zt_cnt"] = market_breadth.get("zt_cnt")
            _em_mb_scr["mainboard_dt_cnt"] = market_breadth.get("dt_cnt")
            _em_mb_scr["verify_status"] = "dual_verified" if int(market_breadth.get("total") or 0) >= 2850 else "single_em_qq_drop"
            _em_mb_scr["source_label"] = f"东财全A({_em_mb_scr['total']})+腾讯主板({market_breadth.get('total')})双源核验"
            market_breadth = _em_mb_scr
    except Exception:
        pass
    _today_zt_list = []
    for _qz in quotes.values():
        _nmz = str(_qz.get("name", "")).upper()
        if "ST" in _nmz or _nmz.startswith("S") or "退" in _nmz:
            continue
        _cz = str(_qz.get("code") or "").strip()
        if not _is_mainboard_safe(_cz):
            continue
        _pcz, _clz = float(_qz.get("prev_close") or 0.0), float(_qz.get("close") or 0.0)
        if _pcz <= 0 or _clz <= 0:
            continue
        _ztpz = float(_qz.get("zt_price") or 0.0)
        _pctz = (_clz - _pcz) / _pcz * 100.0
        if (_ztpz > 0 and _clz >= _ztpz - 1e-4) or (_ztpz <= 0 and _pctz >= 9.85):
            _today_zt_list.append(_cz)
    if isinstance(market_breadth, dict):
        market_breadth["zt_codes"] = _today_zt_list[:120]
        _sec_zt_map = {}
        for _zc in _today_zt_list:
            _zhy = str((stock_to_hy or {}).get(_zc) or "").strip()
            if _zhy and _zhy not in ("未知", "A股", "其他"):
                _sec_zt_map[_zhy] = _sec_zt_map.get(_zhy, 0) + 1
        market_breadth["sector_zt_map"] = _sec_zt_map

    p1_p = v98.get_four_line_screener_params("P1_ZT_LOW")
    p2_p = v98.get_four_line_screener_params("P2_GAP_K3")
    p4_p = v98.get_four_line_screener_params("P4_QUAD_K3")
    _s2_cfg, s2_g, s2_c5 = _get_s2_cfg_parts()
    candidates = []

    for q in quotes.values():
        nm = str(q.get("name", "")).upper()
        if "ST" in nm or nm.startswith("S") or "退" in nm:
            continue
        code_s = str(q.get("code") or "").strip()
        if not _is_mainboard_safe(code_s):
            continue
        if q["close"] <= 0 or q["prev_close"] <= 0:
            continue

        mv = float(q.get("float_mv") or 0.0)
        pct_v = (q["close"] - q["prev_close"]) / q["prev_close"] * 100.0
        is_one_word = abs(float(q["high"]) - float(q["low"])) <= max(0.01, float(q["close"]) * 0.001)
        is_zt_now = (
            (q["zt_price"] > 0 and q["close"] >= q["zt_price"] - 1e-4 and abs(q["close"] - q["high"]) < 1e-4)
            or (q["zt_price"] <= 0 and pct_v >= 9.45 and abs(q["close"] - q["high"]) <= max(0.01, q["close"] * 0.001))
        )
        est_amt = q["amount"] / ratio if is_live_intraday else q["amount"]
        est_turn = (q["turnover"] / ratio) if (is_live_intraday and q["turnover"] > 0) else q["turnover"]
        t_s3_eff = float(est_turn if is_live_intraday else (q.get("turnover") or 0.0))

        # 🥇 P1 首板低开四金 直通初筛（非一字首板涨停，盘中兼容实时与折算换手，彻底摆脱旧 F05_LOCK 卡脖子）
        p1_pre = False
        if USE_SYS2 and is_zt_now and (not is_one_word) and q["close"] >= float(p1_p.get("min_price", 2.5)):
            if est_amt >= float(p1_p.get("min_amt_wan", 4000.0)) * 0.85e4:
                t_raw = float(q.get("turnover") or 0.0)
                t_lo_chk = max(1.0, float(p1_p.get("turn_min", 3.0)) - 1.2)
                t_hi_chk = float(p1_p.get("turn_max", 10.0)) + 2.0
                if t_raw <= 0.0 or (t_lo_chk <= t_raw <= t_hi_chk) or (t_lo_chk <= t_s3_eff <= t_hi_chk):
                    p1_pre = True

        # 🥈 P2 跳空不补圣杯 直通初筛
        p2_pre = False
        if (not is_zt_now) and q["close"] >= float(p2_p.get("min_price", 2.5)) and est_amt >= float(p2_p.get("min_amt_wan", 4000.0)) * 0.85e4:
            if q["open"] >= q["prev_close"] * (1.0 + max(0.5, float(p2_p.get("gap_min_pct", 1.0)) - 0.25) / 100.0) and q["close"] >= q["open"] * 0.975:
                if t_s3_eff <= 0.0 or (max(1.2, float(p2_p.get("turn_min", 2.0)) - 0.5) <= t_s3_eff <= float(p2_p.get("turn_max", 8.0)) + 1.5):
                    p2_pre = True

        # 🏅 P4 四核纯血起势 直通初筛（彻底解绑旧 eval_engine_keyword scr<=15 针眼死锁！）
        p4_pre = False
        if USE_SYS1 and (not is_zt_now) and q["close"] >= float(p4_p.get("min_price", 2.5)) and est_amt >= float(p4_p.get("min_amt_wan", 4000.0)) * 0.85e4:
            if (float(p4_p.get("pct_min", 3.0)) - 0.5) <= pct_v <= (float(p4_p.get("pct_max", 8.5)) + 0.8) and q["close"] >= q["open"] * 0.995:
                if t_s3_eff <= 0.0 or (max(1.2, float(p4_p.get("turn_min", 2.0)) - 0.5) <= t_s3_eff <= float(p4_p.get("turn_max", 6.0)) + 2.0):
                    p4_pre = True

        # 经典四核波段辅助补充初筛（不阻塞三线，兼容 S1 精锐指标展示）
        s1_extra = False
        if USE_SYS1 and (not p4_pre) and (not is_zt_now) and (15.0 <= mv <= 500.0) and q["close"] >= 2.2 and (2.3 <= pct_v <= 9.8):
            blown_zt = q["zt_price"] > 0 and q["high"] >= q["zt_price"] - 1e-4 and (not is_zt_now)
            if (not blown_zt) and est_amt >= v98.calc_dynamic_liq_floor(mv) * 0.92:
                if t_s3_eff <= 0.0 or (float(v98.get_pool_rule("S1B").get("min_turn_pct", 2.0)) <= t_s3_eff < 20.0):
                    s1_extra = True

        if p1_pre or p2_pre or p4_pre or s1_extra:
            candidates.append((q, p1_pre, p2_pre, p4_pre, s1_extra))

    print(
        f"⚡ V46.9 纯三线直通极速扫描(36线程) | 广度:{market_breadth['label']}(涨{market_breadth['up_ratio']}%) | 初筛:{len(candidates)}只 "
        f"(P1首板={sum(1 for x in candidates if x[1])} / P2跳空={sum(1 for x in candidates if x[2])} / P3起势={sum(1 for x in candidates if x[3])})",
        flush=True,
    )

    pick_kw_flags = (v98.env_flag("PICK_3_ACTIVE", True), v98.env_flag("PICK_2_ACTIVE", True), False, False)

    def _quick_four_lines_eval(tup):
        q, p1_pre, p2_pre, p4_pre, s1_extra = tup
        df, _, has_real_amt = v98.fetch_daily_kline(q["symbol"], days=280, qfq=True)
        if df.empty or len(df) < 65:
            return None
        df = _append_live_quote_to_df(df, q)
        if (not is_live_intraday) and float(q.get("turnover") or 0.0) > 0.0 and len(df) > 0:
            _qd_chk = str(q.get("date") or "").strip()[:10]
            if (not _qd_chk) or (_qd_chk == str(df["date"].iloc[-1])[:10]):
                df.iloc[-1, df.columns.get_loc("turn_hist")] = float(q["turnover"])
        mv = float(q.get("float_mv") or 50.0)
        peer_name, peer_map = v98.get_peer_benchmark(mv)
        s = v98.compute_v10_series(
            df=df, idx_map=idx_map, peer_close_map=peer_map, peer_name=peer_name,
            capital=q["capital"], is_valid_mb=True, is_live_intraday=is_live_intraday,
            from_open=from_open, has_real_amount=has_real_amt, chip_lookback=300,
        )
        i = s["n"] - 1
        r0_val = float(s["r0_score_arr"][i])
        fl_hits = []
        if USE_SYS2 and bool(s["line_p1_zt_mask"][i]):
            fl_hits.append("P1_ZT_LOW")
        if bool(s["line_p2_gap_mask"][i]):
            fl_hits.append("P2_GAP_K3")
        if USE_SYS1 and bool(s["line_p4_quad_mask"][i]):
            fl_hits.append("P4_QUAD_K3")

        s1_hit = None
        if USE_SYS1 and (p4_pre or s1_extra):
            rk = v98.eval_engine_keyword(
                s, i, pick_kw_flags,
                is_loss=bool(q.get("is_loss", False)),
                is_low_val=bool(q.get("is_low_val", False)),
                market_breadth=market_breadth, mv=mv,
            )
            if rk.get("passed") and int(rk.get("score", 0)) >= V14_MIN_TECH_SCORE:
                s1_hit = (q, rk["pool"], float(rk.get("v156_score") or rk["score"]))

        s2_hits = []
        if USE_SYS2 and p1_pre and len(df) >= 130:
            code_c = str(q.get("code") or "").strip()
            s2_hits = _s2_eval_two_conditions(
                df_ohlcv=df, code=code_c, name=str(q.get("name") or code_c),
                float_mv=mv, capital=float(q.get("capital") or 0.0),
                free_turnover_pct=(float(q["turnover"]) if q.get("turnover", 0) > 0 else None),
                sh_bull20=bool(sh_macro.get("sh_bull20", True)),
                sh_ma60_safe=bool(sh_macro.get("sh_ma60_safe", True)),
                mkt_up_ok=bool(sh_macro.get("mkt_up_ok", True)),
                nuke_safe=bool(sh_macro.get("nuke_safe", True)),
                f05_exit_mode=F05_EXIT_MODE,
            )
            if s2_hits:
                recent3 = lw_eng.get_recent_daily_for_sys2(lw_hist, code_c, max_days=3)
                for h in s2_hits:
                    h["hist_dark_audit"] = _s2_eval_hist_dark_3d(h["cond_id"], recent3)

        _chip_st_cur = getattr(v98._TLS, "last_chip_state", None)
        _keep_aux = bool(isinstance(s, dict) and int(s.get("n") or 0) >= 65 and float(q.get("amt_wan") or q.get("amount") or 0.0) >= 3000.0)
        if (not fl_hits) and (s1_hit is None) and (not s2_hits):
            if not _keep_aux:
                return None
            return ("AUX_ONLY", q, s, _chip_st_cur)
        return (q, fl_hits, r0_val, s1_hit, s2_hits, df, has_real_amt, s, _chip_st_cur)

    fl_buckets = {"P1_ZT_LOW": [], "P2_GAP_K3": [], "P4_QUAD_K3": []}
    s1_raw_hits = []
    s2_flat_hits = []
    df_cache = {}
    s_cache = {}
    aux_s_cache = {}
    aux_q_by_code = {}
    q_by_code = {}
    fl_lines_by_code = {}

    with ThreadPoolExecutor(max_workers=36) as ex:
        futs = [ex.submit(_quick_four_lines_eval, item) for item in candidates]
        for fut in as_completed(futs):
            try:
                res = fut.result()
            except Exception as _ev_err:
                print(f"⚠️ 单股快筛异常已防弹跳过: {_ev_err}", flush=True)
                continue
            if res is None:
                continue
            if isinstance(res, tuple) and len(res) == 4 and res[0] == "AUX_ONLY":
                _, q_aux, s_aux, cs_aux = res
                c_aux = str(q_aux["code"]).strip()
                aux_s_cache[c_aux] = (s_aux, cs_aux)
                aux_q_by_code[c_aux] = q_aux
                continue
            q, fl_hits, r0_val, s1_h, s2_h_list, df_one, has_amt_one, s_one, chip_st_one = res
            c_code = str(q["code"]).strip()
            df_cache[c_code] = (df_one, has_amt_one)
            s_cache[c_code] = (s_one, chip_st_one)
            aux_s_cache[c_code] = (s_one, chip_st_one)
            q_by_code[c_code] = q
            aux_q_by_code[c_code] = q
            if fl_hits:
                fl_lines_by_code[c_code] = list(fl_hits)
                for lk in fl_hits:
                    fl_buckets[lk].append((c_code, r0_val, q))
            if s1_h is not None:
                s1_raw_hits.append(s1_h)
            if s2_h_list:
                for h in s2_h_list:
                    h_copy = dict(h)
                    h_copy["_q"] = q
                    h_copy["_all_hits"] = s2_h_list
                    s2_flat_hits.append(h_copy)

    # 1) 四线直通配额：V51.2 实测提纯排序（P1低位轻套置顶 / P3剔除高位沉底 / 全参数直读 strategy_rules.json）
    _v51_wd = v98.get_v51_combat_ssot()
    _v31_wd = v98.get_v31_purification_ssot()
    _low_g60_wd = float(_v51_wd.get("pos_tier_low_max_g60", 15.0))
    _p3_ban_g60_wd = float(_v31_wd.get("p3_max_g60_pct", _v51_wd.get("p3_high_pos_ban_g60", 35.0)))
    _ov_light_wd = float(_v31_wd.get("p2_ov05_light_max", _v51_wd.get("ov05_light_max", 15.0)))

    def _bucket_sort_key(lk_name, item_tup):
        c_k, r0_k, _q_k = item_tup
        _s_k = (s_cache.get(c_k) or (None, None))[0] or {}
        _n_k = int(_s_k.get("n") or 0)
        _g60_k = float(_s_k["gain60"][_n_k - 1]) if (_n_k > 0 and "gain60" in _s_k) else 99.0
        _ov_k = float(_s_k["ov_0_5"][_n_k - 1]) if (_n_k > 0 and "ov_0_5" in _s_k) else 99.0
        _v521_cfg = v98.get_v521_vacuum_reswall_ssot() if hasattr(v98, "get_v521_vacuum_reswall_ssot") else {}
        _v521_on = bool(_v521_cfg.get("enabled", True))
        _rw_k = v98.calc_res_wall_v521(_s_k, idx=_n_k - 1, cfg=_v521_cfg) if (_v521_on and _n_k > 0 and hasattr(v98, "calc_res_wall_v521")) else {}
        _is_vac_k = 1 if (_v521_on and bool(_rw_k.get("is_true_vacuum"))) else 0
        _r0_eff_k = float(r0_k) - (float(_v521_cfg.get("resonance_wall_r0_penalty", 15.0)) if (_v521_on and bool(_rw_k.get("is_resonance_wall"))) else 0.0)
        if bool(_rw_k.get("d_break_is_iron")):
            _r0_eff_k -= 25.0
        if lk_name == "P1_ZT_LOW":
            return (_is_vac_k, 1 if _g60_k < _low_g60_wd else 0, 1 if _ov_k <= _ov_light_wd else 0, _r0_eff_k)
        _mv_k = float(_s_k["dyn_mv_yi"][_n_k - 1]) if (_n_k > 0 and "dyn_mv_yi" in _s_k) else float((_q_k or {}).get("float_mv") or 999.0)
        _ov60_k = float(_s_k["ov60_fast"][_n_k - 1]) if (_n_k > 0 and "ov60_fast" in _s_k) else 99.0
        _v52_sort = (v98.get_v52_light_cap_ssot().get("smart_sort_policy") or {}) if hasattr(v98, "get_v52_light_cap_ssot") else {}
        _lt_mv = float(_v52_sort.get("light_mv_bonus_max_yi", 60.0))
        _lt_ov60 = float(_v52_sort.get("light_ov60_bonus_max_pct", 35.0))
        _is_light_mv = 1 if (0.0 < _mv_k <= _lt_mv) else 0
        _is_light_ov60 = 1 if _ov60_k <= _lt_ov60 else 0
        if lk_name == "P4_QUAD_K3":
            return (_is_vac_k, 1 if _g60_k < _p3_ban_g60_wd else 0, _is_light_mv, _is_light_ov60, 1 if _ov_k <= _ov_light_wd else 0, 1 if _g60_k < _low_g60_wd else 0, _r0_eff_k)
        return (_is_vac_k, _is_light_mv, _is_light_ov60, 1 if _ov_k <= _ov_light_wd else 0, _r0_eff_k)

    fl_picked_codes = set()
    fl_counts = {}
    for lk, cfg_l in (("P1_ZT_LOW", p1_p), ("P2_GAP_K3", p2_p), ("P4_QUAD_K3", p4_p)):
        lim_l = int(cfg_l.get("quota_top_n", 8))
        arr = sorted(fl_buckets[lk], key=lambda x: _bucket_sort_key(lk, x), reverse=True)
        if lk == "P2_GAP_K3":
            arr = v98.filter_p2_sector_top3(
                arr,
                sector_fn=lambda x: str(stock_to_hy.get(x[0]) or "").strip(),
                score_fn=lambda x: float(x[1] or 0.0),
            )
        picked_n = 0
        for c_code, _r0, _q in arr[:lim_l]:
            fl_picked_codes.add(c_code)
            picked_n += 1
        fl_counts[lk] = picked_n

    # 2) V47.6 斩断旧s1/s2强行贴牌污染：仅允许已通过纯三线真源掩码(fl_picked_codes)的标的入池
    s1_picked_codes = set()
    s2_by_code = {}
    lim_s2 = int(v98.get_pool_rule("S2").get("quota_top_n", 2))
    for h in _s2_rank_candidates([h for h in s2_flat_hits if h.get("cond_id") == "COND_F05_LOCK"]):
        code = str(h.get("code") or h["_q"]["code"]).strip()
        if code in fl_picked_codes and ("P1_ZT_LOW" in (fl_lines_by_code.get(code) or [])) and code not in s2_by_code:
            s2_by_code[code] = (h["_q"], h["_all_hits"])
            if len(s2_by_code) >= lim_s2:
                break

    all_picked_codes = sorted(fl_picked_codes)

    def _build_full_v40(code):
        q = q_by_code[code]
        df_use, has_amt_use = df_cache.get(code, (None, False))
        s_use, chip_st_use = s_cache.get(code, (None, None))
        res, s_obj = v98.analyze_stock_v98(
            q, idx_map, stock_to_hy, is_live_intraday, from_open,
            True, pick_kw_flags, market_breadth, (True, False, False, False),
            return_series=True, df_override=df_use, has_real_amount_override=has_amt_use,
            series_override=s_use, chip_state_override=chip_st_use,
        )
        if not res:
            return None
        res["hit_summary"] = extract_hit_summary_py(s_obj, res)
        if code in fl_lines_by_code:
            res["_fl_direct_lines"] = list(fl_lines_by_code[code])
        if df_use is not None:
            res["_df_ref"] = df_use
        return res

    full_s1_picked, full_s2_picked = [], []
    if all_picked_codes:
        with ThreadPoolExecutor(max_workers=24) as ex:
            for res in ex.map(_build_full_v40, all_picked_codes):
                if not res:
                    continue
                c = str(res["code"]).strip()
                if (c in fl_picked_codes) or (c in s1_picked_codes):
                    full_s1_picked.append(res)
                if c in s2_by_code:
                    full_s2_picked.append((res, s2_by_code[c][1]))

    # V53.0/V56.8 独立全市场关键词共振(超短)扫描（使用全量 aux_s_cache，绝不只扫 P1/P2/P3 入围股！）
    _v53_kw_hits = []
    _v53_up_r = float((market_breadth or {}).get("up_ratio") or 50.0)
    _v53_sec_zt = dict((market_breadth or {}).get("sector_zt_map") or {})
    for _kc, (_ks, _kcs) in aux_s_cache.items():
        if not isinstance(_ks, dict) or int(_ks.get("n") or 0) <= 0:
            continue
        _ki = int(_ks["n"]) - 1
        _kq = aux_q_by_code.get(_kc) or q_by_code.get(_kc) or {}
        _kind = str(stock_to_hy.get(_kc) or "").strip() or "A股"
        _k_rw = v98.calc_res_wall_v521(_ks, idx=_ki) if hasattr(v98, "calc_res_wall_v521") else {}
        _k_rec = {
            "v53_di_cnt": int(_ks["v53_di_cnt"][_ki]) if "v53_di_cnt" in _ks else 0,
            "v53_qi_cnt": int(_ks["v53_qi_cnt"][_ki]) if "v53_qi_cnt" in _ks else 0,
            "v53_xi_cnt": int(_ks["v53_xi_cnt"][_ki]) if "v53_xi_cnt" in _ks else 0,
            "v53_di_to_qi": bool(_ks["v53_di_to_qi"][_ki]) if "v53_di_to_qi" in _ks else False,
            "v53_pre_di_to_xi": bool(_ks["v53_pre_di_to_xi"][_ki]) if "v53_pre_di_to_xi" in _ks else False,
            "v53_stag5_res": bool(_ks["v53_stag5_res"][_ki]) if "v53_stag5_res" in _ks else False,
            "v53_gong_warn": bool(_ks["v53_gong_warn"][_ki]) if "v53_gong_warn" in _ks else False,
            "v53_neg_hard": bool(_ks["v53_neg_hard"][_ki]) if "v53_neg_hard" in _ks else False,
            "ortho_lights": int(_ks["ortho_lights"][_ki]) if "ortho_lights" in _ks else int(_ks["lights"][_ki]),
            "dyn_mv_yi": float(_ks["dyn_mv_yi"][_ki]) if "dyn_mv_yi" in _ks else float(_kq.get("float_mv") or 0.0),
            "ov05_v2": float(_k_rw.get("ov05_v2", float(_ks["ov05_fast"][_ki]) if "ov05_fast" in _ks else 20.0)),
            "dist_res1_pct": float(_k_rw.get("dist_res1_pct", float(_ks["eff_res_dist_arr"][_ki]) if "eff_res_dist_arr" in _ks else 5.0)),
            "gain60": float(_ks["gain60"][_ki]) if "gain60" in _ks else 0.0,
            "d_break": float(_k_rw.get("d_break", 0.0)),
            "d_break_is_iron": bool(_k_rw.get("d_break_is_iron", False)),
            "close": float(_ks["C"][_ki]),
        }
        _k_ev = v98.evaluate_v53_kw_resonance_stock(_k_rec, up_ratio=_v53_up_r, sector_zt_cnt=int(_v53_sec_zt.get(_kind, 0)))
        if _k_ev.get("hit"):
            _v53_kw_hits.append({
                "code": _kc, "name": str(_kq.get("name") or _kc), "ind": _kind or "A股",
                "price": round(float(_ks["C"][_ki]), 2), "prev_close": round(float(_ks["C"][_ki]), 2),
                "chg": round(float(_ks["pct"][_ki]), 2),
                "float_mv": round(_k_rec["dyn_mv_yi"], 1), "ov05": round(_k_rec["ov05_v2"], 1),
                "d_break": round(_k_rec["d_break"], 2), "dist_res1_pct": round(_k_rec["dist_res1_pct"], 1),
                "gain60": round(_k_rec["gain60"], 1),
                "ortho_lights": _k_rec["ortho_lights"],
                "ortho_lights_bits": [int(bool(_ks[f"ortho_l{j}"][_ki])) for j in range(1, 7)] if "ortho_l1" in _ks else [0]*6,
                "sector_zt_cnt": int(_v53_sec_zt.get(_kind, 0)),
                "v53_di_cnt": _k_rec["v53_di_cnt"], "v53_qi_cnt": _k_rec["v53_qi_cnt"],
                "v53_xi_cnt": _k_rec["v53_xi_cnt"], "v53_di_to_qi": _k_rec["v53_di_to_qi"],
                "v53_pre_di_to_xi": _k_rec["v53_pre_di_to_xi"], "v53_stag5_res": _k_rec["v53_stag5_res"],
                "track_key": _k_ev["track_key"], "track_label": _k_ev["track_label"], "tracks": _k_ev["tracks"],
                "buy_lo_pct": _k_ev["buy_lo_pct"], "buy_hi_pct": _k_ev["buy_hi_pct"],
                "buy_lo_px": _k_ev["buy_lo_px"], "buy_hi_px": _k_ev["buy_hi_px"], "buy_band": _k_ev["buy_band"],
                "exit_code": _k_ev["exit_code"], "stop_px": _k_ev["stop_px"], "half_px": _k_ev["half_px"], "full_px": _k_ev["full_px"],
                "sell_rule": _k_ev["sell_rule"], "bench_txt": _k_ev["bench_txt"], "badges": _k_ev["badges"],
                "is_gray": bool(_k_ev["is_gray"]), "gray_reason": _k_ev["gray_reason"],
                "signal_date": str(_ks["dates"][_ki])[:10] if _ks.get("dates") else "",
            })
    globals()["_V53_KW_SCAN_CACHE"] = _v53_kw_hits

    # V53.3/V56.8 第8独立策略卡「🦵 09:25 反核大长腿」全市场扫描（使用全量 aux_s_cache + CYQ_V2 + 广度<40%防守）
    _v53_anll_hits = []
    for _ac, (_as, _acs) in aux_s_cache.items():
        if not isinstance(_as, dict) or int(_as.get("n") or 0) < 25:
            continue
        _ai = int(_as["n"]) - 1
        _aq = aux_q_by_code.get(_ac) or q_by_code.get(_ac) or {}
        _aind = str(stock_to_hy.get(_ac) or "").strip() or "A股"
        _a_rw = v98.calc_res_wall_v521(_as, idx=_ai) if hasattr(v98, "calc_res_wall_v521") else {}
        _aC = _as["C"]; _aO = _as["O"]; _aH = _as["H"]; _aL = _as["L"]; _aPct = _as["pct"]
        _c_now = float(_aC[_ai])
        _w10_s = max(0, _ai - 9)
        _max_pct_10d = float(max(_aPct[_w10_s:_ai + 1])) if _ai >= 0 else 0.0
        _max_h10 = float(max(_aH[_w10_s:_ai + 1])) if _ai >= 0 else _c_now
        _pb_10d = ((_c_now - _max_h10) / _max_h10 * 100.0) if _max_h10 > 0 else 0.0
        _w5_s = max(0, _ai - 4)
        _has_ll_5d = any(
            (float(_aH[j]) > float(_aL[j])) and ((min(float(_aO[j]), float(_aC[j])) - float(_aL[j])) / (float(_aH[j]) - float(_aL[j])) >= 0.25)
            for j in range(_w5_s, _ai + 1)
        )
        _prev_pct = float(_aPct[_ai])
        _two_drop = _prev_pct + (float(_aPct[_ai - 1]) if _ai >= 1 else 0.0)
        _prev_c_1 = float(_aC[_ai - 1]) if _ai >= 1 else _c_now
        _prev_is_zt = (_prev_pct >= 9.5) and (abs(_c_now - float(_aH[_ai])) <= max(0.02, _c_now * 0.002))
        _prev_bomb = (_prev_c_1 > 0) and ((float(_aH[_ai]) / _prev_c_1 - 1.0) >= 0.095) and (not _prev_is_zt)
        _c5_ref = float(_aC[_ai - 5]) if _ai >= 5 else _c_now
        _c20_ref = float(_aC[_ai - 20]) if _ai >= 20 else _c_now
        _g5 = ((_c_now / _c5_ref - 1.0) * 100.0) if _c5_ref > 0 else 0.0
        _g20 = ((_c_now / _c20_ref - 1.0) * 100.0) if _c20_ref > 0 else 0.0
        _ma20_v = float(_as["ma20"][_ai]) if ("ma20" in _as and float(_as["ma20"][_ai]) > 0) else _c_now
        _bias20 = ((_c_now / _ma20_v - 1.0) * 100.0) if _ma20_v > 0 else 0.0
        _amt20_v = float(sum(_as["amt"][max(0, _ai - 19):_ai + 1]) / max(1, min(20, _ai + 1)) / 10000.0) if "amt" in _as else 5000.0
        _amp_a = max(float(_aH[_ai]) - float(_aL[_ai]), 0.001)
        _upper_sh_a = round((float(_aH[_ai]) - max(float(_aO[_ai]), _c_now)) / _amp_a * 100.0, 1)
        _had_crash10_a = any(float(_aPct[j]) <= -7.5 for j in range(_w10_s, _ai + 1))
        _v53_svb = market_breadth.get("small_vs_big_spread_pct") if isinstance(market_breadth, dict) else None
        _a_rec = {
            "close": _c_now,
            "dyn_mv_yi": float(_as["dyn_mv_yi"][_ai]) if "dyn_mv_yi" in _as else float(_aq.get("float_mv") or 0.0),
            "ov05_v2": float(_a_rw.get("ov05_v2", float(_as["ov05_fast"][_ai]) if "ov05_fast" in _as else 20.0)),
            "dist_res1_pct": float(_a_rw.get("dist_res1_pct", float(_as["eff_res_dist_arr"][_ai]) if "eff_res_dist_arr" in _as else 5.0)),
            "gain60": float(_as["gain60"][_ai]) if "gain60" in _as else 0.0,
            "gain5": _g5, "gain20": _g20, "bias20": _bias20,
            "d_break": float(_a_rw.get("d_break", 0.0)),
            "d_break_is_iron": bool(_a_rw.get("d_break_is_iron", False)),
            "prev_is_zt": _prev_is_zt, "prev_bomb": _prev_bomb,
            "avg_amt20_wan": _amt20_v,
            "max_pct_10d": _max_pct_10d, "pb_10d": _pb_10d, "has_long_leg_5d": _has_ll_5d,
            "prev_pct": _prev_pct, "two_day_drop": _two_drop,
            "upper_sh": _upper_sh_a, "had_crash10": _had_crash10_a,
        }
        _a_ev = v98.evaluate_v53_anti_nuke_longleg_stock(_a_rec, up_ratio=_v53_up_r, sector_zt_cnt=int(_v53_sec_zt.get(_aind, 0)), small_vs_big=_v53_svb)
        if _a_ev.get("hit"):
            _v53_anll_hits.append({
                "code": _ac, "name": str(_aq.get("name") or _ac), "ind": _aind or "A股",
                "price": round(_c_now, 2), "prev_close": round(_c_now, 2), "chg": round(_prev_pct, 2),
                "float_mv": round(_a_rec["dyn_mv_yi"], 1), "ov05": round(_a_rec["ov05_v2"], 1),
                "d_break": round(_a_rec["d_break"], 2), "dist_res1_pct": round(_a_rec["dist_res1_pct"], 1),
                "gain60": round(_a_rec["gain60"], 1), "pb_10d": round(_pb_10d, 1),
                "ortho_lights": int(_as["ortho_lights"][_ai]) if "ortho_lights" in _as else int(_as["lights"][_ai]),
                "sector_zt_cnt": int(_v53_sec_zt.get(_aind, 0)),
                "track_key": _a_ev["track_key"], "track_label": _a_ev["track_label"], "tracks": _a_ev["tracks"],
                "buy_lo_pct": _a_ev["buy_lo_pct"], "buy_hi_pct": _a_ev["buy_hi_pct"],
                "buy_lo_px": _a_ev["buy_lo_px"], "buy_hi_px": _a_ev["buy_hi_px"], "ref_buy_px": _a_ev["ref_buy_px"],
                "buy_band": _a_ev["buy_band"], "exit_code": _a_ev["exit_code"],
                "stop_px": _a_ev["stop_px"], "half_px": _a_ev["half_px"], "full_px": _a_ev["full_px"],
                "sell_rule": _a_ev["sell_rule"], "bench_txt": _a_ev["bench_txt"], "badges": _a_ev["badges"],
                "is_gray": bool(_a_ev["is_gray"]), "gray_reason": _a_ev["gray_reason"],
                "signal_date": str(_as["dates"][_ai])[:10] if _as.get("dates") else "",
            })
    globals()["_V53_ANLL_SCAN_CACHE"] = _v53_anll_hits

    # V56.7/V56.8 第10大策略池「🌊 14:50 尾盘蓄势(3模式动态切换·B版)」全市场扫描（使用全量 aux_s_cache，覆盖全部主板流通股！）
    _v567_xs_cands = []
    _v567_mb = market_breadth if isinstance(market_breadth, dict) else {}
    _v567_up_r = float(_v567_mb.get("up_ratio") if _v567_mb.get("up_ratio") is not None else 50.0)
    _v567_zt_cnt = float(_v567_mb.get("zt_cnt") or 40.0)
    _v567_svb = float(_v567_mb.get("small_vs_big_spread_pct") if _v567_mb.get("small_vs_big_spread_pct") is not None else 0.0)
    _v567_sec_zt = dict(_v567_mb.get("sector_zt_map") or {})
    for _xc, (_xs, _xcs) in aux_s_cache.items():
        if not isinstance(_xs, dict) or int(_xs.get("n") or 0) < 65:
            continue
        _xq = aux_q_by_code.get(_xc) or q_by_code.get(_xc) or {}
        _xnm = str(_xq.get("name") or _xc)
        if "ST" in _xnm.upper():
            continue
        _xi = int(_xs["n"]) - 1
        _xO = _xs["O"]; _xH = _xs["H"]; _xL = _xs["L"]; _xC = _xs["C"]
        _xs_out = v98.compute_xushi_tail_signal_arrays(_xO, _xH, _xL, _xC)
        if not bool(_xs_out["pass_mask"][_xi]):
            continue
        _xc_now = float(_xC[_xi])
        _xo_now = float(_xO[_xi])
        _xh_now = float(_xH[_xi])
        _xl_now = float(_xL[_xi])
        _x_rng = max(_xh_now - _xl_now, 1e-6)
        _x_vwap = float(_xq.get("vwap") or ((_xh_now + _xl_now + _xc_now) / 3.0))
        _x_cvwap = ((_xc_now / _x_vwap) - 1.0) * 100.0 if _x_vwap > 0 else 0.0
        _x_cpos = (_xc_now - _xl_now) / _x_rng
        _x_body = ((_xc_now - _xo_now) / max(_xo_now, 1e-6)) * 100.0
        _x_lsh = ((min(_xo_now, _xc_now) - _xl_now) / max(_xc_now, 1e-6)) * 100.0
        _x_ush = ((_xh_now - max(_xo_now, _xc_now)) / max(_xc_now, 1e-6)) * 100.0
        _x_turn = float(_xq.get("hsl") or (_xs["turn"][_xi] if "turn" in _xs else 0.0))
        _x_vr5 = float(_xs["vr5"][_xi]) if "vr5" in _xs else 1.0
        _x_amt_yi = float(_xs["amt"][_xi]) / 1e8 if "amt" in _xs else (float(_xq.get("amt_wan") or 0.0) / 10000.0)
        _x_pct_arr = _xs["pct"]
        _x_zt20 = sum(1 for _k in range(max(0, _xi - 19), _xi + 1) if float(_x_pct_arr[_k]) >= 9.5)
        _x_zt5 = sum(1 for _k in range(max(0, _xi - 4), _xi + 1) if float(_x_pct_arr[_k]) >= 9.5)
        _x_ma5 = float(_xs["ma5"][_xi]) if "ma5" in _xs else _xc_now
        _x_ma20 = float(_xs["ma20"][_xi]) if "ma20" in _xs else _xc_now
        _x_rw = v98.calc_res_wall_v521(_xs, idx=_xi) if hasattr(v98, "calc_res_wall_v521") else {}
        _xind = str(stock_to_hy.get(_xc) or "").strip() or "A股"
        _v567_xs_cands.append({
            "code": _xc,
            "name": _xnm,
            "ind": _xind,
            "price": _xc_now,
            "low_px": _xl_now,
            "float_mv": float(_xs["dyn_mv_yi"][_xi]) if "dyn_mv_yi" in _xs else float(_xq.get("float_mv") or 0.0),
            "xs_score": float(_xs_out["xs_score"][_xi]),
            "xs_ret": float(_xs_out["xs_ret"][_xi]),
            "c_vs_vwap": _x_cvwap,
            "close_pos": _x_cpos,
            "body_pct": _x_body,
            "lower_sh": _x_lsh,
            "upper_sh": _x_ush,
            "turn_pct": _x_turn,
            "vr5": _x_vr5,
            "amt_yi": _x_amt_yi,
            "had_zt_20d": _x_zt20,
            "had_zt_5d": _x_zt5,
            "gain60": float(_xs["gain60"][_xi]) if "gain60" in _xs else 0.0,
            "atr_pct": float(_xs["atr_pct"][_xi]) if "atr_pct" in _xs else 3.5,
            "dist_ma5": ((_xc_now / _x_ma5) - 1.0) * 100.0 if _x_ma5 > 0 else 0.0,
            "dist_ma20": ((_xc_now / _x_ma20) - 1.0) * 100.0 if _x_ma20 > 0 else 0.0,
            "ov05": float(_x_rw.get("ov05_v2", float(_xs["ov05_fast"][_xi]) if "ov05_fast" in _xs else 15.0)),
            "d_break": float(_x_rw.get("d_break", 0.0)),
            "sup60": float(_xs["sup60"][_xi]) if "sup60" in _xs else 60.0,
            "scr": float(_xs["scr"][_xi]) if "scr" in _xs else 11.0,
            "winner": float(_xs["winner"][_xi]) if "winner" in _xs else 65.0,
            "eff_res_dist": float(_x_rw.get("dist_res1_pct", float(_xs["eff_res_dist_arr"][_xi]) if "eff_res_dist_arr" in _xs else 5.5)),
            "rs_peer": float(_xs["rs_peer"][_xi]) if "rs_peer" in _xs else 2.0,
            "sec_avg_pct": 0.2,
            "sec_zt_cnt": int(_v567_sec_zt.get(_xind, 0)),
            "up_ratio_pct": _v567_up_r,
            "zt_cnt": _v567_zt_cnt,
            "small_vs_big_spread_pct": _v567_svb,
            "prev_1b_big_loss_pct": 9.5,
            "zz1000_pct": float(_v567_mb.get("zz1000_pct") or 0.0),
            "lhb_5d_dir": int(((globals().get("_VAULT_RISK_CTX_CACHE") or {}).get("lhb_5d_dir") or {}).get(str(code), 0)),
            "has_unlock_reduce": bool(str(code) in ((globals().get("_VAULT_RISK_CTX_CACHE") or {}).get("unlock_30d") or {})),
        })
    globals()["_V567_XUSHI_CANDS_CACHE"] = _v567_xs_cands

    print(
        f"✅ {v98.SYSTEM_VERSION} 纯三线直通选股完成 | P1首板[{fl_counts['P1_ZT_LOW']}] / P2跳空[{fl_counts['P2_GAP_K3']}] / "
        f"P3起势[{fl_counts['P4_QUAD_K3']}] ｜ 关键词共振[{len(_v53_kw_hits)}] ｜ 尾盘蓄势底池[{len(_v567_xs_cands)}] ｜ 兼容四核[{len(s1_picked_codes)}] ｜ F05[{len(s2_by_code)}] ｜ 总入池 {len(all_picked_codes)} 只",
        flush=True,
    )
    return full_s1_picked, full_s2_picked, {
        "market_breadth": market_breadth,
        "scan_ts": v98.get_bj_now().strftime("%Y-%m-%d %H:%M:%S"),
    }

def _is_prev_day_t1_item_py(x: dict, trade_date: str, idx_map: dict) -> bool:
    """判断股票是否属于昨日收盘定型的 T+1 今日实战池（全天保护绝不被盘中选股覆盖或误删）"""
    if not isinstance(x, dict):
        return False
    if str(x.get("pool_cohort") or "") == "YESTERDAY_T1":
        sd0 = str(x.get("fl_signal_date") or x.get("signal_date") or x.get("sys2_signal_date") or x.get("added_date") or "").strip()
        if sd0 and count_trade_days_between(sd0, trade_date, idx_map) == 1:
            return True
    if str(x.get("signal_pool") or "") in V19_TIER1_POOLS and count_trade_days_between(str(x.get("signal_date") or ""), trade_date, idx_map) == 1:
        return True
    if bool(x.get("sys2_hits")) and count_trade_days_between(str(x.get("sys2_signal_date") or ""), trade_date, idx_map) == 1:
        return True
    if str(x.get("fl_line") or "").strip() and count_trade_days_between(str(x.get("fl_signal_date") or ""), trade_date, idx_map) == 1:
        return True
    if str(x.get("source") or "").startswith("auto") and count_trade_days_between(str(x.get("added_date") or ""), trade_date, idx_map) == 1:
        return True
    return False


def _is_t2_wash_backup_item_py(x: dict, trade_date: str, idx_map: dict) -> bool:
    """V46.9 判断股票是否属于前日选出、昨日(T+1)未买顺延至今日(T+2)的洗盘空槽替补候选 (gap==2)"""
    if not isinstance(x, dict):
        return False
    t2_cfg = ((v98.STRATEGY_RULES.get("v469_compromise_2slot_engine") or {}).get("t2_wash_backup") or {})
    if not bool(t2_cfg.get("enabled", True)):
        return False
    if v98.to_float(x.get("hold_cost"), 0.0) > 0:
        return False
    fl_ln = str(x.get("fl_line") or "").strip()
    if fl_ln not in ("P1_ZT_LOW", "P2_GAP_K3", "P4_QUAD_K3") and not bool(x.get("sys2_hits")):
        return False
    sd0 = str(x.get("fl_signal_date") or x.get("sys2_signal_date") or x.get("signal_date") or x.get("added_date") or "").strip()
    return bool(sd0 and count_trade_days_between(sd0, trade_date, idx_map) == 2)


def merge_dual_screener_into_pool(pool, s1_items, s2_pairs, trade_date, idx_map, clear_old_auto=False, market_clock=None):
    """
    V37.5 盘中15分钟自动选股 ＋ 昨选/今选双池分家 ＋ 掉队保留「旧」标签绝不淘汰：
    1) 实盘持仓、手动自选、一键智选、昨日T+1实战池(gap==1) 100% 永久保护，盘中绝不覆盖其昨选基准；
    2) 今日盘中曾选出但本轮刷新已不再命中的标的：严禁删除！自动标 intraday_status='OLD' 并记录首次/掉队时间；
    3) 仅清理超过 2 个交易日(gap>=2) 的远古自动选股。
    """
    now_bj_m = v98.get_bj_now()
    now_hm = now_bj_m.strftime("%H:%M")
    _mclk_m = market_clock if isinstance(market_clock, dict) else calc_dual_cutoff_clock_v476_py(trade_date, now_bj=now_bj_m, idx_map=idx_map)
    _sess_m = str(_mclk_m.get("session_state") or "REST_PREP")
    _act_ex_m = str(_mclk_m.get("active_exec_date") or calc_next_trade_date_py(trade_date, idx_map))
    _new_ex_m = calc_next_trade_date_py(trade_date, idx_map)
    _prev_ex_m = calc_prev_trade_date_py(_act_ex_m, idx_map)
    hit_today_codes = set()
    for _s in (s1_items or []):
        _c = str(_s.get("code") or "").strip()
        if _c:
            hit_today_codes.add(_c)
    for _res2, _hits2 in (s2_pairs or []):
        _c = str((_res2 or {}).get("code") or "").strip()
        if _c:
            hit_today_codes.add(_c)

    if clear_old_auto and (not hit_today_codes) and _sess_m == "REST_PREP" and now_bj_m.hour < 9:
        _ex_act_cnt = sum(1 for _x in (pool or []) if isinstance(_x, dict) and str(_x.get("source") or "").startswith("auto") and resolve_item_exec_date_py(_x, idx_map) == _act_ex_m)
        if _ex_act_cnt >= 2:
            print(f"🛡️ [凌晨零票保护] 本次凌晨选股命中0只，已自动保留原 {_act_ex_m} 定稿池({_ex_act_cnt}只)！", flush=True)
            clear_old_auto = False
    kept = []
    for x in (pool or []):
        if not isinstance(x, dict) or not x.get("code"):
            continue
        code_x = str(x.get("code")).strip()
        is_prot = (x.get("source") in ("manual", "smart")) or (x.get("group") == "一键智选") or (v98.to_float(x.get("hold_cost"), 0.0) > 0)
        _it_ex_m = resolve_item_exec_date_py(x, idx_map)
        if _it_ex_m and not x.get("exec_date"):
            x["exec_date"] = _it_ex_m
        _today_ymd_m = now_bj_m.strftime("%Y-%m-%d")
        is_prev_t1 = bool(
            _sess_m in ("LIVE_COMBAT", "VIRTUAL_AUCTION")
            and _it_ex_m
            and (_it_ex_m == _today_ymd_m or _it_ex_m == _act_ex_m)
        )
        is_today_auto = (
            str(x.get("source") or "").startswith("auto")
            and (not is_prev_t1)
            and (
                str(x.get("added_date") or "") >= str(trade_date)
                or str(x.get("fl_signal_date") or "") >= str(trade_date)
                or str(x.get("signal_date") or "") >= str(trade_date)
                or str(x.get("sys2_signal_date") or "") >= str(trade_date)
            )
        )
        is_t2_bk = (
            (not is_prev_t1)
            and (not (_sess_m == "REST_PREP" and _it_ex_m and _it_ex_m < _act_ex_m))
            and _is_t2_wash_backup_item_py(x, trade_date, idx_map)
        )
        if is_prev_t1:
            x["pool_cohort"] = "YESTERDAY_T1"
            kept.append(x)
            continue
        if is_t2_bk:
            x["pool_cohort"] = "T2_WASH_BACKUP"
            kept.append(x)
            continue
        if is_today_auto:
            if clear_old_auto and (not is_prot):
                # V40.0 手动满血选股(clear_old_auto=True)：清空今日掉队旧残渣，仅保留本轮最新直通合格股（绝不动实盘持仓/自选/昨选T+1！）
                if code_x not in hit_today_codes:
                    continue
            x["pool_cohort"] = "TODAY_T0"
            if code_x not in hit_today_codes:
                # 盘中15分钟自动刷新(clear_old_auto=False)：掉队标的保留并挂「旧」标签绝不自动删！
                x["intraday_status"] = "OLD"
                if not x.get("intraday_dropped_hm"):
                    x["intraday_dropped_hm"] = now_hm
                if not x.get("intraday_first_hm"):
                    x["intraday_first_hm"] = x.get("intraday_last_hm") or now_hm
            kept.append(x)
            continue
        is_expired_auto = bool(
            str(x.get("source") or "").startswith("auto")
            and (not is_prot)
            and _it_ex_m
            and (
                (_it_ex_m < _today_ymd_m)
                or (_sess_m == "REST_PREP" and _it_ex_m < _act_ex_m)
            )
        )
        if is_expired_auto:
            continue
        if is_prot or (not clear_old_auto):
            kept.append(x)
    pool = kept

    by_code = {str(x.get("code", "")).strip(): x for x in pool}
    new_add = []
    grp_map = {
        "LOW_QI": "🥇四核1级·最强(低灯启)", "DI_TO_QI": "🥇四核1级·最强(底转启)",
        "ORTHO_QI": "🥈四核2级·次强(正交启)", "TU_DEEP": "🥉四核3级·次次强(强突)",
        "TU_6L": "🥉四核3级·次次强(强突)", "PRIME_QI": "🏅四核4级·补位(纯启)", "COIL_PREP": "四核·观察",
    }

    def _stamp_today_active(rec: dict, s_obj: dict, fallback_line: str = ""):
        _rec_ex_m = resolve_item_exec_date_py(rec, idx_map)
        _today_ymd_s = now_bj_m.strftime("%Y-%m-%d")
        is_y_t1 = bool((_rec_ex_m and _rec_ex_m == _today_ymd_s) or (_sess_m in ("LIVE_COMBAT", "VIRTUAL_AUCTION") and _rec_ex_m == _act_ex_m))
        if is_y_t1:
            rec["pool_cohort"] = "YESTERDAY_T1"
            rec["today_rescan_hit"] = True
            rec["intraday_last_hm"] = now_hm
            return
        if _is_t2_wash_backup_item_py(rec, trade_date, idx_map):
            rec["pool_cohort"] = "T2_WASH_BACKUP"
            rec["today_rescan_hit"] = True
            rec["intraday_last_hm"] = now_hm
            return
        rec["pool_cohort"] = "TODAY_T0"
        rec["exec_date"] = _new_ex_m
        rec["intraday_status"] = "ACTIVE"
        rec["intraday_first_hm"] = rec.get("intraday_first_hm") or now_hm
        rec["intraday_last_hm"] = now_hm
        rec["intraday_dropped_hm"] = ""
        rec["intraday_hit_count"] = int(rec.get("intraday_hit_count") or 0) + 1
        fl_h = list((s_obj or {}).get("four_lines_hits") or [])
        if fallback_line and fallback_line not in fl_h:
            fl_h.append(fallback_line)
        if fl_h:
            prev_h = list(rec.get("fl_hits_saved") or [])
            merged_h = sorted(set(prev_h + fl_h), key=lambda k: {"P2_GAP_K3": 1, "P4_QUAD_K3": 2, "P1_ZT_LOW": 3}.get(k, 9))
            rec["fl_hits_saved"] = merged_h
            rec["fl_line"] = merged_h[0]
            rec["fl_signal_date"] = trade_date
            if (s_obj or {}).get("close"):
                rec["fl_signal_close"] = s_obj.get("close")
            if (s_obj or {}).get("r0_score") is not None:
                rec["fl_r0_score"] = s_obj.get("r0_score")
            if "P4_QUAD_K3" in merged_h:
                rec["fl_p4_elite_ov10"] = bool((s_obj or {}).get("is_p4_elite_ov10", False))
                if (s_obj or {}).get("amp20") is not None:
                    rec["fl_amp20"] = s_obj.get("amp20")

    _fl_grp_v40 = {
        "P2_GAP_K3": "👑P2跳空圣杯·头号高胜",
        "P4_QUAD_K3": "⚡P3起势·三核去磨叽",
        "P1_ZT_LOW": "🥈P1首板低开·距压金刀",
    }
    for s in s1_items:
        code = str(s["code"]).strip()
        _fl_dir = list(s.get("_fl_direct_lines") or [])
        if _fl_dir:
            _pri_map = {"P2_GAP_K3": 1, "P4_QUAD_K3": 2, "P1_ZT_LOW": 3}
            _fl_dir = sorted(set(k for k in _fl_dir if k in _pri_map), key=lambda k: _pri_map[k])
        if _fl_dir:
            _main_fl = _fl_dir[0]
            _grp_fl = _fl_grp_v40.get(_main_fl, "四线主力")
            _src_fl = "auto_sys2" if _main_fl == "P1_ZT_LOW" else ("auto_gap" if _main_fl == "P2_GAP_K3" else "auto")
            fl_meta = {
                "fl_line": _main_fl,
                "fl_hits_saved": _fl_dir,
                "fl_signal_date": trade_date,
                "fl_signal_close": s.get("close"),
                "fl_r0_score": s.get("r0_score"),
                "is_p1p2_dual": bool(s.get("is_p1p2_dual", False)),
            }
            if _main_fl == "P1_ZT_LOW":
                fl_meta["sys2_signal_date"] = trade_date
                fl_meta["sys2_signal_close"] = s.get("close")
            pt = normalize_pool_type(s)
            if pt in V19_TIER1_POOLS:
                fl_meta.update({
                    "signal_pool": pt, "signal_date": trade_date, "signal_close": s.get("close"),
                    "signal_score": s.get("focus_score"), "signal_stop": s.get("price_stop"),
                    "signal_word": s.get("hit_word", ""), "signal_reason": s.get("hit_charts", ""),
                })
            if code not in by_code:
                entry = {
                    "code": code, "name": s["name"], "group": _grp_fl, "source": _src_fl,
                    "added_date": trade_date, "hit_times": 1, "v98_tag": _grp_fl,
                    "def_price": s.get("price_stop") or s.get("tom_def"),
                    "res_price": s.get("price_sell") or s.get("tom_res"),
                    **fl_meta,
                }
                _stamp_today_active(entry, s, _main_fl)
                new_add.append(entry)
                by_code[code] = entry
            else:
                item = by_code[code]
                if not _is_prev_day_t1_item_py(item, trade_date, idx_map):
                    item.update(fl_meta)
                    if item.get("source") not in ("manual", "smart") and item.get("group") != "一键智选":
                        item["group"] = _grp_fl
                _stamp_today_active(item, s, _main_fl)
            continue
        if s.get("_is_fl_gap"):
            grp = "🥈P2跳空圣杯·共振主战"
            fl_meta = {
                "fl_line": "P2_GAP_K3", "fl_signal_date": trade_date,
                "fl_signal_close": s.get("close"), "fl_r0_score": s.get("r0_score"),
            }
            if code not in by_code:
                entry = {"code": code, "name": s["name"], "group": grp, "source": "auto_gap", "added_date": trade_date, "hit_times": 1, "v98_tag": grp, **fl_meta}
                _stamp_today_active(entry, s, "P2_GAP_K3")
                new_add.append(entry)
                by_code[code] = entry
            else:
                if not _is_prev_day_t1_item_py(by_code[code], trade_date, idx_map):
                    by_code[code].update(fl_meta)
                _stamp_today_active(by_code[code], s, "P2_GAP_K3")
            continue
        pt = normalize_pool_type(s)
        grp = grp_map.get(pt, "稳健主升")
        t1_meta = {}
        if pt in V19_TIER1_POOLS:
            p5_flag = is_prime5_t1_gold(pt, s.get("pct"), s.get("winner"), s.get("turn"))
            t1_meta = {
                "signal_pool": pt, "signal_date": trade_date, "signal_close": s.get("close"),
                "signal_score": s.get("focus_score"), "signal_stop": s.get("price_stop"),
                "signal_word": s.get("hit_word", ""), "signal_reason": s.get("hit_charts", ""),
                "signal_prime5": p5_flag, "signal_pct": s.get("pct"),
                "signal_win": s.get("winner"), "signal_turn": s.get("turn"),
            }
        if code in by_code:
            item = by_code[code]
            already_t1 = _is_prev_day_t1_item_py(item, trade_date, idx_map)
            if not already_t1:
                if item.get("added_date") != trade_date:
                    item["hit_times"] = int(item.get("hit_times", 1)) + 1
                    item["added_date"] = trade_date
                item["v98_tag"] = s.get("v98_tag", "")
                item["def_price"] = s.get("price_stop") or s.get("tom_def")
                item["res_price"] = s.get("price_sell") or s.get("tom_res")
                if t1_meta:
                    item.update(t1_meta)
                if item.get("source") not in ("manual", "smart") and item.get("group") != "一键智选":
                    item["group"] = grp
            _stamp_today_active(item, s, "P4_QUAD_K3" if pt in V19_TIER1_POOLS else "")
        else:
            entry = {
                "code": code, "name": s["name"], "group": grp, "source": "auto",
                "added_date": trade_date, "hit_times": 1, "v98_tag": s.get("v98_tag", ""),
                "def_price": s.get("price_stop") or s.get("tom_def"),
                "res_price": s.get("price_sell") or s.get("tom_res"),
                **t1_meta,
            }
            _stamp_today_active(entry, s, "P4_QUAD_K3" if pt in V19_TIER1_POOLS else "")
            new_add.append(entry)
            by_code[code] = entry

    for res, hits_list in s2_pairs:
        code = str(res["code"]).strip()
        clean_hits = [{k: v for k, v in h.items() if not str(k).startswith("_")} for h in hits_list]
        ranked_h = _s2_rank_candidates(clean_hits)
        best_h = ranked_h[0]
        if best_h.get("sub_tag") == "F05_LOW_VAC":
            continue
        s2_grp = "👑首板纯锁筹·极强双冠" if best_h.get("sub_tag") == "F05_LOCK_VAC_DUAL" else "🔷首板纯锁·挂-2.5%深吸"
        s2_meta = {
            "sys2_hits": ranked_h,
            "sys2_cond_ids": [h["cond_id"] for h in ranked_h],
            "sys2_signal_date": trade_date,
            "sys2_signal_close": best_h.get("close") or res.get("close"),
            "sys2_score": best_h.get("final_score") or best_h.get("score"),
        }
        if code in by_code:
            item = by_code[code]
            already_s2_t1 = _is_prev_day_t1_item_py(item, trade_date, idx_map)
            if not already_s2_t1:
                item.update(s2_meta)
            _stamp_today_active(item, res, "P1_ZT_LOW")
        else:
            entry = {
                "code": code, "name": res["name"], "group": s2_grp, "source": "auto_sys2",
                "added_date": trade_date, "hit_times": 1,
                "v98_tag": s2_grp, "def_price": best_h.get("stop_hard_px"), "res_price": res.get("tom_res"),
                **s2_meta,
            }
            _stamp_today_active(entry, res, "P1_ZT_LOW")
            new_add.append(entry)
            by_code[code] = entry

    merged = new_add + pool
    save_pool(merged)
    return merged

def calc_pre_launch_distance_py(res: dict, deep_audit: dict, diag_6d: dict) -> dict:
    """
    V36.8 预启动池精准算距引擎：量化计算距离「启动区间」还差多少！
    输出：还差多少%涨幅 / 差多少量比 / 差几灯 / 差几图共振 / 差几天企稳 + 预计目标启动区。
    """
    r = res or {}
    da = deep_audit or {}
    d6 = diag_6d or {}

    if bool(r.get("has_fatal_risk")):
        return {"eligible": False, "readiness": 0, "target_zone": "", "gaps": [], "summary_cn": ""}
    if list(r.get("bad_red_tags") or []):
        return {"eligible": False, "readiness": 0, "target_zone": "", "gaps": [], "summary_cn": ""}
    ov05 = v98.to_float(da.get("ov_0_5_pct"), 15.0)
    ov212 = v98.to_float(da.get("ov_2_12_pct"), 18.0)
    eff_rd = v98.to_float(r.get("eff_res_dist"), v98.to_float(da.get("up_space_pct"), 10.0))
    if ov05 > 18.0 or ov212 >= 25.0 or eff_rd <= 3.0:
        return {"eligible": False, "readiness": 0, "target_zone": "", "gaps": [], "summary_cn": ""}

    fl_obj = r.get("four_lines") if isinstance(r.get("four_lines"), dict) else {}
    fl_hits = list(r.get("four_lines_hits") or fl_obj.get("hits") or [])
    fl_pri = str(fl_obj.get("primary") or "")
    pt = str(r.get("pool_type") or r.get("pool") or "DIAG")
    if fl_hits or fl_pri in ("P1_ZT_LOW", "P2_GAP_K3", "P4_QUAD_K3") or pt in ("LOW_QI", "DI_TO_QI", "ORTHO_QI", "TU_DEEP", "TU_6L", "PRIME_QI"):
        return {"eligible": False, "readiness": 100, "target_zone": "已启动", "gaps": [], "summary_cn": ""}

    pct_v = v98.to_float(r.get("pct"), 0.0)
    vr5_v = v98.to_float(r.get("vr5"), v98.to_float(r.get("vol_ratio5"), 1.0))
    tn_v = v98.to_float(r.get("turn"), 0.0)
    pos250 = v98.to_float(r.get("pos_250"), 50.0)
    gain60 = v98.to_float(r.get("gain60"), 0.0)
    win_v = v98.to_float(r.get("winner"), 50.0)
    scr_v = v98.to_float(r.get("scr"), 20.0)
    lights = int(r.get("lights") or 0)
    o_mask = int(r.get("ortho_qi_mask") or 0)
    qi_cnt = bin(o_mask).count("1") if o_mask > 0 else int(r.get("hit_cnt") or 0)
    is_stable = bool(d6.get("is_stable", False))
    ret5_abs = abs(v98.to_float(d6.get("min_ret20"), 0.0))

    gaps = []
    penalty = 0.0
    target_zone = "四核/四线启动区"

    if pos250 <= 58.0 and gain60 <= 38.0 and win_v <= 72.0:
        if pct_v < 3.6 and (3.6 - pct_v) <= 3.5:
            d_pct = round(3.6 - pct_v, 1)
            gaps.append(f"差涨幅+{d_pct:.1f}%(需≥+3.6%)")
            penalty += d_pct * 8.0
            target_zone = "四核1级启区(+3.6%~+9.5%)"
        elif 3.0 <= pct_v < 3.6:
            d_pct = round(3.6 - pct_v, 1)
            gaps.append(f"差涨幅+{d_pct:.1f}%(现+{pct_v:.1f}%)")
            penalty += d_pct * 8.0
            target_zone = "四核1级/P3起势区"
        if vr5_v < 1.15 and (1.15 - vr5_v) <= 0.45:
            d_vr = round(1.15 - vr5_v, 2)
            gaps.append(f"差量比+{d_vr:.2f}x(需≥1.15x)")
            penalty += d_vr * 25.0
        elif vr5_v < 1.05 and (1.05 - vr5_v) <= 0.45:
            d_vr = round(1.05 - vr5_v, 2)
            gaps.append(f"差量比+{d_vr:.2f}x(需≥1.05x)")
            penalty += d_vr * 25.0
        if lights < 3 and (3 - lights) <= 1:
            gaps.append(f"差1灯(今{lights}灯/需3灯)")
            penalty += 12.0
        if qi_cnt < 2 and lights >= 2:
            gaps.append(f"差{2 - qi_cnt}图共振[启](今{qi_cnt}/需2图)")
            penalty += 10.0
        if tn_v > 0 and tn_v < 2.0 and (2.0 - tn_v) <= 0.8:
            gaps.append(f"差换手+{2.0 - tn_v:.1f}%(需≥2.0%)")
            penalty += 8.0
    elif pos250 <= 62.0 and gain60 <= 26.0 and scr_v >= 14.0:
        target_zone = "P3圣杯钻石企稳区"
        if not is_stable:
            est_days = max(1, min(4, int(round(ret5_abs / 2.2)) or 2))
            gaps.append(f"约差{est_days}个交易日企稳(60日涨{gain60:+.1f}%)")
            penalty += est_days * 10.0
        if ov05 > 10.0:
            gaps.append(f"近套{ov05:.0f}%需消化至≤10%")
            penalty += (ov05 - 10.0) * 2.0

    if not gaps or penalty > 42.0:
        return {"eligible": False, "readiness": 0, "target_zone": "", "gaps": [], "summary_cn": ""}

    readiness = int(max(55, min(96, round(98.0 - penalty))))
    return {
        "eligible": True,
        "readiness": readiness,
        "target_zone": target_zone,
        "gaps": gaps[:3],
        "summary_cn": f"还差 {' · '.join(gaps[:2])} → {target_zone}",
    }


def attach_pre_launch_pool_to_state(state_obj: dict):
    """V49.6: 完整打包 pre_launch_pool(差一步启动, 上限16只) 与 LW_STANDBY(形态达标暗盘暂弱保活)"""
    if not isinstance(state_obj, dict):
        return state_obj
    rows = state_obj.get("rows") if isinstance(state_obj.get("rows"), list) else []
    pool_list = []
    standby_list = []
    for r in rows:
        if not isinstance(r, dict):
            continue
        pw = calc_pre_launch_distance_py(r, r.get("deep_audit"), r.get("diag_6d"))
        lw3 = r.get("lw_3layer") if isinstance(r.get("lw_3layer"), dict) else {}
        fl = r.get("four_lines") if isinstance(r.get("four_lines"), dict) else {}
        is_lw_standby = bool((not (fl.get("hits") or [])) and (str(lw3.get("tier") or "") == "red"))
        r["pre_launch_watch"] = pw
        if pw.get("eligible"):
            r["is_standby_pool"] = True
            r["standby_kind"] = "PRE_LAUNCH"
            r["standby_summary_cn"] = pw.get("summary_cn", "")
            pool_list.append({
                "code": str(r.get("code") or "").strip(),
                "name": str(r.get("name") or "").strip(),
                "price": r.get("price"),
                "change_pct": r.get("change_pct"),
                "kind": "PRE_LAUNCH",
                "readiness": pw.get("readiness", 0),
                "target_zone": pw.get("target_zone", ""),
                "gaps": pw.get("gaps", []),
                "summary_cn": pw.get("summary_cn", ""),
            })
        elif is_lw_standby:
            ap_w = v98.to_float(lw3.get("ap_wan"), 0.0)
            sb_gap = f"暗盘待翻红(昨{ap_w:+.0f}万)" if ap_w < 0 else "昨日资金暂弱保活·等盘中放量站均线翻红"
            r["is_standby_pool"] = True
            r["standby_kind"] = "LW_STANDBY"
            r["standby_summary_cn"] = f"形态达标 · {sb_gap}"
            standby_list.append({
                "code": str(r.get("code") or "").strip(),
                "name": str(r.get("name") or "").strip(),
                "price": r.get("price"),
                "change_pct": r.get("change_pct"),
                "kind": "LW_STANDBY",
                "readiness": 72,
                "target_zone": "LW_STANDBY 暗盘暂弱保活",
                "gaps": [sb_gap],
                "summary_cn": f"形态达标 · {sb_gap}",
            })
        else:
            r["is_standby_pool"] = False
            r["standby_kind"] = ""
            r["standby_summary_cn"] = ""
    pool_list.sort(key=lambda x: x.get("readiness", 0), reverse=True)
    merged_standby = pool_list[:16] + standby_list[:16]
    state_obj["pre_launch_pool"] = pool_list[:16]
    state_obj["lw_standby_pool"] = standby_list[:16]
    state_obj["standby_pool_all"] = merged_standby[:24]
    return state_obj


_V496_WD_STOCK_NEG_RE = re.compile(
    r"立案|调查|退市|风险警示|\*ST|财务造假|实控人被留置|实控人被采取强制措施|"
    r"清仓减持|大额减持|业绩暴雷|巨亏|预亏|涉嫌违法违规|被证监会|停产|违约|被列为失信"
)
_V496_WD_IND_NEG_RE = re.compile(
    r"集采大幅降价|出口管制|加征关税|全面整顿|监管叫停|限产停工|反倾销裁定|行业严监管|暂停审批"
)
_V496_WD_POS_CAT_RE = re.compile(
    r"业绩预增|净利润同比增长|大额回购|回购股份|增持计划|中标|重大合同|政策利好|"
    r"产品涨价|提价|获批上市|订单饱满|景气度回升|扭亏为盈"
)


def fetch_v496_realtime_telegraph_py(max_items: int = 80) -> list:
    """V49.6: 抓取财联社 7x24 + 东财 7x24 实时电报"""
    items = []
    try:
        r = requests.get(
            "https://www.cls.cn/nodeapi/updateTelegraphList?app=CailianpressWeb&os=web&rn=45",
            headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.cls.cn/"},
            timeout=3.5,
        )
        if r.status_code == 200:
            for x in ((((r.json() or {}).get("data") or {}).get("roll_data")) or []):
                title = str(x.get("title") or "").strip()
                content = str(x.get("content") or x.get("brief") or "").strip()
                txt = (title + " " + content).strip()
                if txt:
                    items.append({"src": "财联社", "title": title or content[:42], "text": txt[:320], "ts": str(x.get("ctime") or "")})
    except Exception:
        pass
    try:
        r2 = requests.get(
            "https://np-listapi.eastmoney.com/comm/web/getNewsByColumns"
            "?client=web&biz=web_news_col&column=350&order=1&needInteractData=0&page_index=1&page_size=45",
            headers={"User-Agent": "Mozilla/5.0", "Referer": "https://kuaixun.eastmoney.com/"},
            timeout=3.5,
        )
        if r2.status_code == 200:
            for x in ((((r2.json() or {}).get("data") or {}).get("list")) or []):
                title = str(x.get("title") or "").strip()
                summary = str(x.get("summary") or "").strip()
                txt = (title + " " + summary).strip()
                if txt:
                    items.append({"src": "东财7x24", "title": title or summary[:42], "text": txt[:320], "ts": str(x.get("showTime") or "")})
    except Exception:
        pass
    return items[:max_items]


def fetch_v496_lhb_mines_py() -> dict:
    """V49.6: 拉取东财最新交易日龙虎榜净卖<0 与 机构净卖<-2000万排雷表"""
    mines = {}
    hdr = {"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"}
    try:
        u1 = (
            "https://datacenter-web.eastmoney.com/api/data/v1/get"
            "?sortColumns=TRADE_DATE,SECURITY_CODE&sortTypes=-1,1&pageSize=120&pageNumber=1"
            "&reportName=RPT_DAILYBILLBOARD_DETAILSNEW"
            "&columns=SECURITY_CODE,SECURITY_NAME_ABBR,TRADE_DATE,BILLBOARD_NET_AMT"
        )
        r = requests.get(u1, headers=hdr, timeout=4.0)
        if r.status_code == 200:
            arr = (((r.json() or {}).get("result") or {}).get("data")) or []
            ldt = str(arr[0].get("TRADE_DATE", ""))[:10] if arr else ""
            for x in arr:
                dt = str(x.get("TRADE_DATE", ""))[:10]
                if ldt and dt != ldt:
                    continue
                c = str(x.get("SECURITY_CODE") or "").strip()[:6]
                nw = v98.to_float(x.get("BILLBOARD_NET_AMT"), 0.0) / 10000.0
                if c and nw < 0:
                    mines[c] = {"hit": True, "date": dt, "net_wan": round(nw, 1), "org_net_wan": 0.0, "badge": f"⚠️龙虎榜净卖排雷({nw:+.0f}万)"}
    except Exception:
        pass
    try:
        u2 = (
            "https://datacenter-web.eastmoney.com/api/data/v1/get"
            "?sortColumns=TRADE_DATE,SECURITY_CODE&sortTypes=-1,1&pageSize=120&pageNumber=1"
            "&reportName=RPT_ORGANIZATION_TRADE_DETAILS"
            "&columns=SECURITY_CODE,TRADE_DATE,NET_BUY_AMT"
        )
        r2 = requests.get(u2, headers=hdr, timeout=4.0)
        if r2.status_code == 200:
            arr2 = (((r2.json() or {}).get("result") or {}).get("data")) or []
            ldt2 = str(arr2[0].get("TRADE_DATE", ""))[:10] if arr2 else ""
            osums = {}
            for x in arr2:
                dt = str(x.get("TRADE_DATE", ""))[:10]
                if ldt2 and dt != ldt2:
                    continue
                c = str(x.get("SECURITY_CODE") or "").strip()[:6]
                if c:
                    osums[c] = osums.get(c, 0.0) + v98.to_float(x.get("NET_BUY_AMT"), 0.0) / 10000.0
            for c, onw in osums.items():
                if onw < -2000.0:
                    cur = mines.get(c) or {"hit": True, "date": ldt2, "net_wan": 0.0, "org_net_wan": 0.0, "badge": ""}
                    cur["org_net_wan"] = round(onw, 1)
                    cur["badge"] = f"⚠️龙虎榜净卖排雷(机构{onw:+.0f}万)"
                    mines[c] = cur
    except Exception:
        pass
    if not mines:
        mines = _load_local_lhb_mines_fallback_py()
    return mines


def _load_local_lhb_mines_fallback_py(vault_dir: str = "market_data_vault") -> dict:
    """V58.43: 在线龙虎榜抓空/超时时，回退读 6 年库最近 1 个交易日龙虎榜净卖<0 / 机构净卖<-2000万 排雷表（含 flow_db/daily_lhb/lhb_history.csv 次级备源）"""
    mines = {}
    try:
        import pandas as _pd
        lhb_p = os.path.join(vault_dir, "lhb_daily.parquet")
        org_p = os.path.join(vault_dir, "lhb_org.parquet")
        if os.path.isfile(lhb_p):
            df_l = _pd.read_parquet(lhb_p)
            if df_l is not None and not df_l.empty and "trade_date" in df_l.columns and "code" in df_l.columns:
                df_l["trade_date"] = df_l["trade_date"].astype(str).str[:10]
                ldt = str(df_l["trade_date"].max())
                sub = df_l[df_l["trade_date"] == ldt]
                for _, row in sub.iterrows():
                    c = str(row.get("code") or "").strip().zfill(6)[:6]
                    nw = v98.to_float(row.get("net_amt_wan"), 0.0)
                    if c and nw < 0:
                        mines[c] = {
                            "hit": True,
                            "date": ldt,
                            "net_wan": round(nw, 1),
                            "org_net_wan": 0.0,
                            "badge": f"⚠️龙虎榜净卖排雷({nw:+.0f}万·本地库)",
                            "source": "vault_fallback",
                        }
        if os.path.isfile(org_p):
            df_o = _pd.read_parquet(org_p)
            if df_o is not None and not df_o.empty and "trade_date" in df_o.columns and "code" in df_o.columns:
                df_o["trade_date"] = df_o["trade_date"].astype(str).str[:10]
                ldt2 = str(df_o["trade_date"].max())
                sub_o = df_o[df_o["trade_date"] == ldt2]
                osums = {}
                for _, row in sub_o.iterrows():
                    c = str(row.get("code") or "").strip().zfill(6)[:6]
                    if c:
                        osums[c] = osums.get(c, 0.0) + v98.to_float(row.get("org_net_wan"), 0.0)
                for c, onw in osums.items():
                    if onw < -2000.0:
                        cur = mines.get(c) or {"hit": True, "date": ldt2, "net_wan": 0.0, "org_net_wan": 0.0, "badge": "", "source": "vault_fallback"}
                        cur["org_net_wan"] = round(onw, 1)
                        cur["badge"] = f"⚠️龙虎榜净卖排雷(机构{onw:+.0f}万·本地库)"
                        mines[c] = cur
    except Exception:
        pass
    if not mines:
        # 次级备源: flow_db/daily_lhb/lhb_history.csv
        try:
            import csv as _csv
            csv_p = os.path.join("flow_db", "daily_lhb", "lhb_history.csv")
            if os.path.isfile(csv_p):
                with open(csv_p, "r", encoding="utf-8", errors="ignore") as _cf:
                    recs = list(_csv.DictReader(_cf))
                if recs:
                    dt_col = next((k for k in recs[0].keys() if "date" in str(k).lower()), "")
                    code_col = next((k for k in recs[0].keys() if "code" in str(k).lower()), "")
                    net_col = next((k for k in recs[0].keys() if "net" in str(k).lower()), "")
                    if dt_col and code_col and net_col:
                        ldt = max(str(r.get(dt_col) or "")[:10] for r in recs)
                        for r in recs:
                            if str(r.get(dt_col) or "")[:10] != ldt:
                                continue
                            c = re.sub(r"\D", "", str(r.get(code_col) or ""))[-6:]
                            nw = v98.to_float(r.get(net_col), 0.0)
                            if abs(nw) > 100000:
                                nw = nw / 10000.0
                            if c and nw < 0:
                                mines[c] = {
                                    "hit": True,
                                    "date": ldt,
                                    "net_wan": round(nw, 1),
                                    "org_net_wan": 0.0,
                                    "badge": f"⚠️龙虎榜净卖排雷({nw:+.0f}万·备源)",
                                    "source": "csv_fallback",
                                }
        except Exception:
            pass
    if mines:
        print(f"🛡️ [V58.43 龙虎榜本地兜底] 在线接口抓空，已自动回退本地库命中 {len(mines)} 只龙虎榜排雷股", flush=True)
    return mines


def load_and_export_vault_risk_facts_py(state_obj: dict, vault_dir: str = "market_data_vault") -> dict:
    """
    V58.43 打通 6 年库排雷真源 -> 选股防雷 / docs/risk_facts.json / 龙虎榜5日方向与兜底：
      1) events_unlock_reduce.parquet -> 未来30天限售解禁(UNLOCK) + 近15天硬雷公告(RISK_ANN含巨潮兜底) + 预亏/首亏/续亏(EARNINGS)
      2) cb_risk_daily.parquet -> 在市可转债临近/触发强赎压制(现价 >= redeem_trig_price * 0.96)
      3) lhb_daily.parquet & lhb_org.parquet (+ flow_db/daily_lhb/lhb_history.csv) -> 近5交易日净买卖方向 + 本地排雷兜底
      4) ex_div_reconcile.json -> 当日除权双源对账偏差(ex_div_warn)
      5) 写入 docs/risk_facts.json 供 gemini_news_intel._collect_local_risk_facts 与 09:25 竞价终审直接消费
    """
    ctx = {
        "unlock_30d": {},
        "risk_ann_15d": {},
        "earnings_loss_15d": {},
        "cb_risk": {},
        "ex_div_warn": {},
        "lhb_5d_dir": {},
        "lhb_mines_local": {},
        "risk_facts": {},
    }
    if not isinstance(state_obj, dict):
        return ctx
    try:
        from datetime import datetime as _dt_cls, timedelta as _td_cls
        td_str = str(state_obj.get("trade_date") or v98.get_bj_now().strftime("%Y-%m-%d")).strip()[:10]
        try:
            td_dt = _dt_cls.strptime(td_str, "%Y-%m-%d").date()
        except Exception:
            td_dt = v98.get_bj_now().date()
            td_str = td_dt.strftime("%Y-%m-%d")

        _v31_ssot = v98.get_v31_purification_ssot() if hasattr(v98, "get_v31_purification_ssot") else {}
        p3_ban_unlock_days = int((_v31_ssot or {}).get("p3_ban_unlock_days", 30) or 30)
        unlock_end_str = (td_dt + _td_cls(days=p3_ban_unlock_days)).strftime("%Y-%m-%d")
        ann_start_str = (td_dt - _td_cls(days=15)).strftime("%Y-%m-%d")

        # 收集当前池内个股现价用于可转债强赎比对
        px_map = {}
        for pk in ("rows", "dark_inflow_pool", "kw_resonance_pool", "anti_nuke_longleg_pool", "xushi_tail_pool", "pre_launch_pool"):
            for it in (state_obj.get(pk) or []):
                if isinstance(it, dict):
                    c = str(it.get("code") or "").strip().zfill(6)[:6]
                    px = v98.to_float(it.get("price") or it.get("close"), 0.0)
                    if c and px > 0:
                        px_map[c] = px
        dc = state_obj.get("auction_dual_core")
        if isinstance(dc, dict):
            for it in (dc.get("items") or []):
                if isinstance(it, dict):
                    c = str(it.get("code") or "").strip().zfill(6)[:6]
                    px = v98.to_float(it.get("price") or it.get("close"), 0.0)
                    if c and px > 0:
                        px_map[c] = px

        import pandas as _pd

        # 1) events_unlock_reduce.parquet
        ev_p = os.path.join(vault_dir, "events_unlock_reduce.parquet")
        if os.path.isfile(ev_p):
            try:
                df_ev = _pd.read_parquet(ev_p)
                if df_ev is not None and not df_ev.empty and "event_type" in df_ev.columns and "code" in df_ev.columns:
                    df_ev["trade_date"] = df_ev["trade_date"].astype(str).str[:10]
                    df_ev["code"] = df_ev["code"].astype(str).str.strip().str.zfill(6).str[:6]
                    # a) 未来 30 个自然日内 UNLOCK
                    sub_u = df_ev[(df_ev["event_type"] == "UNLOCK") & (df_ev["trade_date"] >= td_str) & (df_ev["trade_date"] <= unlock_end_str)]
                    for _, r in sub_u.iterrows():
                        c = str(r["code"])
                        dt = str(r["trade_date"])
                        ratio = round(v98.to_float(r.get("ratio_pct"), 0.0), 2)
                        amt_w = round(v98.to_float(r.get("amount_wan"), 0.0), 1)
                        try:
                            dleft = (_dt_cls.strptime(dt, "%Y-%m-%d").date() - td_dt).days
                        except Exception:
                            dleft = 0
                        txt = f"{dt}解禁({ratio:.2f}%)" if ratio > 0 else f"{dt}限售解禁"
                        prev = ctx["unlock_30d"].get(c)
                        if (not prev) or dt < prev.get("date", "9999-99-99"):
                            ctx["unlock_30d"][c] = {
                                "date": dt,
                                "ratio_pct": ratio,
                                "amount_wan": amt_w,
                                "days_left": int(dleft),
                                "text": txt,
                            }
                    # b) 近 15 天 RISK_ANN 与预亏 EARNINGS
                    sub_r = df_ev[(df_ev["event_type"] == "RISK_ANN") & (df_ev["trade_date"] >= ann_start_str) & (df_ev["trade_date"] <= td_str)]
                    for _, r in sub_r.sort_values("trade_date", ascending=False).iterrows():
                        c = str(r["code"])
                        if c not in ctx["risk_ann_15d"]:
                            sm = str(r.get("summary") or "").strip()[:48]
                            ctx["risk_ann_15d"][c] = f"{r['trade_date']} {sm}".strip()
                    sub_e = df_ev[(df_ev["event_type"] == "EARNINGS") & (df_ev["trade_date"] >= ann_start_str) & (df_ev["trade_date"] <= td_str)]
                    for _, r in sub_e.sort_values("trade_date", ascending=False).iterrows():
                        sm = str(r.get("summary") or "").strip()
                        if any(k in sm for k in ("预亏", "首亏", "续亏", "增亏", "巨亏")):
                            c = str(r["code"])
                            if c not in ctx["earnings_loss_15d"]:
                                ctx["earnings_loss_15d"][c] = f"{r['trade_date']} 业绩{sm}"
            except Exception as _ev_err:
                print(f"ℹ️ [V58.43 6年库事件表] 读取跳过: {_ev_err}", flush=True)

        # 2) cb_risk_daily.parquet
        cb_p = os.path.join(vault_dir, "cb_risk_daily.parquet")
        if os.path.isfile(cb_p):
            try:
                df_cb = _pd.read_parquet(cb_p)
                if df_cb is not None and not df_cb.empty and "code" in df_cb.columns and "redeem_trig_price" in df_cb.columns:
                    for _, r in df_cb.iterrows():
                        c = str(r.get("code") or "").strip().zfill(6)[:6]
                        trig = v98.to_float(r.get("redeem_trig_price"), 0.0)
                        delist_d = str(r.get("delist_date") or "").strip()[:10]
                        if (not c) or trig <= 0 or (delist_d and delist_d < td_str):
                            continue
                        cur_px = px_map.get(c, 0.0)
                        if cur_px > 0 and cur_px >= trig * 0.96:
                            cb_nm = str(r.get("cb_name") or r.get("cb_code") or "可转债").strip()
                            ctx["cb_risk"][c] = {
                                "cb_name": cb_nm,
                                "redeem_trig_price": round(trig, 2),
                                "price": round(cur_px, 2),
                                "text": f"{cb_nm}临近强赎(现{cur_px:.2f}/触{trig:.2f})",
                            }
            except Exception as _cb_err:
                print(f"ℹ️ [V58.43 6年库转债表] 读取跳过: {_cb_err}", flush=True)

        # 3) lhb_daily.parquet & lhb_org.parquet -> 5日方向 + 本地排雷兜底
        lhb_p = os.path.join(vault_dir, "lhb_daily.parquet")
        if os.path.isfile(lhb_p):
            try:
                df_l = _pd.read_parquet(lhb_p)
                if df_l is not None and not df_l.empty and "trade_date" in df_l.columns and "code" in df_l.columns:
                    df_l["trade_date"] = df_l["trade_date"].astype(str).str[:10]
                    dts = sorted(df_l["trade_date"].dropna().unique().tolist())[-5:]
                    if dts:
                        sub5 = df_l[df_l["trade_date"].isin(dts)]
                        sums = sub5.groupby("code")["net_amt_wan"].sum().to_dict() if "net_amt_wan" in sub5.columns else {}
                        for c_raw, nv in sums.items():
                            c = str(c_raw).strip().zfill(6)[:6]
                            fv = v98.to_float(nv, 0.0)
                            if c:
                                ctx["lhb_5d_dir"][c] = 1 if fv > 0 else (-1 if fv < 0 else 0)
            except Exception:
                pass
        ctx["lhb_mines_local"] = _load_local_lhb_mines_fallback_py(vault_dir)

        # 4) ex_div_reconcile.json
        ex_p = os.path.join(vault_dir, "ex_div_reconcile.json")
        ex_rec = {}
        if os.path.isfile(ex_p):
            try:
                ex_rec = json.load(open(ex_p, "r", encoding="utf-8"))
            except Exception:
                ex_rec = {}
        elif os.path.isfile(os.path.join(vault_dir, "manifest_meta.json")):
            try:
                _mm = json.load(open(os.path.join(vault_dir, "manifest_meta.json"), "r", encoding="utf-8"))
                if isinstance(_mm, dict) and isinstance(_mm.get("ex_div_reconcile"), dict):
                    ex_rec = _mm["ex_div_reconcile"]
            except Exception:
                ex_rec = {}
        if isinstance(ex_rec, dict):
            for mm in (ex_rec.get("mismatches") or []):
                if isinstance(mm, dict) and mm.get("code"):
                    c = str(mm.get("code") or "").strip().zfill(6)[:6]
                    rsn = str(mm.get("reason") or "除权双源对账存在偏差").strip()[:80]
                    ctx["ex_div_warn"][c] = rsn

        # 5) 汇总写入 docs/risk_facts.json（供 gemini_news_intel._collect_local_risk_facts 与 09:25 竞价终审复用）
        all_codes = set(ctx["unlock_30d"].keys()) | set(ctx["risk_ann_15d"].keys()) | set(ctx["earnings_loss_15d"].keys()) | set(ctx["cb_risk"].keys()) | set(ctx["ex_div_warn"].keys()) | set(ctx["lhb_mines_local"].keys())
        rf_out = {}
        for c in sorted(all_codes):
            rec = {}
            if c in ctx["unlock_30d"]:
                rec["unlock_30d"] = ctx["unlock_30d"][c]["text"]
                rec["unlock_date"] = ctx["unlock_30d"][c]["date"]
                rec["unlock_ratio_pct"] = ctx["unlock_30d"][c]["ratio_pct"]
            if c in ctx["risk_ann_15d"]:
                rec["risk_ann_15d"] = ctx["risk_ann_15d"][c]
            if c in ctx["earnings_loss_15d"]:
                rec["earnings_loss_15d"] = ctx["earnings_loss_15d"][c]
            if c in ctx["cb_risk"]:
                rec["cb_risk"] = ctx["cb_risk"][c]["text"]
            if c in ctx["ex_div_warn"]:
                rec["ex_div_warn"] = ctx["ex_div_warn"][c]
            if c in ctx["lhb_5d_dir"]:
                rec["lhb_5d_dir"] = int(ctx["lhb_5d_dir"][c])
            if c in ctx["lhb_mines_local"]:
                rec["lhb_mine"] = ctx["lhb_mines_local"][c]
            if rec:
                rf_out[c] = rec
        # 保留全局本地龙虎榜兜底映射与除权偏差摘要（非6位代码键不影响 _collect_local_risk_facts 按6位代码读取）
        rf_out["_meta"] = {
            "trade_date": td_str,
            "updated_at": v98.get_bj_now().strftime("%Y-%m-%d %H:%M:%S"),
            "p3_ban_unlock_days": p3_ban_unlock_days,
            "unlock_30d_cnt": len(ctx["unlock_30d"]),
            "risk_ann_15d_cnt": len(ctx["risk_ann_15d"]),
            "earnings_loss_15d_cnt": len(ctx["earnings_loss_15d"]),
            "cb_risk_cnt": len(ctx["cb_risk"]),
            "ex_div_warn_cnt": len(ctx["ex_div_warn"]),
            "lhb_mines_local_cnt": len(ctx["lhb_mines_local"]),
        }
        rf_out["_lhb_mines_map"] = ctx["lhb_mines_local"]
        ctx["risk_facts"] = rf_out
        try:
            os.makedirs("docs", exist_ok=True)
            with open(os.path.join("docs", "risk_facts.json"), "w", encoding="utf-8") as _rf:
                json.dump(rf_out, _rf, ensure_ascii=False, indent=2)
        except Exception as _w_err:
            print(f"⚠️ [V58.43 docs/risk_facts.json] 写入失败: {_w_err}", flush=True)

        state_obj["_vault_risk_ctx"] = ctx
        globals()["_VAULT_RISK_CTX_CACHE"] = ctx
        print(
            f"🛡️ [V58.43 6年库排雷真源] 已同步 docs/risk_facts.json: 30日解禁={len(ctx['unlock_30d'])} | "
            f"15日硬雷={len(ctx['risk_ann_15d'])} | 预亏={len(ctx['earnings_loss_15d'])} | "
            f"转债强赎={len(ctx['cb_risk'])} | 除权偏差={len(ctx['ex_div_warn'])} | 龙虎榜本地兜底={len(ctx['lhb_mines_local'])}",
            flush=True,
        )
    except Exception as _vr_err:
        print(f"ℹ️ [V58.43 6年库排雷真源] 安全降级跳过: {_vr_err}", flush=True)
    return ctx


def attach_vault_risk_and_health_to_state_py(state_obj: dict, vault_dir: str = "market_data_vault") -> None:
    """
    V58.43 将 6 年库排雷字段、跨行业热点题材与数据源健康态透传至全池标的及 docs/data.json：
      - 为 rows / auction_dual_core.items / kw_resonance_pool / anti_nuke_longleg_pool / xushi_tail_pool / dark_inflow_pool
        挂载精简字段: unlock_30d_info, risk_ann_hit, cb_risk_info, ex_div_warn, matched_themes, ann_data_warning
      - 汇总 market_data_vault/source_health.json + ex_div_reconcile.json + gemini_intel_meta.source_health -> state_obj["data_source_health"]
      - 透传 hot_themes -> state_obj["hot_themes"]
    """
    if not isinstance(state_obj, dict):
        return
    try:
        ctx = state_obj.get("_vault_risk_ctx") if isinstance(state_obj.get("_vault_risk_ctx"), dict) else (globals().get("_VAULT_RISK_CTX_CACHE") or {})
        unlock_30d = ctx.get("unlock_30d") or {}
        risk_ann = ctx.get("risk_ann_15d") or {}
        earn_loss = ctx.get("earnings_loss_15d") or {}
        cb_risk = ctx.get("cb_risk") or {}
        ex_div_warn = ctx.get("ex_div_warn") or {}

        g_map = state_obj.get("gemini_intel_map") if isinstance(state_obj.get("gemini_intel_map"), dict) else {}
        g_meta = state_obj.get("gemini_intel_meta") if isinstance(state_obj.get("gemini_intel_meta"), dict) else {}
        if not g_map and os.path.isfile(os.path.join("docs", "gemini_news_intel.json")):
            try:
                _gd = json.load(open(os.path.join("docs", "gemini_news_intel.json"), "r", encoding="utf-8"))
                if isinstance(_gd, dict):
                    g_map = _gd.get("items") or {}
                    if not g_meta and isinstance(_gd.get("market_context"), dict):
                        g_meta = {
                            "hot_themes": _gd["market_context"].get("hot_themes") or [],
                            "source_health": _gd.get("source_health") or {},
                        }
            except Exception:
                pass

        # 1) 挂载精简字段至全池标的
        def _attach_item(it: dict) -> None:
            if not isinstance(it, dict):
                return
            c = str(it.get("code") or "").strip().zfill(6)[:6]
            if not c:
                return
            gi = g_map.get(c) if isinstance(g_map.get(c), dict) else {}
            u_info = (unlock_30d.get(c) or {}).get("text", "") if isinstance(unlock_30d.get(c), dict) else ""
            r_hit = str(risk_ann.get(c) or earn_loss.get(c) or "").strip()
            cb_info = (cb_risk.get(c) or {}).get("text", "") if isinstance(cb_risk.get(c), dict) else ""
            ex_w = str(ex_div_warn.get(c) or "").strip()
            m_themes = list(gi.get("matched_themes") or [])[:3] if isinstance(gi.get("matched_themes"), list) else []
            ann_w = str(gi.get("data_warning") or "").strip()
            it["unlock_30d_info"] = u_info
            it["risk_ann_hit"] = r_hit
            it["cb_risk_info"] = cb_info
            it["ex_div_warn"] = ex_w
            it["matched_themes"] = m_themes
            it["ann_data_warning"] = ann_w

        for pk in ("rows", "kw_resonance_pool", "anti_nuke_longleg_pool", "xushi_tail_pool", "dark_inflow_pool", "pre_launch_pool"):
            for it in (state_obj.get(pk) or []):
                _attach_item(it)
        dc = state_obj.get("auction_dual_core")
        if isinstance(dc, dict) and isinstance(dc.get("items"), list):
            for it in dc["items"]:
                _attach_item(it)

        # 2) hot_themes 透传至 state_obj["hot_themes"]
        hot_themes = g_meta.get("hot_themes") if isinstance(g_meta.get("hot_themes"), list) else []
        if not hot_themes and os.path.isfile(os.path.join("docs", "gemini_news_intel.json")):
            try:
                _gd2 = json.load(open(os.path.join("docs", "gemini_news_intel.json"), "r", encoding="utf-8"))
                hot_themes = ((_gd2.get("market_context") or {}).get("hot_themes")) or []
            except Exception:
                hot_themes = []
        state_obj["hot_themes"] = list(hot_themes)[:8]

        # 3) 汇总 data_source_health
        vault_sh = {}
        ex_rec = {}
        mm_path = os.path.join(vault_dir, "manifest_meta.json")
        mm_obj = {}
        if os.path.isfile(mm_path):
            try:
                mm_obj = json.load(open(mm_path, "r", encoding="utf-8"))
            except Exception:
                mm_obj = {}
        sh_path = os.path.join(vault_dir, "source_health.json")
        if os.path.isfile(sh_path):
            try:
                vault_sh = json.load(open(sh_path, "r", encoding="utf-8"))
            except Exception:
                vault_sh = {}
        elif isinstance(mm_obj, dict) and isinstance(mm_obj.get("source_health"), dict):
            vault_sh = dict(mm_obj["source_health"])
        ex_path = os.path.join(vault_dir, "ex_div_reconcile.json")
        if os.path.isfile(ex_path):
            try:
                ex_rec = json.load(open(ex_path, "r", encoding="utf-8"))
            except Exception:
                ex_rec = {}
        elif isinstance(mm_obj, dict) and isinstance(mm_obj.get("ex_div_reconcile"), dict):
            ex_rec = dict(mm_obj["ex_div_reconcile"])

        g_sh = g_meta.get("source_health") if isinstance(g_meta.get("source_health"), dict) else {}
        empty_blocked = []
        for mk, mv in (vault_sh or {}).items():
            if isinstance(mv, dict) and str(mv.get("status") or "").upper() == "EMPTY_OR_BLOCKED":
                empty_blocked.append({
                    "module": str(mk),
                    "primary": str(mv.get("primary") or ""),
                    "note": str(mv.get("note") or "抓取为空或被限流"),
                    "updated_at": str(mv.get("updated_at") or ""),
                })
        ann_both_failed = int((g_sh or {}).get("ann_both_failed") or 0)
        if ann_both_failed == 0 and isinstance(g_map, dict):
            ann_both_failed = sum(1 for _v in g_map.values() if isinstance(_v, dict) and str(_v.get("data_warning") or "") == "ANN_BOTH_FAILED")
        ex_mismatch_cnt = int((ex_rec or {}).get("mismatch_cnt") or 0)
        warning_items = []
        for eb in empty_blocked:
            warning_items.append(f"6年库[{eb['module']}]抓取为空/限流({eb['note']})")
        if ann_both_failed > 0:
            warning_items.append(f"个股公告双源未核验 {ann_both_failed} 只(请手查)")
        if ex_mismatch_cnt > 0:
            warning_items.append(f"除权双源对账存在偏差 {ex_mismatch_cnt} 只")
        state_obj["data_source_health"] = {
            "updated_at": v98.get_bj_now().strftime("%Y-%m-%d %H:%M:%S"),
            "has_warning": bool(empty_blocked or ann_both_failed > 0 or ex_mismatch_cnt > 0),
            "empty_or_blocked": empty_blocked,
            "ann_both_failed": ann_both_failed,
            "ex_div_mismatch_cnt": ex_mismatch_cnt,
            "ex_div_reconcile": {
                "trade_date": str((ex_rec or {}).get("trade_date") or ""),
                "ex_div_total": int((ex_rec or {}).get("ex_div_total") or 0),
                "mismatch_cnt": ex_mismatch_cnt,
                "mismatches": list((ex_rec or {}).get("mismatches") or [])[:10],
            },
            "vault_sources": vault_sh,
            "gemini_source_health": g_sh,
            "warning_items": warning_items,
        }
    except Exception as _ah_err:
        print(f"ℹ️ [V58.43 健康态/风控字段挂载] 跳过: {_ah_err}", flush=True)


def apply_v496_news_lhb_and_yesterday_py(state_obj: dict):
    """V49.6: 1) 新闻利空排除/池内标雷/利好标注; 2) 龙虎榜净卖排雷; 3) 昨日三线汇总防盘中冲掉快照"""
    if not isinstance(state_obj, dict):
        return state_obj
    rows = state_obj.get("rows") if isinstance(state_obj.get("rows"), list) else []

    # 1) 昨日三线持久化快照（读取旧 docs/data.json，盘中刷新绝不冲掉昨日三线）
    cur_td = str(state_obj.get("trade_date") or "")[:10]
    yest_snap = {"date": "", "items": []}
    try:
        if os.path.isfile(DATA_OUT):
            prev_data = json.load(open(DATA_OUT, "r", encoding="utf-8"))
            if isinstance(prev_data, dict):
                prev_td = str(prev_data.get("trade_date") or "")[:10]
                old_snap = prev_data.get("yesterday_3line_snapshot")
                if prev_td and cur_td and prev_td < cur_td:
                    # 跨日切换：把上一交易日所有三线股固化进昨日三线快照
                    snap_items = []
                    for pr in (prev_data.get("rows") or []):
                        if not isinstance(pr, dict):
                            continue
                        fl = pr.get("four_lines") if isinstance(pr.get("four_lines"), dict) else {}
                        hits = fl.get("hits") or []
                        if hits:
                            snap_items.append({
                                "code": str(pr.get("code") or "").strip(),
                                "name": str(pr.get("name") or "").strip(),
                                "ind": str(pr.get("real_industry") or pr.get("hy_name") or ""),
                                "line_hits": list(hits),
                                "source_cn": " / ".join(hits),
                                "ref_price": v98.to_float(pr.get("price"), 0.0),
                                "signal_date": prev_td,
                            })
                    if snap_items:
                        yest_snap = {"date": prev_td, "items": snap_items[:60]}
                elif isinstance(old_snap, dict) and (old_snap.get("items") or []):
                    yest_snap = old_snap
    except Exception:
        pass
    # 兜底：若首次升级尚无快照，用当前池中 T+1（昨选今吸）三线股回填
    if not (yest_snap.get("items") or []):
        fallback_items = []
        for r in rows:
            if not isinstance(r, dict):
                continue
            fl = r.get("four_lines") if isinstance(r.get("four_lines"), dict) else {}
            if (fl.get("hits") or []) and bool(fl.get("is_t1")):
                fallback_items.append({
                    "code": str(r.get("code") or "").strip(),
                    "name": str(r.get("name") or "").strip(),
                    "ind": str(r.get("real_industry") or r.get("hy_name") or ""),
                    "line_hits": list(fl.get("hits") or []),
                    "source_cn": " / ".join(fl.get("hits") or []),
                    "ref_price": v98.to_float(r.get("prev_close") or r.get("price"), 0.0),
                    "signal_date": str(r.get("signal_date") or cur_td)[:10],
                })
        if fallback_items:
            yest_snap = {"date": cur_td, "items": fallback_items[:60]}
    state_obj["yesterday_3line_snapshot"] = yest_snap

    # 2) 财联社+东财 7x24 电报利空过滤/利好标注 + 龙虎榜净卖排雷
    telegraphs = fetch_v496_realtime_telegraph_py(max_items=80)
    lhb_mines = fetch_v496_lhb_mines_py()
    kept_rows = []
    excluded_codes = []
    neg_digest = []
    pos_digest = []

    for it in telegraphs:
        txt = it.get("text", "")
        if _V496_WD_STOCK_NEG_RE.search(txt) or _V496_WD_IND_NEG_RE.search(txt):
            if len(neg_digest) < 12:
                neg_digest.append({"src": it["src"], "title": it["title"][:56], "ts": it["ts"]})
        elif _V496_WD_POS_CAT_RE.search(txt):
            if len(pos_digest) < 12:
                pos_digest.append({"src": it["src"], "title": it["title"][:56], "ts": it["ts"]})

    for r in rows:
        if not isinstance(r, dict):
            continue
        c = str(r.get("code") or "").strip()
        nm = str(r.get("name") or "").replace("*", "").replace("ST", "").strip()
        ind_clean = re.sub(r"\(.*?\)|（.*?）", "", str(r.get("real_industry") or r.get("hy_name") or "")).strip()
        is_protected = (v98.to_float(r.get("hold_cost"), 0.0) > 0) or bool(r.get("user_added")) or (str(r.get("source") or "") in ("manual", "holding", "star"))

        news_risk = None
        news_cat = None
        for it in telegraphs:
            txt = it.get("text", "")
            hit_s = (c and c in txt) or (len(nm) >= 2 and nm in txt)
            hit_i = (len(ind_clean) >= 2 and ind_clean in txt)
            if not (hit_s or hit_i):
                continue
            if hit_s and _V496_WD_STOCK_NEG_RE.search(txt):
                news_risk = {"hit": True, "level": "STOCK_BLACK_SWAN", "badge": "🚨个股黑天鹅", "title": it["title"][:52], "src": it["src"]}
                break
            if hit_i and _V496_WD_IND_NEG_RE.search(txt):
                news_risk = {"hit": True, "level": "IND_NEG", "badge": f"🚨行业利空({ind_clean})", "title": it["title"][:52], "src": it["src"]}
                break
            if (news_cat is None) and _V496_WD_POS_CAT_RE.search(txt):
                news_cat = {"hit": True, "badge": "🔥利好催化", "title": it["title"][:48], "src": it["src"]}

        if news_risk and (not is_protected):
            excluded_codes.append({"code": c, "name": r.get("name", c), "badge": news_risk["badge"], "title": news_risk["title"]})
            continue

        r["news_risk"] = news_risk
        r["news_catalyst"] = news_cat

        lhb_m = lhb_mines.get(c)
        r["lhb_mine"] = lhb_m
        if lhb_m:
            uv = r.get("unified_verdict")
            if isinstance(uv, dict):
                uv["lhb_mine_blocked"] = True
                uv["is_blocked"] = True
                uv["block_reason"] = (str(uv.get("block_reason") or "") + " " + lhb_m["badge"]).strip()

        kept_rows.append(r)

    state_obj["rows"] = kept_rows
    state_obj["news_excluded_codes"] = excluded_codes
    state_obj["lhb_mines_map"] = lhb_mines
    state_obj["market_news_digest"] = {
        "updated_at": state_obj.get("update_time", ""),
        "total_scanned": len(telegraphs),
        "neg_items": neg_digest,
        "pos_items": pos_digest,
        "lhb_mine_cnt": len(lhb_mines),
    }
    return state_obj

def calc_target_trade_clock_py(trade_date: str, now_bj=None, idx_map=None) -> dict:
    return calc_dual_cutoff_clock_v476_py(trade_date, now_bj=now_bj, idx_map=idx_map)


def build_v34_four_lines_meta(res: dict, item: dict, cur_px: float, day_open_pct, trade_date: str, idx_map: dict, market_clock: dict = None):
    """V42.0 四线全集成统一元数据构造器（含50%/50%双挂单标尺 + 分线临压阈值 + 0~100封顶六图评分）"""
    fl_cfg = (v98.STRATEGY_RULES.get("four_lines") or {})
    lines_cfg = fl_cfg.get("lines") or {}
    exits_cfg = fl_cfg.get("exits") or {}
    dual_cfg = fl_cfg.get("dual_order_plan") or {}
    dip_off_pct = float(dual_cfg.get("dip_offset_pct", -1.3))

    hits = list((res or {}).get("four_lines_hits") or [])
    fl_sig_d = str((item or {}).get("fl_signal_date") or (item or {}).get("signal_date") or (item or {}).get("sys2_signal_date") or (item or {}).get("added_date") or "").strip()
    sig_gap_days = count_trade_days_between(fl_sig_d, trade_date, idx_map) if fl_sig_d else 0
    _mclk_fl = market_clock if isinstance(market_clock, dict) else calc_dual_cutoff_clock_v476_py(trade_date, idx_map=idx_map)
    _sess_fl = str(_mclk_fl.get("session_state") or "REST_PREP")
    _act_ex_fl = str(_mclk_fl.get("active_exec_date") or "")
    _item_ex_fl = resolve_item_exec_date_py(item or {}, idx_map)
    is_fl_t1 = ((_item_ex_fl == _act_ex_fl) if _sess_fl in ("LIVE_COMBAT", "VIRTUAL_AUCTION") else (_item_ex_fl < _act_ex_fl)) if (_item_ex_fl and _act_ex_fl) else bool(fl_sig_d and sig_gap_days == 1)
    t2_cfg = ((v98.STRATEGY_RULES.get("v469_compromise_2slot_engine") or {}).get("t2_wash_backup") or {})
    is_fl_t2 = (bool(bool(t2_cfg.get("enabled", True)) and _sess_fl in ("LIVE_COMBAT", "VIRTUAL_AUCTION") and _item_ex_fl < _act_ex_fl and sig_gap_days == 2) if (_item_ex_fl and _act_ex_fl) else bool(bool(t2_cfg.get("enabled", True)) and fl_sig_d and sig_gap_days == 2))
    is_today_saved = bool(fl_sig_d and fl_sig_d >= str(trade_date))
    saved_fl = str((item or {}).get("fl_line") or "").strip()
    saved_hits_list = list((item or {}).get("fl_hits_saved") or [])
    if is_fl_t1 or is_fl_t2 or is_today_saved or str((item or {}).get("intraday_status") or "") == "OLD":
        for _sh in saved_hits_list:
            if _sh and _sh not in hits:
                hits.append(_sh)
        if saved_fl and saved_fl not in hits:
            hits.append(saved_fl)
    _b_cnt_now = int((res or {}).get("board_cnt") or 0)
    _zt3_now = int((res or {}).get("zt_cnt3") or _b_cnt_now)
    _prev_pct_now = float((res or {}).get("prev_day_pct") or 0.0)
    _is_zt_now = bool((res or {}).get("is_zt")) or (float((res or {}).get("pct") or 0.0) >= 9.5)
    _is_today_non_pure1b = bool(is_today_saved and (not is_fl_t1) and (not is_fl_t2) and (_b_cnt_now >= 2 or _zt3_now >= 2 or _prev_pct_now >= 9.5))
    if _is_today_non_pure1b and "P1_ZT_LOW" in hits:
        hits = [h for h in hits if h != "P1_ZT_LOW"]
    if (is_fl_t1 or is_fl_t2) and bool((item or {}).get("sys2_hits")) and "P1_ZT_LOW" not in hits:
        hits.append("P1_ZT_LOW")
    _promoted_2b_t1 = bool((is_fl_t1 or is_fl_t2) and ("P1_ZT_LOW" in hits) and (_b_cnt_now >= 2 or _is_zt_now))

    prio_order = {"P2_GAP_K3": 1, "P4_QUAD_K3": 2, "P1_ZT_LOW": 3}
    hits = sorted(set(h for h in hits if h in prio_order), key=lambda k: prio_order[k])
    primary = hits[0] if hits else ""
    prio = prio_order.get(primary, 9)
    raw_r0 = float((res or {}).get("r0_score") or (item or {}).get("fl_r0_score") or 0.0)
    r0 = min(100.0, max(0.0, raw_r0))
    t0_sig_c = float((item or {}).get("fl_signal_close") or (res or {}).get("signal_close") or (item or {}).get("signal_close") or 0.0)
    prev_c_now = float((res or {}).get("prev_close") or 0.0)
    t2_wash_ok = False
    t2_fail_reason = ""
    if is_fl_t2:
        t1_c_anchor = prev_c_now if prev_c_now > 0 else float(cur_px or 0.0)
        if t0_sig_c > 0 and t1_c_anchor > 0:
            rel_t1_pct = (t1_c_anchor / t0_sig_c - 1.0) * 100.0
            lo_w = float(t2_cfg.get("t1_rel_close_min_pct", -4.5))
            hi_w = float(t2_cfg.get("t1_rel_close_max_pct", 5.0))
            if rel_t1_pct > hi_w:
                t2_fail_reason = f"T+1已涨+{rel_t1_pct:.1f}%(>{hi_w:.1f}%)脱离洗盘区·T+2不追"
            elif rel_t1_pct < lo_w:
                t2_fail_reason = f"T+1回撤{rel_t1_pct:.1f}%(<{lo_w:.1f}%)破位·T+2弃买"
            else:
                t2_wash_ok = True
        else:
            t2_wash_ok = True
        ref_c = t1_c_anchor if t1_c_anchor > 0 else (t0_sig_c or float(cur_px or 0.0))
    else:
        ref_c = (t0_sig_c or float(cur_px or 0.0)) if is_fl_t1 else float(cur_px or 0.0)

    plan = None
    in_buy_band = False
    if primary and primary in lines_cfg and ref_c > 0:
        lc = lines_cfg[primary]
        eff_exit_code = str(t2_cfg.get("exit_code", "SW2_MA5_H35")) if is_fl_t2 else str(lc.get("exit_code", "SW3_MA5_H35"))
        ex = exits_cfg.get(eff_exit_code) or exits_cfg.get("SW3_MA5_H35") or exits_cfg.get("E4_30_50_2D") or {}
        eff_lo_pct = float(t2_cfg.get("t2_buy_lo_pct", -3.5)) if is_fl_t2 else float(lc.get("buy_lo_pct", -3.5))
        eff_hi_pct = float(t2_cfg.get("t2_buy_hi_pct", -1.0)) if is_fl_t2 else float(lc.get("buy_hi_pct", 0.0))
        b_lo = round(ref_c * (1.0 + eff_lo_pct / 100.0), 2)
        b_hi = round(ref_c * (1.0 + eff_hi_pct / 100.0), 2)
        if is_fl_t2 and bool(t2_cfg.get("allow_ma5_support_dip", True)):
            ma5_v = float((res or {}).get("ma5_px") or 0.0)
            if ma5_v > 0 and b_lo <= ma5_v <= ref_c * 1.005:
                b_hi = round(max(b_hi, min(ref_c * 0.998, ma5_v * 1.002)), 2)
        sw_hi_pct = eff_hi_pct if is_fl_t2 else float(lc.get("sweet_hi_pct", lc.get("buy_hi_pct", -1.0)))
        card_50_px = round(cur_px, 2) if ((is_fl_t1 or is_fl_t2) and cur_px > 0 and b_lo <= cur_px <= b_hi) else round(min(b_hi, ref_c * (1.0 + sw_hi_pct / 100.0)), 2)
        needle_50_px = round(max(b_lo, card_50_px * (1.0 + dip_off_pct / 100.0)), 2) if bool(dual_cfg.get("enabled", False)) else card_50_px
        op_v = float(day_open_pct) if day_open_pct is not None else None
        if op_v is not None and (eff_lo_pct <= op_v <= eff_hi_pct):
            in_buy_band = True
        anchor_px = round((card_50_px + needle_50_px) / 2.0, 2)
        plan = {
            "line_key": primary,
            "priority": prio,
            "badge": lc.get("badge", primary),
            "name": lc.get("name", primary),
            "role": lc.get("role", "observe"),
            "role_cn": lc.get("role_cn", ""),
            "ref_close": round(ref_c, 2),
            "is_t1": is_fl_t1,
            "buy_lo": b_lo,
            "buy_hi": b_hi,
            "card_px_50": card_50_px,
            "needle_px_50": needle_50_px,
            "near_res_veto_pct": float(lc.get("near_res_veto_pct", fl_cfg.get("near_res_veto_pct", 4.0))),
            "dip_real_space_min_pct": float(lc.get("dip_real_space_min_pct", fl_cfg.get("dip_real_space_min_pct", 6.0))),
            "in_buy_band": in_buy_band,
            "exit_code": eff_exit_code,
            **((lambda _ep523: {
                "split_half": round(anchor_px * (1.0 + _ep523["split_half_pct"] / 100.0), 2),
                "auc_sell": round(anchor_px * (1.0 + float(ex.get("auc_sell_pct", 7.0)) / 100.0), 2),
                "tp": round(anchor_px * (1.0 + float(ex.get("tp_pct", 5.0)) / 100.0), 2),
                "close_stop": round(anchor_px * (1.0 + _ep523["close_stop_pct"] / 100.0), 2) if ex.get("close_stop_pct") is not None else None,
                "hard_nuke": round(anchor_px * (1.0 + _ep523["hard_nuke_pct"] / 100.0), 2),
                "hard_nuke_pct": _ep523["hard_nuke_pct"],
                "close_stop_pct": _ep523["close_stop_pct"],
                "split_half_pct": _ep523["split_half_pct"],
                "atr_pct": _ep523["atr_pct"],
            })(v98.calc_v523_exit_pcts(atr_pct=(res or {}).get("atr_pct"), exit_code=eff_exit_code))),
            "max_hold_days": int(ex.get("max_hold_days", 2)),
        }
    is_p1p2_flag = bool((not _promoted_2b_t1) and (_b_cnt_now <= 1) and (bool((res or {}).get("is_p1p2_dual")) or bool((item or {}).get("is_p1p2_dual")) or ((not is_fl_t1) and (not is_fl_t2) and ("P1_ZT_LOW" in hits) and float((res or {}).get("gap_pct") or 0.0) >= 1.0)))
    _p4_scr_cfg = ((lines_cfg.get("P4_QUAD_K3") or {}).get("screener") or {})
    _p4_ov05_lim = float(_p4_scr_cfg.get("elite_ov05_max", 10.0))
    _ov05_val_fl = v98.to_float((res or {}).get("ov05_fast"), v98.to_float((res or {}).get("ov05"), 99.0))
    _amp20_val_fl = v98.to_float((res or {}).get("amp20"), v98.to_float((item or {}).get("fl_amp20"), 0.0))
    _is_p4_hit_fl = ("P4_QUAD_K3" in hits)
    _is_p4_elite_fl = bool(_is_p4_hit_fl and (bool((res or {}).get("is_p4_elite_ov10")) or bool((item or {}).get("fl_p4_elite_ov10")) or (_ov05_val_fl <= _p4_ov05_lim)))
    _p4_tier_fl = ("ELITE_OV10" if _is_p4_elite_fl else ("CORE_R09" if _is_p4_hit_fl else ""))
    _p4_tier_badge_fl = ("💎P3轻套四核" if _is_p4_elite_fl else ("⚡P3三核起势" if _is_p4_hit_fl else ""))
    return {
        "hits": hits,
        "primary": primary,
        "priority": prio,
        "r0_score": round(r0, 1),
        "di5_gene": bool((res or {}).get("di5_gene")),
        "zt_prev90": int((res or {}).get("zt_prev90") or 0),
        "is_p1p2_dual": is_p1p2_flag,
        "promoted_2b": _promoted_2b_t1,
        "board_cnt": _b_cnt_now,
        "zt_cnt3": _zt3_now,
        "is_p4_elite_ov10": _is_p4_elite_fl,
        "p4_tier": _p4_tier_fl,
        "p4_tier_badge": _p4_tier_badge_fl,
        "amp20": round(_amp20_val_fl, 1) if _amp20_val_fl > 0 else None,
        "ov05_fast": round(_ov05_val_fl, 1) if _ov05_val_fl < 98.0 else None,
        "is_t1": is_fl_t1,
        "is_t2_wash": bool(is_fl_t2 and t2_wash_ok),
        "is_t2_raw": is_fl_t2,
        "t2_fail_reason": t2_fail_reason,
        "in_buy_band": in_buy_band,
        "plan": plan,
    }


def build_v364_unified_badge_py(res: dict, fl_meta: dict, diag_6d: dict, lw_3layer: dict, now_bj=None, trade_date: str = "") -> dict:
    """V42.0 全站唯一三层专属图标构造器（按【目标作战日】对齐星期纪律 + [底]基因王炸晋升 + 严格0~100封顶）"""
    fl_cfg = (v98.STRATEGY_RULES.get("four_lines") or {}).get("lines") or {}
    hits = list((fl_meta or {}).get("hits") or [])
    primary = str((fl_meta or {}).get("primary") or "")
    r0 = min(100.0, max(0.0, float((fl_meta or {}).get("r0_score") or (res or {}).get("r0_score") or 0.0)))
    di5_gene = bool((fl_meta or {}).get("di5_gene") or (res or {}).get("di5_gene"))
    pt = str((res or {}).get("pool_type") or (res or {}).get("pool") or "DIAG")
    turn_v = v98.to_float((res or {}).get("turn"), 99.0)
    d6_pre = int((diag_6d or {}).get("pre_total") or 0)
    is_loss = bool((res or {}).get("is_loss"))
    is_zmb = bool((diag_6d or {}).get("is_zombie"))

    overlays = []
    if isinstance(lw_3layer, dict) and lw_3layer.get("has_lw") and lw_3layer.get("tier") == "green":
        if v98.to_float(lw_3layer.get("tot_pct"), 0.0) >= 2.0 or v98.to_float(lw_3layer.get("ap_pct"), 0.0) >= 2.0:
            overlays.append("💰暗盘吸")
    if di5_gene and "🧬近底基因" not in overlays:
        overlays.append("🧬近底基因")

    tclk = calc_target_trade_clock_py(trade_date or str((res or {}).get("tech_date") or ""), now_bj=now_bj)
    tgt_dow = int(tclk["target_wd"])
    is_thu_fri = tgt_dow in (4, 5)
    is_wed_to_fri = tgt_dow in (3, 4, 5)

    short_fl_map = {"P1_ZT_LOW": "P1", "P2_GAP_K3": "P2", "P4_QUAD_K3": "P3"}
    tier_rank, tier_badge, line_badge, play_style, win_pct, dd_cn = 4, "🥉观察", "🩺 诊股", "", 0.0, ""

    if primary and primary in fl_cfg:
        lc = fl_cfg[primary]
        if len(hits) >= 2:
            line_badge = "+".join(short_fl_map.get(h, h) for h in hits[:2])
        else:
            line_badge = str(lc.get("badge") or primary)
        play_style = str(lc.get("play_style") or ("⚡快刀" if primary == "P1_ZT_LOW" else "🌊宜波段"))
        win_pct = float(lc.get("win_pct") or 60.5)
        dd_cn = str(lc.get("dd_cn") or "")
        if primary == "P2_GAP_K3":
            if (is_thu_fri and (turn_v <= 6.0 or di5_gene)) or (is_wed_to_fri and di5_gene):
                win_pct = float(lc.get("elite_win_pct") or 82.1) if is_thu_fri else 79.5
                tier_rank, tier_badge = 1, "极品"
            elif tgt_dow in (2, 3, 4, 5):
                win_pct = float(lc.get("win_pct") or 78.0)
                tier_rank, tier_badge = 1, "主力"
            else:
                tier_rank, tier_badge = 4, "⏸️周一休战"
        elif primary == "P4_QUAD_K3":
            if r0 >= 84.0 and di5_gene:
                win_pct = float(lc.get("elite_win_pct") or 79.2)
                tier_rank, tier_badge = 1, "极品"
            else:
                win_pct = float(lc.get("win_pct") or 77.0)
                tier_rank, tier_badge = 2, "优选"
        elif primary == "P1_ZT_LOW":
            if tgt_dow == 5:
                tier_rank, tier_badge = 4, "⏸️周五让槽"
            elif r0 >= 86.0 or len(hits) >= 2 or "💰暗盘吸" in overlays:
                win_pct = float(lc.get("elite_win_pct") or 74.4)
                tier_rank, tier_badge = 1, "极品"
            else:
                win_pct = float(lc.get("win_pct") or 72.5)
                tier_rank, tier_badge = 2, "优选"
    elif pt in ("LOW_QI", "DI_TO_QI"):
        tier_rank, tier_badge, line_badge, play_style, win_pct, dd_cn = 2, "🥇优选", "❖ 四核1", "🌊宜波段", 60.3, "8日波段+103% · 5日骑龙胜60.3%"
    elif pt == "ORTHO_QI":
        tier_rank, tier_badge, line_badge, play_style, win_pct, dd_cn = 2, "🥇优选", "❖ 四核2", "🌊宜波段", 65.1, "5日骑龙胜65.1% · 回撤-11.2%"
    elif pt in ("TU_DEEP", "TU_6L"):
        tier_rank, tier_badge, line_badge, play_style, win_pct, dd_cn = 3, "🥈备选", "❖ 四核3", "⚡快刀", 60.4, "回撤-5.0%"
    elif pt == "PRIME_QI":
        tier_rank, tier_badge, line_badge, play_style, win_pct, dd_cn = 2, "🥇优选", "❖ 四核4", "🌊宜波段", 67.1, "回撤-5.0%"
    elif d6_pre >= 80 and (not is_zmb):
        tier_rank, tier_badge, line_badge, play_style, win_pct, dd_cn = 3, "🥈备选", "💎 圣杯", "🌊宜波段", 62.1, "回撤-5.7%"

    win_str = f"胜{win_pct:.1f}%".replace(".0%", "%") if win_pct > 0 else ""
    return {
        "tier_rank": tier_rank,
        "tier_badge": tier_badge,
        "line_badge": line_badge,
        "play_style": play_style,
        "win_pct": win_pct,
        "win_str": win_str,
        "dd_cn": dd_cn,
        "overlays": (overlays[:1] + (["⚠️机械/电件弱势"] if is_weak_industry_v476_py(str((res or {}).get("real_industry") or "")) else []) + (["💎轻套优选"] if (v98.to_float((res or {}).get("ov05_pct"), 99.0) <= 15.0 and r0 >= 52.0) else []))[:2], "weak_ind_warn": is_weak_industry_v476_py(str((res or {}).get("real_industry") or "")), "is_elite_ov15": bool(v98.to_float((res or {}).get("ov05_pct"), 99.0) <= 15.0 and r0 >= 52.0),
        "loss_warn": bool(is_loss),
    }

def _v526_d_break_grade(ov05_v: float) -> str:
    if ov05_v <= 5.0:
        return "🟢轻套好拉"
    if ov05_v <= 12.0:
        return "🟡中套阻力"
    return "🟠套牢偏重"


def _v526_extract_from_anchor(arr) -> dict:
    if not isinstance(arr, (list, tuple)) or len(arr) < 18:
        return {}
    has_v2 = len(arr) >= 22
    ov05_v = float(arr[5])
    dist_res1_v = float(arr[12])
    d_brk = float(arr[19]) if has_v2 else 0.0
    is_iron = bool(ov05_v >= 24.0 and dist_res1_v < 3.5)
    return {
        "has_cyq_v2": has_v2,
        "ov05_v2": ov05_v,
        "res1_px": float(arr[10]),
        "res2_px": float(arr[11]),
        "dist_res1_pct": dist_res1_v,
        "dist_res_atr": float(arr[13]),
        "res1_type": str(arr[14] or ""),
        "is_true_vacuum": bool(arr[15]),
        "is_resonance_wall": bool(arr[16]),
        "sup1_px": float(arr[18]) if has_v2 else 0.0,
        "d_break": round(d_brk, 2),
        "d_break_grade": "🔴贴身巨套" if is_iron else _v526_d_break_grade(ov05_v),
        "d_break_is_iron": is_iron,
        "sup08_v2": float(arr[20]) if has_v2 else 0.0,
        "ret5_pct": float(arr[21]) if has_v2 else 0.0,
    }


def export_daily_anchor_lite_json(state_obj: dict) -> None:
    """
    V58.1 全市场日线 CYQ_V2 筹码与均线轻索引 (docs/daily_anchor_lite.json)：
    - 直读本地 market_data_vault 近390日 kline_*.parquet，为全主板 ~3196 只统一计算真 CYQ_V2 指标；
    - 精简 22 字段单一真源（已物理清除废弃字段）；
    - 缓存于 state_obj["_anchor_v526_map"] 供下游 O(1) 复用。
    """
    t0_anc = time.time()
    try:
        import numpy as _np

        trade_date = str((state_obj or {}).get("trade_date") or "").strip()[:10]
        now_s = v98.get_bj_now().strftime("%Y-%m-%d %H:%M:%S")
        vault_dir = os.environ.get("DWL_VAULT_DIR", "market_data_vault")
        anchor_map = {}

        if os.path.isfile(DAILY_ANCHOR_LITE_OUT):
            try:
                with open(DAILY_ANCHOR_LITE_OUT, "r", encoding="utf-8") as _af:
                    _prev_anc = json.load(_af)
                if isinstance(_prev_anc, dict) and isinstance(_prev_anc.get("map"), dict):
                    anchor_map.update(_prev_anc["map"])
            except Exception:
                pass

        ind_name_map = {}
        mv_yi_map = {}
        fund_fp = os.path.join(vault_dir, "stock_fundamentals.parquet")
        if os.path.isfile(fund_fp):
            try:
                _fdf = v98.pd.read_parquet(fund_fp)
                for _row_f in _fdf.itertuples(index=False):
                    _cs = str(getattr(_row_f, "code", "")).strip()
                    _ind = str(getattr(_row_f, "industry", "")).strip()
                    if _cs and _ind and _ind not in ("-", "None", "nan"):
                        ind_name_map[_cs] = _ind
                    _fmv = getattr(_row_f, "float_mv", None)
                    if _cs and _fmv is not None and _fmv == _fmv:
                        _fmv_f = float(_fmv)
                        if _fmv_f > 1e5:
                            _fmv_f = _fmv_f / 1e8
                        if _fmv_f > 0:
                            mv_yi_map[_cs] = round(_fmv_f, 2)
            except Exception:
                pass

        k_files = []
        if os.path.isdir(vault_dir):
            k_files = sorted(
                os.path.join(vault_dir, fn)
                for fn in os.listdir(vault_dir)
                if fn.startswith("kline_") and fn.endswith(".parquet") and not fn.endswith("_5m.parquet")
            )[-3:]

        if k_files:
            base_cols = ["code", "date", "open_qfq", "high_qfq", "low_qfq", "close_qfq", "close_raw", "vol", "amount"]
            frames = []
            for _kf in k_files:
                try:
                    _df_k = v98.pd.read_parquet(_kf)
                    _use_cols = [c for c in base_cols if c in _df_k.columns]
                    if "turn_hist" in _df_k.columns:
                        _use_cols.append("turn_hist")
                    elif "turn" in _df_k.columns:
                        _use_cols.append("turn")
                    frames.append(_df_k[_use_cols])
                except Exception:
                    pass
            if frames:
                kdf = v98.pd.concat(frames, ignore_index=True)
                if not kdf.empty:
                    max_kd = str(kdf["date"].max())[:10]
                    if not trade_date:
                        trade_date = max_kd
                    try:
                        cut_dt = (datetime.date.fromisoformat(max_kd) - datetime.timedelta(days=390)).strftime("%Y-%m-%d")
                        kdf = kdf[kdf["date"] >= cut_dt]
                    except Exception:
                        pass
                    kdf = kdf.sort_values(["code", "date"]).drop_duplicates(subset=["code", "date"], keep="last")
                    c_col = kdf["code"].astype(str).to_numpy()
                    if len(c_col) > 0:
                        oq_all = kdf["open_qfq"].to_numpy(dtype=float) if "open_qfq" in kdf.columns else kdf["close_qfq"].to_numpy(dtype=float)
                        cq_all = kdf["close_qfq"].to_numpy(dtype=float)
                        cr_all = kdf["close_raw"].to_numpy(dtype=float)
                        hq_all = kdf["high_qfq"].to_numpy(dtype=float)
                        lq_all = kdf["low_qfq"].to_numpy(dtype=float)
                        vo_all = kdf["vol"].to_numpy(dtype=float)
                        am_all = kdf["amount"].to_numpy(dtype=float)
                        tp_all = (
                            kdf["turn_hist"].to_numpy(dtype=float) if "turn_hist" in kdf.columns
                            else (kdf["turn"].to_numpy(dtype=float) if "turn" in kdf.columns else None)
                        )
                        v526_cfg = v98.get_v526_cyq_dual_ruler_ssot()
                        chg_idx = _np.flatnonzero(c_col[1:] != c_col[:-1]) + 1
                        starts = _np.concatenate(([0], chg_idx))
                        ends = _np.concatenate((chg_idx, [len(c_col)]))
                        for s_i, e_i in zip(starts, ends):
                            n_g = int(e_i - s_i)
                            if n_g < 5:
                                continue
                            cs = str(c_col[s_i]).strip()
                            cq_last = float(cq_all[e_i - 1])
                            cr_last = float(cr_all[e_i - 1]) if float(cr_all[e_i - 1]) > 0 else cq_last
                            if cq_last <= 0 or cr_last <= 0:
                                continue
                            ratio_r = cr_last / cq_last
                            ma5_v = round(float(cq_all[e_i - 5:e_i].mean()) * ratio_r, 2)
                            ma10_v = round(float(cq_all[max(s_i, e_i - 10):e_i].mean()) * ratio_r, 2)
                            ma20_v = round(float(cq_all[max(s_i, e_i - 20):e_i].mean()) * ratio_r, 2)
                            amt20_w = int(round(float(am_all[max(s_i, e_i - 20):e_i].mean()) / 10000.0))
                            lo60_v = float(lq_all[max(s_i, e_i - 60):e_i].min())
                            g60_v = round((cq_last - lo60_v) / max(lo60_v, 0.01) * 100.0, 1)

                            mv_cs = float(mv_yi_map.get(cs, 0.0))
                            tp_sub = tp_all[s_i:e_i] if tp_all is not None else None
                            cyq2 = v98.calc_cyq_v2_dual_ruler_arrays(
                                oq_all[s_i:e_i], hq_all[s_i:e_i], lq_all[s_i:e_i], cq_all[s_i:e_i], vo_all[s_i:e_i],
                                A=am_all[s_i:e_i], turn_pct_arr=tp_sub, mv_yi=mv_cs, idx=n_g - 1, cfg=v526_cfg,
                            )
                            res1_r = round(float(cyq2.get("res1_px") or 0.0) * ratio_r, 2)
                            res2_r = round(float(cyq2.get("res2_px") or 0.0) * ratio_r, 2)
                            sup1_r = round(float(cyq2.get("sup1_px") or 0.0) * ratio_r, 2)
                            anchor_map[cs] = [
                                round(cr_last, 2),
                                ma5_v,
                                ma10_v,
                                ma20_v,
                                res1_r,
                                float(cyq2.get("ov05_v2", 12.0)),
                                float(cyq2.get("scr_v2", 15.0)),
                                amt20_w,
                                g60_v,
                                ind_name_map.get(cs, ""),
                                res1_r,
                                res2_r,
                                float(cyq2.get("dist_res1_pct", 0.0)),
                                float(cyq2.get("dist_res_atr", 0.0)),
                                str(cyq2.get("res1_type") or ""),
                                1 if bool(cyq2.get("is_true_vacuum")) else 0,
                                1 if bool(cyq2.get("is_resonance_wall")) else 0,
                                mv_cs,
                                sup1_r,
                                float(cyq2.get("d_break", 0.0)),
                                float(cyq2.get("sup08_v2", 0.0)),
                                float(cyq2.get("ret5_pct", 0.0)),
                            ]

        for r in ((state_obj or {}).get("rows") or []):
            if not isinstance(r, dict):
                continue
            cs = str(r.get("code") or "").strip()
            if len(cs) != 6:
                continue
            px_r = v98.to_float(r.get("price"), 0.0)
            if px_r <= 0:
                continue
            da = r.get("deep_audit") if isinstance(r.get("deep_audit"), dict) else {}
            d6 = r.get("diag_6d") if isinstance(r.get("diag_6d"), dict) else {}
            prev_item = list(anchor_map.get(cs) or [px_r, px_r, px_r, px_r, 0.0, 12.0, 15.0, 5000, 0.0, ""])[:22]
            while len(prev_item) < 22:
                idx_p = len(prev_item)
                prev_item.append("" if idx_p in (9, 14) else 0.0)
            ma5_r = round(v98.to_float(r.get("ma5_px") or r.get("ma5"), prev_item[1]), 2)
            ma10_r = round(v98.to_float(r.get("ma10"), prev_item[2]), 2)
            ma20_r = round(v98.to_float(r.get("ma20"), prev_item[3]), 2)
            res1_r = round(v98.to_float(r.get("res1_px"), prev_item[10]), 2)
            res2_r = round(v98.to_float(r.get("res2_px"), prev_item[11]), 2)
            ov05_r = round(v98.to_float(r.get("ov05_v2"), v98.to_float(da.get("ov_0_5_pct"), prev_item[5])), 1)
            scr_r = round(v98.to_float(r.get("scr"), prev_item[6]), 1)
            amt20_r = int(round(v98.to_float(d6.get("avg_amt20_wan"), prev_item[7] or v98.to_float(r.get("amt_wan"), 0.0))))
            g60_r = round(v98.to_float(r.get("gain60"), prev_item[8]), 1)
            ind_r = str(r.get("real_industry") or prev_item[9] or ind_name_map.get(cs, "")).strip()
            d_res1_r = round(v98.to_float(r.get("dist_res1_pct"), prev_item[12]), 2)
            d_atr_r = round(v98.to_float(r.get("dist_res_atr"), prev_item[13]), 2)
            r1_type_r = str(r.get("res1_type") or prev_item[14] or "").strip()
            vac_r = 1 if bool(r.get("is_true_vacuum")) else 0
            rwall_r = 1 if bool(r.get("is_resonance_wall")) else 0
            mv_r = round(v98.to_float(r.get("mv"), prev_item[17] or mv_yi_map.get(cs, 0.0)), 2)
            sup1_r = round(v98.to_float(r.get("sup1_px"), prev_item[18]), 2)
            d_brk_r = round(v98.to_float(r.get("d_break"), prev_item[19]), 2)
            sup08_r = round(v98.to_float(r.get("sup08_v2"), prev_item[20]), 1)
            ret5_r = round(v98.to_float(r.get("ret5_pct"), prev_item[21]), 1)
            anchor_map[cs] = [
                round(px_r, 2), ma5_r, ma10_r, ma20_r, res1_r, ov05_r, scr_r, amt20_r, g60_r, ind_r,
                res1_r, res2_r, d_res1_r, d_atr_r, r1_type_r, vac_r, rwall_r, mv_r,
                sup1_r, d_brk_r, sup08_r, ret5_r,
            ]

        if isinstance(state_obj, dict):
            state_obj["_anchor_v526_map"] = anchor_map

        payload = {
            "schema": "DWL_DAILY_ANCHOR_LITE_V2",
            "trade_date": trade_date,
            "updated_at": now_s,
            "count": len(anchor_map),
            "fields": [
                "c", "ma5", "ma10", "ma20", "res", "ov05", "scr", "amt20", "g60", "ind",
                "res1", "res2", "d_res1", "d_atr", "r1_type", "vac", "rwall", "mv",
                "sup1", "d_brk", "sup08", "ret5",
            ],
            "map": anchor_map,
        }
        os.makedirs(os.path.dirname(DAILY_ANCHOR_LITE_OUT), exist_ok=True)
        with open(DAILY_ANCHOR_LITE_OUT, "w", encoding="utf-8") as wf:
            json.dump(payload, wf, ensure_ascii=False, separators=(",", ":"))
        sz_kb = os.path.getsize(DAILY_ANCHOR_LITE_OUT) / 1024.0
        print(f"📐 [V52.6] 已导出全市场 CYQ_V2 双尺轻索引 {DAILY_ANCHOR_LITE_OUT}: {len(anchor_map)} 只 ({sz_kb:.1f} KB | {time.time() - t0_anc:.2f}s)", flush=True)
    except Exception as _anc_err:
        print(f"ℹ️ 导出日线轻索引跳过: {_anc_err}", flush=True)


def build_dark_inflow_pool_py(state_obj: dict) -> None:
    """
    V51.7 专业量化版·双轨安全低吸独立引擎（零侵入现有 V51.2 三线/猎手规则）：
      一、共同真安全底线（放开亏损/PE一刀切，全面纳入 15~600亿 微盘与中小盘）：
          主板非ST/非退市风险、股价>=2.5元(防面值退市)、流通市值15~600亿、无黑天鹅与龙虎榜出货雷、
          近60日涨幅<=25%、250日分位<=65%、近20日无跌停(>-8.5%)、分级流动性底线防僵尸股。
      二、模式 A（shallow_gold_pool｜🌊浅水低开金矿 · 09:25直买 · 阶段一实证定案）：
          主板非ST非退市 + 流通市值<=25亿 + ov05<=10% + 距3.8%统一因果压力位>=4.0% + g60<=35% +
          剔除昨涨停/昨连板/昨炸板未封；09:25 实时开盘落入 [-3.0%, -0.3%) 浅水低开区直买，SW3 机械退出。
      三、模式 B（dark_inflow_pool｜🧲水下暗吸 · 腾讯零封锁全主板 + 四源校准暗盘）：
          彻底根治海外节点东财限流撞墙及 Top600 漏掉水下/微盘股的问题；
          严格仅保留两档（💎水下暗吸 -10%~0% 首选，<-5%角标提醒 / 🟢平盘微红 0%~+2.0% 次选，>+2.0%全剔除）；
          明盘>0 且 暗盘>0；总净流入 >= max(150万, 0.12%×流通市值) 且 占当日成交额 >= 6.0%；
          换手率 <= 15% 防微盘对倒派发。
    """
    t0 = time.time()
    try:
        import numpy as _np

        vault_dir = os.environ.get("DWL_VAULT_DIR", "market_data_vault")
        trade_date = str((state_obj or {}).get("trade_date") or "").strip()[:10]
        now_s = v98.get_bj_now().strftime("%Y-%m-%d %H:%M:%S")
        excluded_news = set(str(x).strip() for x in ((state_obj or {}).get("news_excluded_codes") or []))
        lhb_mines = set(str(k).strip() for k in ((state_obj or {}).get("lhb_mines_map") or {}).keys())
        bad_codes = excluded_news | lhb_mines

        # 1) 全市场基本面档案（盈利/估值仅作安全加分，不再一刀切误杀活跃微亏股）
        fund_map = {}
        fund_fp = os.path.join(vault_dir, "stock_fundamentals.parquet")
        if os.path.isfile(fund_fp):
            try:
                _fdf = v98.pd.read_parquet(fund_fp)
                for _r in _fdf.itertuples(index=False):
                    c = str(getattr(_r, "code", "") or "").strip()
                    if not _is_mainboard_safe(c):
                        continue
                    nm = str(getattr(_r, "name", "") or "").strip()
                    if ("ST" in nm.upper()) or ("退" in nm):
                        continue
                    def _fnum(attr, default=0.0):
                        v = getattr(_r, attr, default)
                        try:
                            fv = float(v)
                            return fv if fv == fv else default
                        except Exception:
                            return default
                    ind = str(getattr(_r, "industry", "") or "").strip()
                    if ind in ("", "-", "None", "nan"):
                        ind = "A股"
                    fund_map[c] = {
                        "name": nm or c,
                        "industry": ind,
                        "float_mv": _fnum("float_mv", 0.0),
                        "pe_ttm": _fnum("pe_ttm", -1.0),
                        "pb": _fnum("pb", -1.0),
                        "is_loss": bool(getattr(_r, "is_loss", False)),
                    }
            except Exception as _fe:
                print(f"ℹ️ [V51.7] 读取 stock_fundamentals.parquet 跳过: {_fe}", flush=True)

        # 2) 读取近 1.2 年日 K，向量化计算 ADX(14)、NATR(14)、BBW(20)、%B、RSI(6)、MA20/MA60、60日涨幅、250日分位
        k_files = []
        if os.path.isdir(vault_dir):
            k_files = sorted(
                os.path.join(vault_dir, fn)
                for fn in os.listdir(vault_dir)
                if fn.startswith("kline_") and fn.endswith(".parquet")
            )[-2:]

        tech_map = {}
        if k_files:
            k_cols = ["code", "date", "open_qfq", "high_qfq", "low_qfq", "close_qfq", "close_raw", "vol", "amount"]
            frames = []
            for _kf in k_files:
                try:
                    frames.append(v98.pd.read_parquet(_kf, columns=k_cols))
                except Exception:
                    pass
            if frames:
                kdf = v98.pd.concat(frames, ignore_index=True)
                if not kdf.empty:
                    max_kd = str(kdf["date"].max())[:10]
                    try:
                        cut_dt = (datetime.date.fromisoformat(max_kd) - datetime.timedelta(days=390)).strftime("%Y-%m-%d")
                        kdf = kdf[kdf["date"] >= cut_dt]
                    except Exception:
                        pass
                    kdf = kdf.sort_values(["code", "date"]).drop_duplicates(subset=["code", "date"], keep="last")
                    c_arr = kdf["code"].astype(str).to_numpy()
                    cq_arr = kdf["close_qfq"].to_numpy(dtype=float)
                    cr_arr = kdf["close_raw"].to_numpy(dtype=float)
                    hq_arr = kdf["high_qfq"].to_numpy(dtype=float)
                    lq_arr = kdf["low_qfq"].to_numpy(dtype=float)
                    vol_arr = kdf["vol"].to_numpy(dtype=float)
                    amt_arr = kdf["amount"].to_numpy(dtype=float)

                    if len(c_arr) > 0:
                        cuts = _np.flatnonzero(c_arr[1:] != c_arr[:-1]) + 1
                        starts = _np.concatenate(([0], cuts))
                        ends = _np.concatenate((cuts, [len(c_arr)]))
                        for st, ed in zip(starts, ends):
                            c = c_arr[st]
                            n = ed - st
                            if n < 72 or (not _is_mainboard_safe(c)):
                                continue
                            cq = cq_arr[st:ed]
                            cr = cr_arr[st:ed]
                            hq = hq_arr[st:ed]
                            lq = lq_arr[st:ed]
                            vv = vol_arr[st:ed]
                            am = amt_arr[st:ed]
                            last_cq = float(cq[-1])
                            last_cr = float(cr[-1]) if float(cr[-1]) > 0 else last_cq
                            if last_cq <= 0 or last_cr <= 0:
                                continue
                            qfq_ratio = last_cr / last_cq

                            am5_raw = float(_np.nanmean(am[-5:]))
                            avg_amt5_wan = (am5_raw / 10000.0) if am5_raw > 5e5 else am5_raw
                            am20_raw = float(_np.nanmean(am[-20:]))
                            avg_amt20_wan = (am20_raw / 10000.0) if am20_raw > 5e5 else am20_raw
                            v20_avg = float(_np.nanmean(vv[-20:]))
                            vr_hist = float(vv[-1] / v20_avg) if v20_avg > 0 else 1.0

                            lo60_q = float(_np.nanmin(lq[-60:])) if n >= 60 else float(_np.nanmin(lq))
                            gain60 = ((last_cq - lo60_q) / max(lo60_q, 0.01) * 100.0) if lo60_q > 0 else 0.0
                            win250_hi = float(_np.nanmax(hq[-250:]))
                            win250_lo = float(_np.nanmin(lq[-250:]))
                            pos250 = ((last_cq - win250_lo) / (win250_hi - win250_lo) * 100.0) if (win250_hi > win250_lo) else 50.0

                            c20 = cq[-20:]
                            pc20 = cq[-21:-1]
                            ret20 = (c20 - pc20) / _np.maximum(pc20, 0.01) * 100.0
                            max_abs_ret20 = float(_np.nanmax(_np.abs(ret20)))
                            min_ret20 = float(_np.nanmin(ret20))

                            ma20_q = float(_np.nanmean(c20))
                            std20_q = float(_np.nanstd(c20, ddof=0))
                            bb_up_q = ma20_q + 2.0 * std20_q
                            bb_lo_q = ma20_q - 2.0 * std20_q
                            bbw20 = ((bb_up_q - bb_lo_q) / ma20_q * 100.0) if ma20_q > 0 else 99.0
                            pct_b = ((last_cq - bb_lo_q) / (bb_up_q - bb_lo_q)) if (bb_up_q > bb_lo_q) else 0.5

                            ma60_q = float(_np.nanmean(cq[-60:]))
                            ma60_prev10 = float(_np.nanmean(cq[-70:-10]))
                            ma60_slope = (ma60_q / ma60_prev10) if ma60_prev10 > 0 else 1.0
                            above_ma60_ok = last_cq >= ma60_q * 0.965

                            sl = min(n, 45)
                            h_s, l_s, c_s = hq[-sl:], lq[-sl:], cq[-sl:]
                            pc_s = c_s[:-1]
                            tr_s = _np.maximum(h_s[1:] - l_s[1:], _np.maximum(_np.abs(h_s[1:] - pc_s), _np.abs(l_s[1:] - pc_s)))
                            up_m = h_s[1:] - h_s[:-1]
                            dn_m = l_s[:-1] - l_s[1:]
                            pdm = _np.where((up_m > dn_m) & (up_m > 0), up_m, 0.0)
                            mdm = _np.where((dn_m > up_m) & (dn_m > 0), dn_m, 0.0)
                            p14 = 14
                            atr14_q = float(_np.nanmean(tr_s[-p14:])) if len(tr_s) >= p14 else float(_np.nanmean(tr_s))
                            natr14 = (atr14_q / last_cq * 100.0) if last_cq > 0 else 0.0

                            dx_list = []
                            di_plus_last, di_minus_last = 20.0, 20.0
                            if len(tr_s) >= 28:
                                for k_i in range(len(tr_s) - 14, len(tr_s)):
                                    tr_w = float(_np.sum(tr_s[k_i - 13 : k_i + 1]))
                                    if tr_w <= 1e-9:
                                        continue
                                    dip = 100.0 * float(_np.sum(pdm[k_i - 13 : k_i + 1])) / tr_w
                                    dim = 100.0 * float(_np.sum(mdm[k_i - 13 : k_i + 1])) / tr_w
                                    di_plus_last, di_minus_last = dip, dim
                                    denom = dip + dim
                                    dx_list.append(100.0 * abs(dip - dim) / denom if denom > 1e-9 else 0.0)
                            adx14 = float(_np.mean(dx_list)) if dx_list else 22.0

                            diffs6 = _np.diff(cq[-7:])
                            gains6 = float(_np.sum(_np.maximum(diffs6, 0.0)))
                            losses6 = float(_np.sum(_np.maximum(-diffs6, 0.0)))
                            rsi6 = 100.0 if losses6 <= 1e-9 else (100.0 - 100.0 / (1.0 + gains6 / losses6))

                            low20_raw = float(_np.nanmin(lq[-20:])) * qfq_ratio
                            high20_raw = float(_np.nanmax(hq[-20:])) * qfq_ratio
                            ma20_raw = ma20_q * qfq_ratio
                            bb_up_raw = bb_up_q * qfq_ratio
                            bb_lo_raw = bb_lo_q * qfq_ratio
                            atr14_raw = atr14_q * qfq_ratio

                            tech_map[c] = {
                                "last_close": round(last_cr, 2),
                                "last_pct": round(float(ret20[-1]), 2),
                                "avg_amt5_wan": round(avg_amt5_wan, 1),
                                "avg_amt20_wan": round(avg_amt20_wan, 1),
                                "vr_hist": round(vr_hist, 2),
                                "gain60": round(gain60, 1),
                                "pos_250": round(pos250, 1),
                                "max_abs_ret20": round(max_abs_ret20, 2),
                                "min_ret20": round(min_ret20, 2),
                                "low20": round(low20_raw, 2),
                                "high20": round(high20_raw, 2),
                                "ma20": round(ma20_raw, 2),
                                "bb_up": round(bb_up_raw, 2),
                                "bb_lo": round(bb_lo_raw, 2),
                                "bbw20": round(bbw20, 2),
                                "pct_b": round(pct_b, 3),
                                "atr14": round(atr14_raw, 3),
                                "natr14": round(natr14, 2),
                                "adx14": round(adx14, 1),
                                "di_diff": round(di_minus_last - di_plus_last, 1),
                                "rsi6": round(rsi6, 1),
                                "ma60_slope": round(ma60_slope, 4),
                                "above_ma60_ok": bool(above_ma60_ok),
                            }

        def _min_amt_wan_for_mv(mv_yi: float) -> float:
            if mv_yi < 35.0:
                return 3000.0
            if mv_yi < 100.0:
                return 5000.0
            return 10000.0

        def _check_safe_iron_bottom(c: str, t: dict, f: dict, live: dict = None):
            if (not t) or (c in bad_codes):
                return False, 0
            nm = str((live or {}).get("name") or (f or {}).get("name") or "").strip()
            if (not nm) or ("ST" in nm.upper()) or ("退" in nm):
                return False, 0
            px_chk = float((live or {}).get("price") or t.get("last_close") or 0.0)
            if px_chk < 2.50:
                return False, 0
            mv = float((live or {}).get("float_mv") or 0.0)
            if mv <= 0:
                mv = float((f or {}).get("float_mv") or 0.0)
            if not (15.0 <= mv <= 600.0):
                return False, 0
            if float(t.get("avg_amt5_wan") or 0.0) < _min_amt_wan_for_mv(mv):
                return False, 0
            if float(t.get("gain60") or 99.0) > 25.0:
                return False, 0
            if float(t.get("pos_250") or 99.0) > 65.0:
                return False, 0
            if float(t.get("min_ret20") or -10.0) <= -8.5:
                return False, 0

            pe = float((live or {}).get("pe_ttm") or (f or {}).get("pe_ttm") or -1.0)
            is_loss = bool((f or {}).get("is_loss", False)) or (pe < 0)
            s_fund = 25 if ((not is_loss) and 0 < pe <= 40) else (18 if (not is_loss) else 12)
            s_pos = 25 if (t["pos_250"] <= 40 and t["gain60"] <= 12) else 18
            s_vol = 25 if (t["adx14"] < 22 and t["natr14"] <= 3.8) else 17
            s_liq = 25 if t["avg_amt5_wan"] >= _min_amt_wan_for_mv(mv) * 1.6 else 18
            return True, min(100, s_fund + s_pos + s_vol + s_liq)

        # 2.5) 收集全部过安全铁底的主板股，用腾讯零封锁通道批量拉取全市场实时盘口（绝不卡海外东财封锁）
        safe_codes_map = {}
        for c, t in tech_map.items():
            f = fund_map.get(c) or {}
            ok_s, s_sc = _check_safe_iron_bottom(c, t, f, None)
            if ok_s:
                safe_codes_map[c] = s_sc

        _all_qt_codes = list(safe_codes_map.keys())
        safe_syms = [("sh" if c.startswith("6") else "sz") + c for c in _all_qt_codes]
        qt_safe_all = v98.fetch_qt_batch(safe_syms, allow_pre_open=True) if safe_syms else {}

        def _qt_for_code(c: str) -> dict:
            sym = ("sh" if c.startswith("6") else "sz") + c
            return qt_safe_all.get(sym) or qt_safe_all.get(c) or {}


        # 4) 模式 B：🧲 水下暗吸（腾讯零封锁全主板初筛 -10%~+2.0% + 四源校准明暗盘双正）
        dark_cand_rows = []
        for c, safe_sc in safe_codes_map.items():
            q = _qt_for_code(c)
            if not q:
                continue
            px = float(q.get("close") or q.get("price") or 0.0)
            prev_c = float(q.get("prev_close") or 0.0)
            if px < 2.50 or prev_c <= 0:
                continue
            pct_now = (px - prev_c) / prev_c * 100.0
            # V51.3 6年双盲终审铁闸：仅保留 流派A深水(-7%~-3%) 与 流派B低位中阳(+2%~+5%)
            is_band_a = (-7.0 <= pct_now <= -3.0)
            is_band_b = (2.0 <= pct_now <= 5.0)
            if not (is_band_a or is_band_b):
                continue
            hsl_now = float(q.get("turnover") or 0.0)
            if not (2.0 <= hsl_now <= 6.5):
                continue
            t_pre = tech_map.get(c) or {}
            g60_pre = t_pre.get("gain60")
            if g60_pre is not None and float(g60_pre) >= 15.0:
                continue
            amt_raw = float(q.get("amount") or 0.0)
            amt_w = round((amt_raw / 10000.0) if amt_raw > 5e5 else amt_raw, 1)
            mv_now = float(q.get("float_mv") or (fund_map.get(c) or {}).get("float_mv") or 50.0)
            _dk_mv_max = float(((v98.get_v52_light_cap_ssot().get("dark_inflow") or {}).get("float_mv_max_yi", 40.0)) if hasattr(v98, "get_v52_light_cap_ssot") else 40.0)
            if not (10.0 <= mv_now <= _dk_mv_max):
                continue
            if amt_w < max(1200.0, _min_amt_wan_for_mv(mv_now) * 0.30):
                continue
            # 优先挑水下且相对活跃（成交额/流通市值靠前）的候选送进四源校准暗盘
            act_ratio = amt_w / max(1.0, mv_now * 10000.0)
            dark_cand_rows.append((c, safe_sc, px, prev_c, pct_now, hsl_now, amt_w, mv_now, act_ratio, str(q.get("name") or "")))

        dark_cand_rows.sort(key=lambda x: (0 if x[4] <= 0.0 else 1, -x[8]))
        dark_probe_rows = dark_cand_rows[:220]
        dark_probe_codes = [x[0] for x in dark_probe_rows]
        dark_flow_map = lw_eng.fetch_native_calibrated_dark_flow_batch(dark_probe_codes, qt_map=qt_safe_all) if dark_probe_codes else {}

        dark_inflow_pool = []
        for c, safe_sc, px, prev_c, pct_now, hsl_now, amt_w, mv_now, _, q_nm in dark_probe_rows:
            fl = dark_flow_map.get(c) or {}
            ming_w = round(float(fl.get("mp_wan") or 0.0), 1)
            an_w = round(float(fl.get("ap_wan") or 0.0), 1)
            t = tech_map[c]
            f = fund_map.get(c) or {}
            q_now = _qt_for_code(c) or {}
            ma5_val = float(t.get("ma5") or 0.0)
            hi_now = float(q_now.get("high") or px)
            lo_now = float(q_now.get("low") or px)
            close_pos = ((px - lo_now) / max(0.01, hi_now - lo_now)) if hi_now > lo_now else 0.5
            ov05_val = t.get("ov05")
            if ov05_val is not None and float(ov05_val) > 15.0:
                continue

            # 流派A：深水低位抗跌·明暗双正 (6年 IS PF 1.60 / OOS PF 1.69, 胜率73.2%)
            hit_a = (-7.0 <= pct_now <= -3.0) and (ming_w > 0.0 and an_w > 0.0) and (ma5_val <= 0.0 or px >= ma5_val)
            # 流派B：低位中阳·明洗暗吸 (6年 IS PF 1.23~1.48 / OOS PF 1.35~1.42, 胜率67%)
            hit_b = (2.0 <= pct_now <= 5.0) and (ming_w <= 0.0 and an_w > 0.0) and (close_pos >= 0.60)
            if not (hit_a or hit_b):
                continue

            total_in_w = round((ming_w + an_w) if hit_a else an_w, 1)
            amt_eff = float(fl.get("amt_wan") or amt_w or 0.0)
            inflow_ratio = round((total_in_w / amt_eff) * 100.0, 1) if amt_eff > 0 else 0.0
            mv_absorb_pct = round((total_in_w / (mv_now * 10000.0)) * 100.0, 3) if mv_now > 0 else 0.0

            tier_key = "UNDERWATER" if hit_a else "FLAT_RED"
            tier_label = "💎A·深水明暗双正" if hit_a else "🟢B·低位明洗暗吸"
            deep_drop_warn = False
            is_dual_res = False

            dark_inflow_pool.append({
                "code": c,
                "name": q_nm or f.get("name") or c,
                "industry": f.get("industry") or "A股",
                "price": round(px, 2),
                "prev_close": round(prev_c, 2),
                "pct": round(pct_now, 2),
                "tier_key": tier_key,
                "tier_label": tier_label,
                "deep_drop_warn": deep_drop_warn,
                "dual_resonance_safe": is_dual_res,
                "ming_wan": ming_w,
                "an_wan": an_w,
                "total_inflow_wan": total_in_w,
                "amt_wan": round(amt_eff, 1),
                "inflow_ratio_pct": inflow_ratio,
                "mv_absorb_pct": mv_absorb_pct,
                "hsl": round(hsl_now, 2),
                "low20": t["low20"],
                "high20": t["high20"],
                "stop_px": round(px * 0.97, 2),
                "target_px": round(px * 1.03, 2),
                "float_mv": round(mv_now, 1),
                "gain60": t["gain60"],
                "pos_250": t["pos_250"],
                "safety_score": safe_sc,
                "signal_date": trade_date,
            })

        dark_code_set = {r["code"] for r in dark_inflow_pool}

        import math as _math
        def _dark_sci_rank_py(r: dict) -> float:
            f_mv = max(0.0, float(r.get("mv_absorb_pct") or 0.0))
            f_amt = max(0.0, float(r.get("inflow_ratio_pct") or 0.0))
            s_flow = 18.0 * (1.0 - _math.exp(-f_mv / 0.30)) + 12.0 * (1.0 - _math.exp(-f_amt / 12.0))
            g60 = float(r.get("gain60") or 15.0)
            s_pos = 5.0 * max(0.0, min(1.0, (35.0 - g60) / 30.0))
            s_safe = 10.0 * max(0.0, min(1.0, (float(r.get("safety_score") or 75.0) - 50.0) / 50.0))
            h = float(r.get("hsl") or 0.0)
            s_hsl = 5.0 * (h / 2.0) if (0 < h < 2.0) else (5.0 if (2.0 <= h <= 6.5) else (5.0 * max(0.0, 1.0 - (h - 6.5) / 5.5) if h > 6.5 else 2.5))
            pct = float(r.get("pct") or 0.0)
            p_drop = min(10.0, 4.0 + abs(pct + 5.0) * 1.5) if pct < -5.0 else 0.0
            bonus = 3.0 if r.get("dual_resonance_safe") else 0.0
            return round(s_flow + s_pos + s_safe + s_hsl + bonus - p_drop, 2)

        # V58.1 水下暗吸统一贴身巨量套牢墙硬闸
        _anc526_dk = state_obj.get("_anchor_v526_map") if isinstance(state_obj.get("_anchor_v526_map"), dict) else {}
        _dk_v526_filtered = []
        for _dk_item in dark_inflow_pool:
            _cv2 = _v526_extract_from_anchor(_anc526_dk.get(_dk_item.get("code")))
            if _cv2.get("has_cyq_v2"):
                _dk_item.update({k: v for k, v in _cv2.items() if k != "has_cyq_v2"})
                _kick_dk, _ = v98.should_hard_kick_cyq_v527(_cv2, track="UNDERWATER")
                if _kick_dk:
                    continue
            _dk_v526_filtered.append(_dk_item)
        dark_inflow_pool = _dk_v526_filtered

        dark_inflow_pool.sort(
            key=lambda r: (
                1 if r.get("is_gray") else 0,
                -_dark_sci_rank_py(r),
                -r["mv_absorb_pct"],
                -r["inflow_ratio_pct"],
            )
        )
        dark_inflow_pool = dark_inflow_pool[:25]

        state_obj.pop("steady_box_pool", None)
        state_obj["dark_inflow_pool"] = dark_inflow_pool
        state_obj["safe_pools_meta"] = {
            "updated_at": now_s,
            "trade_date": trade_date,
            "dark_cnt": len(dark_inflow_pool),
            "dual_cnt": sum(1 for r in dark_inflow_pool if r.get("dual_resonance_safe")),
            "probed_cnt": len(dark_probe_codes),
            "ver": "V51.8_PHASE2_SSOT",
        }
        print(
            f"🛡️ [V51.8阶段二] 独立实战池构建完成: 🧲水下暗吸 {len(dark_inflow_pool)} 只 (腾讯探针 {len(dark_probe_codes)} 只, {time.time() - t0:.2f}s)",
            flush=True,
        )
    except Exception as _sp_err:
        print(f"ℹ️ [V51.8阶段二] 独立实战池构建跳过: {_sp_err}", flush=True)
        state_obj.pop("steady_box_pool", None)
        state_obj.setdefault("dark_inflow_pool", [])


def attach_phase2_auction_dual_core_py(state_obj: dict) -> None:
    """
    阶段二 SSOT：在服务端完成 09:25 竞价双核三项灰显判定、高亮置顶/灰显置底排序、
    多票共振日（无风险池 >= 4只）点亮与 09:25 五档委比/竞价额仅展示附加，前端零重算。
    """
    try:
        sh_path = os.path.join("docs", "shadow_arena_state.json")
        if not os.path.isfile(sh_path):
            state_obj.setdefault("auction_dual_core", {"items": [], "clean_cnt": 0, "gray_cnt": 0, "is_multi_resonance": False})
            return
        with open(sh_path, "r", encoding="utf-8") as _sf:
            sh_data = json.load(_sf)
        dc = (sh_data.get("auction_dual_core") or {}) if isinstance(sh_data, dict) else {}
        td_now = str(state_obj.get("trade_date") or "").strip()[:10]
        dc_sig_date = str(dc.get("signal_date") or sh_data.get("last_date") or "").strip()[:10]
        if td_now and dc_sig_date and dc_sig_date < td_now:
            print(f"🧹 [竞价双核过期熔断] shadow_arena_state 停在 {dc_sig_date} (< 今日 {td_now})，已拦截跨日旧票不混入今日池", flush=True)
            state_obj["auction_dual_core"] = {
                "signal_date": dc_sig_date,
                "stale_date": dc_sig_date,
                "is_stale": True,
                "stale_msg": f"上游竞价双核尚停在 {dc_sig_date}（等待 6 年库同步后自动更新至 {td_now}），已拦截过期旧票",
                "is_m1_retreat": False,
                "clean_cnt": 0,
                "gray_cnt": 0,
                "total_cnt": 0,
                "is_multi_resonance": False,
                "resonance_badge": "",
                "counts": {},
                "items": [],
            }
            return
        raw_items = list(dc.get("items") or [])

        e3_gate = state_obj.get("e3_emotion_gate") if isinstance(state_obj.get("e3_emotion_gate"), dict) else {}
        e3_reg = str(e3_gate.get("regime") or "").upper()
        is_m1_retreat = (not bool(e3_gate.get("allow_buy", True))) or (e3_reg in ("RETREAT", "FREEZE", "ICE", "BEAR", "WEAK_RETREAT"))

        codes = [str(it.get("code") or "").strip().zfill(6) for it in raw_items if str(it.get("code") or "").strip()]
        syms = [("sh" if c.startswith("6") else "sz") + c for c in codes]
        qt_map = v98.fetch_qt_batch(syms, allow_pre_open=True) if syms else {}

        p2_cfg = (v98.get_phase2_empirical_ssot().get("dual_core_gray_rules") or {})
        res_min_cnt = int(p2_cfg.get("resonance_clean_min_cnt", 4))
        iso_max_cnt = int(p2_cfg.get("isolated_day_max_cnt", 3))
        res_badge = str(p2_cfg.get("resonance_badge") or "🔥 多票共振日（OOS胜率80.5%）")

        # 从主表 rows 补齐 V52.1 第一有效阻力墙字段，供 V52.2 G6 共振强墙(<1.0ATR)灰显判定
        rw_lookup = {}
        for _r in (state_obj.get("rows") or []):
            if isinstance(_r, dict):
                _rc = str(_r.get("code") or "").strip().zfill(6)
                if _rc:
                    rw_lookup[_rc] = _r

        _anc526_dc_all = state_obj.get("_anchor_v526_map") if isinstance(state_obj.get("_anchor_v526_map"), dict) else {}
        if not _anc526_dc_all:
            try:
                _al_dc_p = os.path.join(BASE_DIR, "docs", "daily_anchor_lite.json")
                if os.path.isfile(_al_dc_p):
                    with open(_al_dc_p, "r", encoding="utf-8") as _alf_dc:
                        _al_dc_j = json.load(_alf_dc)
                    if isinstance(_al_dc_j, dict) and isinstance(_al_dc_j.get("map"), dict):
                        _anc526_dc_all = _al_dc_j["map"]
            except Exception:
                _anc526_dc_all = {}

        pre_day_cnt = len(raw_items) if (0 < len(raw_items) <= iso_max_cnt) else None
        out_items = []
        for it in raw_items:
            row = dict(it)
            c = str(row.get("code") or "").strip().zfill(6)
            sym = ("sh" if c.startswith("6") else "sz") + c
            q = qt_map.get(sym) or qt_map.get(c) or {}
            if float(row.get("float_mv") or 0.0) <= 0.0 and float(q.get("float_mv") or 0.0) > 0.0:
                row["float_mv"] = round(float(q.get("float_mv") or 0.0), 2)
            if float(row.get("dyn_mv_yi") or 0.0) <= 0.0 and float(row.get("float_mv") or 0.0) > 0.0:
                row["dyn_mv_yi"] = float(row.get("float_mv") or 0.0)
            _rw_ref = rw_lookup.get(c)
            if _rw_ref:
                if not row.get("res1_type") and _rw_ref.get("res1_type"):
                    row["res1_type"] = str(_rw_ref.get("res1_type") or "")
                if row.get("dist_res_atr") is None and _rw_ref.get("dist_res_atr") is not None:
                    row["dist_res_atr"] = _rw_ref.get("dist_res_atr")
                if "is_resonance_wall" not in row and "is_resonance_wall" in _rw_ref:
                    row["is_resonance_wall"] = bool(_rw_ref.get("is_resonance_wall"))
            _cv2_dc = _v526_extract_from_anchor(_anc526_dc_all.get(c))
            if _cv2_dc.get("has_cyq_v2"):
                for _k2, _v2 in _cv2_dc.items():
                    if _k2 != "has_cyq_v2" and _k2 not in row:
                        row[_k2] = _v2
            ev = v98.evaluate_dual_core_gray_rules(row, is_m1_retreat=is_m1_retreat, day_dc_cnt=pre_day_cnt)
            row["is_gray"] = bool(ev["is_gray"])
            row["gray_reasons"] = list(ev["gray_reasons"])
            # 09:25 五档委比与竞价额（仅 09:15~09:30 竞价窗写入 auc_amt_wan，其余时段置 None，全天额存 day_amt_wan）
            _now_hm_dc = v98.get_bj_now().strftime("%H:%M")
            _is_auc_win_dc = ("09:15" <= _now_hm_dc <= "09:30")
            _is_intraday_dc = ("09:15" <= _now_hm_dc < "15:00")
            b5 = float(q.get("bid5_vol") or 0.0)
            a5 = float(q.get("ask5_vol") or 0.0)
            row["bid_ask_ratio_5"] = round((b5 - a5) / (b5 + a5) * 100.0, 1) if (_is_intraday_dc and (b5 + a5) > 0) else None
            _raw_dc_amt_w = round(float(q.get("amount") or 0.0) / 10000.0, 1) if float(q.get("amount") or 0.0) > 0 else None
            row["auc_amt_wan"] = _raw_dc_amt_w if _is_auc_win_dc else None
            row["day_amt_wan"] = _raw_dc_amt_w
            _kick_dc, _ = v98.should_hard_kick_cyq_v527(row, track="UNDERWATER" if str(row.get("side") or "") == "under" else "STRONG")
            if _kick_dc:
                continue
            out_items.append(row)

        # V58.14 全维度实战精锐综合分(100分制) + 统一长上影/重套压顶排雷闸：
        # 1) 筹码真空度35分(ov05/d_break/距首压) + 2) 板块主线合力25分(sector_zt_cnt) + 3) 真资金承接20分(fund_score) + 4) 轻盘低位性价比20分(float_mv/g60)
        _mb_dc = state_obj.get("market_breadth") if isinstance(state_obj.get("market_breadth"), dict) else {}
        _sec_zt_dc = state_obj.get("sector_zt_map") or _mb_dc.get("sector_zt_map") or {}
        _an_ush_map = {}
        for _an_r in (state_obj.get("anti_nuke_longleg_pool") or []):
            if isinstance(_an_r, dict) and _an_r.get("code") and _an_r.get("upper_sh") is not None:
                _an_ush_map[str(_an_r.get("code")).zfill(6)] = float(_an_r.get("upper_sh") or 0.0)

        for _it in out_items:
            _c6 = str(_it.get("code") or "").zfill(6)
            _ind_dc = str(_it.get("industry") or _it.get("ind") or "").strip()
            _szt_dc = int(_sec_zt_dc.get(_ind_dc, _it.get("v525_sec_zt") or 0) or 0)
            _it["sector_zt_cnt"] = _szt_dc
            _ov5_v = float(_it.get("ov05_v2") if _it.get("ov05_v2") is not None else (_it.get("ov05") or 12.0))
            _db_v = float(_it.get("d_break") if _it.get("d_break") is not None else 2.5)
            _dr1_v = float(_it.get("dist_res1_pct") if _it.get("dist_res1_pct") is not None else 5.0)
            _mv_v = float(_it.get("dyn_mv_yi") or _it.get("float_mv") or 40.0)
            _g60_v = float(_it.get("g60") or 15.0)
            _fnd_v = float(_it.get("fund_score") or 0.0)
            _pct_v = float(_it.get("pct") or 0.0)
            _ush_v = _it.get("upper_sh")
            if _ush_v is None:
                _ush_v = _an_ush_map.get(_c6)
            if _ush_v is None:
                _q_dc = qt_map.get(("sh" if _c6.startswith("6") else "sz") + _c6) or qt_map.get(_c6) or {}
                _qh, _ql, _qo, _qc = float(_q_dc.get("high") or 0), float(_q_dc.get("low") or 0), float(_q_dc.get("open") or 0), float(_q_dc.get("price") or 0)
                if _qh > _ql > 0 and _qo > 0 and _qc > 0:
                    _ush_v = round((_qh - max(_qo, _qc)) / (_qh - _ql), 4)
            _ush_f = float(_ush_v or 0.0)
            _it["upper_sh"] = round(_ush_f, 4)

            _grs = list(_it.get("gray_reasons") or [])
            if _ush_f > 0.35 and _pct_v < 9.7:
                _u_tag = f"[灰·长上影避雷针({_ush_f*100:.0f}%>35%)]"
                if _u_tag not in _grs:
                    _grs.append(_u_tag)
            if _db_v > 4.5 and _ov5_v >= 14.0:
                _db_tag = f"[灰·重套压顶(Db={_db_v:.1f}天)]"
                if _db_tag not in _grs:
                    _grs.append(_db_tag)
            if _grs:
                _it["is_gray"] = True
                _it["gray_reasons"] = _grs

            # 1) 筹码真空度 (35分)
            _s_ov = 15.0 if _ov5_v <= 5.0 else (11.0 if _ov5_v <= 10.0 else (6.0 if _ov5_v <= 15.0 else 1.0))
            _s_db = 12.0 if _db_v <= 1.0 else (8.0 if _db_v <= 2.0 else (4.0 if _db_v <= 3.5 else 0.0))
            _s_dr = 8.0 if _dr1_v >= 12.0 else (6.0 if _dr1_v >= 6.0 else (3.0 if _dr1_v >= 3.5 else 0.0))
            # 2) 板块主线合力 (25分)
            _s_sec = 25.0 if _szt_dc >= 5 else (20.0 if _szt_dc >= 3 else (14.0 if _szt_dc == 2 else (8.0 if _szt_dc == 1 else 0.0)))
            # 3) 真资金承接 (20分)
            _s_fnd = min(20.0, max(0.0, _fnd_v * 4.0))
            # 4) 轻盘与低位性价比 (20分)
            _s_mv = 10.0 if (10.0 <= _mv_v <= 45.0) else (6.0 if (_mv_v < 10.0 or _mv_v <= 65.0) else 2.0)
            _s_g60 = 10.0 if _g60_v <= 15.0 else (7.0 if _g60_v <= 25.0 else (4.0 if _g60_v <= 32.0 else 1.0))
            _elite_sc = round(_s_ov + _s_db + _s_dr + _s_sec + _s_fnd + _s_mv + _s_g60, 1)
            _it["elite_score_v5814"] = _elite_sc
            _it["score"] = _elite_sc

        out_items.sort(key=lambda x: (1 if x.get("is_gray") else 0, -float(x.get("score") or 0.0)))
        clean_list = [x for x in out_items if not x.get("is_gray")][:8]
        if e3_reg == "REPAIR_DIVERGE":
            for _ci in clean_list:
                _bgs = list(_ci.get("badges") or [])
                if "🟡修复分歧·轻仓低吸" not in _bgs:
                    _bgs.insert(0, "🟡修复分歧·轻仓低吸")
                    _ci["badges"] = _bgs
        gray_quota = max(0, 6 - len(clean_list))
        gray_list = [x for x in out_items if x.get("is_gray")][:gray_quota]
        out_items = clean_list + gray_list
        clean_cnt = len(clean_list)
        gray_cnt = len(gray_list)
        is_multi_res = bool(clean_cnt >= res_min_cnt)

        state_obj["auction_dual_core"] = {
            "signal_date": dc.get("signal_date") or state_obj.get("trade_date") or "",
            "is_m1_retreat": is_m1_retreat,
            "clean_cnt": clean_cnt,
            "gray_cnt": gray_cnt,
            "total_cnt": len(out_items),
            "is_multi_resonance": is_multi_res,
            "resonance_badge": res_badge if is_multi_res else "",
            "counts": dc.get("counts") or {},
            "items": out_items,
        }
    except Exception as _dc_err:
        print(f"ℹ️ [V51.8阶段二] 竞价双核灰显组装跳过: {_dc_err}", flush=True)
        state_obj.setdefault("auction_dual_core", {"items": [], "clean_cnt": 0, "gray_cnt": 0, "is_multi_resonance": False})

def attach_v525_s_tier_defense_py(state_obj: dict) -> None:
    """
    V52.5 方案A（③号冠军配方 · 分级标星 + 灰显防守 · 零删票）：
      - 追强线 (P1/P2/P3/竞价水上)：行业涨停>=4 + 大盘上涨>=40% + 1/4月踢亏损
      - 水下暗吸 (竞价水下/水下暗吸池)：大盘低开(<0%) + 大盘上涨>=40% + 真阳线 + 1/4月踢亏损
    """
    try:
        mb = state_obj.get("market_breadth") or {}
        up_ratio = v98.to_float(mb.get("up_ratio"), 50.0)
        sec_zt_map = mb.get("sector_zt_map") if isinstance(mb.get("sector_zt_map"), dict) else {}
        sh_open_pct = state_obj.get("sh_open_pct")
        if sh_open_pct is not None:
            sh_open_pct = v98.to_float(sh_open_pct, 0.0)
        # 15:00 盘后针对“明日(T+1)备战”的水下票，不得拿今早 09:25 大盘开盘提前枪毙明早的票
        _now_hm_v525 = v98.get_bj_now().strftime("%H:%M")
        _is_after_close_v525 = (_now_hm_v525 >= "15:00")
        sh_open_pct_under = None if _is_after_close_v525 else sh_open_pct
        td_str = str(state_obj.get("trade_date") or "")

        def _get_sec_zt(rec: dict) -> int:
            ind = str(rec.get("industry") or rec.get("ind") or "").strip()
            if not ind:
                return 0
            if ind in sec_zt_map:
                return int(sec_zt_map.get(ind) or 0)
            for k_s, v_s in sec_zt_map.items():
                if k_s and (k_s in ind or ind in k_s):
                    return int(v_s or 0)
            return 0

        s_up_cnt, s_un_cnt = 0, 0
        has_sec_map = bool(sec_zt_map)

        # 1) 三线主池 rows (P1/P2/P3)
        for r in (state_obj.get("rows") or []):
            if not isinstance(r, dict):
                continue
            szt = _get_sec_zt(r) if has_sec_map else None
            ev = v98.evaluate_v525_s_tier_defense(
                r, side="UP", up_ratio=up_ratio, sector_zt_cnt=szt, sh_open_pct=sh_open_pct, trade_date_str=td_str
            )
            r.update(ev)
            if ev["v525_is_s"]:
                s_up_cnt += 1

        # 2) 竞价双核 auction_dual_core.items
        dc_obj = state_obj.get("auction_dual_core") or {}
        for it in (dc_obj.get("items") or []):
            if not isinstance(it, dict):
                continue
            tks = it.get("tier_keys") or []
            is_under_dc = any("UNDER" in str(tk).upper() for tk in tks) or (str(it.get("side") or "").upper() == "UNDER")
            side_dc = "UNDER" if is_under_dc else "UP"
            szt = _get_sec_zt(it) if (not is_under_dc and has_sec_map) else None
            ev = v98.evaluate_v525_s_tier_defense(
                it, side=side_dc, up_ratio=up_ratio, sector_zt_cnt=szt, sh_open_pct=(sh_open_pct_under if is_under_dc else sh_open_pct), trade_date_str=td_str
            )
            it.update(ev)
            if ev["v525_is_s"]:
                if is_under_dc:
                    s_un_cnt += 1
                else:
                    s_up_cnt += 1

        # 3) 水下暗吸独立池 dark_inflow_pool
        for dk in (state_obj.get("dark_inflow_pool") or []):
            if not isinstance(dk, dict):
                continue
            ev = v98.evaluate_v525_s_tier_defense(
                dk, side="UNDER", up_ratio=up_ratio, sector_zt_cnt=None, sh_open_pct=sh_open_pct_under, trade_date_str=td_str
            )
            dk.update(ev)
            if ev["v525_is_s"]:
                s_un_cnt += 1


        hot_secs = sorted([(k, int(v)) for k, v in sec_zt_map.items() if int(v) >= 4], key=lambda x: -x[1])[:8]
        tot_s = s_up_cnt + s_un_cnt
        if up_ratio < 40.0:
            banner = f"🛡️ V58.42防守日：全市场上涨{up_ratio:.1f}%<40%，非S级标的已灰显，建议空仓观望"
        elif tot_s > 0:
            banner = f"🔥 V58.42主攻日：广度{up_ratio:.1f}% · 命中S级主攻 {tot_s} 只（追强{s_up_cnt} / 水下{s_un_cnt}）"
        else:
            banner = f"⚪ V58.42观望日：广度{up_ratio:.1f}%达标但暂无满足S级主攻标的，非S级已灰显"

        state_obj["v525_s_tier_summary"] = {
            "enabled": True,
            "mode": "A_TIER_BADGE_AND_GRAY_DEFENSE",
            "up_ratio": round(up_ratio, 1),
            "sh_open_pct": sh_open_pct,
            "s_cnt_up": s_up_cnt,
            "s_cnt_under": s_un_cnt,
            "s_cnt_total": tot_s,
            "hot_sectors_ge4": [{"name": k, "zt_cnt": v} for k, v in hot_secs],
            "defense_banner": banner,
        }
    except Exception as _v525_err:
        print(f"ℹ️ [V52.5] S级分级防守评估跳过: {_v525_err}", flush=True)


def build_v53_kw_resonance_pool_py(state_obj: dict) -> None:
    """
    V53.0 独立「🔑 关键词共振(超短)」实战池构建器 + 全行业涨停数 sector_zt_map 补齐（供前端图4板块雷达读取）：
    - 严格调用 core_v98.evaluate_v53_kw_resonance_stock，零马后炮、零毒药[攻]、零贴身巨量套牢墙(ov05≥24%)。
    - 输出 state_obj["kw_resonance_pool"]、state_obj["kw_resonance_meta"] 与 state_obj["sector_zt_map"]。
    """
    try:
        if not isinstance(state_obj, dict):
            return
        mb = state_obj.get("market_breadth") if isinstance(state_obj.get("market_breadth"), dict) else {}
        up_ratio = float(mb.get("up_ratio") if mb.get("up_ratio") is not None else 50.0)
        anc_map = state_obj.get("_anchor_v526_map") if isinstance(state_obj.get("_anchor_v526_map"), dict) else {}
        sec_zt_map = dict(mb.get("sector_zt_map") or {})
        if not sec_zt_map:
            zt_codes = mb.get("zt_codes") or []
            _anc_fallback = anc_map
            if not _anc_fallback:
                try:
                    _al_p = os.path.join(BASE_DIR, "docs", "daily_anchor_lite.json")
                    if os.path.isfile(_al_p):
                        with open(_al_p, "r", encoding="utf-8") as _alf:
                            _al_j = json.load(_alf)
                        if isinstance(_al_j, dict) and isinstance(_al_j.get("map"), dict):
                            _anc_fallback = _al_j["map"]
                except Exception:
                    _anc_fallback = {}
            for zc in zt_codes:
                cs = str(zc or "").strip().zfill(6)
                arr = _anc_fallback.get(cs)
                ind_n = str(arr[9]).strip() if (isinstance(arr, (list, tuple)) and len(arr) > 9 and arr[9]) else ""
                if ind_n and ind_n not in ("未知", "A股", "其他"):
                    sec_zt_map[ind_n] = int(sec_zt_map.get(ind_n, 0)) + 1
            if sec_zt_map and isinstance(mb, dict):
                mb["sector_zt_map"] = sec_zt_map
        state_obj["sector_zt_map"] = sec_zt_map

        kw_items = list(globals().get("_V53_KW_SCAN_CACHE") or [])
        # V58.28 防盘中保鲜清空护盾：watch_only/push 模式未跑全市场扫描时，若 state_obj 为空，先从现存 docs/data.json 承接昨日/同日备战池，绝不误清空！
        _disk_prev_state_v5823 = None
        if (not kw_items) and (not state_obj.get("kw_resonance_pool") or not state_obj.get("anti_nuke_longleg_pool")):
            try:
                if os.path.exists(DATA_OUT):
                    with open(DATA_OUT, "r", encoding="utf-8") as _df:
                        _disk_prev_state_v5823 = json.load(_df)
            except Exception:
                _disk_prev_state_v5823 = None
        _kw_src_prev = state_obj.get("kw_resonance_pool") if (isinstance(state_obj.get("kw_resonance_pool"), list) and len(state_obj.get("kw_resonance_pool")) > 0) else (
            (_disk_prev_state_v5823.get("kw_resonance_pool") if isinstance(_disk_prev_state_v5823, dict) else []) or []
        )
        if not kw_items and isinstance(_kw_src_prev, list) and len(_kw_src_prev) > 0:
            for _ex in _kw_src_prev:
                if isinstance(_ex, dict) and str(_ex.get("code") or "").strip():
                    _ec = dict(_ex)
                    if str(_ec.get("track_key") or "") not in ("PRE_DI_TO_XI_SHALLOW", "DI_TO_QI_SHALLOW", "DI_3CHART_GAPUP", "POS_DEEP_SW2"):
                        _tl_fix = str(_ec.get("track_label") or "")
                        _ec["track_key"] = "PRE_DI_TO_XI_SHALLOW" if ("底→吸" in _tl_fix or "马前炮" in _tl_fix) else ("DI_TO_QI_SHALLOW" if "底→启" in _tl_fix else ("POS_DEEP_SW2" if ("阶梯" in _tl_fix or "深水" in _tl_fix) else "DI_3CHART_GAPUP"))
                    if up_ratio < 40.0 and not _ec.get("is_gray"):
                        _ec["is_gray"] = True
                        _ec["gray_reason"] = f"广度{up_ratio:.0f}%<40%·防守观望"
                    kw_items.append(_ec)
        seen = {str(x.get("code") or "").strip().zfill(6) for x in kw_items if isinstance(x, dict)}
        for r in (state_obj.get("rows") or []):
            if not isinstance(r, dict):
                continue
            cs = str(r.get("code") or "").strip().zfill(6)
            if len(cs) != 6 or cs in seen:
                continue
            ind_n = str(r.get("real_industry") or r.get("hy_name") or "").strip()
            sec_zt = int(sec_zt_map.get(ind_n, 0))
            ev = v98.evaluate_v53_kw_resonance_stock(r, up_ratio=up_ratio, sector_zt_cnt=sec_zt)
            r["kw_v53_badges"] = list(ev.get("badges") or [])
            r["sector_zt_cnt"] = sec_zt
            if ev.get("hit"):
                seen.add(cs)
                kw_items.append({
                    "code": cs,
                    "name": str(r.get("name") or cs),
                    "ind": ind_n or "A股",
                    "price": float(r.get("close") or r.get("price") or 0.0),
                    "prev_close": float(r.get("close") or r.get("price") or 0.0),
                    "chg": float(r.get("pct") or r.get("change_pct") or 0.0),
                    "float_mv": float(r.get("dyn_mv_yi") or r.get("mv") or 0.0),
                    "ov05": float(r.get("ov05_v2") if r.get("ov05_v2") is not None else (r.get("ov05_pct") or 12.0)),
                    "d_break": float(r.get("d_break") or 0.0),
                    "dist_res1_pct": float(r.get("dist_res1_pct") if r.get("dist_res1_pct") is not None else (r.get("eff_res_dist") or 5.0)),
                    "gain60": float(r.get("gain60") or 0.0),
                    "ortho_lights": int(r.get("ortho_lights") or r.get("lights") or 0),
                    "ortho_lights_bits": list(r.get("ortho_lights_bits") or [0, 0, 0, 0, 0, 0]),
                    "sector_zt_cnt": sec_zt,
                    "v53_di_cnt": int(r.get("v53_di_cnt") or 0),
                    "v53_qi_cnt": int(r.get("v53_qi_cnt") or 0),
                    "v53_xi_cnt": int(r.get("v53_xi_cnt") or 0),
                    "v53_di_to_qi": bool(r.get("v53_di_to_qi")),
                    "track_key": ev["track_key"],
                    "track_label": ev["track_label"],
                    "tracks": list(ev["tracks"]),
                    "buy_lo_pct": ev["buy_lo_pct"],
                    "buy_hi_pct": ev["buy_hi_pct"],
                    "buy_lo_px": ev["buy_lo_px"],
                    "buy_hi_px": ev["buy_hi_px"],
                    "buy_band": ev["buy_band"],
                    "exit_code": ev["exit_code"],
                    "stop_px": ev["stop_px"],
                    "half_px": ev["half_px"],
                    "full_px": ev["full_px"],
                    "sell_rule": ev["sell_rule"],
                    "bench_txt": ev["bench_txt"],
                    "badges": list(ev["badges"]),
                    "is_gray": bool(ev["is_gray"]),
                    "gray_reason": str(ev["gray_reason"] or ""),
                    "signal_date": str(state_obj.get("trade_date") or ""),
                })

        kw_items.sort(key=lambda x: (
            1 if x.get("is_gray") else 0,
            0 if x.get("track_key") == "PRE_DI_TO_XI_SHALLOW" else (1 if x.get("track_key") == "DI_TO_QI_SHALLOW" else (2 if x.get("track_key") == "DI_3CHART_GAPUP" else 3)),
            -int(x.get("ortho_lights") or 0),
            -int(x.get("sector_zt_cnt") or 0),
            float(x.get("ov05") or 20.0),
        ))
        clean_cnt = sum(1 for x in kw_items if not x.get("is_gray"))
        res_min = int((v98.get_v53_kw_resonance_ssot() or {}).get("resonance_min_cnt", 2))
        state_obj["kw_resonance_pool"] = kw_items[:30]
        state_obj["kw_resonance_meta"] = {
            "version": "V53.3",
            "trade_date": str(state_obj.get("trade_date") or ""),
            "updated_at": v98.get_bj_now().strftime("%Y-%m-%d %H:%M:%S"),
            "count": len(kw_items[:30]),
            "clean_cnt": clean_cnt,
            "gray_cnt": max(0, len(kw_items[:30]) - clean_cnt),
            "is_resonance_day": bool(clean_cnt >= res_min),
            "pre_xi_cnt": sum(1 for x in kw_items[:30] if x.get("track_key") == "PRE_DI_TO_XI_SHALLOW"),
            "di_to_qi_cnt": sum(1 for x in kw_items[:30] if x.get("track_key") == "DI_TO_QI_SHALLOW"),
            "di3_cnt": sum(1 for x in kw_items[:30] if x.get("track_key") == "DI_3CHART_GAPUP"),
            "deep_cnt": sum(1 for x in kw_items[:30] if x.get("track_key") == "POS_DEEP_SW2"),
            "up_ratio": round(up_ratio, 1),
        }
        print(f"🔑 [V53.3 关键词共振] 构建完成: 共 {len(kw_items[:30])} 只 (高亮主攻 {clean_cnt} / 灰显观望 {max(0, len(kw_items[:30]) - clean_cnt)})", flush=True)

        # V53.3/V58.28 第8独立策略卡「🦵 09:25 反核大长腿」持久化组装（--watch/push保鲜时从内存或现存docs/data.json承接，绝不误清空！）
        anll_items = list(globals().get("_V53_ANLL_SCAN_CACHE") or [])
        _an_src_prev = state_obj.get("anti_nuke_longleg_pool") if (isinstance(state_obj.get("anti_nuke_longleg_pool"), list) and len(state_obj.get("anti_nuke_longleg_pool")) > 0) else (
            (_disk_prev_state_v5823.get("anti_nuke_longleg_pool") if isinstance(_disk_prev_state_v5823, dict) else []) or []
        )
        if not anll_items and isinstance(_an_src_prev, list) and len(_an_src_prev) > 0:
            for _ex in _an_src_prev:
                if isinstance(_ex, dict) and str(_ex.get("code") or "").strip():
                    _ec = dict(_ex)
                    if up_ratio < 40.0:
                        _ec["is_gray"] = True
                        _ec["gray_reason"] = f"广度{up_ratio:.0f}%<40%·防守观望"
                    anll_items.append(_ec)
        anll_items.sort(key=lambda x: (
            1 if x.get("is_gray") else 0,
            0 if x.get("track_key") == "DW_BOTH" else (1 if x.get("track_key") == "AN_ANTI_NUKE" else 2),
            float(x.get("d_break") or 9.0),
            float(x.get("ov05") or 20.0),
            float(x.get("float_mv") or 80.0),
        ))
        anll_top = anll_items[:20]
        anll_clean = sum(1 for x in anll_top if not x.get("is_gray"))
        state_obj["anti_nuke_longleg_pool"] = anll_top
        state_obj["anti_nuke_longleg_meta"] = {
            "version": "V53.3",
            "trade_date": str(state_obj.get("trade_date") or ""),
            "updated_at": v98.get_bj_now().strftime("%Y-%m-%d %H:%M:%S"),
            "count": len(anll_top),
            "clean_cnt": anll_clean,
            "gray_cnt": max(0, len(anll_top) - anll_clean),
            "is_resonance_day": bool(anll_clean >= 2),
            "both_cnt": sum(1 for x in anll_top if x.get("track_key") == "DW_BOTH"),
            "ll_cnt": sum(1 for x in anll_top if x.get("track_key") == "LL_LONG_LEG"),
            "an_cnt": sum(1 for x in anll_top if x.get("track_key") == "AN_ANTI_NUKE"),
            "up_ratio": round(up_ratio, 1),
        }
        print(f"🦵 [V53.3 反核大长腿] 构建完成: 共 {len(anll_top)} 只 (高亮主攻 {anll_clean} / 灰显观望 {max(0, len(anll_top) - anll_clean)})", flush=True)

        # V55.6 永久防清空护盾：--watch / push 保鲜模式下，自动从 docs/history_verify.json 最新交易日合入备战池，绝不被保鲜冲刷归零！
        try:
            _hv_fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "history_verify.json")
            if os.path.exists(_hv_fp):
                with open(_hv_fp, "r", encoding="utf-8") as _hf:
                    _hv_obj = json.load(_hf)
                _hv_recs = _hv_obj.get("records") if isinstance(_hv_obj, dict) else None
                if isinstance(_hv_recs, list) and _hv_recs:
                    _lat_d = max((str(r.get("signal_date") or "") for r in _hv_recs), default="")
                    _lat_recs = [r for r in _hv_recs if str(r.get("signal_date") or "") == _lat_d]
                    if _lat_recs:
                        def _hv_to_pool_item(r, sk):
                            px = float(r.get("signal_close") or 0.0)
                            bb = str(r.get("buy_band") or "-5.0%~-1.5%")
                            try:
                                blo, bhi = [float(x.replace("%", "")) for x in bb.split("~")]
                            except Exception:
                                _def_bands = {"AUCTION_DUAL": (-7.0, -3.0), "THREE_LINE": (-3.5, -0.3), "ANTI_NUKE_LONGLEG": (-5.0, -1.5)}
                                blo, bhi = _def_bands.get(sk, (-5.0, -1.5))
                            tr_s = str(r.get("track") or "")
                            if sk == "KW_RESONANCE":
                                if ("底→吸" in tr_s) or ("马前炮" in tr_s):
                                    tk = "PRE_DI_TO_XI_SHALLOW"
                                elif "底→启" in tr_s:
                                    tk = "DI_TO_QI_SHALLOW"
                                elif ("阶梯" in tr_s) or ("深水" in tr_s):
                                    tk = "POS_DEEP_SW2"
                                else:
                                    tk = "DI_3CHART_GAPUP"
                            else:
                                tk = "DW_BOTH" if "双响" in tr_s else ("LL_LONG_LEG" if "大长腿" in tr_s else ("AN_ANTI_NUKE" if sk == "ANTI_NUKE_LONGLEG" else "UNDER_CHAMP"))
                            it_d = {
                                "code": str(r.get("code") or "").zfill(6),
                                "name": str(r.get("name") or ""),
                                "ind": str(r.get("ind") or "A股"),
                                "price": px, "prev_close": px, "chg": 0.0,
                                "float_mv": float(r.get("float_mv") or 0.0),
                                "ov05": float(r.get("ov05") or 0.0),
                                "d_break": float(r.get("d_break") or 0.0),
                                "dist_res1_pct": r.get("dist_res1_pct"), "gain60": float(r.get("g60") or 0.0),
                                "sector_zt_cnt": int(r.get("sector_zt_cnt") or 0),
                                "track_key": tk, "track_label": tr_s or sk,
                                "buy_lo_pct": blo, "buy_hi_pct": bhi,
                                "buy_lo_px": round(px * (1 + blo / 100.0), 2) if px > 0 else 0,
                                "buy_hi_px": round(px * (1 + bhi / 100.0), 2) if px > 0 else 0,
                                "buy_band": bb, "exit_code": "SW2" if sk == "KW_RESONANCE" else "SW3",
                                "stop_px": round(px * 0.935, 2) if px > 0 else 0,
                                "half_px": round(px * 1.040, 2) if px > 0 else 0,
                                "full_px": None,
                                "sell_rule": "V55.6留半不封顶 · +4%卖半抬+0.3%保本 / 反核&水下回撤6.5%移动止盈",
                                "badges": [str(r.get("pos_tier") or "🟡常规轻仓25%"), f"📅{str(_lat_d)[5:]}选·待15:05换批", "⏳待次日09:25验真"],
                                "is_gray": bool(r.get("is_defense")),
                                "gray_reason": str(r.get("defense_reason") or ""),
                                "signal_date": _lat_d,
                                "upper_sh": r.get("upper_sh"), "had_crash10": bool(r.get("had_crash10")),
                                "small_vs_big": r.get("small_vs_big"), "sh_above_ma5": r.get("sh_above_ma5"),
                            }
                            if sk == "AUCTION_DUAL":
                                it_d["side"] = "under"
                            return it_d
                        if not state_obj.get("anti_nuke_longleg_pool"):
                            _an_fb = [_hv_to_pool_item(r, "ANTI_NUKE_LONGLEG") for r in _lat_recs if r.get("strategy") == "ANTI_NUKE_LONGLEG"]
                            if _an_fb:
                                state_obj["anti_nuke_longleg_pool"] = _an_fb
                                _ac = sum(1 for x in _an_fb if not x["is_gray"])
                                state_obj["anti_nuke_longleg_meta"] = {"version": "V55.6", "trade_date": _lat_d, "count": len(_an_fb), "clean_cnt": _ac, "gray_cnt": len(_an_fb) - _ac, "is_resonance_day": _ac >= 2}
                        if not state_obj.get("kw_resonance_pool"):
                            _kw_fb = [_hv_to_pool_item(r, "KW_RESONANCE") for r in _lat_recs if r.get("strategy") == "KW_RESONANCE"]
                            if _kw_fb:
                                state_obj["kw_resonance_pool"] = _kw_fb
                                _kc = sum(1 for x in _kw_fb if not x["is_gray"])
                                state_obj["kw_resonance_meta"] = {"version": "V55.6", "trade_date": _lat_d, "count": len(_kw_fb), "clean_cnt": _kc, "gray_cnt": len(_kw_fb) - _kc, "is_resonance_day": _kc >= 2}
                        _cur_td_v556 = str(state_obj.get("trade_date") or "").strip()[:10]
                        _ad_fb = [_hv_to_pool_item(r, "AUCTION_DUAL") for r in _lat_recs if r.get("strategy") == "AUCTION_DUAL"]
                        if _ad_fb and (not _cur_td_v556 or _lat_d == _cur_td_v556):
                            _ao = state_obj.get("auction_dual_core") if isinstance(state_obj.get("auction_dual_core"), dict) else {}
                            _ao_sd = str(_ao.get("signal_date") or "").strip()[:10]
                            if (not _ao.get("items")) or (_ao_sd < _lat_d) or _ao.get("is_stale"):
                                _ao.update({"signal_date": _lat_d, "is_stale": False, "stale_msg": "", "version": "V55.6", "items": _ad_fb, "count": len(_ad_fb), "total_cnt": len(_ad_fb), "clean_cnt": sum(1 for x in _ad_fb if not x["is_gray"]), "gray_cnt": sum(1 for x in _ad_fb if x["is_gray"])})
                                state_obj["auction_dual_core"] = _ao
                        print(f"🔗 [V55.6 保鲜防清空] 已与 history_verify.json({_lat_d}) 同步: 反核/长腿={len(state_obj.get('anti_nuke_longleg_pool') or [])} 关键词={len(state_obj.get('kw_resonance_pool') or [])} 双核={len((state_obj.get('auction_dual_core') or {}).get('items') or [])}", flush=True)
        except Exception as _fb_err:
            print(f"ℹ️ [V55.6 保鲜防清空] 跳过: {_fb_err}", flush=True)
    except Exception as _v53_err:
        print(f"ℹ️ [V53.0 关键词共振] 构建跳过: {_v53_err}", flush=True)
        state_obj.setdefault("kw_resonance_pool", [])
        state_obj.setdefault("kw_resonance_meta", {"version": "V53.0", "count": 0, "clean_cnt": 0, "gray_cnt": 0, "is_resonance_day": False})


def build_v567_xushi_tail_pool_py(state_obj: dict) -> None:
    """
    V56.7 第10大策略池「🌊 14:50 尾盘蓄势(3模式实时动态切换·B版)」构建与防清空护盾：
    - 全市场扫描模式下调用 core_v98.evaluate_v567_xushi_tail_pool 计算当日 M1/M2/M3 实时切换结果；
    - --watch / push 保鲜模式下优先复用已有同日 xushi_tail_pool 与 thermometer_hist，若为空则从 docs/history_verify.json 最新日同源补齐，绝不清空！
    """
    try:
        if not isinstance(state_obj, dict):
            return
        mb = state_obj.get("market_breadth") if isinstance(state_obj.get("market_breadth"), dict) else {}
        td = str(state_obj.get("trade_date") or "").strip()[:10]
        dt_cnt = int(float(mb.get("dt_cnt_nonst") if mb.get("dt_cnt_nonst") is not None else (mb.get("dt_cnt") or 0)))
        up_ratio = float(mb.get("up_ratio") if mb.get("up_ratio") is not None else 50.0)

        # 读取已有 data.json 中的历史池与温度计3日滚动队列（防 --watch 覆盖丢失）
        prev_pool, prev_meta = [], {}
        if os.path.exists(DATA_OUT):
            try:
                _pd = json.load(open(DATA_OUT, "r", encoding="utf-8"))
                if isinstance(_pd, dict):
                    if isinstance(_pd.get("xushi_tail_pool"), list):
                        prev_pool = _pd.get("xushi_tail_pool")
                    if isinstance(_pd.get("xushi_tail_meta"), dict):
                        prev_meta = _pd.get("xushi_tail_meta")
            except Exception:
                pass

        # 计算中证1000(sh000852)是否站上MA20（零未来）
        zz_bull = bool(state_obj.get("sh_bull20", True))
        zz_pct = 0.0
        try:
            _zk_res = v98.fetch_daily_kline("sh000852", days=45)
            _zk_df = _zk_res[0] if isinstance(_zk_res, tuple) else _zk_res
            _zcs = []
            if _zk_df is not None and hasattr(_zk_df, "empty") and not _zk_df.empty and "close" in _zk_df.columns:
                _zcs = [float(v) for v in _zk_df["close"].tolist() if v is not None and float(v) > 0]
            elif isinstance(_zk_df, list):
                _zcs = [float(x.get("close") or x.get("c") or 0.0) for x in _zk_df if isinstance(x, dict) and float(x.get("close") or x.get("c") or 0.0) > 0]
            if len(_zcs) >= 20:
                _zma20 = sum(_zcs[-20:]) / 20.0
                zz_bull = bool(_zcs[-1] > _zma20)
                if len(_zcs) >= 2 and _zcs[-2] > 0:
                    zz_pct = (_zcs[-1] / _zcs[-2] - 1.0) * 100.0
        except Exception:
            pass

        cands = list(globals().get("_V567_XUSHI_CANDS_CACHE") or [])
        if cands:
            # 注入当日龙虎榜5日净方向/黑雷与6年库未来30天解禁/减持（真源）
            lhb_map = state_obj.get("lhb_mines_map") if isinstance(state_obj.get("lhb_mines_map"), dict) else {}
            _vctx = state_obj.get("_vault_risk_ctx") if isinstance(state_obj.get("_vault_risk_ctx"), dict) else (globals().get("_VAULT_RISK_CTX_CACHE") or {})
            _lhb_5d_map = _vctx.get("lhb_5d_dir") or {}
            _unlock_30d_map = _vctx.get("unlock_30d") or {}
            _risk_ann_map = _vctx.get("risk_ann_15d") or {}
            for _c in cands:
                _cc6 = str(_c.get("code") or "").strip().zfill(6)[:6]
                _c["zz1000_pct"] = zz_pct
                _dir_v = int(_lhb_5d_map.get(_cc6, _c.get("lhb_5d_dir", 0)) or 0)
                if _cc6 in lhb_map:
                    _dir_v = -1
                _c["lhb_5d_dir"] = _dir_v
                _has_ur = bool(_cc6 in _unlock_30d_map)
                if (not _has_ur) and ("减持" in str(_risk_ann_map.get(_cc6) or "")):
                    _has_ur = True
                _c["has_unlock_reduce"] = _has_ur
            mkt_ctx = {
                "trade_date": td,
                "dt_cnt": dt_cnt,
                "zz1000_above_ma20": zz_bull,
                "up_ratio": up_ratio,
            }
            th_hist = prev_meta.get("thermometer_hist") if isinstance(prev_meta.get("thermometer_hist"), list) else []
            xs_pool, xs_meta = v98.evaluate_v567_xushi_tail_pool(cands, mkt_ctx, thermo_hist=th_hist)
            state_obj["xushi_tail_pool"] = xs_pool
            state_obj["xushi_tail_meta"] = xs_meta
            print(f"🌊 [V56.7 尾盘蓄势] 构建完成: 模式={xs_meta['active_mode']} | 选出 {len(xs_pool)} 只 (高亮 {xs_meta['clean_cnt']} / 灰显 {xs_meta['gray_cnt']}) | 3日换手={xs_meta['t10_turn_3d']}% g60={xs_meta['t10_g60_3d']}%", flush=True)
            return

        # --watch / push 保鲜模式：仅保留【今日同日】xushi_tail_pool（严禁把上周五等跨日旧票当今日尾盘池展示！）
        _prev_td = str((prev_meta or {}).get("trade_date") or "")[:10]
        _same_day_pool = [
            x for x in (prev_pool or [])
            if isinstance(x, dict) and str(x.get("signal_date") or _prev_td)[:10] == td
        ] if td else []
        if _same_day_pool:
            state_obj["xushi_tail_pool"] = _same_day_pool
            state_obj["xushi_tail_meta"] = prev_meta or {"version": "V56.7", "trade_date": td, "count": len(_same_day_pool), "clean_cnt": sum(1 for x in _same_day_pool if not x.get("is_gray")), "gray_cnt": sum(1 for x in _same_day_pool if x.get("is_gray")), "active_mode": "M1_慢牛抱团风口"}
            print(f"🌊 [V56.7 尾盘蓄势保鲜] 保留今日({td}) {len(_same_day_pool)} 只 (模式={state_obj['xushi_tail_meta'].get('active_mode')})", flush=True)
            return

        # 兜底：仅当 history_verify.json 存在【今日同日】XUSHI_TAIL 记录时才回填（跨日历史票仅在「历史验真」查看）
        _hv_fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "history_verify.json")
        if os.path.exists(_hv_fp) and td:
            with open(_hv_fp, "r", encoding="utf-8") as _hf:
                _hv_obj = json.load(_hf)
            _hv_recs = _hv_obj.get("records") if isinstance(_hv_obj, dict) else None
            if isinstance(_hv_recs, list) and _hv_recs:
                _xs_all = [r for r in _hv_recs if r.get("strategy") == "XUSHI_TAIL" and str(r.get("signal_date") or "")[:10] == td]
                if _xs_all:
                    _lat_d = td
                    _lat_xs = _xs_all
                    _cfg_xs = v98.get_v567_xushi_tail_ssot()
                    _htip = str(_cfg_xs.get("hold_tip_badge") or "📌 T+1未大涨且不破底→多拿1天到T+2高抛")
                    _fb_pool = []
                    for r in _lat_xs:
                        px = float(r.get("signal_close") or 0.0)
                        lpx = float(r.get("buy_low_px") or (round(px * 0.97, 2) if px > 0 else 0.0))
                        tr = str(r.get("track") or "🔥M1慢牛抱团风口")
                        tk = "M1_CLUSTER" if "M1" in tr else ("M2_DIP_MF" if "M2" in tr else "M3_DEFENSE")
                        _fb_pool.append({
                            "code": str(r.get("code") or "").zfill(6),
                            "name": str(r.get("name") or ""),
                            "ind": str(r.get("ind") or "A股"),
                            "price": px, "prev_close": px, "chg": float(r.get("xs_ret") or 0.0), "low_px": lpx,
                            "float_mv": float(r.get("float_mv") or 0.0), "ov05": float(r.get("ov05") or 0.0),
                            "d_break": float(r.get("d_break") or 0.0), "dist_res1_pct": float(r.get("dist_res1_pct") or 5.5),
                            "gain60": float(r.get("g60") or 0.0), "turn_pct": float(r.get("turn_pct") or 0.0),
                            "amt_yi": float(r.get("amt_yi") or 0.0), "xs_score": float(r.get("xs_score") or 0.0),
                            "mf_score": float(r.get("mf_score") or 0.0), "sector_zt_cnt": int(r.get("sector_zt_cnt") or 0),
                            "score": int(r.get("score") or 85),
                            "active_mode": str(r.get("active_mode") or tr), "mode_key": tk,
                            "track_key": tk, "track_label": tr, "tracks": [tk],
                            "buy_lo_pct": -0.3, "buy_hi_pct": 0.3,
                            "buy_lo_px": round(px * 0.997, 2) if px > 0 else 0,
                            "buy_hi_px": round(px * 1.003, 2) if px > 0 else 0,
                            "ref_buy_px": px, "buy_band": "14:50现价±0.3%", "exit_code": "T1_T2_TAIL",
                            "stop_px": round(min(lpx, px * 0.97), 2) if px > 0 else 0,
                            "half_px": round(px * 1.035, 2) if px > 0 else 0,
                            "full_px": round(px * 1.060, 2) if px > 0 else 0,
                            "hold_tip_badge": _htip,
                            "sell_rule": f"{_cfg_xs.get('sell_rule', '')}（买日底价 {lpx:.2f} 元）",
                            "bench_txt": str(_cfg_xs.get("bench_txt") or ""),
                            "badges": [tr, _htip, "⚪防守空仓0%" if r.get("is_defense") else "🟡常规轻仓25%"],
                            "is_gray": bool(r.get("is_defense")),
                            "gray_reason": str(r.get("defense_reason") or ""),
                            "signal_date": _lat_d,
                        })
                    _cc = sum(1 for x in _fb_pool if not x["is_gray"])
                    state_obj["xushi_tail_pool"] = _fb_pool
                    state_obj["xushi_tail_meta"] = {
                        "version": "V56.7", "trade_date": _lat_d, "count": len(_fb_pool),
                        "clean_cnt": _cc, "gray_cnt": len(_fb_pool) - _cc,
                        "active_mode": _fb_pool[0]["active_mode"] if _fb_pool else "M3_恐慌空仓",
                        "mode_key": _fb_pool[0]["mode_key"] if _fb_pool else "M3_DEFENSE",
                        "hold_tip_badge": _htip,
                    }
                    print(f"🔗 [V56.7 尾盘蓄势回填] 已从 history_verify.json({_lat_d}) 同步 {len(_fb_pool)} 只", flush=True)
                    return
        _th_hist_keep = prev_meta.get("thermometer_hist") if isinstance(prev_meta.get("thermometer_hist"), list) else []
        _is_m3_now = bool(dt_cnt >= 30 or not zz_bull)
        _now_bj_s = (datetime.datetime.utcnow() + datetime.timedelta(hours=8)).strftime("%Y-%m-%d %H:%M:%S")
        state_obj["xushi_tail_pool"] = []
        state_obj["xushi_tail_meta"] = {
            "version": "V56.7",
            "trade_date": td,
            "updated_at": _now_bj_s,
            "count": 0,
            "clean_cnt": 0,
            "gray_cnt": 0,
            "raw_pool_cnt": 0,
            "active_mode": "M3_恐慌空仓" if _is_m3_now else "今日暂无命中",
            "mode_key": "M3_DEFENSE" if _is_m3_now else "M2_DIP_MF",
            "mode_reason": f"M3恐慌空仓(跌停{dt_cnt}家·{'中证1000破MA20' if not zz_bull else '情绪防守'})·今日暂无可买蓄势票" if _is_m3_now else f"今日({td})尾盘蓄势暂无命中标的",
            "dt_cnt": dt_cnt,
            "zz1000_above_ma20": zz_bull,
            "up_ratio": up_ratio,
            "thermometer_hist": _th_hist_keep,
        }
        print(f"🧹 [V56.7 尾盘蓄势] 已清空跨日旧票({_prev_td or '无'} -> {td})，今日暂为 0 只", flush=True)
    except Exception as _xs_err:
        print(f"ℹ️ [V56.7 尾盘蓄势] 构建跳过: {_xs_err}", flush=True)
        state_obj.setdefault("xushi_tail_pool", [])
        state_obj.setdefault("xushi_tail_meta", {"version": "V56.7", "count": 0, "clean_cnt": 0, "gray_cnt": 0, "active_mode": "待扫描"})


def export_xushi_401_base_json(state_obj: dict) -> None:
    """V58.39 蓄势401全主板实时选股预筛种子底座 (docs/xushi_401_base.json)"""
    t0_xs = time.time()
    try:
        import numpy as _np
        vault_dir = os.environ.get("DWL_VAULT_DIR", "market_data_vault")
        trade_date = str((state_obj or {}).get("trade_date") or "").strip()[:10]
        now_s = v98.get_bj_now().strftime("%Y-%m-%d %H:%M:%S")
        name_map, ind_map, mv_map = {}, {}, {}
        fund_fp = os.path.join(vault_dir, "stock_fundamentals.parquet")
        if os.path.isfile(fund_fp):
            try:
                _fdf = v98.pd.read_parquet(fund_fp)
                for _rf in _fdf.itertuples(index=False):
                    _cs = str(getattr(_rf, "code", "") or "").strip().zfill(6)
                    if not _is_mainboard_safe(_cs):
                        continue
                    _nm = str(getattr(_rf, "name", "") or "").strip()
                    if _nm:
                        name_map[_cs] = _nm
                    _ind = str(getattr(_rf, "industry", "") or "").strip()
                    if _ind and _ind not in ("-", "None", "nan"):
                        ind_map[_cs] = _ind
                    _fmv = getattr(_rf, "float_mv", None)
                    if _fmv is not None and _fmv == _fmv:
                        _fv = float(_fmv)
                        if _fv > 1e5:
                            _fv = _fv / 1e8
                        if _fv > 0:
                            mv_map[_cs] = round(_fv, 1)
            except Exception:
                pass
        k_files = []
        if os.path.isdir(vault_dir):
            k_files = sorted(
                os.path.join(vault_dir, fn)
                for fn in os.listdir(vault_dir)
                if fn.startswith("kline_") and fn.endswith(".parquet") and (not fn.startswith("kline_5m_")) and (not fn.endswith("_5m.parquet"))
            )[-2:]
        if not k_files:
            return
        frames = []
        want_cols = ["code", "date", "open_qfq", "high_qfq", "low_qfq", "close_qfq", "close_raw", "vol", "is_st_day"]
        for _kf in k_files:
            try:
                _dfk = v98.pd.read_parquet(_kf)
                _uc = [c for c in want_cols if c in _dfk.columns]
                frames.append(_dfk[_uc])
            except Exception:
                pass
        if not frames:
            return
        kdf = v98.pd.concat(frames, ignore_index=True)
        if kdf.empty:
            return
        max_kd = str(kdf["date"].max())[:10]
        base_td = max_kd or trade_date
        kdf = kdf.sort_values(["code", "date"]).drop_duplicates(subset=["code", "date"], keep="last")
        c_col = kdf["code"].astype(str).to_numpy()
        oq_all = kdf["open_qfq"].to_numpy(dtype=float)
        hq_all = kdf["high_qfq"].to_numpy(dtype=float)
        lq_all = kdf["low_qfq"].to_numpy(dtype=float)
        cq_all = kdf["close_qfq"].to_numpy(dtype=float)
        cr_all = kdf["close_raw"].to_numpy(dtype=float) if "close_raw" in kdf.columns else cq_all
        vol_all = kdf["vol"].to_numpy(dtype=float) if "vol" in kdf.columns else _np.zeros(len(cq_all), dtype=float)
        st_all = kdf["is_st_day"].to_numpy(dtype=float) if "is_st_day" in kdf.columns else None
        # 读取最新一日因果筹码与压力位，确保 P1/P2/P3/P4 种子 100% 携带真实 ov05/d_res1
        ind_last_map = {}
        try:
            _ind_files = sorted(
                os.path.join(vault_dir, fn)
                for fn in os.listdir(vault_dir)
                if fn.startswith("indicators_") and fn.endswith(".parquet")
            )
            if _ind_files:
                _idf = v98.pd.read_parquet(_ind_files[-1], columns=["code", "date", "ov05", "sup60", "eff_res_dist", "gain60"])
                _idf = _idf.sort_values(["code", "date"]).drop_duplicates(subset=["code"], keep="last")
                for _ir in _idf.itertuples(index=False):
                    _ics = str(getattr(_ir, "code", "") or "").strip().zfill(6)
                    ind_last_map[_ics] = (
                        round(float(getattr(_ir, "ov05", 12.0) or 12.0), 1),
                        round(float(getattr(_ir, "sup60", 15.0) or 15.0), 1),
                        round(float(getattr(_ir, "eff_res_dist", 8.0) or 8.0), 1),
                        round(float(getattr(_ir, "gain60", 15.0) or 15.0), 1),
                    )
        except Exception:
            pass
        if len(c_col) == 0:
            return
        chg_idx = _np.flatnonzero(c_col[1:] != c_col[:-1]) + 1
        starts = _np.concatenate(([0], chg_idx))
        ends = _np.concatenate((chg_idx, [len(c_col)]))

        def _ema_vec(arr, span):
            a = 2.0 / (span + 1.0)
            out = _np.empty(len(arr), dtype=float)
            out[0] = float(arr[0])
            for k in range(1, len(arr)):
                out[k] = a * float(arr[k]) + (1.0 - a) * out[k - 1]
            return out

        seeds = []
        for s_i, e_i in zip(starts, ends):
            n_g = int(e_i - s_i)
            if n_g < 65:
                continue
            cs = str(c_col[s_i]).strip().zfill(6)
            if not _is_mainboard_safe(cs):
                continue
            nm = name_map.get(cs, cs)
            nm_u = nm.upper()
            if "ST" in nm_u or nm_u.startswith("S") or "退" in nm_u:
                continue
            if st_all is not None and float(st_all[e_i - 1] or 0) > 0:
                continue
            oq = oq_all[s_i:e_i]
            hq = hq_all[s_i:e_i]
            lq = lq_all[s_i:e_i]
            cq = cq_all[s_i:e_i]
            cr = cr_all[s_i:e_i]
            cq_last = float(cq[-1])
            cr_last = float(cr[-1]) if float(cr[-1]) > 0 else cq_last
            if cq_last <= 0 or cr_last <= 0 or cr_last >= 55.0:
                continue
            ratio_r = cr_last / cq_last
            e5_a = _ema_vec(cq, 5)
            e10_a = _ema_vec(cq, 10)
            e30_a = _ema_vec(cq, 30)
            e112_a = _ema_vec(cq, 112)

            def _pack_ref(idx_ref):
                if idx_ref < 60:
                    return None
                c20 = cq[idx_ref - 19 : idx_ref + 1]
                hhv_c20 = float(_np.max(c20))
                llv_c20 = float(_np.min(c20))
                if llv_c20 <= 0:
                    return None
                x1 = 1 if (hhv_c20 / llv_c20) < 1.25 else 0
                m20p = float(_np.mean(c20))
                x5p = 1 if float(cq[idx_ref]) > m20p else 0
                x3p = 1
                for k in (idx_ref - 2, idx_ref - 1, idx_ref):
                    ck, ok = float(cq[k]), float(oq[k])
                    mn = min(ck, ok)
                    mx = max(ck, ok)
                    if mn <= 0 or (mx / mn) >= 1.036:
                        x3p = 0
                        break
                s19 = float(_np.sum(cq[idx_ref - 18 : idx_ref + 1]))
                l9 = float(_np.min(lq[idx_ref - 8 : idx_ref + 1]))
                h19 = float(_np.max(hq[idx_ref - 18 : idx_ref + 1]))
                return {
                    "pc": round(float(cq[idx_ref]) * ratio_r, 4),
                    "m20p": round(m20p * ratio_r, 4),
                    "s19": round(s19 * ratio_r, 4),
                    "l9": round(l9 * ratio_r, 4),
                    "h19": round(h19 * ratio_r, 4),
                    "e5": round(float(e5_a[idx_ref]) * ratio_r, 4),
                    "e10": round(float(e10_a[idx_ref]) * ratio_r, 4),
                    "e30": round(float(e30_a[idx_ref]) * ratio_r, 4),
                    "e112": round(float(e112_a[idx_ref]) * ratio_r, 4),
                    "x1": x1,
                    "x3p": x3p,
                    "x5p": x5p,
                }

            st_next = _pack_ref(n_g - 1)
            st_prev = _pack_ref(n_g - 2)
            r10_n = float(e10_a[-1]) / max(float(e112_a[-1]), 1e-6)
            r10_p = float(e10_a[-2]) / max(float(e112_a[-2]), 1e-6)
            mv_v = float(mv_map.get(cs, 0.0) or 0.0)
            has_real_ind = cs in ind_last_map
            ov05_v, sup60_v, d_res1_v, g60_v = ind_last_map.get(cs, (12.0, 15.0, 8.0, 15.0))
            if not has_real_ind:
                # 云端无 indicators_*.parquet 时直接用 CYQ_V2 因果引擎算真实 ov05 与 eff_res_dist，杜绝假 +15% 真空误判
                try:
                    _cyq = v98.calc_cyq_v2_dual_ruler_arrays(oq, hq, lq, cq, vol_all[s_i:e_i], mv_yi=mv_v, idx=-1)
                    ov05_v = round(float(_cyq.get("ov05_v2", 12.0) or 12.0), 1)
                    sup60_v = round(float(_cyq.get("sup08_v2", 15.0) or 15.0), 1)
                    _dr_raw = float(_cyq.get("dist_res1_pct", 8.0) or 8.0)
                    # 若 CYQ_V2 未找到近压，再核对近120日前高阻力作为保守上限
                    _h120 = float(_np.max(hq[max(0, n_g - 120):n_g]))
                    _dh120 = round((_h120 / cq_last - 1.0) * 100.0, 1) if cq_last > 0 and _h120 > cq_last else _dr_raw
                    d_res1_v = round(min(_dr_raw, _dh120) if _dh120 >= 0.5 else _dr_raw, 1)
                    g60_v = round((cq_last / float(cq[max(0, n_g - 61)]) - 1.0) * 100.0, 1) if n_g > 60 and float(cq[max(0, n_g - 61)]) > 0 else 15.0
                    has_real_ind = True
                except Exception:
                    pass
            # 覆盖 P1(真空大中盘蓄势) / P2(趋势微跌主力吃货) / P3(4日小实体微跌放量极轻套) / P4(原版蓄势401)
            p1_n = bool(st_next and st_next["x1"] == 1 and 0.98 <= r10_n <= 1.17 and mv_v >= 95.0 and d_res1_v >= 9.0 and ov05_v <= 9.0)
            p1_p = bool(st_prev and st_prev["x1"] == 1 and 0.98 <= r10_p <= 1.17 and mv_v >= 95.0 and d_res1_v >= 9.0 and ov05_v <= 9.0)
            p2_n = bool(st_next and st_next["x5p"] == 1 and d_res1_v >= 5.5)
            p2_p = bool(st_prev and st_prev["x5p"] == 1 and d_res1_v >= 5.5)
            p3_n = bool(st_next and st_next["x3p"] == 1 and ov05_v <= 6.0)
            p3_p = bool(st_prev and st_prev["x3p"] == 1 and ov05_v <= 6.0)
            p4_n = bool(st_next and st_next["x1"] == 1 and st_next["x3p"] == 1 and st_next["x5p"] == 1 and 0.96 <= r10_n <= 1.20)
            p4_p = bool(st_prev and st_prev["x1"] == 1 and st_prev["x3p"] == 1 and st_prev["x5p"] == 1 and 0.96 <= r10_p <= 1.20)
            keep_next = p1_n or p2_n or p3_n or p4_n
            keep_prev = p1_p or p2_p or p3_p or p4_p
            if not (keep_next or keep_prev):
                continue
            v5_avg = round(float(_np.mean(vol_all[max(s_i, e_i - 5):e_i])), 1) if e_i > s_i else 0.0
            seeds.append({
                "c": cs,
                "n": nm,
                "i": ind_map.get(cs, "主板"),
                "mv": mv_map.get(cs, 0.0),
                "v5": v5_avg,
                "ov": ov05_v,
                "sp": sup60_v,
                "dr": d_res1_v,
                "g60": g60_v,
                "rl": 1 if has_real_ind else 0,
                "d0": [
                    round(float(oq[-1]) * ratio_r, 3),
                    round(float(hq[-1]) * ratio_r, 3),
                    round(float(lq[-1]) * ratio_r, 3),
                    round(cr_last, 3),
                ],
                "nx": st_next if keep_next else None,
                "pv": st_prev if keep_prev else None,
            })

        payload = {
            "schema": "XUSHI_401_BASE_V1",
            "trade_date": base_td,
            "updated_at": now_s,
            "count": len(seeds),
            "seeds": seeds,
        }
        os.makedirs(os.path.dirname(XUSHI_401_BASE_OUT), exist_ok=True)
        with open(XUSHI_401_BASE_OUT, "w", encoding="utf-8") as wf:
            json.dump(payload, wf, ensure_ascii=False, separators=(",", ":"))
        sz_kb = os.path.getsize(XUSHI_401_BASE_OUT) / 1024.0
        print(f"📊 [V58.39 蓄势401底座] 已导出 {XUSHI_401_BASE_OUT}: {len(seeds)} 只预筛种子 ({sz_kb:.1f} KB | {time.time() - t0_xs:.2f}s)", flush=True)
    except Exception as _xs401_err:
        print(f"ℹ️ [V58.39 蓄势401底座] 导出跳过: {_xs401_err}", flush=True)


def purge_v5839_static_pe_and_blackswan_py(state_obj: dict) -> None:
    """
    V58.40 修正版口径A全静态池前置排雷（严格保留用户持仓，绝不删持仓股！）：
      - 剔除非持仓候选中的深亏(-20<=PE<0)、1/4/12月下旬中重亏(-50<=PE<0)、ST/退市、以及 Gemini 标红黑天鹅；
      - 极微亏(PE<-50，如天普股份)保留并挂载 v5839_micro_loss=True 与 ⚠️极微亏 徽章。
    """
    if not isinstance(state_obj, dict):
        return
    try:
        td_str = str(state_obj.get("trade_date") or state_obj.get("updated_at") or "").strip()[:10]
        hold_codes = set()
        for h in (state_obj.get("holdings") or []):
            if isinstance(h, dict) and h.get("code"):
                hold_codes.add(str(h["code"]).strip())
        for r in (state_obj.get("rows") or []):
            if isinstance(r, dict) and r.get("is_holding") and r.get("code"):
                hold_codes.add(str(r["code"]).strip())
        g_map = state_obj.get("gemini_intel_map") or {}
        if not isinstance(g_map, dict) or not g_map:
            g_map = {}
            if os.path.isfile(os.path.join("docs", "gemini_news_intel.json")):
                try:
                    _g_disk = json.load(open(os.path.join("docs", "gemini_news_intel.json"), "r", encoding="utf-8"))
                    if isinstance(_g_disk, dict) and isinstance(_g_disk.get("items"), dict):
                        g_map = _g_disk["items"]
                except Exception:
                    pass
        _v31_p3_ssot = v98.get_v31_purification_ssot() if hasattr(v98, "get_v31_purification_ssot") else {}
        _p3_ban_unlock_days = int((_v31_p3_ssot or {}).get("p3_ban_unlock_days", 30) or 30)
        _vctx_p = state_obj.get("_vault_risk_ctx") if isinstance(state_obj.get("_vault_risk_ctx"), dict) else (globals().get("_VAULT_RISK_CTX_CACHE") or {})
        _unlock_30d_p = _vctx_p.get("unlock_30d") or {}

        def _is_blocked(it: dict) -> bool:
            if not isinstance(it, dict):
                return False
            c = str(it.get("code") or "").strip().zfill(6)[:6]
            if c in hold_codes or bool(it.get("is_holding")):
                return False
            gi = g_map.get(c) if isinstance(g_map.get(c), dict) else {}
            if str(gi.get("verdict") or "").upper() == "RED_BLACK_SWAN":
                return True
            pr = v98.eval_v5839_pe_risk(it, td_str)
            if pr.get("blocked"):
                return True
            if pr.get("micro_loss"):
                it["v5839_micro_loss"] = True
                it["v5839_pe_badge"] = f"⚠️极微亏(PE={pr['pe_ttm']:.0f})" if pr.get("pe_ttm") is not None else "⚠️极微亏"
            # 对照 strategy_rules.json v31_purification_ssot.p3_ban_unlock_days (30): P3起势(P4_QUAD_K3)命中未来30天解禁的非持仓标的降级灰显避雷
            if _p3_ban_unlock_days > 0 and c in _unlock_30d_p:
                _fl = it.get("four_lines") if isinstance(it.get("four_lines"), dict) else {}
                _fl_hits = _fl.get("hits") if isinstance(_fl.get("hits"), list) else []
                _fl_line = str(it.get("fl_line") or _fl.get("primary") or "")
                if ("P4_QUAD_K3" in _fl_line) or any("P4_QUAD_K3" in str(h) or "P3" in str(h) for h in _fl_hits):
                    _utxt = str((_unlock_30d_p.get(c) or {}).get("text") or "30日内限售解禁")
                    it["is_gray"] = True
                    it["v31_p3_unlock_blocked"] = True
                    it["gray_reason"] = f"⚠️P3解禁避雷({_utxt})"
                    if isinstance(_fl, dict):
                        _fl["p3_unlock_ban"] = True
                        _fl["p3_unlock_reason"] = _utxt
            return False

        purged_cnt = 0
        for pk in ("rows", "dark_inflow_pool", "kw_resonance_pool", "anti_nuke_longleg_pool", "xushi_tail_pool", "pre_launch_pool"):
            arr = state_obj.get(pk)
            if isinstance(arr, list) and arr:
                kept = [x for x in arr if not _is_blocked(x)]
                purged_cnt += max(0, len(arr) - len(kept))
                state_obj[pk] = kept
        dc = state_obj.get("auction_dual_core")
        if isinstance(dc, dict) and isinstance(dc.get("items"), list):
            arr = dc["items"]
            kept = [x for x in arr if not _is_blocked(x)]
            purged_cnt += max(0, len(arr) - len(kept))
            dc["items"] = kept
        if purged_cnt > 0:
            print(f"🛡️ [V58.40 口径A静态前置排雷] 已前置剔除 {purged_cnt} 条深/中亏及公告黑天鹅候选（持仓与极微亏PE<-50已保留）", flush=True)
    except Exception as _pe_err:
        print(f"ℹ️ [V58.40 口径A静态排雷] 跳过: {_pe_err}", flush=True)


def render_outputs(state_obj, charts_map):
    # V58.43 优先加载 6 年库排雷真源并同步导出 docs/risk_facts.json（供龙虎榜兜底、尾盘蓄势与 Gemini 情报直接消费）
    load_and_export_vault_risk_facts_py(state_obj)
    state_obj = apply_v496_news_lhb_and_yesterday_py(state_obj)
    state_obj = attach_pre_launch_pool_to_state(state_obj)
    export_daily_anchor_lite_json(state_obj); export_xushi_401_base_json(state_obj)
    # V51.8 独立实战池（🧲水下暗吸）与竞价双核三灰显服务端预组装
    build_dark_inflow_pool_py(state_obj)
    attach_phase2_auction_dual_core_py(state_obj)
    attach_v525_s_tier_defense_py(state_obj)
    build_v53_kw_resonance_pool_py(state_obj)
    build_v567_xushi_tail_pool_py(state_obj)
    # V56.0 Gemini 实时个股公告新闻排雷 × 硬催化智析（全9池+持仓）
    try:
        import gemini_news_intel as _gni
        _force_ai = str(os.environ.get("FORCE_GEMINI_NEWS", "")).strip().lower() in ("1", "true", "yes")
        _bj_hm = _gni.bj_now().strftime("%H:%M")
        if (not _force_ai) and (("09:15" <= _bj_hm <= "09:32") or ("15:00" <= _bj_hm <= "15:30")):
            _force_ai = True
        _gni.enrich_state_with_gemini_intel(state_obj, force=_force_ai, ttl_minutes=180)
    except Exception as _gni_e:
        print(f"⚠️ [V56.0 Gemini资讯排雷] 跳过: {_gni_e}", flush=True)
    # V58.39 修正版口径A全静态池前置排雷（剔深/中亏与黑天鹅，保极微亏PE<-50与用户持仓）
    purge_v5839_static_pe_and_blackswan_py(state_obj)
    # V58.43 挂载全池精简风险/题材字段，并汇总 data_source_health 与 hot_themes 写入 docs/data.json
    attach_vault_risk_and_health_to_state_py(state_obj)
    state_obj.pop("_vault_risk_ctx", None)
    state_obj.pop("_anchor_v526_map", None)
    # V26.2 全站界面文案彻底去“老王”净化（含第三方模块返回的提示文案，确保界面0出现“老王”）
    state_obj = scrub_ui_laowang_deep_py(state_obj)
    os.makedirs(os.path.dirname(HTML_OUT), exist_ok=True)
    with open(DATA_OUT, "w", encoding="utf-8") as f:
        json.dump(state_obj, f, ensure_ascii=False, separators=(",", ":"))
    with open(CHARTS_OUT, "w", encoding="utf-8") as f:
        json.dump(charts_map, f, ensure_ascii=False, separators=(",", ":"))
    if os.path.isfile(os.path.join("web_src", "manifest.json")):
        from scripts.build_web_from_src import build_template_from_web_src
        html_tpl = build_template_from_web_src()
    elif os.path.exists(TEMPLATE_FILE):
        with open(TEMPLATE_FILE, "r", encoding="utf-8") as tf:
            html_tpl = tf.read()
    else:
        print(f"⚠️ 未找到 web_src/manifest.json 或 {TEMPLATE_FILE}，已更新 {DATA_OUT} 与 {CHARTS_OUT}", flush=True)
        return
    data_str = (
        json.dumps(state_obj, ensure_ascii=False, separators=(",", ":"))
        .replace("</", r"<\/")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )
    page = (
        html_tpl
        .replace("__REPO_FULL_NAME__", GITHUB_REPO, 1)
        .replace("__INITIAL_DATA_JSON__", data_str, 1)
    )
    page = _inject_saved_custom_app_icon_html(page)
    with open(HTML_OUT, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"✅ 已静默生成 V28.3 全栈单一真源(SSOT)自动联动驾驶舱 {HTML_OUT}、{DATA_OUT} 与 {CHARTS_OUT}", flush=True)



def _inject_saved_custom_app_icon_html(page_html: str) -> str:
    """V45.7 云端每15分钟重算时自动保留并内联用户自定义相册APP图标，实现跨设备首屏0闪烁且永不冲刷"""
    icon_obj = None
    for cand in ("app_custom_icon.json", "docs/custom_app_icon.json"):
        if os.path.isfile(cand):
            try:
                with open(cand, "r", encoding="utf-8") as f:
                    tmp = json.load(f)
                if isinstance(tmp, dict) and (tmp.get("fav_64") or isinstance(tmp.get("pngs"), dict)):
                    icon_obj = tmp
                    break
            except Exception:
                pass
    if not icon_obj:
        return page_html
    pngs = icon_obj.get("pngs") if isinstance(icon_obj.get("pngs"), dict) else {}
    fav64 = str(icon_obj.get("fav_64") or pngs.get("ic_hdpi") or "").strip()
    pwa180 = str(icon_obj.get("pwa_180") or pngs.get("ic_xxxhdpi") or "").strip()
    ic192 = str(icon_obj.get("ic_192") or pngs.get("ic_xxxhdpi") or pwa180).strip()
    rd192 = str(icon_obj.get("rd_192") or pngs.get("rd_xxxhdpi") or ic192).strip()
    bg_hex = str(icon_obj.get("bg_hex") or "#131A29").strip()
    if not re.match(r"^#[0-9A-Fa-f]{6}$", bg_hex):
        bg_hex = "#131A29"
    app_nm = str(icon_obj.get("app_name") or "双核驾驶舱").strip()[:14] or "双核驾驶舱"

    web_sync_path = "docs/custom_app_icon.json"
    try:
        os.makedirs("docs", exist_ok=True)
        if not os.path.isfile(web_sync_path):
            lite_payload = {
                "schema": "DWL_CUSTOM_ICON_V457_WEB",
                "updated_at": str(icon_obj.get("updated_at") or ""),
                "app_name": app_nm,
                "bg_hex": bg_hex,
                "fav_64": fav64,
                "pwa_180": pwa180,
                "ic_192": ic192,
                "rd_192": rd192,
            }
            with open(web_sync_path, "w", encoding="utf-8") as wf:
                json.dump(lite_payload, wf, ensure_ascii=False, separators=(",", ":"))
    except Exception:
        pass

    if fav64:
        page_html = re.sub(
            r'(<link id="v457FaviconLink"[^>]*href=")data:image/png;base64,[^"]+(")',
            lambda m: m.group(1) + "data:image/png;base64," + fav64 + m.group(2),
            page_html,
            count=1,
        )
        page_html = re.sub(
            r'(<img id="v457TopBrandImg"[^>]*src=")data:image/png;base64,[^"]+(")',
            lambda m: m.group(1) + "data:image/png;base64," + fav64 + m.group(2),
            page_html,
            count=1,
        )
    if pwa180:
        page_html = re.sub(
            r'(<link id="v457AppleTouchLink"[^>]*href=")data:image/png;base64,[^"]+(")',
            lambda m: m.group(1) + "data:image/png;base64," + pwa180 + m.group(2),
            page_html,
            count=1,
        )
    inline_meta = json.dumps(
        {
            "custom": True,
            "updated_at": str(icon_obj.get("updated_at") or ""),
            "app_name": app_nm,
            "bg_hex": bg_hex,
        },
        ensure_ascii=False,
        separators=(",", ":"),
    ).replace("</", r"<\/")
    page_html = page_html.replace("/*__V457_SERVER_CUSTOM_ICON__*/null", inline_meta, 1)
    if fav64:
        page_html = page_html.replace('/*__V457_DEFAULT_FAV_64__*/""', json.dumps(fav64, ensure_ascii=False), 1)
    if pwa180:
        page_html = page_html.replace('/*__V457_DEFAULT_PWA_180__*/""', json.dumps(pwa180, ensure_ascii=False), 1)
    if pngs:
        _gold_keys = (
            "fg_xxxhdpi", "fg_xxhdpi", "fg_xhdpi", "fg_hdpi", "fg_mdpi",
            "ic_xxxhdpi", "ic_xxhdpi", "ic_xhdpi", "ic_hdpi", "ic_mdpi",
            "rd_xxxhdpi", "rd_xxhdpi", "rd_xhdpi", "rd_hdpi", "rd_mdpi",
        )
        _gold_payload = {k: str(pngs.get(k) or "") for k in _gold_keys if pngs.get(k)}
        if _gold_payload:
            page_html = page_html.replace(
                "/*__V457_DEFAULT_GOLD_PNGS__*/{}",
                json.dumps(_gold_payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
                1,
            )
    return page_html


def main():
    _t0_all = time.time()
    now_bj = v98.get_bj_now()
    today_str = now_bj.strftime("%Y-%m-%d")
    now_str = now_bj.strftime("%m-%d %H:%M")
    now_full_ts = now_bj.strftime("%Y-%m-%d %H:%M:%S")
    from_open = v98.calc_from_open(now_bj)
    purge_deprecated_repo_files()
    diag_req_codes = pop_diag_req_codes()

    _idx_qts = v98.fetch_qt_batch(["sh000001", "sh000852"])
    sh_quote = _idx_qts.get("sh000001")
    z1k_quote = _idx_qts.get("sh000852")
    sh_open_pct = round(((float(sh_quote["open"]) - float(sh_quote["prev_close"])) / float(sh_quote["prev_close"]) * 100.0), 2) if (sh_quote and float(sh_quote.get("prev_close") or 0) > 0 and float(sh_quote.get("open") or 0) > 0) else None
    z1k_open_pct = round(((float(z1k_quote["open"]) - float(z1k_quote["prev_close"])) / float(z1k_quote["prev_close"]) * 100.0), 2) if (z1k_quote and float(z1k_quote.get("prev_close") or 0) > 0 and float(z1k_quote.get("open") or 0) > 0) else None
    idx_map, idx_info = v98.build_index_map(sh_quote)
    if not idx_info:
        print("获取上证指数失败，退出。", flush=True)
        return
    trade_date = idx_info["date"]
    if EVENT_NAME == "schedule" and trade_date != today_str:
        print(f"今日({today_str})非交易日（最近交易日 {trade_date}），跳过定时执行。", flush=True)
        return

    is_live_intraday = (trade_date == today_str) and (0 <= from_open < 240)
    time_phase = v98.get_time_phase(is_live_intraday, from_open)
    market_clock = calc_dual_cutoff_clock_v476_py(trade_date, now_bj=now_bj, idx_map=idx_map)
    session_state = str(market_clock.get("session_state") or "REST_PREP")
    active_exec_date = str(market_clock.get("active_exec_date") or calc_next_trade_date_py(trade_date, idx_map))
    next_exec_date = str(market_clock.get("next_exec_date") or calc_next_trade_date_py(active_exec_date, idx_map))
    prev_exec_date = calc_prev_trade_date_py(active_exec_date, idx_map)
    vol_ratio = v98.expected_vol_ratio(from_open) if is_live_intraday else 1.0

    prev_lw, scan_ts, market_breadth, prev_lw_hub, prev_ind_map, prev_br_hist, prev_prof_map, prev_snap_map = load_prev_state(trade_date, allow_prev_day_lw=(not is_live_intraday))
    prev_rows_map, prev_charts_map = load_prev_rows_and_charts()
    single_codes = [c for c in re.findall(r"(?:60|00)\d{4}", SINGLE_CODE_RAW)]
    fast_target_set = set(single_codes) | set(diag_req_codes)
    if fast_target_set:
        print(f"⚡ 启用单票定向极速增量模式：定向精算 {sorted(fast_target_set)}，其余老票毫秒级复用缓存！", flush=True)
    lw_hist = lw_eng.load_lw_history(LW_HISTORY_FILE)
    lw_hist_dirty = False

    sh_macro = calc_sh_macro_lines(idx_map, idx_info["close"], market_breadth=market_breadth, now_bj=now_bj)
    sh_ma20, sh_bull20 = sh_macro["sh_ma20"], sh_macro["sh_bull20"]
    env_txt = "弱势防炸" if (not sh_bull20) else ("冰点" if idx_info["freeze"] else ("分化" if idx_info["diverge"] else "暖盘"))

    use_flags = (False, False, False, True, False)

    pool = load_pool()
    holdings_vault = load_holdings_vault()
    vault_dirty = False
    # V48.1 控盘台表格持仓双向并入：读取 user_control_panel.json 中的真实实盘持仓并无损合并入 holdings_vault
    if os.path.exists("user_control_panel.json"):
        try:
            with open("user_control_panel.json", "r", encoding="utf-8") as _cpf:
                _cp_obj = json.load(_cpf)
            for _ph in ((_cp_obj or {}).get("holdings") or []):
                if not isinstance(_ph, dict):
                    continue
                _pc = str(_ph.get("code") or "").strip()
                _ppx = v98.to_float(_ph.get("buy_price"), 0.0)
                if _is_mainboard_safe(_pc) and _ppx > 0.0 and _pc not in holdings_vault:
                    _pdt = str(_ph.get("buy_date") or trade_date).strip()[:10]
                    _pline = str(_ph.get("strategy_line") or "")
                    _psid = "sys2_v193" if ("P1" in _pline or "首板" in _pline) else "sys1_quad"
                    holdings_vault[_pc] = {
                        "code": _pc,
                        "name": str(_ph.get("name") or _pc).strip(),
                        "hold_cost": round(_ppx, 3),
                        "hold_peak": round(_ppx, 3),
                        "hold_dd_pct": 3.5,
                        "hold_half_sell_px": None,
                        "hold_date": _pdt or trade_date,
                        "strategy_id": _psid,
                        "exit_profile": None,
                        "from_control_sheet": True,
                    }
                    vault_dirty = True
        except Exception as _cp_err:
            print(f"ℹ️ 读取 user_control_panel.json 持仓跳过: {_cp_err}", flush=True)
    _sold_latest_date = {}
    if os.path.exists(LEDGER_FILE):
        try:
            with open(LEDGER_FILE, "r", encoding="utf-8") as _slf:
                _sld = json.load(_slf)
            if isinstance(_sld, list):
                for _tr in _sld:
                    _sc = str((_tr or {}).get("code") or "").strip()
                    _sd = str((_tr or {}).get("sell_date") or "").strip()[:10]
                    if _sc and _sd and _sd > _sold_latest_date.get(_sc, ""):
                        _sold_latest_date[_sc] = _sd
        except Exception:
            pass
    pool_by_c = {str(x.get("code") or "").strip(): x for x in pool if isinstance(x, dict) and x.get("code")}
    _has_holdings_file = os.path.exists(HOLDINGS_FILE)
    _cleaned_sold_pool = False
    for _c, _x in list(pool_by_c.items()):
        _hc = v98.to_float(_x.get("hold_cost"), 0.0)
        if _hc > 0 and _c not in holdings_vault:
            _hd = str(_x.get("hold_date") or "").strip()[:10]
            _sd = _sold_latest_date.get(_c, "")
            # V50.4 真源收口：若 holdings.json 已存在，以 holdings.json 为唯一在持真源，直接清掉 stock_pool.json 残留 hold_cost 防僵尸持仓复活！
            if _has_holdings_file or (_sd and ((not _hd) or _sd >= _hd)):
                for _hk in ("hold_cost", "hold_peak", "hold_dd_pct", "hold_half_sell_px", "hold_date", "hold_strategy_id", "exit_profile"):
                    _x.pop(_hk, None)
                _cleaned_sold_pool = True
                continue
            holdings_vault[_c] = {
                "code": _c, "name": str(_x.get("name") or _c),
                "hold_cost": round(_hc, 3),
                "hold_peak": round(v98.to_float(_x.get("hold_peak"), _hc), 3),
                "hold_dd_pct": round(v98.to_float(_x.get("hold_dd_pct"), 3.5), 1),
                "hold_half_sell_px": (round(v98.to_float(_x.get("hold_half_sell_px"), 0.0), 3) or None),
                "hold_date": str(_x.get("hold_date") or trade_date),
                "strategy_id": str(_x.get("hold_strategy_id") or "sys1_quad"),
                "exit_profile": _x.get("exit_profile"),
            }
            vault_dirty = True

    pool_recovered = False
    for _c, _hv in holdings_vault.items():
        _hc = v98.to_float(_hv.get("hold_cost"), 0.0)
        if _hc <= 0:
            continue
        if _c in pool_by_c:
            _it = pool_by_c[_c]
            if v98.to_float(_it.get("hold_cost"), 0.0) <= 0:
                _it["hold_cost"] = round(_hc, 3)
                _it["hold_peak"] = round(v98.to_float(_hv.get("hold_peak"), _hc), 3)
                _it["hold_dd_pct"] = round(v98.to_float(_hv.get("hold_dd_pct"), 3.5), 1)
                if v98.to_float(_hv.get("hold_half_sell_px"), 0.0) > 0:
                    _it["hold_half_sell_px"] = round(v98.to_float(_hv.get("hold_half_sell_px"), 0.0), 3)
                _it["hold_date"] = str(_hv.get("hold_date") or trade_date)
                if _hv.get("strategy_id"):
                    _it["hold_strategy_id"] = _hv["strategy_id"]
                if _hv.get("exit_profile"):
                    _it["exit_profile"] = _hv["exit_profile"]
                pool_recovered = True
        else:
            _new_it = {
                "code": _c, "name": str(_hv.get("name") or _c), "group": "手动自选", "source": "manual",
                "added_date": str(_hv.get("hold_date") or trade_date),
                "hold_cost": round(_hc, 3), "hold_peak": round(v98.to_float(_hv.get("hold_peak"), _hc), 3),
                "hold_dd_pct": round(v98.to_float(_hv.get("hold_dd_pct"), 3.5), 1),
                "hold_half_sell_px": (round(v98.to_float(_hv.get("hold_half_sell_px"), 0.0), 3) or None),
                "hold_date": str(_hv.get("hold_date") or trade_date),
                "hold_strategy_id": str(_hv.get("strategy_id") or "sys1_quad"),
                "exit_profile": _hv.get("exit_profile"),
            }
            pool.insert(0, _new_it)
            pool_by_c[_c] = _new_it
            pool_recovered = True
    if pool_recovered or _cleaned_sold_pool:
        save_pool(pool)
    if vault_dirty:
        save_holdings_vault(holdings_vault)

    precomputed = {}
    precomputed_df = {}
    precomputed_s2 = {}
    _ia_cfg_w = (v98.STRATEGY_RULES.get("intraday_auto_screen") or {})
    _auto_sched_screen = bool(
        _ia_cfg_w.get("enabled", True)
        and EVENT_NAME == "schedule"
        and (not fast_target_set)
        and (not (is_live_intraday and from_open < 5))
    )
    do_screen = ((RUN_MODE == "screen_and_watch") or _auto_sched_screen) and (session_state != "VIRTUAL_AUCTION")
    # V36.0 清旧建新：自动清理超过1个交易日的历史过期自动选股（严格保留全部实盘持仓、手动自选、一键智选与昨日T+1有效保护股）
    _v36_clean_pool = []
    _v36_purged_cnt = 0
    for _px in pool:
        _is_keep = (
            (v98.to_float(_px.get("hold_cost"), 0.0) > 0)
            or (_px.get("source") in ("manual", "smart"))
            or (_px.get("group") == "一键智选")
            or bool(resolve_item_exec_date_py(_px, idx_map) >= active_exec_date) or bool(prev_exec_date and resolve_item_exec_date_py(_px, idx_map) == prev_exec_date)
            or (count_trade_days_between(str(_px.get("fl_signal_date") or _px.get("signal_date") or _px.get("sys2_signal_date") or _px.get("added_date") or ""), trade_date, idx_map) <= 1)
        )
        if _is_keep:
            _v36_clean_pool.append(_px)
        else:
            _v36_purged_cnt += 1
    if _v36_purged_cnt > 0:
        pool = _v36_clean_pool
        pool_by_c = {str(x.get("code") or "").strip(): x for x in pool if isinstance(x, dict) and x.get("code")}
        save_pool(pool)
        print(f"🧹 V36.0 清旧建新：已自动清除 {_v36_purged_cnt} 只过期旧自动选股，保留 {len(pool)} 只有效持仓/自选/活跃策略股！", flush=True)
    # 非选股模式下跳过全市场5000股行业大表拉取（池内缺失行业由下方精准批量补齐），盘中保鲜省时提速
    stock_to_hy = v98.fetch_em_industry_maps() if do_screen else {}
    recent_trade_dates = sorted(idx_map.keys())[-15:]

    if do_screen:
        s1_picked, s2_picked_pairs, stat = run_dual_system_screener(
            idx_map, stock_to_hy, is_live_intraday, from_open, use_flags=use_flags, sh_macro=sh_macro, lw_hist=lw_hist
        )
        if stat.get("market_breadth"):
            market_breadth = stat["market_breadth"]
        if stat.get("scan_ts"):
            scan_ts = stat["scan_ts"]
        if (not stat.get("auction_skip")) and (not stat.get("abort_merge")):
            for s in s1_picked:
                c = s["code"]
                precomputed[c] = s
                if "_df_ref" in s:
                    precomputed_df[c] = s.pop("_df_ref")
            for res_s2, hits_s2 in s2_picked_pairs:
                c = res_s2["code"]
                precomputed.setdefault(c, res_s2)
                if "_df_ref" in res_s2:
                    precomputed_df[c] = res_s2.pop("_df_ref")
                precomputed_s2[c] = [{k: v for k, v in h.items() if not str(k).startswith("_")} for h in hits_s2]
            pool = merge_dual_screener_into_pool(pool, s1_picked, s2_picked_pairs, trade_date, idx_map, clear_old_auto=CLEAR_OLD_AUTO, market_clock=market_clock)
    elif not diag_req_codes:
        if is_breadth_cache_fresh(market_breadth, trade_date, now_bj, is_live_intraday, bool(fast_target_set), is_scheduled=(EVENT_NAME == "schedule")):
            print(f"⚡ 复用缓存市场广度：{market_breadth.get('label')}(涨{market_breadth.get('up_ratio')}%)，跳过3000股全盘扫描！", flush=True)
        else:
            try:
                live_mb = v98.fetch_fast_market_breadth()
                if isinstance(live_mb, dict) and live_mb.get("total", 0) >= 300:
                    if isinstance(market_breadth, dict):
                        if not live_mb.get("sector_zt_map") and isinstance(market_breadth.get("sector_zt_map"), dict):
                            live_mb["sector_zt_map"] = market_breadth["sector_zt_map"]
                        if not live_mb.get("zt_codes") and isinstance(market_breadth.get("zt_codes"), list):
                            live_mb["zt_codes"] = market_breadth["zt_codes"]
                    if not live_mb.get("sector_zt_map") and isinstance(live_mb.get("zt_codes"), list) and live_mb.get("zt_codes"):
                        try:
                            _al_p2 = os.path.join(BASE_DIR, "docs", "daily_anchor_lite.json")
                            if os.path.isfile(_al_p2):
                                with open(_al_p2, "r", encoding="utf-8") as _alf2:
                                    _anc2 = (json.load(_alf2) or {}).get("map") or {}
                                _szt2 = {}
                                for _zc2 in live_mb["zt_codes"]:
                                    _arr2 = _anc2.get(str(_zc2 or "").strip().zfill(6))
                                    _ind2 = str(_arr2[9]).strip() if (isinstance(_arr2, (list, tuple)) and len(_arr2) > 9 and _arr2[9]) else ""
                                    if _ind2 and _ind2 not in ("未知", "A股", "其他"):
                                        _szt2[_ind2] = int(_szt2.get(_ind2, 0)) + 1
                                if _szt2:
                                    live_mb["sector_zt_map"] = _szt2
                        except Exception:
                            pass
                    market_breadth = live_mb
                    print(f"极速广度同步：{live_mb['label']}(涨{live_mb['up_ratio']}%)", flush=True)
            except Exception as _mb_err:
                print(f"极速广度同步跳过：{_mb_err}", flush=True)

    # 维护 5 日广度历史并刷新两套独立大盘总闸
    br_hist = [x for x in (prev_br_hist or []) if isinstance(x, dict) and x.get("date") and x.get("up_ratio") is not None]
    if isinstance(market_breadth, dict) and market_breadth.get("up_ratio") is not None:
        _prev_zt_codes = []
        for _bh in reversed(br_hist):
            if _bh.get("date") and _bh.get("date") < trade_date and isinstance(_bh.get("zt_codes"), list) and _bh.get("zt_codes"):
                _prev_zt_codes = [str(x).strip() for x in _bh["zt_codes"] if str(x).strip()]
                break
        if _prev_zt_codes and market_breadth.get("zt_prev_prem") is None:
            try:
                _z_syms = [v98.code_to_symbol(c) for c in _prev_zt_codes[:50]]
                _z_qts = v98.fetch_qt_batch(_z_syms)
                _prems = []
                for _zq in (_z_qts or {}).values():
                    _zpc, _zcl = float(_zq.get("prev_close") or 0.0), float(_zq.get("close") or 0.0)
                    if _zpc > 0 and _zcl > 0:
                        _prems.append((_zcl - _zpc) / _zpc * 100.0)
                if len(_prems) >= 3:
                    market_breadth["zt_prev_prem"] = round(sum(_prems) / len(_prems), 2)
            except Exception:
                pass
        up_now = float(market_breadth["up_ratio"])
        br_hist = [x for x in br_hist if x["date"] != trade_date]
        br_hist.append({"date": trade_date, "up_ratio": up_now, "dt_cnt": int(market_breadth.get("dt_cnt") or 0), "zt_cnt": int(market_breadth.get("zt_cnt") or len(market_breadth.get("zt_codes") or [])), "is_ice_point": bool(market_breadth.get("is_freeze", False)), "zt_codes": market_breadth.get("zt_codes") or []})
        br_hist = sorted(br_hist, key=lambda x: x["date"])[-5:]
        recent3 = [float(x["up_ratio"]) for x in br_hist[-3:]]
        ma3_val = round(sum(recent3) / len(recent3), 1) if recent3 else up_now
        market_breadth["ma3_up_ratio"] = ma3_val
        market_breadth["ma3_ok"] = bool(ma3_val >= 45.0)
        if sh_bull20:
            env_txt = "冰点" if market_breadth.get("is_freeze") else ("分化" if market_breadth.get("is_diverge") else "暖盘")

    g3_gate = v98.check_g3_macro_gate(idx_info=idx_info, market_breadth=market_breadth, now_bj=now_bj)
    e3_emotion_gate = eval_e3_emotion_gate_py(trade_date, market_breadth, br_hist)
    if isinstance(g3_gate, dict):
        g3_gate["e3_emotion_gate"] = e3_emotion_gate
        if not e3_emotion_gate.get("allow_buy", True):
            _e3_why = str(e3_emotion_gate.get("label") or "🔴E3情绪总闸停买")
            g3_gate["gate_level"] = "RED"
            g3_gate["s1_gate_level"] = "RED"
            g3_gate["allow_open"] = False
            for _rk in ("hard_reasons", "lock_reasons"):
                _rl = list(g3_gate.get(_rk) or [])
                if _e3_why not in _rl:
                    _rl.insert(0, _e3_why)
                g3_gate[_rk] = _rl
            env_txt = _e3_why
        elif e3_emotion_gate.get("regime") == "ICE_BREAK":
            env_txt = "🔥冰点破局(6/6全红窗)"
    if isinstance(g3_gate, dict) and isinstance(g3_gate.get("lock_reasons"), list):
        g3_gate["lock_reasons"] = [str(x).replace("MA3 ", "3日均").replace("MA3", "3日均") for x in g3_gate["lock_reasons"]]
    sh_macro = calc_sh_macro_lines(idx_map, idx_info["close"], market_breadth=market_breadth, now_bj=now_bj)

    last_ocr_codes = []

    plugins_manifest = {
        "sys1": v98.get_sys1_plugin_manifest(),
        "sys2": _s2_get_manifest(),
    }

    if not pool:
        _keep_rows = [r for r in (prev_rows_map.values() if isinstance(prev_rows_map, dict) else []) if isinstance(r, dict) and (v98.to_float(r.get("hold_cost"), 0.0) > 0 or bool(r.get("user_added")) or str(((r.get("four_lines") or {}).get("primary") or "")) in ("P2_GAP_K3", "P4_QUAD_K3"))]
        _keep_charts = prev_charts_map if isinstance(prev_charts_map, dict) and _keep_rows else {}
        render_outputs({
            "version": str(v98.STRATEGY_RULES.get("version") or "V42.3_PURE_3SWORDS_D1_SSOT"), "strategy_rules": v98.STRATEGY_RULES, "update_time": now_str, "trade_date": trade_date,
            "recent_consec_losses": 0, "e3_emotion_gate": e3_emotion_gate, "live_entry_mode": "PURE_0925_AUCTION_E3_V476",
            "tech_date": trade_date, "tech_ts": now_full_ts, "scan_ts": scan_ts,
            "lw_date": trade_date, "lw_hub": prev_lw_hub, "time_phase": time_phase,
            "vol_ratio": round(float(vol_ratio), 4), "sh_close": f"{idx_info['close']:.2f}",
            "sh_pct": f"{idx_info['pct']:+.2f}", "sh_ma20": sh_ma20, "sh_bull20": sh_bull20, "sh_ret20": sh_macro.get("sh_ret20", 0.0), "sh_ret60": sh_macro.get("sh_ret60", 0.0),
            "g3_gate": g3_gate, "sys2_gate": sh_macro, "plugins": plugins_manifest,
            "v19_modes": v98.SYS1_PLUGIN_CONFIG["risk_modes"], "default_risk_mode": V19_RISK_MODE,
            "env": env_txt, "market_breadth": market_breadth, "breadth_history": br_hist,
            "recent_trade_dates": recent_trade_dates, "data_src": idx_info["src"],
            "trade_ledger": [], "holdings_journal": [], "hy_cover": f"{len(_keep_rows)}/{len(_keep_rows)}", "lw_status": "保鲜沿用" if _keep_rows else "空池", "sys1_count": len(_keep_rows), "sys2_count": 0, "both_count": 0, "rows": _keep_rows,
        }, _keep_charts)
        try:
            import forward_tracker as _ft_empty
            if hasattr(_ft_empty, "run_forward_update"):
                _ft_empty.run_forward_update(state_obj={"trade_date": trade_date, "rows": _keep_rows}, qt_map={})
        except Exception as _fte:
            print(f"ℹ️ 空池前向账本刷新跳过: {_fte}", flush=True)
        return

    miss_ind_codes = [
        str(x.get("code") or "").strip()
        for x in pool
        if ((not fast_target_set) or str(x.get("code") or "").strip() in fast_target_set)
        and (not is_valid_industry_py(prev_ind_map.get(str(x.get("code") or "").strip(), "") or str(x.get("real_industry") or "")))
    ]
    if miss_ind_codes:
        fetched_inds = fetch_em_industry_batch(miss_ind_codes)
        if fetched_inds:
            prev_ind_map.update(fetched_inds)
            _ind_saved = False
            for x in pool:
                c_i = str(x.get("code") or "").strip()
                if c_i in fetched_inds:
                    x["real_industry"] = fetched_inds[c_i]
                    _ind_saved = True
            if _ind_saved:
                save_pool(pool)
    if (not fast_target_set) and (not v98.is_em_disabled()) and not (isinstance(prev_lw_hub, dict) and prev_lw_hub.get("top") and prev_lw_hub.get("bot")):
        em_top8, em_bot5 = fetch_em_sector_flow_top_bot()
        if em_top8 or em_bot5:
            prev_lw_hub = dict(prev_lw_hub) if isinstance(prev_lw_hub, dict) else {"d": trade_date, "ts": now_full_ts}
            prev_lw_hub.setdefault("top", em_top8)
            prev_lw_hub.setdefault("bot", em_bot5)
            prev_lw_hub["d"] = trade_date
            prev_lw_hub["ts"] = prev_lw_hub.get("ts") or now_full_ts

    symbols = [v98.code_to_symbol(item["code"]) for item in pool]
    qt_map = v98.fetch_qt_batch(symbols, allow_pre_open=True)
    _miss_pool_syms = [s for s in symbols if s not in qt_map]
    if _miss_pool_syms:
        time.sleep(0.25)
        qt_map.update(v98.fetch_qt_batch(_miss_pool_syms, allow_pre_open=True))

    # V19.5 智能增量分流：老票历史K线与图已最新时零重拉，只精算变动/新加/定向股票！
    native_dark_flow_map = lw_eng.fetch_native_calibrated_dark_flow_batch([item['code'] for item in pool], qt_map=qt_map)
    if native_dark_flow_map:
        print(f'⚡ [四源校准暗盘] 已免Token实时校准 {len(native_dark_flow_map)}/{len(pool)} 只主板股明暗盘资金', flush=True)
    reusable_codes = set()
    need_calc = []
    for item in pool:
        code = str(item["code"]).strip()
        if (code in precomputed) and (code in precomputed_df):
            continue
        p_row = prev_rows_map.get(code)
        p_ch = prev_charts_map.get(code)
        is_tgt = (code in fast_target_set)
        is_vital = (
            is_tgt
            or (v98.to_float(item.get("hold_cost"), 0.0) > 0)
            or (item.get("source") in ("manual", "smart"))
            or (item.get("group") == "一键智选")
            or (str(item.get("added_date") or "") >= str(trade_date))
            or (count_trade_days_between(str(item.get("fl_signal_date") or item.get("signal_date") or item.get("sys2_signal_date") or ""), trade_date, idx_map) == 1)
        )
        if (not do_screen) and (not is_vital) and isinstance(p_row, dict) and isinstance(p_ch, dict) and str(p_row.get("schema_ver") or "") in COMPAT_SCHEMA_VERS and (not p_row.get("need_calc")) and str(p_row.get("tech_date") or "") >= str(trade_date):
            reusable_codes.add(code)
            continue
        if fast_target_set and (not is_tgt) and isinstance(p_row, dict) and isinstance(p_ch, dict) and str(p_row.get("schema_ver") or "") in COMPAT_SCHEMA_VERS and (not p_row.get("need_calc")) and str(p_row.get("tech_date") or "") >= str(trade_date):
            reusable_codes.add(code)
            continue
        if (not do_screen) and can_reuse_cached_row(p_row, p_ch, trade_date, is_live_intraday, is_tgt, now_bj=now_bj):
            reusable_codes.add(code)
            continue
        sym_c = v98.code_to_symbol(code)
        q = qt_map.get(sym_c)
        if not q:
            p_nm = str((p_row or {}).get("name") or item.get("name") or code).strip()
            p_px = v98.to_float((p_row or {}).get("price") or item.get("signal_close") or item.get("hold_cost"), 0.0)
            p_mv = v98.to_float((p_row or {}).get("mv"), 50.0)
            q = {
                "symbol": sym_c, "code": code, "name": p_nm, "date": "",
                "open": p_px, "high": p_px, "low": p_px, "close": p_px, "prev_close": p_px,
                "vol": 0.0, "amount": 0.0, "turnover": 0.0, "float_mv": p_mv,
                "capital": max((p_mv * 1e8 / max(p_px, 1.0) / 100.0) if p_mv > 0 else 1.0, 1.0),
                "zt_price": 0.0, "dt_price": 0.0, "pe_ttm": 0.0, "pb": 0.0,
                "is_loss": bool((p_row or {}).get("is_loss", False)), "is_low_val": False,
                "is_pre_open": True,
            }
            qt_map[sym_c] = q
        need_calc.append((q, item))

    if reusable_codes:
        print(f"⚡ 增量缓存命中：复用 {len(reusable_codes)} 只老票的历史280日K线与图（仅刷最新实时价），本次精算 {len(need_calc)} 只！", flush=True)
    if need_calc:
        print(f"双插件并发精算 {len(need_calc)} 只股票独立5图与筹码深度体检...", flush=True)
        pick_kw_flags = (True, True, False, False)

        def _calc_pool_one(pair):
            q, item = pair
            code = str(q["code"]).strip()
            df, _, has_real_amt = v98.fetch_daily_kline(q["symbol"], days=280, qfq=True)
            if df.empty or len(df) < 60:
                return code, None, None
            df = _append_live_quote_to_df(df, q)
            res, s_obj = v98.analyze_stock_v98(
                q, idx_map, stock_to_hy, is_live_intraday, from_open,
                True, pick_kw_flags, market_breadth, (True, bool(use_flags[2]), False, False), return_series=True,
                df_override=df, has_real_amount_override=has_real_amt,
            )
            if not res:
                return code, None, df
            sig_pool = str(item.get("signal_pool") or "")
            sig_date = str(item.get("signal_date") or "")
            if sig_pool in V19_TIER1_POOLS and count_trade_days_between(sig_date, trade_date, idx_map) == 1:
                res = apply_t1_dip_watch_protection(res, item)
            res["hit_summary"] = extract_hit_summary_py(s_obj, res)
            return code, res, df

        with ThreadPoolExecutor(max_workers=24) as ex:
            futs = [ex.submit(_calc_pool_one, pair) for pair in need_calc]
            for fut in as_completed(futs):
                try:
                    c_out, r_out, df_out = fut.result()
                except Exception as _cp_err:
                    print(f"⚠️ 池内单股精算防弹跳过: {_cp_err}", flush=True)
                    continue
                if r_out:
                    precomputed[c_out] = r_out
                if df_out is not None:
                    precomputed_df[c_out] = df_out

    # 统计当日同行业四核信号共振数（用于 🤝 同业共振徽章）
    ind_sys1_cnt = {}
    for item in pool:
        c_i = str(item["code"]).strip()
        r_i = precomputed.get(c_i)
        ind_i = prev_ind_map.get(c_i, "") or str(item.get("real_industry") or "").strip()
        if r_i and normalize_pool_type(r_i) in v98.V19_CORE_POOLS and is_valid_industry_py(ind_i):
            ind_sys1_cnt[ind_i] = ind_sys1_cnt.get(ind_i, 0) + 1

    bot_sec_list = (prev_lw_hub.get("bot") if isinstance(prev_lw_hub, dict) else []) or []

    bs_loader = getattr(lw_eng, "load_black_swan_map", None)
    bs_map = bs_loader(pool) if callable(bs_loader) else {}
    if bs_map:
        print(f"🦢 黑天鹅硬预警雷达命中 {len(bs_map)} 只股票：{list(bs_map.keys())}", flush=True)

    rows = []
    charts_map = {}
    lw_kept = peer_ok_cnt = bs_cnt = 0
    lw_last_ts = ""
    sys1_cnt = sys2_cnt = both_cnt = 0
    pool_dirty = False
    data_src_label = idx_info["src"]

    for item in pool:
        code = str(item["code"]).strip()
        sym = v98.code_to_symbol(code)
        rt = qt_map.get(sym)
        res = precomputed.get(code)
        df_stock = precomputed_df.get(code)
        if not rt and not res:
            if code in prev_rows_map:
                rows.append(dict(prev_rows_map[code]))
                if isinstance(prev_charts_map.get(code), dict):
                    charts_map[code] = prev_charts_map[code]
            continue

        # 清理超过 T+1 的四核/首板活跃期标签（绝不删票！）
        if item.get("signal_pool") and count_trade_days_between(str(item.get("signal_date") or ""), trade_date, idx_map) >= 2:
            for k in ("signal_pool", "signal_date", "signal_close", "signal_score", "signal_stop", "signal_word", "signal_reason", "signal_rank_score", "signal_lw_mp", "signal_lw_ap", "signal_lw_ts", "signal_prime5", "signal_pct", "signal_win", "signal_turn"):
                item.pop(k, None)
            pool_dirty = True

        s2_saved_hits = item.get("sys2_hits") if isinstance(item.get("sys2_hits"), list) else []
        s2_sig_date = str(item.get("sys2_signal_date") or "").strip()
        s2_gap = count_trade_days_between(s2_sig_date, trade_date, idx_map) if s2_sig_date else 99
        s2_t1_watch = bool(s2_saved_hits and s2_gap == 1)
        if s2_saved_hits and s2_gap >= 2:
            item["sys2_last_hits"] = s2_saved_hits
            item.pop("sys2_hits", None)
            s2_saved_hits = []
            pool_dirty = True

        hold_cost = v98.to_float(item.get("hold_cost"), 0.0)
        hold_cost_val = round(hold_cost, 3) if hold_cost > 0 else None
        hold_dd_val = hold_peak_val = None
        _raw_half = v98.to_float(item.get("hold_half_sell_px"), 0.0)
        hold_half_val = round(_raw_half, 3) if _raw_half > 0 else None
        hold_date_val = str(item.get("hold_date") or "").strip() or None
        is_holding = hold_cost_val is not None
        if is_holding:
            raw_dd = v98.to_float(item.get("hold_dd_pct"), 3.5)
            hold_dd_val = round(min(max(raw_dd, 1.0), 15.0), 1)
            prev_peak = v98.to_float(item.get("hold_peak"), hold_cost_val)
            cur_px_h = (rt["close"] if rt else (res["close"] if res else hold_cost_val)) or hold_cost_val
            cur_hi_h = (rt["high"] if rt else cur_px_h) or cur_px_h
            bought_earlier = bool(hold_date_val and trade_date and hold_date_val < trade_date)
            hold_peak_val = round(max(hold_cost_val, prev_peak, cur_px_h, cur_hi_h if bought_earlier else cur_px_h), 3)
            if hold_peak_val > prev_peak + 1e-4 or item.get("hold_peak") is None:
                item["hold_peak"] = hold_peak_val
                item["hold_dd_pct"] = hold_dd_val
                if not hold_date_val:
                    item["hold_date"] = trade_date
                    hold_date_val = trade_date
                pool_dirty = True

        is_smart = (item.get("source") == "smart") or (item.get("group") == "一键智选")
        is_manual = (item.get("source") == "manual") or is_smart or is_holding
        row_source_val = "smart" if is_smart else ("manual" if is_manual else str(item.get("source") or "auto"))

        # V25.7 同步并沉淀老王全周期轨迹：非开盘时段/遇 0万/0万 空包一律自动回退历史最后一笔有效非零暗盘，严禁出现 0！
        _nf_rec = native_dark_flow_map.get(code) if isinstance(native_dark_flow_map, dict) else None
        if _nf_rec and str(_nf_rec.get('date') or trade_date)[:10] >= str(trade_date)[:10]:
            lw_mp, lw_ap, lw_ts = _nf_rec['mp_str'], _nf_rec['ap_str'], (now_full_ts or _nf_rec.get('ts') or trade_date)
        else:
            lw_mp, lw_ap, lw_ts = prev_lw.get(code, (None, None, ""))
        h_mp, h_ap, h_ts = _get_last_nonzero_lw_from_hist(lw_hist, code)
        if (h_mp is not None or h_ap is not None) and (
            (lw_mp is None and lw_ap is None)
            or _is_zero_lw_pair_py(lw_mp, lw_ap)
            or (str(h_ts or "") > str(lw_ts or ""))
        ):
            lw_mp, lw_ap, lw_ts = h_mp, h_ap, h_ts
        elif _is_zero_lw_pair_py(lw_mp, lw_ap):
            lw_mp, lw_ap, lw_ts = None, None, ""
        if lw_mp is not None or lw_ap is not None:
            lw_kept += 1
            if lw_ts and str(lw_ts) > lw_last_ts:
                lw_last_ts = str(lw_ts)
        mp_w, ap_w = lw_eng.parse_wan(lw_mp), lw_eng.parse_wan(lw_ap)
        cur_px_now = float((rt or {}).get("close") or (res or {}).get("close") or 0.0)
        raw_amt_wan = float((res or {}).get("raw_amt_wan") or (res or {}).get("amt_wan") or ((rt or {}).get("amount", 0.0) / 10000.0) or 0.0)
        vwap_now = float((res or {}).get("vwap") or cur_px_now or 0.0)
        if (mp_w is not None or ap_w is not None) and (not _is_zero_lw_pair_py(mp_w, ap_w)):
            lw_eng.record_lw_snapshot(
                lw_hist, code=code, trade_date=trade_date, ts_str=(lw_ts or now_full_ts),
                price=cur_px_now, avg_price=vwap_now, amt_wan=raw_amt_wan,
                mp_wan=mp_w, ap_wan=ap_w,
                high=float((rt or {}).get("high") or cur_px_now),
                low=float((rt or {}).get("low") or cur_px_now),
                is_limit_up=bool((res or {}).get("is_zt", False)),
            )
            lw_hist_dirty = True

        real_ind = prev_ind_map.get(code, "") or str(item.get("real_industry") or "").strip()
        hold_td_val = count_trade_days_between(hold_date_val, trade_date, idx_map) if (is_holding and hold_date_val) else 0
        hv_rec = holdings_vault.get(code) or {}
        hold_info = {
            "hold_cost": hold_cost_val, "hold_peak": hold_peak_val, "hold_dd_pct": hold_dd_val,
            "hold_half_sell_px": hold_half_val, "hold_date": hold_date_val, "hold_trade_days": hold_td_val,
            "strategy_id": str(hv_rec.get("strategy_id") or item.get("hold_strategy_id") or "sys1_quad"),
            "exit_profile": hv_rec.get("exit_profile") or item.get("exit_profile"),
        }

        if (not res) and (code in reusable_codes) and (code in prev_rows_map):
            p_row = prev_rows_map[code]
            p_ch = prev_charts_map.get(code)
            lw_stage_r = "holding" if is_holding else ("t1_buy" if bool(p_row.get("is_t1_dip_watch") or str(p_row.get("pool_cohort") or "") in ("YESTERDAY_T1", "T2_WASH_BACKUP") or ((p_row.get("four_lines") or {}).get("is_t2_raw"))) else "t0_new")
            lw_anchor_r = hold_date_val if is_holding else (str(p_row.get("signal_date") or item.get("signal_date") or "") if p_row.get("is_t1_dip_watch") else trade_date)
            is_swing_r = bool((is_holding and hold_info["strategy_id"] == "sys2_v193") or (is_manual and not is_holding and str(p_row.get("pool_type") or "DIAG") == "DIAG"))
            lw_3l_r = lw_eng.evaluate_laowang_three_layers(
                lw_hist, code=code, trade_date=trade_date,
                mp_wan=mp_w, ap_wan=ap_w, amt_wan=raw_amt_wan,
                stage=lw_stage_r, anchor_date=(lw_anchor_r or ""), is_swing=is_swing_r,
                vwap_hold=bool(p_row.get("vwap_hold", True)),
            )
            bs_info_r = bs_map.get(code)
            reused = refresh_reused_row_with_live(
                p_row, rt, item, hold_info, lw_mp, lw_ap, lw_ts, lw_3l_r, g3_gate, sh_macro, real_ind, bs_info=bs_info_r
            )
            if reused.get("black_swan"):
                bs_cnt += 1
            if isinstance(p_ch, dict):
                charts_map[code] = p_ch
            if reused.get("sys1_active"):
                sys1_cnt += 1
            if reused.get("sys2_active"):
                sys2_cnt += 1
            if reused.get("dual_resonance"):
                both_cnt += 1
            if reused.get("hy_ok"):
                peer_ok_cnt += 1
            rows.append(reused)
            continue

        if not res:
            if code in prev_rows_map:
                p_fb = dict(prev_rows_map[code])
                if rt and rt.get("name") and (not p_fb.get("name") or p_fb.get("name") == code):
                    p_fb["name"] = rt["name"]
                rows.append(p_fb)
                if isinstance(prev_charts_map.get(code), dict):
                    charts_map[code] = prev_charts_map[code]
            continue

        data_src_label = res.get("data_src", data_src_label)
        if res.get("hy_ok"):
            peer_ok_cnt += 1

        pt = normalize_pool_type(res)
        _today_ymd_r = v98.get_bj_now().strftime("%Y-%m-%d")
        _item_ex_r = resolve_item_exec_date_py(item, idx_map)
        is_t1_watch = bool(res.get("is_t1_dip_watch", False) or (_item_ex_r and _item_ex_r == _today_ymd_r))
        # 老王三层事件锚定透视（买前看2天，持仓看买入日起最多3天，波段/长期自选看5天）
        lw_stage = "holding" if is_holding else ("t1_buy" if bool(is_t1_watch or _is_prev_day_t1_item_py(item, trade_date, idx_map) or str(item.get("pool_cohort") or "") in ("YESTERDAY_T1", "T2_WASH_BACKUP") or ((res.get("four_lines") or {}).get("is_t2_raw"))) else "t0_new")
        lw_anchor = hold_date_val if is_holding else (str(res.get("signal_date") or item.get("signal_date") or "") if is_t1_watch else trade_date)
        is_swing_lw = bool((is_holding and hold_info["strategy_id"] == "sys2_v193") or (is_manual and not is_holding and pt == "DIAG"))
        lw_3layer = lw_eng.evaluate_laowang_three_layers(
            lw_hist, code=code, trade_date=trade_date,
            mp_wan=mp_w, ap_wan=ap_w, amt_wan=raw_amt_wan,
            stage=lw_stage, anchor_date=(lw_anchor or ""), is_swing=is_swing_lw,
            vwap_hold=bool(res.get("vwap_hold", True)),
            is_zt=bool(res.get("is_zt", False)),
        )

        # 板块弱势孤狼与同业共振判定
        is_lone_wolf = bool(is_valid_industry_py(real_ind) and any(_match_sector_name(real_ind, s.get("n", "")) for s in bot_sec_list) and ind_sys1_cnt.get(real_ind, 0) <= 1)
        sec_info = {"is_lone_wolf": is_lone_wolf, "peer_sig_cnt": ind_sys1_cnt.get(real_ind, 0)}

        # 先计算连续健康体检分并写入 res["focus_score"]，彻底杜绝自选股底座分=0/验老王仅35分 Bug！
        health_sc = calc_continuous_health_score_py(res)
        focus_sc = int(res.get("focus_score") or 0) if pt == "COIL_PREP" else (
            min(int(res.get("focus_score") or 0) or health_sc, 25) if res.get("has_fatal_risk")
            else max(int(res.get("focus_score") or 0), health_sc)
        )
        res["focus_score"] = focus_sc

        # 1) 插件一：🏆 四核波段独立自描述卡片（严格四级串行一票否决）
        sys1_card = v98.evaluate_sys1_plugin_card(
            res=res, g3_gate=g3_gate, lw_eval=lw_3layer,
            lw_mp_wan=mp_w, lw_ap_wan=ap_w,
            is_t1_watch=is_t1_watch,
            sig_close=v98.to_float(res.get("signal_close") or item.get("signal_close"), 0.0),
            sector_info=sec_info, risk_mode=V19_RISK_MODE,
            is_holding=is_holding and (hold_info["strategy_id"] != "sys2_v193"),
            hold_info=hold_info,
        )
        if is_t1_watch and isinstance(sys1_card, dict):
            for _tk in ("headline",):
                if isinstance(sys1_card.get(_tk), str):
                    sys1_card[_tk] = sys1_card[_tk].replace("明09:25", "今日09:25").replace("明日09:25", "今日09:25").replace("次日09:25", "今日09:25")
            _pd = sys1_card.get("plain_diag")
            if isinstance(_pd, dict):
                for _pk in ("status_line", "action_line"):
                    if isinstance(_pd.get(_pk), str):
                        _pd[_pk] = _pd[_pk].replace("明09:25", "今日09:25").replace("明日09:25", "今日09:25").replace("次日09:25", "今日09:25")
        # 自选体检股（非四核且无硬伤/无老王出逃）：语气改为温和“自选体检·暂未命中四核”，不误标刺眼红牌
        if (not is_holding) and pt == "DIAG" and sys1_card.get("status") == "REJECT":
            if (not res.get("has_fatal_risk")) and (not res.get("bad_red_tags")) and lw_3layer.get("tier") != "red":
                sys1_card["status"] = "WATCH_DIAG"
                sys1_card["tone"] = "wait"
                sys1_card["headline"] = "🔎 自选体检 · 暂未命中四核（可切首板视角看）"
                sys1_card["plain_diag"]["action_line"] = "当前走势暂未触发四核波段开仓信号（不占主战仓位），可点顶部「🔷 用首板与起爆看」做另一套独立5图体检。"

        # 2) 插件二：🔷 首板与起爆 V19.3 独立自描述卡片（一字不改核心参数，独立 5 图与标尺）
        recent_dark_3d = lw_eng.get_recent_daily_for_sys2(lw_hist, code, max_days=3)
        intraday_pts = lw_eng.get_intraday_points(lw_hist, code, trade_date)
        bs_info = bs_map.get(code)
        sys2_card = _s2_analyze_card(
            df_ohlcv=df_stock, q=rt or res,
            sh_bull20=sh_macro["sh_bull20"], sh_ma60_safe=sh_macro["sh_ma60_safe"],
            mkt_up_ok=sh_macro["mkt_up_ok"], nuke_safe=sh_macro["nuke_safe"],
            recent_dark_3d=recent_dark_3d, intraday_pts=intraday_pts, lw_eval=lw_3layer,
            is_t1_watch=s2_t1_watch, saved_hits=s2_saved_hits,
            sig_close=v98.to_float(item.get("sys2_signal_close"), 0.0),
            is_holding=is_holding and (hold_info["strategy_id"] == "sys2_v193"),
            hold_info=hold_info, f05_exit_mode=F05_EXIT_MODE,
            force_chart=True,  # 为池内所有股票（含自选/持仓）都产出独立首板起爆5图，切换视角零卡顿！
            black_swan_info=bs_info,
            sys2_gate=sh_macro,
        )

        # V27.5 485万根实测首板纯锁终审校准：挂 -2.5% 深水低吸(禁>+0.5%或<-3.5%) · 4日撑压闭环(胜52.4%·PF2.69·回撤-3.3%·6/6正)
        if isinstance(sys2_card, dict) and sys2_card.get("matched"):
            _s2_ref = v98.to_float(item.get("sys2_signal_close"), 0.0) if s2_t1_watch else cur_px_now
            _r_s2 = v98.get_pool_rule("S2")
            if _s2_ref > 0 and isinstance(sys2_card.get("ruler"), dict) and not (is_holding and hold_info["strategy_id"] == "sys2_v193"):
                _b2_flr = round(_s2_ref * v98._pct_to_ratio(_r_s2["buy_floor_pct"]), 2)
                _b2_lim = round(_s2_ref * v98._pct_to_ratio(_r_s2["limit_buy_pct"]), 2)
                _b2_ban = round(_s2_ref * v98._pct_to_ratio(_r_s2["chase_ban_pct"]), 2)
                _stp2 = round(_b2_lim * v98._pct_to_ratio(_r_s2["stop_pct"]), 2)
                _s2_sell_lo = round(_b2_lim * v98._pct_to_ratio(_r_s2["be_arm_pct"]), 2)
                _s2_sell_hi = round(_b2_lim * v98._pct_to_ratio(_r_s2["tp_cap_pct"]), 2)
                _s2_ru = sys2_card["ruler"]
                _s2_ru["stop_line"] = _stp2
                _s2_ru["buy_lo"] = _b2_flr
                _s2_ru["buy_hi"] = _b2_lim
                _s2_ru["target_buy_px"] = _b2_lim
                _s2_ru["sell_lo"] = _s2_sell_lo
                _s2_ru["sell_hi"] = _s2_sell_hi
                _s2_ru["items"] = [
                    {"key": "stop", "label": f"🔴 硬止损({_r_s2['stop_pct']:.1f}%)", "price": _stp2, "copy": f"{_stp2:.2f}", "tone": "bad"},
                    {"key": "dip_lo", "label": f"🟢 深水挂吸({_r_s2['limit_buy_pct']:.1f}%)", "price": _b2_lim, "copy": f"{_b2_lim:.2f}", "tone": "good"},
                    {"key": "dip_hi", "label": f"🚫 高开弃买({_r_s2['chase_ban_pct']:+.1f}%)", "price": _b2_ban, "copy": f"{_b2_ban:.2f}", "tone": "warn"},
                    {"key": "tp", "label": f"🎯 保本/高抛(+{_r_s2['be_arm_pct']:.1f}%)", "price": _s2_sell_lo, "copy": f"{_s2_sell_lo:.2f}", "tone": "hi"},
                ]
                sys2_card["chase_ban_px"] = _b2_ban
                sys2_card["v23_track_cn"] = f"V28.3首板轻仓{_r_s2['pos_pct_default']}%：挂{_r_s2['limit_buy_pct']:.1f}%深水低吸({_r_s2['chase_ban_pct']:+.1f}%或<{_r_s2['buy_floor_pct']:.1f}%弃) · {_r_s2['max_hold_days']}日撑压/卖半骑龙"

        # 更新 pool 中 SYS2 实时命中记录（不覆盖 SYS1 字段）
        if sys2_card and sys2_card.get("matched") and sys2_card.get("sys2_hits") and (not s2_t1_watch):
            clean_h2 = [{k: v for k, v in h.items() if not str(k).startswith("_")} for h in sys2_card["sys2_hits"]]
            item["sys2_hits"] = clean_h2
            item["sys2_cond_ids"] = [h["cond_id"] for h in clean_h2]
            item["sys2_signal_date"] = trade_date
            item["sys2_signal_close"] = clean_h2[0].get("close")
            s2_sig_date = trade_date
            pool_dirty = True

        # 3) V19.4 全维度筹码与盘口深度体检（两套策略 + 自选通用，24档筹码峰图写入 charts.json）
        primary_ruler = (sys2_card.get("ruler") if (sys2_card and sys2_card.get("matched") and (pt not in v98.V19_CORE_POOLS)) else sys1_card.get("ruler"))
        deep_audit_full = v98.build_chip_deep_audit(
            df_ohlcv=df_stock, res=res, lw_eval=lw_3layer,
            sector_info=sec_info, ruler=primary_ruler, is_holding=is_holding,
        )
        diag_6d_obj = calc_six_dim_diag_score_py(df_stock, res, deep_audit_full, lw_3layer, sec_info=sec_info, sh_ret20=sh_macro.get("sh_ret20", 0.0), sh_ret60=sh_macro.get("sh_ret60", 0.0))
        if isinstance(bs_info, dict) and bs_info.get("hit"):
            bs_cnt += 1
            apply_black_swan_veto_to_cards(
                sys1_card, sys2_card, diag_6d_obj, bs_info,
                is_holding=is_holding, hold_cost=float(hold_cost_val or 0.0), cur_px=cur_px_now,
            )
            if isinstance(deep_audit_full, dict):
                deep_audit_full["pull_grade"] = f"🦢 黑天鹅警报({bs_info.get('kw', '硬雷')})"
                deep_audit_full["pull_tone"] = "bad"
                deep_audit_full["zone_text"] = f"🦢 {bs_info.get('reason', '触发黑天鹅硬预警')}！非持仓严禁低吸抄底，持仓优先反抽避险。"
        chip_prof_obj = deep_audit_full.pop("chip_profile", None) if isinstance(deep_audit_full, dict) else None

        # 物理分离写入 charts.json：主节点为四核原版四联图，sys2_chart 为首板起爆专属四图，chip_profile 为24档横向筹码峰图
        ch_entry = dict(res.get("chart") or {})
        if sys2_card and sys2_card.get("sys2_chart"):
            ch_entry["sys2_chart"] = sys2_card.pop("sys2_chart")
        if chip_prof_obj:
            ch_entry["chip_profile"] = chip_prof_obj
        charts_map[code] = ch_entry

        sys1_active = bool(pt in V19_TIER1_POOLS)
        sys2_active = bool(sys2_card and sys2_card.get("matched"))
        _d6_pre = int((diag_6d_obj or {}).get("pre_total") or 0)
        _d6_zmb = bool((diag_6d_obj or {}).get("is_zombie", False))
        # V25.10 终极提纯硬线：验前底分>=80 + 非亏损 + 非僵尸股（砍掉78~79分与亏损杂票）
        sys3_active = False  # S3 超短圣杯历史兼容轨已于 V52.5 物理退场
        dual_resonance = bool(
            sys1_active and sys2_active
            and sys1_card.get("status") not in ("REJECT",)
            and sys2_card.get("status") not in ("REJECT", "NO_MATCH")
        )
        systems = []
        if sys1_active:
            systems.append("SYS1")
            sys1_cnt += 1
        if sys2_active:
            systems.append("SYS2")
            sys2_cnt += 1
        if sys3_active:
            systems.append("SYS3")
        if dual_resonance:
            both_cnt += 1
        if not systems:
            systems = ["MANUAL" if is_manual else "WATCH"]

        hub_delta, is_hot_nuke = calc_hub_delta_py(
            code, real_ind if is_valid_industry_py(real_ind) else "", prev_lw_hub,
            gain60=res.get("gain60"), pos_250=res.get("pos_250"), pct=res.get("pct"),
        )
        _is_formal_3l = bool(((res.get("four_lines") or {}).get("hits") or []))
        s1_cap = 100 if (_is_formal_3l or (pt in v98.V19_CORE_POOLS)) else (65 if pt in ("KW_RES", "BOX_BREAK", "GAP_BREAK", "COIL_PREP") else 59)
        if (not _is_formal_3l) and sys1_card.get("status") == "REJECT":
            s1_cap = min(s1_cap, 40 if (pt in v98.V19_CORE_POOLS) else 35)
        rank_sc = int(min(max(int(sys1_card.get("rank_score") or focus_sc) + hub_delta, 0), s1_cap))
        if isinstance(deep_audit_full, dict) and (_is_formal_3l or (pt in v98.V19_CORE_POOLS)) and (_is_formal_3l or sys1_card.get("status") not in ("REJECT", "LW_STANDBY")):
            rank_sc = v98.apply_sys1_chip_adjustment(
                rank_sc, pool_type=pt, deep_audit=deep_audit_full,
                is_zt=bool(res.get("is_zt")), has_lw=bool(lw_3layer.get("has_lw")),
            )
            rank_sc = int(min(max(rank_sc, 0), s1_cap))
        sys1_card["rank_score"] = rank_sc
        # 兼容顶层 signal/signal_tip（始终以严格四级漏斗后的卡片结论为准，绝不出现天正电气式误导）
        primary_card = sys2_card if (sys2_active and (not sys1_active) and (not is_holding)) else sys1_card
        day_open_val = round(rt["open"], 2) if (rt and rt.get("open")) else None
        _pc_rt = float(rt.get("prev_close") or 0.0) if rt else 0.0
        day_open_pct_val = round((float(rt["open"]) - _pc_rt) / _pc_rt * 100.0, 2) if (rt and rt.get("open") and _pc_rt > 0) else None
        day_high_val = round(rt["high"], 2) if (rt and rt.get("high")) else cur_px_now
        day_low_val = round(rt["low"], 2) if (rt and rt.get("low")) else None
        if is_t1_watch:
            if item.get("signal_prime5") is not None:
                is_prime5_val = bool(item.get("signal_prime5"))
            else:
                is_prime5_val = is_prime5_t1_gold(
                    pt, item.get("signal_pct"), item.get("signal_win"), item.get("signal_turn")
                )
        else:
            is_prime5_val = is_prime5_t1_gold(pt, res.get("pct"), res.get("winner"), res.get("turn"))
        if bs_info and bs_info.get("hit"):
            is_prime5_val = False

        rows.append({
            "code": code, "name": (res["name"] if (res.get("name") and str(res.get("name")) != code) else (item.get("name") or (prev_rows_map.get(code) or {}).get("name") or code)), "group": item.get("group", "观察"),
            "source": row_source_val, "user_added": bool(item.get("user_added") or is_manual), "real_industry": real_ind,
            "systems": systems, "sys1_active": sys1_active, "sys2_active": sys2_active, "sys3_active": sys3_active,
            "pick_origin": (
                "🏆 四核波段" if sys1_active else
                ("🔷 首板纯锁" if sys2_active else
                 ("🔥 超短圣杯" if sys3_active else "🩺 一键诊股"))
            ),
            "dual_resonance": dual_resonance,
            "is_prime5": is_prime5_val,
            "priority_meta": build_three_system_priority_meta_py(res, sys1_card, sys2_card, diag_6d_obj, turn_val=res.get("turn")),
            "gene_card": res.get("gene_card"),
            "rec_sell_mode": res.get("rec_sell_mode_pair", "E1_HALF35_MA5"),
            "sys1_card": sys1_card,
            "sys2_card": sys2_card,
            "lw_3layer": lw_3layer,
            "black_swan": bs_info if (isinstance(bs_info, dict) and bs_info.get("hit")) else None,
            "deep_audit": deep_audit_full,
            "diag_6d": diag_6d_obj,
            "sys2_hits": (sys2_card.get("sys2_hits") or []) if sys2_card else [],
            "sys2_t1_watch": s2_t1_watch, "sys2_signal_date": s2_sig_date,
            "sys2_signal_close": item.get("sys2_signal_close"),
            "hold_cost": hold_cost_val, "hold_peak": hold_peak_val, "hold_dd_pct": hold_dd_val,
            "hold_half_sell_px": hold_half_val, "hold_date": hold_date_val,
            "hold_time": str(item.get("hold_time") or ""), "hold_trade_days": hold_td_val,
            "hold_strategy_id": hold_info["strategy_id"], "exit_profile": hold_info["exit_profile"],
            "board_cnt": int(res.get("board_cnt") or 0), "vol_ratio5": res.get("vol_ratio5"),
            "pool_cohort": (
                "MANUAL" if is_manual else (
                    ("TODAY_T0" if _item_ex_r > _today_ymd_r else ("YESTERDAY_T1" if _item_ex_r == _today_ymd_r else ("T2_WASH_BACKUP" if (bool((res.get("four_lines") or {}).get("is_t2_wash")) or _is_t2_wash_backup_item_py(item, trade_date, idx_map)) else "EXPIRED")))
                    if _item_ex_r else ("YESTERDAY_T1" if _is_prev_day_t1_item_py(item, trade_date, idx_map) else "TODAY_T0")
                )
            ),
            "intraday_status": ("" if _is_prev_day_t1_item_py(item, trade_date, idx_map) else str(item.get("intraday_status") or ("ACTIVE" if str(item.get("source") or "").startswith("auto") else ""))),
            "intraday_first_hm": str(item.get("intraday_first_hm") or ""),
            "intraday_last_hm": str(item.get("intraday_last_hm") or ""),
            "intraday_dropped_hm": str(item.get("intraday_dropped_hm") or ""),
            "intraday_hit_count": int(item.get("intraday_hit_count") or 0),
            "fl_signal_date": str(item.get("fl_signal_date") or ""),
            "exec_date": resolve_item_exec_date_py(item, idx_map),
            "added_date": item.get("added_date", trade_date), "tech_date": res.get("tech_date") or trade_date,
            "tech_ts": res.get("tech_ts") or now_full_ts, "tech_close": res.get("tech_close") or cur_px_now,
            "is_t1_dip_watch": is_t1_watch,
            "signal_date": res.get("signal_date") or item.get("signal_date") or "",
            "signal_close": res.get("signal_close") or item.get("signal_close"),
            "signal_stop": res.get("signal_stop") or item.get("signal_stop"),
            "signal_lw_mp": item.get("signal_lw_mp"), "signal_lw_ap": item.get("signal_lw_ap"),
            "health_score": health_sc, "trigger_price": res.get("trigger_price"), "box_floor": res.get("box_floor"),            "day_open": day_open_val, "day_open_pct": day_open_pct_val, "prev_close": (round(_pc_rt, 2) if _pc_rt > 0 else None), "day_high": day_high_val, "day_low": day_low_val,
            "hit_times": int(item.get("hit_times", 1)),
            "pool_type": pt, "v17_tier": res.get("v17_tier", "NONE"),
            "matched_engines": res.get("matched_engines") or ([pt] if pt != "DIAG" else []),
            "engine_scores": res.get("engine_scores") or {}, "v98_tag": res.get("v98_tag", ""),
            "hit_cnt": int(res.get("hit_cnt") or 0), "hit_word": res.get("hit_word", ""),
            "hit_summary": res.get("hit_summary", ""), "hit_charts": res.get("hit_charts", "单票全检"),
            "hy_name": res.get("hy_name", "精准宽基"), "peer_name": res.get("peer_name", "精准宽基"),
            "hy_ok": bool(res.get("hy_ok", False)), "is_zt": bool(res.get("is_zt", False)),
            "is_quasi_dragon": bool(res.get("is_quasi_dragon", False)), "is_loss": bool(res.get("is_loss", False)),
            "is_low_val": bool(res.get("is_low_val", False)), "pe_ttm": res.get("pe_ttm"), "pb": res.get("pb"),
            "safety_grade": res.get("safety_grade", "中安全垫"), "lifecycle_stage": res.get("lifecycle_stage", ""),
            "data_src": res.get("data_src", data_src_label), "time_phase": res.get("time_phase") or time_phase,
            "vol_ratio": float(res.get("vol_ratio") or vol_ratio), "vwap": res.get("vwap"), "live_vwap": res.get("vwap"),
            "vwap_hold": bool(res.get("vwap_hold", True)), "net_flow_t0": res.get("net_flow_t0"), "eff_res_dist": res.get("eff_res_dist"), "need_calc": False, "schema_ver": "V51.2",
            "focus_score": focus_sc, "v156_score": res.get("v156_score") or 0.0,
            "rank_score": rank_sc, "hub_nuke": is_hot_nuke,
            "mv": res.get("mv"), "price": cur_px_now, "change_pct": res.get("pct"), "hsl": res.get("turn"),
            "raw_amt_wan": round(raw_amt_wan, 1), "amt_wan": round(raw_amt_wan, 1),
            "winner": res.get("winner"), "scr": res.get("scr"), "bot_support": res.get("bot_support"),
            "lights": int(res.get("lights") or 0), "rr": res.get("rr"),
            "alpha_id": res.get("alpha_id"), "pos_250": res.get("pos_250"), "cost_ratio": res.get("cost_ratio"),
            "gain60": res.get("gain60"), "status_code": int(res.get("status_code") or 0),
            "pos_tier": v98.classify_pos_tier_v51(res.get("gain60"))["tier"],
            "pos_tier_badge": v98.classify_pos_tier_v51(res.get("gain60"))["badge"],
            "pos_pct": int(sys1_card.get("suggested_pos_pct") or 0),
            "pos_pct_conservative": int(sys1_card.get("pos_cons_pct") or 0),
            "pos_pct_aggressive": int(sys1_card.get("pos_aggr_pct") or 0),
            "final_pos": int(primary_card.get("suggested_pos_pct") or 0),
            "zones": res.get("zones") or {}, "why_pick": res.get("why_pick", ""), "core_risk": res.get("core_risk", ""),
            "price_xi": sys1_card["ruler"]["buy_hi"], "price_xi_deep": sys1_card["ruler"]["buy_lo"],
            "price_stop": sys1_card["ruler"]["stop_line"], "price_sell": sys1_card["ruler"]["sell_lo"],
            "c1_cmd": res.get("c1_cmd", "-"), "c2_top": res.get("c2_top", "-"), "c2_bot": res.get("c2_bot", "-"),
            "c3_top": res.get("c3_top", "-"), "c3_bot": res.get("c3_bot", "-"),
            "c4_top": res.get("c4_top", "-"), "c4_bot": res.get("c4_bot", "-"),
            "has_fatal_risk": bool(res.get("has_fatal_risk", False)),
            "bad_red_tags": res.get("bad_red_tags") or [],
            "bad_red_reasons": res.get("bad_red_reasons") or [],
            "bad_yellow_tags": (list(res.get("bad_yellow_tags") or []) + (["⚠️弱势行业(机械/电件·慎/减半)"] if is_weak_industry_v476_py(real_ind) else []) + (["💎轻套优选(ov≤15%)"] if (v98.to_float((deep_audit_full or {}).get("ov_0_5_pct"), v98.to_float(res.get("ov05_pct"), 99.0)) <= 15.0 and float(res.get("r0_score") or 0.0) >= 52.0) else [])), "weak_ind_warn": is_weak_industry_v476_py(real_ind), "is_elite_ov15": bool(v98.to_float((deep_audit_full or {}).get("ov_0_5_pct"), v98.to_float(res.get("ov05_pct"), 99.0)) <= 15.0 and float(res.get("r0_score") or 0.0) >= 52.0),
            "blocked_reason": res.get("blocked_reason", ""),
            "lw_mingpan": lw_mp, "lw_anpan": lw_ap,
            "lw_total": (round(float(mp_w or 0.0) + float(ap_w or 0.0), 2) if (mp_w is not None or ap_w is not None) else None),
            "lw_ts": lw_ts,
            "signal": primary_card.get("headline", ""),
            "signal_tip": primary_card["plain_diag"]["action_line"],
            "gap_sanctuary_hit": bool(res.get("gap_sanctuary_hit", False)),
            "ov05_pct": res.get("ov05_pct"),
            "gap_pct": res.get("gap_pct"),
            "eff_res_dist": (
                round(min(float(res.get("eff_res_dist") or 99.0), float((deep_audit_full or {}).get("up_space_pct") or 99.0)), 2)
                if (isinstance(deep_audit_full, dict) and float(deep_audit_full.get("first_res_px") or 0) > 0 and ("新高" not in str(deep_audit_full.get("first_res_src") or "")))
                else res.get("eff_res_dist")
            ),
            "r0_score": res.get("r0_score"),
            "atr_pct": res.get("atr_pct"),
            "res1_px": res.get("res1_px"),
            "res2_px": res.get("res2_px"),
            "dist_res1_pct": res.get("dist_res1_pct"),
            "dist_res_atr": res.get("dist_res_atr"),
            "res1_type": str(res.get("res1_type") or ""),
            "res1_sources": list(res.get("res1_sources") or []),
            "is_true_vacuum": bool(res.get("is_true_vacuum", False)),
            "is_resonance_wall": bool(res.get("is_resonance_wall", False)),
            "ov05_v2": res.get("ov05_v2"),
            "ov510_v2": res.get("ov510_v2"),
            "sup08_v2": res.get("sup08_v2"),
            "sup010_v2": res.get("sup010_v2"),
            "sup1_px": res.get("sup1_px"),
            "dist_sup1_pct": res.get("dist_sup1_pct"),
            "sup1_src": str(res.get("sup1_src") or ""),
            "d_break": res.get("d_break"),
            "d_break_grade": str(res.get("d_break_grade") or ""),
            "d_break_is_iron": bool(res.get("d_break_is_iron", False)),
            "ret5_pct": res.get("ret5_pct"),
            "bias_low_peak_pct": res.get("bias_low_peak_pct"),
            "di5_gene": bool(res.get("di5_gene", False)),
            "zt_prev90": int(res.get("zt_prev90") or 0),
            "is_p1p2_dual": bool(res.get("is_p1p2_dual") or item.get("is_p1p2_dual")),
            "gap_pct": res.get("gap_pct"),
            "ma5_px": res.get("ma5_px"),
            "has_gong_today": bool(res.get("has_gong_today", False)),
            "light_up_today": bool(res.get("light_up_today", False)),
            "amp20": res.get("amp20"),
            "is_p4_elite_ov10": bool(res.get("is_p4_elite_ov10", False)),
            "p4_tier_badge": str(res.get("p4_tier_badge") or ""),
            "chart_verdicts": res.get("chart_verdicts") or {},
            "four_lines": (_fl_m_row := build_v34_four_lines_meta(res, item, cur_px_now, day_open_pct_val, trade_date, idx_map, market_clock=market_clock)),
            "unified_badge": (_ub_m_row := build_v364_unified_badge_py(res, _fl_m_row, diag_6d_obj, lw_3layer, now_bj=now_bj, trade_date=trade_date)),
            "unified_verdict": (lambda _pri, _pl: (
                lambda _b_anc, _f_res, _is_nh, _up_sp, _nr_v, _dip_v: (
                    lambda _dip_sp, _space_blk: {
                        "schema": "V45.2",
                        "track": ("HOLD" if v98.to_float(item.get("hold_cost"), 0.0) > 0 else ("STRATEGY" if _pri else "DIAG")),
                        "primary_line": _pri,
                        "dip_real_space_pct": round(_dip_sp, 1) if _f_res > 0 else None,
                        "score_100": int(round(min(49.0, float((_fl_m_row or {}).get("r0_score") or 0.0)) if (bool((_ub_m_row or {}).get("is_blocked")) or _space_blk or bool(res.get("has_fatal_risk"))) else (float((_fl_m_row or {}).get("r0_score") or 0.0) if _pri else float((diag_6d_obj or {}).get("total") or 0.0)))),
                        "is_blocked": bool((_ub_m_row or {}).get("is_blocked") or _space_blk or res.get("has_fatal_risk") or (res.get("bad_red_tags") and not res.get("is_zt"))),
                        "grade": str((diag_6d_obj or {}).get("grade") or ""),
                        "power_tier": str((diag_6d_obj or {}).get("power_tier") or ""),
                    }
                )(
                    round(((_f_res - _b_anc) / _b_anc * 100.0), 1) if (_f_res > 0 and _b_anc > 0 and not _is_nh) else 99.0,
                    bool(_pri and _f_res > 0 and (not _is_nh) and (_up_sp < _nr_v or round(((_f_res - _b_anc) / max(_b_anc, 0.01) * 100.0), 1) < _dip_v))
                )
            )(
                ((float(_pl.get("buy_lo") or 0) + float(_pl.get("buy_hi") or 0)) / 2.0) if (_pl and float(_pl.get("buy_hi") or 0) > 0) else (cur_px_now * 0.9825),
                float((deep_audit_full or {}).get("first_res_px") or 0.0),
                ("新高" in str((deep_audit_full or {}).get("first_res_src") or "")),
                float((deep_audit_full or {}).get("up_space_pct") if isinstance(deep_audit_full, dict) and deep_audit_full.get("up_space_pct") is not None else (res.get("eff_res_dist") or 99.0)),
                float((_pl or {}).get("near_res_veto_pct", 4.0)),
                float((_pl or {}).get("dip_real_space_min_pct", 6.0)),
            ))(str((_fl_m_row or {}).get("primary") or ""), (_fl_m_row or {}).get("plan") or {}),
            "lw_keep": primary_card.get("status") != "REJECT",
        })

    # V31.6 铁律：严禁后端自动删票！所有选出来的股票原封不动保留展示，仅由用户手动删除或确认卖出平仓移出！

    if pool_dirty:
        save_pool(pool)
    if lw_hist_dirty:
        lw_eng.prune_stale_lw_stocks(lw_hist, [x.get('code') for x in pool] + list(holdings_vault.keys()), trade_date)
        lw_eng.save_lw_history(lw_hist, LW_HISTORY_FILE)

    vault_sync_dirty = False
    for r in rows:
        c_h = str(r.get("code") or "").strip()
        if r.get("hold_cost") and c_h in holdings_vault:
            new_pk = v98.to_float(r.get("hold_peak"), 0.0)
            if new_pk > v98.to_float(holdings_vault[c_h].get("hold_peak"), 0.0) + 1e-4:
                holdings_vault[c_h]["hold_peak"] = round(new_pk, 3)
                vault_sync_dirty = True
    if vault_sync_dirty:
        save_holdings_vault(holdings_vault)

    # 排序：先按两套系统独立优先级别与得分自然排列
    def _row_sort_key(r):
        s1_st = (r.get("sys1_card") or {}).get("status", "REJECT")
        s2_st = (r.get("sys2_card") or {}).get("status", "NO_MATCH")
        active_w = 3 if (s1_st in ("BUY_TRIGGER", "T1_WAIT_DIP", "T0_READY") or s2_st in ("BUY_TRIGGER", "T1_WAIT_DIP", "T0_READY", "T0_TAIL_WATCH")) else (2 if r.get("hold_cost") else (1 if s1_st == "WAIT_LW" else 0))
        prio_inv = 10 - min(int((r.get("sys1_card") or {}).get("priority", 9)), int((r.get("sys2_card") or {}).get("priority", 9)))
        _flt = v98.STRATEGY_RULES.get("filters") or {}
        _da = r.get("deep_audit") or {}
        _ov05 = v98.to_float(_da.get("ov_0_5_pct"), 15.0)
        _p250 = v98.to_float(r.get("pos_250"), 50.0)
        _mv = v98.to_float(r.get("mv"), 100.0)
        _sec_cnt = int((r.get("sector_info") or {}).get("peer_sig_cnt") or 0)
        bull_pts = (
            (2 if _ov05 <= float(_flt.get("bull_ov05_max_pct", 8.0)) else 0)
            + (2 if _p250 <= float(_flt.get("bull_pos250_max_pct", 45.0)) else 0)
            + (1 if 15.0 <= _mv <= float(_flt.get("bull_mv_max_yi", 80.0)) else 0)
            + (2 if _sec_cnt >= 2 else 0)
        )
        return (active_w, 1 if r.get("dual_resonance") else 0, 1 if r.get("is_prime5") else 0, prio_inv, bull_pts, float(r.get("rank_score") or 0), float((r.get("sys2_card") or {}).get("score") or 0))

    rows.sort(key=_row_sort_key, reverse=True)

    # 补充公司简介/概念
    miss_prof_codes = []
    for r in rows:
        c = str(r.get("code") or "").strip()
        if not r.get("profile") and c in prev_prof_map:
            r["profile"] = prev_prof_map[c]
            if not r.get("real_industry") and prev_prof_map[c].get("ind"):
                r["real_industry"] = prev_prof_map[c]["ind"]
        if (not r.get("profile")) and ((not fast_target_set) or (c in fast_target_set)):
            miss_prof_codes.append((c, str(r.get("real_industry") or "")))
    if miss_prof_codes and (not v98.is_em_disabled()):
        fetched_profs = {}
        ex_p = ThreadPoolExecutor(max_workers=20)
        try:
            futs = {ex_p.submit(fetch_stock_profile_em, c, ind): c for c, ind in miss_prof_codes[:16]}
            for fut in as_completed(futs, timeout=1.5):
                c = futs[fut]
                try:
                    p_res = fut.result(timeout=0.1)
                    if p_res:
                        fetched_profs[c] = p_res
                except Exception:
                    pass
        except Exception:
            pass
        finally:
            ex_p.shutdown(wait=False)
        _prof_ind_dirty = False
        for r in rows:
            c = str(r.get("code") or "").strip()
            if c in fetched_profs:
                pr = fetched_profs[c]
                r["profile"] = pr
                if (not is_valid_industry_py(r.get("real_industry"))) and is_valid_industry_py(pr.get("ind")):
                    r["real_industry"] = pr["ind"]
                    if c in pool_by_c:
                        pool_by_c[c]["real_industry"] = pr["ind"]
                        _prof_ind_dirty = True
        if _prof_ind_dirty:
            save_pool(pool)

    recent_consec_losses = 0
    trade_ledger_snapshot = []
    holdings_journal_snapshot = []
    if os.path.exists(LEDGER_FILE):
        try:
            with open(LEDGER_FILE, "r", encoding="utf-8") as _lf:
                _ld = json.load(_lf)
            if isinstance(_ld, list):
                trade_ledger_snapshot = [x for x in _ld if isinstance(x, dict)]
                for _tr in trade_ledger_snapshot:
                    if bool(_tr.get("is_test")):
                        continue
                    if v98.to_float(_tr.get("net_pct"), 0.0) <= 0:
                        recent_consec_losses += 1
                    else:
                        break
        except Exception:
            pass
    if os.path.exists("holdings_journal.json"):
        try:
            with open("holdings_journal.json", "r", encoding="utf-8") as _jf:
                _jd = json.load(_jf)
            if isinstance(_jd, dict) and isinstance(_jd.get("records"), list):
                holdings_journal_snapshot = [x for x in _jd["records"] if isinstance(x, dict)]
        except Exception:
            pass

    # V45.1 统计四线三账合一计数（cnt=共选 / usable_cnt=可用 / observe_cnt=观察休战）与 09:25 截面共振家数 K
    _tclk_sum = calc_target_trade_clock_py(trade_date, now_bj=now_bj)
    _tgt_wd_sum = int(_tclk_sum.get("target_wd") or now_bj.isoweekday())
    _fl_sum = {
        "P1_ZT_LOW": {"cnt": 0, "usable_cnt": 0, "observe_cnt": 0, "open_ok": 0},
        "P2_GAP_K3": {"cnt": 0, "usable_cnt": 0, "observe_cnt": 0, "open_ok": 0, "k_ready": False},
        "P4_QUAD_K3": {"cnt": 0, "usable_cnt": 0, "observe_cnt": 0, "open_ok": 0, "k_ready": False},
        "weekday": now_bj.isoweekday(),
        "target_weekday": _tgt_wd_sum,
        "is_live_auction": bool(is_live_intraday),
    }
    for _rw in rows:
        if v98.to_float(_rw.get("hold_cost"), 0.0) > 0 or str(_rw.get("intraday_status") or "").upper() == "OLD" or (session_state == "REST_PREP" and str(_rw.get("exec_date") or "")[:10] and str(_rw.get("exec_date") or "")[:10] < active_exec_date):
            continue
        _flm = _rw.get("four_lines") if isinstance(_rw.get("four_lines"), dict) else {}
        _opv = _rw.get("day_open_pct")
        _is_t1_live = bool(is_live_intraday and _flm.get("is_t1"))
        _uv = _rw.get("unified_verdict") if isinstance(_rw.get("unified_verdict"), dict) else {}
        for _lk in (_flm.get("hits") or []):
            if _lk in _fl_sum:
                _fl_sum[_lk]["cnt"] += 1
                _lc = ((v98.STRATEGY_RULES.get("four_lines") or {}).get("lines") or {}).get(_lk) or {}
                _wds = _lc.get("weekdays") if isinstance(_lc.get("weekdays"), list) else [1, 2, 3, 4, 5]
                _is_obs_l = bool(_lc.get("observe_only") or (_tgt_wd_sum not in _wds) or _uv.get("is_blocked") or _rw.get("has_fatal_risk"))
                if _is_obs_l:
                    _fl_sum[_lk]["observe_cnt"] += 1
                else:
                    _fl_sum[_lk]["usable_cnt"] += 1
                if _is_t1_live and _opv is not None and float(_lc.get("buy_lo_pct", -99)) <= float(_opv) <= float(_lc.get("buy_hi_pct", 99)):
                    _fl_sum[_lk]["open_ok"] += 1
    _fl_sum["P2_GAP_K3"]["k_ready"] = bool(_fl_sum["P2_GAP_K3"]["open_ok"] >= max(1, int((((v98.STRATEGY_RULES.get("four_lines") or {}).get("lines") or {}).get("P2_GAP_K3") or {}).get("need_k", 0))))
    _fl_sum["P4_QUAD_K3"]["k_ready"] = bool(_fl_sum["P4_QUAD_K3"]["open_ok"] >= max(1, int((((v98.STRATEGY_RULES.get("four_lines") or {}).get("lines") or {}).get("P4_QUAD_K3") or {}).get("need_k", 0))))

    state_obj = {
        "version": str(v98.STRATEGY_RULES.get("version") or "V42.3_PURE_3SWORDS_D1_SSOT"),
        "strategy_rules": v98.STRATEGY_RULES,
        "update_time": now_str,
        "recent_consec_losses": recent_consec_losses, "e3_emotion_gate": e3_emotion_gate, "live_entry_mode": "PURE_0925_AUCTION_E3_V476",
        "trade_date": trade_date,
        "tech_date": trade_date,
        "tech_ts": now_full_ts,
        "scan_ts": scan_ts,
        "lw_date": trade_date,
        "lw_last_ts": lw_last_ts,
        "lw_hub": prev_lw_hub,
        "time_phase": time_phase,
        "vol_ratio": round(float(vol_ratio), 4),
        "sh_close": f"{idx_info['close']:.2f}",
        "sh_prev_close": f"{float(sh_quote.get('prev_close') or (idx_info['close'] / (1.0 + idx_info['pct'] / 100.0) if abs(100.0 + idx_info['pct']) > 1e-3 else idx_info['close'])):.2f}" if sh_quote else f"{idx_info['close']:.2f}",
        "sh_pct": f"{idx_info['pct']:+.2f}",
        "trade_ledger": trade_ledger_snapshot[:300],
        "holdings_journal": holdings_journal_snapshot[:300],
        "sh_open_pct": sh_open_pct,
        "z1k_open_pct": z1k_open_pct,
        "sh_ma20": sh_ma20,
        "sh_bull20": sh_bull20,
        "sh_ret20": sh_macro.get("sh_ret20", 0.0),
        "sh_ret60": sh_macro.get("sh_ret60", 0.0),
        "g3_gate": g3_gate,
        "sys2_gate": sh_macro,
        "plugins": plugins_manifest,
        "v19_modes": v98.SYS1_PLUGIN_CONFIG["risk_modes"],
        "default_risk_mode": V19_RISK_MODE,
        "env": env_txt,
        "market_breadth": market_breadth,
        "breadth_history": br_hist,
        "recent_trade_dates": recent_trade_dates,
        "data_src": data_src_label,
        "hy_cover": f"{peer_ok_cnt}/{len(rows)}",
        "lw_status": f"四源校准 {lw_kept}/{len(rows)}" if lw_kept > 0 else "四源自动校准就绪",
        "sys1_count": sys1_cnt,
        "sys2_count": sys2_cnt,
        "sys3_count": sum(1 for _r in rows if _r.get("sys3_active")),
        "both_count": both_cnt,
        "four_lines_summary": _fl_sum,
        "session_state": session_state,
        "active_exec_date": active_exec_date,
        "next_exec_date": next_exec_date,
        "market_clock": market_clock,
        "black_swan_count": bs_cnt,
        "last_ocr_codes": last_ocr_codes,
        "rows": rows,
    }
    render_outputs(state_obj, charts_map)
    try:
        import forward_tracker as _ft
        if hasattr(_ft, "run_forward_update"):
            _ft.run_forward_update(state_obj=state_obj, qt_map=qt_map)
    except Exception as _ft_err:
        print(f"ℹ️ 前向分账同步跳过：{_ft_err}", flush=True)
    _elapsed_sec = time.time() - _t0_all
    print(f"⚡ [耗时统计] 本次云端计算总耗时 {_elapsed_sec:.1f} 秒（复用缓存 {len(reusable_codes)} 只 / 精算 {len(need_calc)} 只）", flush=True)
    try:
        _git_sha = ""
        try:
            import subprocess as _sp
            _git_sha = _sp.check_output(["git", "rev-parse", "--short", "HEAD"], stderr=_sp.DEVNULL, text=True, timeout=4).strip()
        except Exception:
            _git_sha = "unknown"
        _html_sz = os.path.getsize(HTML_OUT) if os.path.isfile(HTML_OUT) else 0
        _data_sz = os.path.getsize(DATA_OUT) if os.path.isfile(DATA_OUT) else 0
        _html_check_str = open(HTML_OUT, "r", encoding="utf-8", errors="ignore").read(2500000) if _html_sz > 0 else ""
        _has_unreplaced = ("__INITIAL_DATA_JSON__" in _html_check_str) or ("__REPO_FULL_NAME__" in _html_check_str)
        _has_v472_dom = ("v49TopShell" in _html_check_str and "liveAlertRiskCabin" in _html_check_str and "dualRowFilterCabin" in _html_check_str and "rightDetailCabin" in _html_check_str and "shareExportModal" in _html_check_str and "ledgerDrawerModal" in _html_check_str and "settingsToolboxModal" in _html_check_str and "V49.0" in _html_check_str)
        _audit_snip = ""
        if os.path.isfile(v98.AUDIT_GATE_LAST_PATH):
            try:
                _audit_snip = open(v98.AUDIT_GATE_LAST_PATH, "r", encoding="utf-8").read().strip()
            except Exception:
                pass
        _diag_lines = [
            "================================================================",
            f"🩺 qt-8m4k9x {v98.SYSTEM_VERSION} 云端升级与运行排查报告 (GitHub Releases TXT)",
            "================================================================",
            f"生成时间(北京): {now_full_ts}",
            f"生效配置版本  : {state_obj.get('version')} (core={v98.SYSTEM_VERSION})",
            f"Git Commit SHA: {_git_sha} | 触发源: {EVENT_NAME} | 模式: {RUN_MODE}",
            f"仓库标识      : {GITHUB_REPO or '(本地/未注入)'}",
            "----------------------------------------------------------------",
            "【1. 静态网页编译与缓存穿透自检】",
            f"  docs/index.html 体积 : {_html_sz / 1024:.1f} KB ({'✅ 正常(已清2MB旧僵尸)' if _html_sz > 250000 else '❌ 异常偏小'})",
            f"  docs/data.json  体积 : {_data_sz / 1024:.1f} KB | 总入池行数: {len(rows)} 只",
            f"  模板占位符替换完整性 : {'❌ 发现未替换占位符!' if _has_unreplaced else '✅ 100% 替换干净'}",
            f"  V49.0 超级主界面就绪 : {'✅ 顶栏(v49TopShell) + 常驻提醒风控舱 + 双排条件池 + 左2行卡右全能详情舱已编译写入' if _has_v472_dom else '⚠️ 未检出V49.0标记'}",
            "----------------------------------------------------------------",
            "【2. 纯三线选股与盘口状态快照】",
            f"  交易基准日 : {trade_date} | 时段: {time_phase} | 上证: {state_obj.get('sh_close')} ({state_obj.get('sh_pct')}%)",
            f"  P1首板回踩 : 可用 {_fl_sum['P1_ZT_LOW']['usable_cnt']} 只 / 观察 {_fl_sum['P1_ZT_LOW']['observe_cnt']} 只",
            f"  P2跳空强势 : 可用 {_fl_sum['P2_GAP_K3']['usable_cnt']} 只 / 观察 {_fl_sum['P2_GAP_K3']['observe_cnt']} 只",
            f"  P3起势主线 : 可用 {_fl_sum['P4_QUAD_K3']['usable_cnt']} 只 / 观察 {_fl_sum['P4_QUAD_K3']['observe_cnt']} 只",
            f"  明暗盘覆盖 : {state_obj.get('lw_status')} (最新时间戳: {lw_last_ts or '无'})",
            f"  计算耗时   : {_elapsed_sec:.1f} 秒 (缓存复用 {len(reusable_codes)} 只 / 精算 {len(need_calc)} 只)",
        ]
        if _audit_snip:
            _diag_lines.append("----------------------------------------------------------------")
            _diag_lines.append(_audit_snip)
        _diag_lines.append("================================================================")
        _diag_txt = "\n".join(_diag_lines) + "\n"
        _is_sched = (str(EVENT_NAME or "").lower() == "schedule")
        v98.publish_github_diag_release_py(
            _diag_txt,
            ver_short=v98.SYSTEM_VERSION,
            status="OK",
            base_dir=".",
            only_if_missing=_is_sched,
        )
    except Exception as _diag_err:
        print(f"ℹ️ 生成升级排查报告提示: {_diag_err}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as _wd_fatal:
        import traceback as _tb
        _crash_txt = "\n".join([
            "================================================================",
            f"🚨 qt-8m4k9x {v98.SYSTEM_VERSION} watch_dashboard.py 运行崩溃排查报告",
            "================================================================",
            f"触发事件: {EVENT_NAME} | 运行模式: {RUN_MODE} | 仓库: {GITHUB_REPO}",
            f"异常类型: {type(_wd_fatal).__name__}: {_wd_fatal}",
            "----------------------------------------------------------------",
            _tb.format_exc(),
            "================================================================",
        ])
        try:
            v98.publish_github_diag_release_py(_crash_txt, ver_short=v98.SYSTEM_VERSION, status="CRASH", base_dir=".")
        except Exception:
            pass
        raise



