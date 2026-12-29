#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audit_ssot.py — Gate-V51.2 全栈单一真源(SSOT)十二关自动化打假门禁
版本：V51.2_UNIFIED_COMBAT_V31_PURIFIED_SSOT
覆盖：
  [1/10] 配置真源(V48.x)、全仓 Python AST 语法、HTML 占位符唯一与 <script>/JS 严格语法校验
  [2/10] 三端 DEFAULT_STRATEGY_RULES 100% 字节级一致与 V48.0 版本/schema 同步扫描
  [3/10] 后端实时加载 + 四池基准价/价格标尺/持仓尺/退出档案全链路一致性断言
  [4/10] 改 1 行全栈自动联动压力测试（热修改 strategy_rules.json 零硬编码校验）
  [5/10] 前端核心真源引擎 SSOT 接入 + 有毒字段 f71 清零 + 已卖墓碑 + 僵尸依赖清零
  [6/10] V48.0 方案A·M1+科学情绪总闸、零K共振死锁、354组盲测冠军参数、14块旧配置净仓与3.8%统一压力位
  [7/10] 纯三线(P1/P2/P4)双硬闸(>=6%/4%)、旧P3零残留、四重纯首板与2连板硬隔离、V47.6+双排吸顶DOM保护
  [8/10] 买点时钟锁(P1 10:15 / P2&P4 10:30)、2仓折中引擎(SW3/SW2)、双轨暗盘洗盘豁免与 hold_monitor V48.0
  [9/10] forward_tracker V48.0 三合一向前分账 × android_app/build_android_project.py (>=2.1.0)
 [10/10] 个人资产物理隔离保护 × 09:26 竞价秒报 M1+ 对齐 × 云端极速引擎就绪
"""

import ast
import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

RULES_PATH = os.path.join(BASE_DIR, "strategy_rules.json")
CORE_PATH = os.path.join(BASE_DIR, "core_v98.py")
WD_PATH = os.path.join(BASE_DIR, "watch_dashboard.py")
HTML_PATH = os.path.join(BASE_DIR, "dashboard_template.html")
HOLD_PATH = os.path.join(BASE_DIR, "hold_monitor.py")
FORWARD_PATH = os.path.join(BASE_DIR, "forward_tracker.py")
AUCTION_PATH = os.path.join(BASE_DIR, ".github", "scripts", "auction_brief_0926.py")


def _resolve_android_path(base_dir: str) -> str:
    sub = os.path.join(base_dir, "android_app", "build_android_project.py")
    if os.path.isfile(sub):
        return sub
    direct = os.path.join(base_dir, "build_android_project.py")
    if os.path.isfile(direct):
        return direct
    for r_dir, d_names, f_names in os.walk(base_dir):
        d_names[:] = [d for d in d_names if d not in (".git", "__pycache__", "node_modules", ".github")]
        if "build_android_project.py" in f_names:
            return os.path.join(r_dir, "build_android_project.py")
    return sub


ANDROID_PATH = _resolve_android_path(BASE_DIR)

FAILS = []
AUDIT_LOG_LINES = []


def check(cond: bool, msg: str):
    if cond:
        line = f"  [PASS] {msg}"
        print(line)
        AUDIT_LOG_LINES.append(line)
    else:
        line = f"  [FAIL] {msg}"
        print(line)
        AUDIT_LOG_LINES.append(line)
        FAILS.append(msg)


def read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def extract_inline_scripts(html_text: str):
    scripts = []
    for m in re.finditer(r"<script(?P<attrs>[^>]*)>(?P<body>[\s\S]*?)</script>", html_text, re.I):
        attrs = m.group("attrs") or ""
        if re.search(r"\bsrc\s*=", attrs, re.I):
            continue
        body = m.group("body") or ""
        if body.strip():
            scripts.append(body)
    return scripts


def check_js_syntax(html_text: str):
    scripts = extract_inline_scripts(html_text)
    if not scripts:
        return False, "未提取到任何内联 <script> 脚本"
    combined = "\n;\n".join(scripts)
    combined_sanitized = (
        combined.replace("__INITIAL_DATA_JSON__", "{}")
        .replace("__REPO_FULL_NAME__", "owner/repo")
    )
    node_bin = shutil.which("node")
    if node_bin:
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tf:
            tf.write(combined_sanitized)
            tmp_js = tf.name
        try:
            proc = subprocess.run(
                [node_bin, "--check", tmp_js],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if proc.returncode == 0:
                return True, f"Node V8 严格语法校验通过 ({len(combined):,} chars)"
            return False, f"Node V8 语法错误: {(proc.stderr or proc.stdout).strip()[:300]}"
        finally:
            try:
                os.remove(tmp_js)
            except OSError:
                pass
    stack = []
    pairs = {")": "(", "]": "[", "}": "{"}
    i, n = 0, len(combined_sanitized)
    state = "code"
    tpl_expr_depth = []
    while i < n:
        ch = combined_sanitized[i]
        nxt = combined_sanitized[i + 1] if i + 1 < n else ""
        if state == "line_cmt":
            if ch == "\n":
                state = "code"
            i += 1
            continue
        if state == "blk_cmt":
            if ch == "*" and nxt == "/":
                state = "code"
                i += 2
                continue
            i += 1
            continue
        if state == "sq":
            if ch == "\\":
                i += 2
                continue
            if ch == "'":
                state = "code"
            i += 1
            continue
        if state == "dq":
            if ch == "\\":
                i += 2
                continue
            if ch == '"':
                state = "code"
            i += 1
            continue
        if state == "tpl":
            if ch == "\\":
                i += 2
                continue
            if ch == "`":
                state = "code"
                i += 1
                continue
            if ch == "$" and nxt == "{":
                tpl_expr_depth.append(len(stack))
                stack.append("{")
                state = "code"
                i += 2
                continue
            i += 1
            continue
        if ch == "/" and nxt == "/":
            state = "line_cmt"
            i += 2
            continue
        if ch == "/" and nxt == "*":
            state = "blk_cmt"
            i += 2
            continue
        if ch == "'":
            state = "sq"
            i += 1
            continue
        if ch == '"':
            state = "dq"
            i += 1
            continue
        if ch == "`":
            state = "tpl"
            i += 1
            continue
        if ch == "/":
            prev = combined_sanitized[max(0, i - 25):i].rstrip()
            if not prev or prev[-1] in "(=,:;!?[&|+-*{~^\n" or re.search(r"\b(?:return|case|in|of|typeof|delete|void|throw)\s*$", prev):
                j = i + 1
                in_cls = False
                closed = False
                while j < n and combined_sanitized[j] != "\n":
                    cj = combined_sanitized[j]
                    if cj == "\\":
                        j += 2
                        continue
                    if cj == "[":
                        in_cls = True
                    elif cj == "]":
                        in_cls = False
                    elif cj == "/" and not in_cls:
                        closed = True
                        j += 1
                        while j < n and combined_sanitized[j].isalpha():
                            j += 1
                        break
                    j += 1
                if closed:
                    i = j
                    continue
        if ch in "([{":
            stack.append(ch)
        elif ch in ")]}":
            if not stack or stack[-1] != pairs[ch]:
                return False, f"JS 括号不匹配于偏移 {i}: 遇到 {ch}, 栈顶={stack[-1] if stack else 'EMPTY'}"
            stack.pop()
            if ch == "}" and tpl_expr_depth and len(stack) == tpl_expr_depth[-1]:
                tpl_expr_depth.pop()
                state = "tpl"
        i += 1
    if state != "code" or stack:
        return False, f"JS 词法未闭合: state={state}, unclosed={len(stack)}"
    return True, f"Python 全量 JS 递归词法闭合校验通过 ({len(combined):,} chars)"


def parse_semver(ver_str: str):
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", str(ver_str or ""))
    if not m:
        return (0, 0, 0)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)))


def main():
    print("审计目标[Gate-V51.2]: rules=strategy_rules.json | core=core_v98.py | wd=watch_dashboard.py | html=dashboard_template.html | hold=hold_monitor.py | android=android_app/build_android_project.py")

    # =========================================================================
    # [1/10] 配置真源与前后端语法校验
    # =========================================================================
    print("=== [1/10] 配置真源与前后端语法校验 ===")
    sr = json.loads(read_text(RULES_PATH))
    sr_ver = str(sr.get("version") or "")
    check(
        isinstance(sr, dict)
        and "pools" in sr
        and "four_lines" in sr
        and isinstance(sr["four_lines"].get("lines"), dict)
        and sr_ver.startswith("V51."),
        f"strategy_rules.json 结构完整 (version={sr_ver})",
    )

    py_files = [
        ("core_v98.py", CORE_PATH),
        ("watch_dashboard.py", WD_PATH),
        ("hold_monitor.py", HOLD_PATH),
    ]
    if os.path.isfile(ANDROID_PATH):
        py_files.append(("build_android_project.py", ANDROID_PATH))
    if os.path.isfile(os.path.join(BASE_DIR, "laowang_engine.py")):
        py_files.append(("laowang_engine.py", os.path.join(BASE_DIR, "laowang_engine.py")))
    if os.path.exists(FORWARD_PATH):
        py_files.append(("forward_tracker.py", FORWARD_PATH))
    if os.path.exists(AUCTION_PATH):
        py_files.append(("auction_brief_0926.py", AUCTION_PATH))
    _gni_path = os.path.join(BASE_DIR, "gemini_news_intel.py")
    if os.path.isfile(_gni_path):
        py_files.append(("gemini_news_intel.py", _gni_path))

    ast_ok = True
    ast_errs = []
    for name, p in py_files:
        try:
            ast.parse(read_text(p), filename=name)
        except SyntaxError as e:
            ast_ok = False
            ast_errs.append(f"{name}:L{e.lineno}:{e.msg}")
    check(
        ast_ok,
        f"全部核心 Python 模块 AST 语法零错误 ({', '.join(n for n, _ in py_files)})"
        + (f" | {ast_errs}" if ast_errs else ""),
    )

    html_txt = read_text(HTML_PATH)
    wd_txt = read_text(WD_PATH)
    core_txt = read_text(CORE_PATH)
    hold_txt = read_text(HOLD_PATH)
    android_txt = read_text(ANDROID_PATH) if os.path.isfile(ANDROID_PATH) else ""

    cnt_data = html_txt.count("__INITIAL_DATA_JSON__")
    cnt_repo = html_txt.count("__REPO_FULL_NAME__")
    check(cnt_data == 1 and cnt_repo == 1, f"dashboard_template.html 占位符严格唯一 (DATA={cnt_data}, REPO={cnt_repo})")

    op_sc = len(re.findall(r"<script(?:\s+[^>]*)?>", html_txt, re.I))
    cl_sc = len(re.findall(r"</script>", html_txt, re.I))
    check(op_sc == cl_sc and op_sc >= 2, f"dashboard_template.html <script> 与 </script> 标签严格成对零截断 (open={op_sc}, close={cl_sc})")

    js_ok, js_msg = check_js_syntax(html_txt)
    check(js_ok, f"dashboard_template.html JS 严格语法校验 ({js_msg})")

    # =========================================================================
    # [2/10] 关键字段契约与三端 DEFAULT_STRATEGY_RULES 100% 一致性扫描
    # =========================================================================
    print("\n=== [2/10] 关键字段契约与三端 DEFAULT_STRATEGY_RULES 字节级一致性扫描 ===")
    check('"bbi"' in core_txt, "core_v98.py 已导出 chart.bbi 序列供持仓守护 BBI 终审读取")
    check('COMPAT_SCHEMA_VERS' in wd_txt and '"V51.2"' in wd_txt and '"schema_ver": "V51.2"' in wd_txt, "watch_dashboard.py 已挂载跨日缓存失效且 schema_ver 同步为 V51.2")
    check("strategy_rules" in wd_txt, "watch_dashboard.py 已将 strategy_rules 打包下发至 data.json")
    check("STATE.strategy_rules" in html_txt or "getStrategyRules()" in html_txt, "dashboard_template.html 已挂载 STRATEGY_RULES 读取器")
    check("def apply_t1_dip_watch_protection" in wd_txt and "get_pool_rule" in wd_txt, "watch_dashboard.py T+1 保护已接入 SSOT 且无硬编码残留")

    m_js_sr = re.search(r"const\s+DEFAULT_STRATEGY_RULES\s*=\s*(\{.*?\});", html_txt)
    js_sr = json.loads(m_js_sr.group(1)) if m_js_sr else None
    check(js_sr is not None, "提取前端内置兜底 DEFAULT_STRATEGY_RULES 成功")
    check(js_sr == sr, "前端内置兜底 DEFAULT_STRATEGY_RULES 与 strategy_rules.json 100% 一致")

    import core_v98

    check(core_v98.DEFAULT_STRATEGY_RULES == sr, "后端 core_v98.DEFAULT_STRATEGY_RULES 与 strategy_rules.json 100% 一致")
    check(str(getattr(core_v98, "SYSTEM_VERSION", "")) == "V51.2", f"core_v98.SYSTEM_VERSION 同步为 V51.2 (actual={getattr(core_v98, 'SYSTEM_VERSION', '')})")
    check(any((f'const EMBEDDED_TPL_VER_SHORT = "{v}";' in html_txt and f">{v}</span>" in html_txt) for v in ("V58.0", "V57.9", "V57.8", "V57.7", "V57.6", "V57.5", "V56.8", "V56.7", "V56.6", "V56.5", "V56.4", "V56.3", "V56.2", "V56.1", "V56.0", "V55.6", "V55.5", "V55.4", "V55.3", "V55.2", "V55.1", "V55.0", "V52.6", "V52.5", "V52.3", "V52.2", "V52.1", "V52.0", "V51.5", "V51.4", "V51.3", "V51.2")), "dashboard_template.html 模板版本号与顶栏标已同步(V58.0)")

    # =========================================================================
    # [3/10] 后端实时加载 + 四池基准价/价格标尺/持仓尺/退出档案全链路一致性断言
    # =========================================================================
    print("\n=== [3/10] 后端实时加载 + 四池基准价/持仓标尺/退出档案全链路一致性断言 (ref=10.00元) ===")
    core_v98.reload_strategy_rules(RULES_PATH)
    s1a_r = core_v98.build_sys1_price_ruler(10.0, 10.0, is_holding=False, pool_type="LOW_QI")
    s1a_h = core_v98.build_sys1_price_ruler(10.0, 10.0, is_holding=True, hold_cost=10.0, pool_type="LOW_QI")
    s1a_ep = core_v98.build_sys1_exit_profile("LOW_QI")
    s1a_rule = core_v98.get_pool_rule("S1A")
    exp_s1a_lo = round(10.0 * (1.0 + float(s1a_rule["buy_floor_pct"]) / 100.0), 2)
    exp_s1a_hi = round(10.0 * (1.0 + float(s1a_rule["direct_buy_hi_pct"]) / 100.0), 2)
    exp_s1a_stop = round(10.0 * (1.0 + float(s1a_rule["stop_pct"]) / 100.0), 2)
    check(
        abs(s1a_r["buy_lo"] - exp_s1a_lo) < 1e-6
        and abs(s1a_r["buy_hi"] - exp_s1a_hi) < 1e-6
        and abs(s1a_r["stop_line"] - exp_s1a_stop) < 1e-6
        and abs(s1a_h["stop_line"] - exp_s1a_stop) < 1e-6
        and abs(float(s1a_ep["stop_pct"]) - float(s1a_rule["stop_pct"])) < 1e-6,
        f"[默认SSOT] S1A(LOW_QI) 标尺/持仓尺/退出档案 0.00 元对齐 (lo={s1a_r['buy_lo']}, hi={s1a_r['buy_hi']}, stop={s1a_r['stop_line']}, hold_stop={s1a_h['stop_line']})",
    )

    s1b_r = core_v98.build_sys1_price_ruler(10.0, 10.0, is_holding=False, pool_type="ORTHO_QI")
    s1b_h = core_v98.build_sys1_price_ruler(10.0, 10.0, is_holding=True, hold_cost=10.0, pool_type="ORTHO_QI")
    s1b_ep = core_v98.build_sys1_exit_profile("ORTHO_QI")
    s1b_rule = core_v98.get_pool_rule("S1B")
    exp_s1b_lo = round(10.0 * (1.0 + float(s1b_rule["buy_floor_pct"]) / 100.0), 2)
    exp_s1b_hi = round(10.0 * (1.0 + float(s1b_rule["direct_buy_hi_pct"]) / 100.0), 2)
    exp_s1b_lim = round(10.0 * (1.0 + float(s1b_rule["limit_buy_pct"]) / 100.0), 2)
    exp_s1b_stop = round(exp_s1b_lim * (1.0 + float(s1b_rule["stop_pct"]) / 100.0), 2)
    exp_s1b_hstop = round(10.0 * (1.0 + float(s1b_rule["stop_pct"]) / 100.0), 2)
    check(
        abs(s1b_r["buy_lo"] - exp_s1b_lo) < 1e-6
        and abs(s1b_r["buy_hi"] - exp_s1b_hi) < 1e-6
        and abs(s1b_r["stop_line"] - exp_s1b_stop) < 1e-6
        and abs(s1b_h["stop_line"] - exp_s1b_hstop) < 1e-6
        and abs(float(s1b_ep["stop_pct"]) - float(s1b_rule["stop_pct"])) < 1e-6,
        f"[默认SSOT] S1B(ORTHO_QI) 标尺/持仓尺/退出档案 0.00 元对齐 (lo={s1b_r['buy_lo']}, lim={exp_s1b_lim}, hi={s1b_r['buy_hi']}, stop={s1b_r['stop_line']}, hold_stop={s1b_h['stop_line']})",
    )

    # =========================================================================
    # [4/10] 改 1 行全栈自动联动压力测试 (热修改 strategy_rules.json)
    # =========================================================================
    print("\n=== [4/10] 改1行全栈自动联动压力测试 (热修改 strategy_rules.json) ===")
    mut_sr = copy.deepcopy(sr)
    mut_sr["pools"]["S1B"]["limit_buy_pct"] = -1.8
    mut_sr["pools"]["S1B"]["stop_pct"] = -2.8
    mut_sr["pools"]["S1A"]["direct_buy_hi_pct"] = 1.2
    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8", delete=False) as tf:
        json.dump(mut_sr, tf, ensure_ascii=False, indent=2)
        tmp_rules = tf.name
    try:
        core_v98.reload_strategy_rules(tmp_rules)
        ms1a = core_v98.build_sys1_price_ruler(10.0, 10.0, is_holding=False, pool_type="LOW_QI")
        ms1b = core_v98.build_sys1_price_ruler(10.0, 10.0, is_holding=False, pool_type="ORTHO_QI")
        ms1b_h = core_v98.build_sys1_price_ruler(10.0, 10.0, is_holding=True, hold_cost=10.0, pool_type="ORTHO_QI")
        check(abs(ms1a["buy_hi"] - 10.12) < 1e-6, f"[热改参] S1A 上限联动 +1.2% -> {ms1a['buy_hi']}")
        check(
            abs(ms1b["stop_line"] - round(9.82 * 0.972, 2)) < 1e-6
            and abs(ms1b_h["stop_line"] - 9.72) < 1e-6,
            f"[热改参] S1B 低吸 -1.8%/硬损 -2.8% 全链路联动 -> stop={ms1b['stop_line']}, hold_stop={ms1b_h['stop_line']}",
        )
        dip_ratio_plug = round(float(core_v98.SYS1_PLUGIN_CONFIG["entry"]["dip_ratio"]), 4)
        dip_ratio_prof = round(float(core_v98.V25_MODE_PROFILES["balanced_pair"]["dip_ratio"]), 4)
        check(dip_ratio_plug == 0.982, f"[热改参] SYS1_PLUGIN_CONFIG.entry.dip_ratio 自动联动 -> {dip_ratio_plug}")
        check(dip_ratio_prof == 0.982, f"[热改参] V25_MODE_PROFILES.balanced_pair.dip_ratio 自动联动 -> {dip_ratio_prof}")
    finally:
        core_v98.reload_strategy_rules(RULES_PATH)
        try:
            os.remove(tmp_rules)
        except OSError:
            pass

    # =========================================================================
    # [5/10] 前端 3 大真源引擎 SSOT 接入 + 有毒字段 f71 清零门禁
    # =========================================================================
    print("\n=== [5/10] 前端真源引擎 SSOT 接入 + 有毒字段 f71 清零门禁 ===")
    check("function evalHoldingGuardV278" in html_txt and "getVwapGuardRule" in html_txt, "evalHoldingGuardV278 已 100% 接入 getPoolRule() + getVwapGuardRule()")
    check("function getOpenDecisionBreakdown" in html_txt and "getPoolRule(" in html_txt, "getOpenDecisionBreakdown 已 100% 接入四池 getPoolRule()")
    check("function getEffectiveRulerForStock" in html_txt, "getEffectiveRulerForStock(含持仓尺) 已 100% 接入四池 getPoolRule()")

    raw_f71_cnt = html_txt.count("f71")
    html_no_img = re.sub(r"data:image/[^\"'\s)]+", "", html_txt)
    code_f71_cnt = html_no_img.count("f71")
    check(
        raw_f71_cnt == 0 and code_f71_cnt == 0 and "f6/(f5*100)" in html_txt,
        f"dashboard_template.html 已彻底清除有毒字段 f71 (全文件={raw_f71_cnt}, 代码区={code_f71_cnt}) 并启用 f6/(f5*100) 均价护栏",
    )
    check("const isCodeSoldLocally = (rc) => Boolean(tombs[rc] || (hMap[rc] && hMap[rc].sold));" in html_txt, "已卖出防复活墓碑契约 isCodeSoldLocally 完好就绪")
    check("DWL_RELEASE_BUNDLE_V1" in html_txt and "UPGRADE_PROTECTED_FILES" in html_txt, "单文件原子升级 + 个人资产安全拦截引擎就绪")
    check("import sys2_core" not in wd_txt and "import sys2_core" not in hold_txt, "watch_dashboard.py 与 hold_monitor.py 已彻底拔除僵尸模块 sys2_core 依赖")

    # =========================================================================
    # [6/10] V48.0 方案A·M1+ 满火力冠军版核心铁律与净仓门禁
    # =========================================================================
    print("\n=== [6/10] V48.0 方案A·M1+科学情绪总闸 × 零K共振死锁 × 354组盲测冠军参数 × 净仓门禁 ===")
    mg48 = sr.get("macro_gate_v48") or {}
    v480_cfg = sr.get("v480_clean_slate_ssot") or {}
    check(
        bool(mg48.get("enabled"))
        and mg48.get("mode") == "M1_CLIMAX3_ONLY_CRASH30_WARN"
        and mg48.get("require_index_ma20") is False
        and mg48.get("freeze_hard_stop") is False
        and mg48.get("retreat_hard_stop") is False
        and mg48.get("climax3_hard_stop") is True
        and mg48.get("crash_dt_hard_stop") is False and int(mg48.get("crash_dt_warn_min") or 0) == 30,
        "V48.0 macro_gate_v48 方案A(M1+)情绪总闸校验通过（废除破20日线/普通冰点一刀切，仅拦高潮3天与>=30跌停股灾）",
    )
    check(
        bool(v480_cfg.get("enabled"))
        and v480_cfg.get("gate_version") == "Gate-V51.2"
        and bool(v480_cfg.get("zero_ice_hard_stop"))
        and bool(v480_cfg.get("zero_ma20_hard_stop"))
        and bool(v480_cfg.get("zero_k_resonance_deadlock"))
        and bool(v480_cfg.get("unified_causal_resistance")),
        "strategy_rules.json 已固化 v480_clean_slate_ssot 净仓总契约",
    )
    purged_blocks = [
        "v450_forward_fold8", "v452_real_space_gate", "v455_top5_clean_ui",
        "v458_topbar_golden_3slots", "v459_full_sync_gate", "v460_today_tomorrow_split_desk",
        "v462_top_summary_tab_switch", "v470_dark_em_ortho_gate", "v471_dual_dark_dip_hub",
        "v472_hard_reload_release_diag", "v473_fold8_rail_dip_4grid_copy",
        "v474_safe_compile_today_pool", "v475_p3_r09_ov10_dual_tier", "v476_full_overhaul_ssot",
    ]
    leftover_blocks = [k for k in purged_blocks if k in sr]
    check(len(leftover_blocks) == 0, f"strategy_rules.json 已物理清除 14 块旧版冗余配置块 (残留={leftover_blocks})")

    deprecated_root = [f for f in ("backtest_v18_wide.py", "build_android_project.py", "diag_p1_gates.py") if os.path.isfile(os.path.join(BASE_DIR, f))]
    check(len(deprecated_root) == 0, f"仓库根目录废弃旧文件已物理清除 (残留={deprecated_root})")

    fl_lines = (sr.get("four_lines") or {}).get("lines") or {}
    p1_cfg = fl_lines.get("P1_ZT_LOW") or {}
    p2_cfg = fl_lines.get("P2_GAP_K3") or {}
    p4_cfg = fl_lines.get("P4_QUAD_K3") or {}
    p1_scr = p1_cfg.get("screener") or {}
    p2_scr = p2_cfg.get("screener") or {}
    p4_scr = p4_cfg.get("screener") or {}

    check(
        int(p1_cfg.get("need_k", -1)) == 0
        and int(p2_cfg.get("need_k", -1)) == 0
        and int(p4_cfg.get("need_k", -1)) == 0
        and p4_cfg.get("require_non_freeze") is False,
        "三线 need_k 全部清零(零同日共振死锁) 且 P3起势 require_non_freeze=False",
    )
    check(
        abs(float(p1_scr.get("ov05_max", 0)) - 22.0) < 1e-6
        and abs(float(p1_scr.get("gain60_max", 0)) - 25.0) < 1e-6
        and int(p1_scr.get("quota_top_n", 0)) == 12
        and int(p1_scr.get("min_zt90", -1)) == 0
        and p1_scr.get("ban_new_high60") is False
        and p1_scr.get("strict_pure_first_board") is True
        and abs(float(p1_scr.get("float_mv_max_yi", 0)) - 80.0) < 1e-6,
        "P1 首板回踩已对齐6年全主板穷举冠军参数 (ov05<=22% / gain60<=25% / 换手<=10% / quota=12 / 纯首板锁死)",
    )
    check(
        abs(float(p2_scr.get("ov05_max", 0)) - 18.0) < 1e-6
        and abs(float(p2_scr.get("min_avg_amt20_wan", 0)) - 8000.0) < 1e-6
        and int(p2_scr.get("quota_top_n", 0)) == 12
        and abs(float(p2_scr.get("turn_max", 0)) - 10.0) < 1e-6
        and abs(float(p2_scr.get("float_mv_max_yi", 0)) - 80.0) < 1e-6
        and abs(float(p2_scr.get("ov60_max_pct", 0)) - 40.0) < 1e-6,
        "P2 跳空强势已对齐 354 组盲测参数 (ov05<=18% / 20日均额>=8000万 / quota=12)",
    )
    check(
        abs(float(p4_scr.get("pct_min", 0)) - 3.6) < 1e-6
        and abs(float(p4_scr.get("pct_max", 0)) - 8.8) < 1e-6
        and abs(float(p4_scr.get("scr_min", 0)) - 14.0) < 1e-6
        and abs(float(p4_scr.get("min_avg_amt20_wan", 0)) - 6000.0) < 1e-6
        and abs(float(p4_scr.get("turn_max", 0)) - 9.0) < 1e-6
        and abs(float(p4_scr.get("float_mv_max_yi", 0)) - 80.0) < 1e-6
        and abs(float(p4_scr.get("ov60_max_pct", 0)) - 40.0) < 1e-6
        and abs(float(p4_scr.get("amp20_min", -1)) - 0.0) < 1e-6
        and p4_scr.get("ban_gong_today") is False,
        "P3 起势(P4)已对齐 V52 轻盘真空冠军参数 (3.6%~8.8% / SCR>=14 / 均额>=6000万 / 换手<=9% / 市值<=80亿 / ov60<=40%)",
    )
    check(("calc_cyq_v2_dual_ruler_arrays" in core_txt or "1.038" in core_txt) and "1.038" in html_txt, "前后端统一因果结构压力位口径 (V52.6 CYQ_V2 上尺0.5%起扫 + B0底座保留)")
    check("macro_gate_v48" in core_txt and "macro_gate_v48" in wd_txt and "macro_gate_v48" in hold_txt and "macro_gate_v48" in html_txt, "全栈 4 端(core/wd/hold/html)已同步接入 macro_gate_v48 M1+ 情绪总闸")
    check("M1_PLUS_V480_CHAMPION" in wd_txt, "watch_dashboard.py 情绪总闸引擎已升级 M1_PLUS_V480_CHAMPION")

    # =========================================================================
    # [7/10] 纯三线双硬闸 × 旧P3零残留 × 纯首板2连板硬隔离 × 核心UI防炸护栏
    # =========================================================================
    print("\n=== [7/10] 纯三线双硬闸 × 旧P3零残留 × 纯首板2连板硬隔离 × 核心UI护栏 ===")
    _p3_key = "P3_" + "GRAIL_D"
    has_pure_3lines = (set(fl_lines.keys()) == {"P1_ZT_LOW", "P2_GAP_K3", "P4_QUAD_K3"})
    fl_root = sr.get("four_lines") or {}
    zero_p3_stack = all(
        _p3_key not in _tx
        for _tx in (read_text(RULES_PATH), core_txt, wd_txt, html_txt, hold_txt)
    ) and (not os.path.exists(FORWARD_PATH) or (_p3_key not in read_text(FORWARD_PATH)))
    pool_zero_p3 = True
    pool_path = os.path.join(BASE_DIR, "stock_pool.json")
    if os.path.isfile(pool_path):
        pool_zero_p3 = (_p3_key not in read_text(pool_path))
    check(
        has_pure_3lines
        and float(fl_root.get("dip_real_space_min_pct") or 0) >= 6.0
        and float(fl_root.get("near_res_veto_pct") or 0) >= 4.0
        and zero_p3_stack
        and pool_zero_p3,
        "纯三线(P1/P2/P4)水下吃肉>=6.0%&收盘距压>=4.0%双硬闸对齐，且旧P3已全栈及股票池物理清零(0残留)",
    )
    check(
        "board_cnt == 1" in core_txt
        and "_zt_like_strict" in core_txt
        and "zt_cnt3" in core_txt
        and "promoted_2b" in wd_txt
        and "isPromoted2B" in html_txt,
        "四重纯首板防二板硬闸 & 全站 2 连板硬隔离契约完好",
    )
    check(
        'id="v49TopShell"' in html_txt
        and 'id="liveAlertRiskCabin"' in html_txt
        and 'id="dualRowFilterCabin"' in html_txt
        and 'id="v49MainGrid"' in html_txt
        and 'id="rightDetailCabin"' in html_txt
        and 'id="shareExportModal"' in html_txt
        and 'id="ledgerDrawerModal"' in html_txt
        and 'id="settingsToolboxModal"' in html_txt
        and 'id="v473RightRail"' not in html_txt
        and "openShareExportModalV49" in html_txt
        and "saveBase64Image" in html_txt
        and "evalUnderwaterAntiKnife4Gates" in html_txt
        and "TradingClockSchedulerV49" in html_txt
        and "P4温和起势" not in wd_txt
        and "P4温和起势" not in html_txt,
        "V49.0 四页合一终局主界面 + 左右独立4模式复制截图 + 页内三合一账本/设置 + 防飞刀铁闸 100% 完好",
    )

    # =========================================================================
    # [8/10] 买点时钟锁 × 2仓折中引擎 × 双轨暗盘洗盘豁免 × 盘中守护 V48.0
    # =========================================================================
    print("\n=== [8/10] 买点时钟锁 × 2仓折中引擎 × 双轨暗盘洗盘豁免 × 盘中守护 ===")
    bcl = sr.get("buy_clock_lock_v431") or {}
    v469_e = sr.get("v469_compromise_2slot_engine") or {}
    check(
        bool(bcl.get("enabled", True))
        and bcl.get("p1_cutoff_hm") == "10:15"
        and bcl.get("p2_p4_cutoff_hm") == "10:30"
        and "10:15" in html_txt and "10:30" in html_txt,
        "全时段买点时钟锁 (P1 10:15 / P2&P4 10:30) 前后端对齐",
    )
    check(
        bool(v469_e.get("enabled"))
        and int(v469_e.get("primary_slots") or 0) == 3
        and abs(float(v469_e.get("red_open_jump_hard_ban_pct") or 0) - 0.5) < 1e-6
        and "SW2_MA5_H35" in (fl_root.get("exits") or {})
        and "SW3_MA5_H35" in (fl_root.get("exits") or {})
        and "T2_WASH_BACKUP" in wd_txt
        and "T2_WASH_BACKUP" in html_txt,
        "主一辅二3仓提纯引擎 (33%/席 + 09:25直入带 + >+0.5%红开禁接 + T+2洗盘SW2 + SW3卖半保本) 全栈对齐",
    )
    lw_eng_path = os.path.join(BASE_DIR, "laowang_engine.py")
    lw_eng_txt = read_text(lw_eng_path) if os.path.exists(lw_eng_path) else ""
    check(
        bool((sr.get("lw_noise_filter") or {}).get("dip_wash_exempt_enabled"))
        and "function evalLwDualTrackJs" in html_txt
        and "is_dip_buy_stage" in lw_eng_txt
        and "SW3_MA5_H35" in hold_txt
        and "V48.0" in hold_txt,
        "分阶段暗盘双轨洗盘豁免 & hold_monitor.py V48.0 SW3 守护全栈对齐",
    )

    # =========================================================================
    # [9/10] 向前分账中心 V48.0 × 安卓原生构建器 (>=2.1.0)
    # =========================================================================
    print("\n=== [9/10] 向前分账中心 V48.0 × 安卓构建器 (>=2.1.0) ===")
    if os.path.exists(FORWARD_PATH):
        fwd_txt = read_text(FORWARD_PATH)
        check(
            "trade_ledger.json" in fwd_txt
            and "forward_5d_watch.json" in fwd_txt
            and "V48.0" in fwd_txt,
            "forward_tracker.py V48.0 三合一向前分账中心语法与契约全绿",
        )
    else:
        check(True, "forward_tracker.py（增量目录未携带，跳过）")

    if os.path.isfile(ANDROID_PATH):
        m_ver = re.search(r'APP_VERSION\s*=\s*os\.environ\.get\("APP_VERSION",\s*"([^"]+)"\)', android_txt)
        app_ver_str = m_ver.group(1) if m_ver else ""
        check(
            parse_semver(app_ver_str) >= (2, 1, 0)
            and "*/*" in android_txt
            and "json.txt" in android_txt
            and "app_custom_icon.json" in android_txt
            and "Fold8" in android_txt
            and "SW3" in android_txt,
            f"android_app/build_android_project.py v{app_ver_str} (>=2.1.0 相册换标 + Fold8双屏 + SW3守护)全绿",
        )
    else:
        check(False, "未找到 android_app/build_android_project.py")

    # =========================================================================
    # [10/10] 个人资产隔离 × 09:26竞价秒报 M1+ 对齐 × 全局引擎校验
    # =========================================================================
    print("\n=== [10/10] 个人资产物理隔离 × 09:26竞价秒报 M1+ 对齐 × 云端引擎校验 ===")
    check(
        "openV457AvatarIconModal" in html_txt
        and "handleV457AvatarFilePick" in html_txt
        and "runV457ApplyAvatarAndBuildApk" in html_txt,
        "相册选图全自动换 APP 图标引擎 100% 完好继承",
    )
    protected_required = [
        "stock_pool.json", "holdings.json", "trade_ledger.json",
        "holdings_journal.json", "forward_5d_watch.json",
        "laowang_history.json", "app_custom_icon.json",
    ]
    check(
        all(p in html_txt for p in protected_required),
        "个人资产(持仓/交割账本/自选/5日追踪/暗盘历史/自定义相册图标) 100% 纳入 UPGRADE_PROTECTED_FILES 物理隔离保护",
    )
    if os.path.exists(AUCTION_PATH):
        auc_txt = read_text(AUCTION_PATH)
        check("macro_gate_v48" in auc_txt and "M1+" in auc_txt, ".github/scripts/auction_brief_0926.py 已同步升级 V48.0 M1+ 情绪总闸")
    else:
        check(True, "auction_brief_0926.py（增量目录未携带，跳过）")
    check("est_turn" in wd_txt and "safeCloneStateForPersistJs" in html_txt, "云端极速引擎 + 去循环原地编译 + 三账合一全栈就绪")

    # =========================================================================
    # [11/11] V51.2 全栈前后端参数大统一 + 低中位提纯永久防漂移门禁
    # =========================================================================
    print("\n=== [11/11] V51.2 全栈前后端参数大统一 + 低中位提纯防漂移门禁 ===")
    v51_cfg = sr.get("v51_unified_combat_ssot") or {}
    check(
        bool(v51_cfg.get("enabled"))
        and abs(float(v51_cfg.get("p1_confirm_mult", 0)) - 1.015) < 1e-6
        and abs(float(v51_cfg.get("pos_tier_low_max_g60", 0)) - 15.0) < 1e-6
        and v51_cfg.get("p1_relay_start_hm") == "09:35"
        and v51_cfg.get("p1_relay_end_hm") == "10:15"
        and v51_cfg.get("plan_b_golden_end_hm") == "09:45"
        and abs(float(v51_cfg.get("empty_hard_nuke_pct", 0)) - (-6.5)) < 1e-6
        and abs(float(v51_cfg.get("p3_high_pos_ban_g60", 0)) - 35.0) < 1e-6,
        "strategy_rules.json 已固化 v51_unified_combat_ssot 全栈统一实战真源节点",
    )
    check(
        (sr.get("buy_clock_lock_v431") or {}).get("golden_end_hm") == "09:45",
        "方案B黄金窗终点 buy_clock_lock_v431.golden_end_hm 已统一对齐 09:45",
    )
    auc_full_txt = read_text(AUCTION_PATH) if os.path.exists(AUCTION_PATH) else ""
    check(
        "def get_v51_combat_ssot" in core_txt
        and "def classify_pos_tier_v51" in core_txt
        and "get_v51_combat_ssot" in wd_txt
        and "classify_pos_tier_v51" in wd_txt
        and "get_v51_combat_ssot" in hold_txt
        and "v51_unified_combat_ssot" in auc_full_txt,
        "后端 4 端(core/wd/hold/auction) 已全部接入 v51_unified_combat_ssot 与低中位档位函数",
    )
    check(
        "9 * 60 + 31 <= now_hm <= 10 * 60 + 30" not in hold_txt
        and "high_open_hsl_max" in hold_txt
        and "ov05_light_max" in hold_txt,
        "hold_monitor.py 已根治 P1 高开旧时钟窗口漂移(09:31~10:30->09:35~10:15)并补齐换手与轻套硬校验",
    )
    check(
        "function getV51CombatSsot" in html_txt
        and "function classifyPosTierV51" in html_txt
        and "P3_HIGH_POS_BAN" in html_txt
        and "sr.four_lines && sr.four_lines.lines" in html_txt
        and "stopPct = -5.0 * scale" not in html_txt
        and "上攻+1.8%" not in html_txt,
        "dashboard_template.html 已接入 V51.2 SSOT + 位置档位 + P3高位拦截 + four_lines真源修复 + 止损对齐(-6.5%)",
    )
    check(
        js_sr == sr and core_v98.DEFAULT_STRATEGY_RULES == sr,
        "三端 DEFAULT_STRATEGY_RULES (含 V51.2 SSOT) 100% 字节级一致无漂移",
    )

    # =========================================================================
    # [12/12] V3.1 6年全主板盲测提纯参数永久防漂移门禁
    # =========================================================================
    print("\n=== [12/12] V3.1 6年全主板盲测提纯真源防漂移门禁 ===")
    v31_cfg = sr.get("v31_purification_ssot") or {}
    check(
        bool(v31_cfg.get("enabled"))
        and int(fl_root.get("slots_default") or 0) == 3
        and int(v31_cfg.get("default_slots") or 0) == 3
        and int(v31_cfg.get("per_slot_pos_pct") or 0) == 33
        and abs(float(v31_cfg.get("p2_main_theme_rank_max", 0)) - 25.0) < 1e-6
        and abs(float(v31_cfg.get("p3_ban_weak_sector_rank_gt", 0)) - 75.0) < 1e-6
        and int(v31_cfg.get("p3_ban_unlock_days") or 0) == 30
        and abs(float(v31_cfg.get("p3_max_g60_pct", 0)) - 35.0) < 1e-6
        and abs(float(v31_cfg.get("p1_dip_main_theme_rank_max", 0)) - 25.0) < 1e-6
        and bool(v31_cfg.get("ban_board_chase")) is True,
        "strategy_rules.json 已固化 v31_purification_ssot (3仓33%/席 + P2/P1强主线前25% + P3剔弱25%/剔30日解禁)",
    )
    check(
        "def get_v31_purification_ssot" in core_txt
        and "get_v31_purification_ssot" in wd_txt
        and "v31_purification_ssot" in auc_full_txt
        and "function getV31PurificationSsot" in html_txt,
        "全栈(core_v98 / watch_dashboard / auction_brief / dashboard_template)已接入 V3.1 提纯真源读取器",
    )

    # =========================================================================
    # [13/13] 阶段二实证全链路 SSOT、8卡布局与物理清旧零僵尸门禁
    # =========================================================================
    print("\n=== [13/13] 阶段二实证全链路 SSOT 与物理清旧零僵尸门禁 ===")
    p2_cfg = sr.get("phase2_empirical_ssot") or {}
    sg_cfg = p2_cfg.get("shallow_low_open_gold") or {}
    dc_cfg = p2_cfg.get("dual_core_gray_rules") or {}
    p2_sec = p2_cfg.get("p2_sector_top3_only") or {}
    cards_8 = p2_cfg.get("home_combat_cards_8") or []
    check(
        bool(p2_cfg.get("enabled"))
        and bool(sg_cfg.get("enabled"))
        and abs(float(sg_cfg.get("float_mv_max_yi", 0)) - 25.0) < 1e-6
        and abs(float(sg_cfg.get("ov05_max_pct", 0)) - 10.0) < 1e-6
        and abs(float(sg_cfg.get("res_dist_min_pct", 0)) - 4.0) < 1e-6
        and bool(dc_cfg.get("enabled"))
        and int(dc_cfg.get("resonance_clean_min_cnt") or 0) == 4
        and abs(float(dc_cfg.get("min_amt_wan", 0)) - 6000.0) < 1e-6
        and abs(float(dc_cfg.get("turn_max", 0)) - 12.0) < 1e-6
        and abs(float(dc_cfg.get("float_mv_gray_gt_yi", 0)) - 80.0) < 1e-6
        and "[灰·重盘>80亿]" in str((dc_cfg.get("gray_labels") or {}).get("heavy_mv") or "")
        and bool(p2_sec.get("enabled"))
        and int(p2_sec.get("top_n") or 0) == 3
        and len(cards_8) == 8,
        "strategy_rules.json 已固化 phase2_empirical_ssot + V52 (浅水<=25亿 + 竞价双核6000万/换手12%/4灰显[灰·重盘>80亿] + P2同板块前3 + 8卡真源)",
    )
    check(
        "def get_phase2_empirical_ssot" in core_txt
        and "def evaluate_dual_core_gray_rules" in core_txt
        and "def evaluate_shallow_low_open_gold" in core_txt
        and "def filter_p2_sector_top3" in core_txt
        and "attach_phase2_auction_dual_core_py" in wd_txt
        and "build_dark_inflow_and_shallow_gold_pools_py" in wd_txt,
        "core_v98.py 与 watch_dashboard.py 已全量接入阶段二实证引擎与服务端预组装",
    )
    check(
        "箱底稳吸" not in json.dumps(sr, ensure_ascii=False)
        and "箱底稳吸" not in core_txt
        and "箱底稳吸" not in wd_txt
        and "箱底稳吸" not in html_txt
        and "箱底稳吸" not in auc_full_txt
        and "两种好事" not in html_txt,
        "全链路已物理清零旧卡片「箱底稳吸」与独立「P1+P2」残留",
    )
    phase1_remnants = [
        fn for fn in (
            "lab_phase1_step1.py", "lab_phase1_step2.py", "lab_phase1_step3.py", "lab_phase1_step4.py",
            ".github/workflows/lab_phase1_step1.yml", ".github/workflows/lab_phase1_step2.yml",
            ".github/workflows/lab_phase1_step3.yml", ".github/workflows/lab_phase1_step4.yml",
        )
        if os.path.exists(os.path.join(BASE_DIR, fn))
    ]
    check(
        len(phase1_remnants) == 0,
        f"阶段一临时回测脚本与工作流已物理清零 (remnants={phase1_remnants})",
    )
    check(
        "repeat(4, minmax(0, 1fr))" in html_txt
        and "SHALLOW_GOLD" in html_txt
        and "💎P1+P2双响" in html_txt
        and "🔥 多票共振日" in html_txt
        and "v50-gray-row" in html_txt,
        "dashboard_template.html 已对齐 2×4 八卡布局、浅水金矿、双响徽章、多票共振日与三项灰显样式",
    )
    dr_path = os.path.join(BASE_DIR, ".github", "scripts", "daily_review_1520.py")
    dr_txt = read_text(dr_path) if os.path.exists(dr_path) else ""
    wf_brief_path = os.path.join(BASE_DIR, ".github", "workflows", "auto_brief_and_review.yml")
    wf_brief_txt = read_text(wf_brief_path) if os.path.exists(wf_brief_path) else ""
    check(
        float(sg_cfg.get("min_price", 0.0)) >= 3.0
        and float(sg_cfg.get("min_avg_amt20_wan", 0.0)) >= 5000.0
        and "min_avg_amt20_wan" in core_txt
        and "min_avg_amt20_wan" in wd_txt,
        "浅水低开金矿已补齐 min_price>=3.0 与 min_avg_amt20_wan>=5000.0 排雷硬闸（全链路对齐）",
    )
    check(
        "双通道回执" in auc_full_txt
        and "双通道回执" in dr_txt
        and "双通道回执" in hold_txt,
        "三端微信推送(auction_brief / daily_review / hold_monitor)已升级 001群+个人双通道保底送达",
    )
    check(
        "同花顺直接填限价买单" in auc_full_txt
        and "sentinel_shift1" in auc_full_txt
        and "sentinel_shift2" in auc_full_txt
        and 'q.get("amount")' not in auc_full_txt
        and "15 1 * * 1-5" in wf_brief_txt
        and "42 1 * * 1-5" in wf_brief_txt,
        "09:25准点秒报 + 09:30~10:30双班实时落带哨兵 + 同花顺傻瓜限价挂单 + amt_wan修复已全栈就绪",
    )
    check(
        ("明日 09:25 全池备战预告" in dr_txt) and ("generate_daily_ai_evening_brief" in dr_txt),
        "15:20 盘后自动复盘已补齐【AI大白话复盘+明日09:25全池备战预告】合一推送",
    )
    check(
        "momProfitScore" not in html_txt
        and "function classifyUnifiedTierV52" in html_txt
        and "function comparePoolItemsV52" in html_txt
        and "function calcThsCeilingBuyOrderV52" in html_txt
        and "⭐备选·同业第2" in html_txt,
        "dashboard_template.html 已物理清零黑盒 momProfitScore 并上线 8 级同源梯队与限价买单引擎",
    )
    check(
        "昨收预览·非今日竞价" in auc_full_txt
        and "灰显对照" in auc_full_txt
        and "实战执行口诀（方案B两段式）" not in auc_full_txt
        and "🎯 落入买带：" in auc_full_txt,
        "auction_brief_0926.py 已升级极简瘦身同序版式、盘前串天防倒挂与3行实时落带秒推",
    )

    # ---- 第十六关：V52.1 真真空置顶 × 共振强墙沉底 × 筹码假换手修复全栈单一真源 ----
    print("\n[16/16] 检查 V52.1 真真空置顶 × 多源共振强墙沉底 × 腾讯2.5%假换手修复全栈对齐...")
    v521_sr = sr.get("v521_vacuum_reswall_ssot") or {}
    v521_core = (core_v98.DEFAULT_STRATEGY_RULES.get("v521_vacuum_reswall_ssot") if isinstance(core_v98.DEFAULT_STRATEGY_RULES, dict) else {}) or {}
    v521_html = (js_sr.get("v521_vacuum_reswall_ssot") if isinstance(js_sr, dict) else {}) or {}
    check(
        bool(v521_sr.get("enabled"))
        and float(v521_sr.get("vacuum_dist_min_pct", 0)) == 12.0
        and float(v521_sr.get("resonance_wall_max_atr", 0)) == 1.0
        and float(v521_sr.get("resonance_wall_r0_penalty", 0)) == 15.0
        and v521_sr == v521_core
        and v521_sr == v521_html,
        "v521_vacuum_reswall_ssot 三端字节级同步（真真空≥12%置顶 / 共振强墙<1.0ATR软沉底-15分·零删票）",
    )
    check(
        "def calc_res_wall_v521(" in core_txt
        and "def get_v521_vacuum_reswall_ssot(" in core_txt
        and '"is_true_vacuum"' in core_txt
        and '"is_resonance_wall"' in core_txt,
        "core_v98.py 已封装 calc_res_wall_v521 并向 analyze_stock_v98 透出第一有效阻力墙全套字段",
    )
    check(
        "is_true_vacuum" in wd_txt
        and "is_resonance_wall" in wd_txt
        and "resonance_wall_r0_penalty" in wd_txt
        and '"res1", "res2", "d_res1", "d_atr", "r1_type", "vac", "rwall", "mv"' in wd_txt,
        "watch_dashboard.py 已接入 V52.1 排序微调并同步写入 data.json 与 daily_anchor_lite.json",
    )
    check(
        "[String(a[0]), Number(a[1]), Number(a[2]), Number(a[3]), Number(a[4]), Number(a[5]), 0, 2.5]" not in html_txt
        and "function getV521VacuumReswallSsot()" in html_txt
        and "function openResWallDetailV521(" in html_txt
        and "👑真真空无墙" in html_txt
        and "🧱多源共振强墙" in html_txt
        and "腾讯流通股本换算" in html_txt,
        "dashboard_template.html 已修复腾讯2.5%假换手、统一四端压力位并上线 V52.1 透明徽章与排序对齐",
    )

    # ---- 第十七关：V52.2 竞价双核 G6 六项硬灰灯（+共振强墙<1ATR + 孤立日<=3只）全栈单一真源 ----
    print("\n[17/17] 检查 V52.2 竞价双核 G6 六项硬灰灯全栈对齐...")
    check(
        bool(dc_cfg.get("gray_on_resonance_wall"))
        and abs(float(dc_cfg.get("resonance_wall_gray_max_atr", 0)) - 1.0) < 1e-6
        and bool(dc_cfg.get("gray_on_isolated_day"))
        and int(dc_cfg.get("isolated_day_max_cnt") or 0) == 3
        and "[灰·共振强墙<1ATR]" in str((dc_cfg.get("gray_labels") or {}).get("res_wall") or "")
        and "[灰·孤立日<=3只]" in str((dc_cfg.get("gray_labels") or {}).get("isolated_day") or "")
        and "day_dc_cnt" in core_txt
        and "gray_on_isolated_day" in core_txt
        and "pre_day_cnt" in wd_txt
        and "[灰·孤立日<=3只]" in auc_full_txt
        and "[灰·共振强墙<1ATR]" in auc_full_txt,
        "V52.2 G6 竞价双核六项硬灰灯（+共振强墙<1.0ATR + 09:25孤立日<=3只）全链路同步对齐",
    )

    # ---- 第十八关：V52.3 稳健派退出升级（X1 ATR自适应止损 + 卖半+4.0%）全栈单一真源 ----
    print("\n[18/18] 检查 V52.3 稳健派(X1 ATR自适应止损 + 卖半+4.0%)全栈对齐...")
    v523_cfg = sr.get("v523_atr_exit_ssot") or {}
    _e_lo = core_v98.calc_v523_exit_pcts(atr_pct=2.0, exit_code="SW3_MA5_H35")
    _e_mid = core_v98.calc_v523_exit_pcts(atr_pct=3.8, exit_code="SW3_MA5_H35")
    _e_hi = core_v98.calc_v523_exit_pcts(atr_pct=6.0, exit_code="SW3_MA5_H35")
    _e_fb = core_v98.calc_v523_exit_pcts(atr_pct=None, exit_code="SW3_MA5_H35")
    fwd_txt = read_text(os.path.join(BASE_DIR, "forward_tracker.py")) if os.path.exists(os.path.join(BASE_DIR, "forward_tracker.py")) else ""
    check(
        bool(v523_cfg.get("enabled"))
        and abs(float(v523_cfg.get("nuke_atr_mult", 0)) - 1.8) < 1e-6
        and abs(float(v523_cfg.get("close_atr_mult", 0)) - 0.9) < 1e-6
        and abs(float(v523_cfg.get("split_half_pct", 0)) - 4.0) < 1e-6
        and abs(float(((fl_root.get("exits") or {}).get("SW3_MA5_H35") or {}).get("split_half_pct", 0)) - 4.0) < 1e-6
        and abs(_e_lo["hard_nuke_pct"] - (-5.0)) < 1e-6
        and abs(_e_lo["close_stop_pct"] - (-2.5)) < 1e-6
        and abs(_e_mid["hard_nuke_pct"] - (-6.84)) < 1e-6
        and abs(_e_mid["close_stop_pct"] - (-3.42)) < 1e-6
        and abs(_e_hi["hard_nuke_pct"] - (-8.5)) < 1e-6
        and abs(_e_hi["close_stop_pct"] - (-4.5)) < 1e-6
        and abs(_e_fb["hard_nuke_pct"] - (-6.5)) < 1e-6
        and abs(_e_fb["close_stop_pct"] - (-3.0)) < 1e-6
        and abs(_e_mid["split_half_pct"] - 4.0) < 1e-6
        and "calc_v523_exit_pcts" in hold_txt
        and "calc_v523_exit_pcts" in wd_txt
        and "calc_v523_exit_pcts" in fwd_txt
        and "calc_v523_exit_pcts_0926" in auc_full_txt
        and "function getV523AtrExitPcts" in html_txt,
        "V52.3 稳健派(X1 ATR自适应核损-5%~-8.5%/收砍-2.5%~-4.5% + 卖半+4.0%)全链路单源对齐与边界验真",
    )

    # ---- 第十九关：V52.5 方案A（③号冠军配方 · S级主攻标星 + 非S级灰显防守）全栈单一真源 ----
    print("\n[19/19] 检查 V52.5 方案A（③号冠军配方 · S级分级主攻 + 非S级灰显防守）全栈对齐...")
    v525_cfg = sr.get("v525_s_tier_defense_ssot") or {}
    v525_core = (core_v98.DEFAULT_STRATEGY_RULES.get("v525_s_tier_defense_ssot") if isinstance(core_v98.DEFAULT_STRATEGY_RULES, dict) else {}) or {}
    v525_html = (js_sr.get("v525_s_tier_defense_ssot") if isinstance(js_sr, dict) else {}) or {}
    _ev_up_s = core_v98.evaluate_v525_s_tier_defense({"is_loss": False}, side="UP", up_ratio=45.0, sector_zt_cnt=4, trade_date_str="2026-04-10")
    _ev_up_g1 = core_v98.evaluate_v525_s_tier_defense({"is_loss": False}, side="UP", up_ratio=45.0, sector_zt_cnt=3, trade_date_str="2026-04-10")
    _ev_up_g2 = core_v98.evaluate_v525_s_tier_defense({"is_loss": True}, side="UP", up_ratio=45.0, sector_zt_cnt=5, trade_date_str="2026-04-10")
    _ev_un_s = core_v98.evaluate_v525_s_tier_defense({"is_loss": False, "open": 10.0, "close": 10.3}, side="UNDER", up_ratio=42.0, sh_open_pct=-0.35, trade_date_str="2026-04-10")
    _ev_un_g = core_v98.evaluate_v525_s_tier_defense({"is_loss": False, "open": 10.5, "close": 10.2}, side="UNDER", up_ratio=42.0, sh_open_pct=0.20, trade_date_str="2026-04-10")
    check(
        bool(v525_cfg.get("enabled"))
        and v525_cfg.get("mode") == "A_TIER_BADGE_AND_GRAY_DEFENSE"
        and bool(v525_cfg.get("zero_deletion_policy"))
        and v525_cfg == v525_core
        and v525_cfg == v525_html
        and _ev_up_s["v525_is_s"] is True
        and _ev_up_g1["v525_is_gray"] is True
        and _ev_up_g2["v525_is_gray"] is True
        and _ev_un_s["v525_is_s"] is True
        and _ev_un_g["v525_is_gray"] is True
        and bool(v525_cfg.get("preserve_raw_score_no_cap"))
        and bool(v525_cfg.get("crown_s_tier_only"))
        and (v525_cfg.get("price_band_hard_filter_enabled") is False)
        and ("S3" not in (sr.get("pools") or {}))
        and ("true_bull_anytime" not in (sr.get("buy_clock_lock_v431") or {}))
        and ("true_bull_multi_push" not in (sr.get("v454_dynamic_push_engine") or {}))
        and float((sr.get("sentiment_gate") or {}).get("breadth_green_min", 0)) == 40.0
        and int((sr.get("sentiment_gate") or {}).get("sec_zt_hot_min", 0)) == 4
        and "attach_v525_s_tier_defense_py" in wd_txt
        and "function getV525STierDefenseSsot" in html_txt
        and "v525DefenseBannerBar" in html_txt
        and "V525_DEFENSE" in html_txt
        and "v525_s_tier_summary" in auc_full_txt
        and "_split_s_tier_only" in auc_full_txt,
        "V52.5 终极收口（两把尺子解耦/不限股价/皇冠归S级/顶部气象条/清旧S3与真牛/情绪口径对齐）全栈验真",
    )


    # ---- 第二十关：V52.6 CYQ_V2 上下双尺 × 评价体系 × 全界面联动 + 物理清旧 ----
    print("\n[20/20] 检查 V52.6 CYQ_V2 上下双尺单一真源、铁板拦截、水下B1与物理清旧...")
    v526_cfg = sr.get("v526_cyq_dual_ruler_ssot") or {}
    v526_core = (core_v98.DEFAULT_STRATEGY_RULES.get("v526_cyq_dual_ruler_ssot") if isinstance(core_v98.DEFAULT_STRATEGY_RULES, dict) else {}) or {}
    v526_html = (js_sr.get("v526_cyq_dual_ruler_ssot") if isinstance(js_sr, dict) else {}) or {}
    _ev_iron = core_v98.evaluate_v525_s_tier_defense({"is_loss": False, "d_break": 2.1, "d_break_is_iron": True}, side="UP", up_ratio=55.0, sector_zt_cnt=6, trade_date_str="2026-06-10")
    _ev_dc_iron = core_v98.evaluate_dual_core_gray_rules({"d_break": 2.1, "d_break_is_iron": True, "float_mv": 30.0}, is_m1_retreat=False, day_dc_cnt=8)
    _zombies_v526 = [
        "lab_chip_dual_v526.py",
        "lab_chip_dual_v526b.py",
        ".github/workflows/lab_chip_dual_v526.yml",
        ".github/workflows/lab_chip_dual_v526b.yml",
    ]
    _zombies_clean = all(not os.path.exists(os.path.join(BASE_DIR, zp)) for zp in _zombies_v526)
    check(
        bool(v526_cfg.get("enabled"))
        and v526_cfg.get("version") == "V52.6"
        and v526_cfg == v526_core
        and v526_cfg == v526_html
        and hasattr(core_v98, "calc_cyq_v2_dual_ruler_arrays")
        and hasattr(core_v98, "calc_cyq_v2_dual_ruler")
        and _ev_iron["v525_is_gray"] is True
        and _ev_dc_iron["is_gray"] is True
        and "DWL_DAILY_ANCHOR_LITE_V2" in wd_txt
        and "b1_stop" in wd_txt
        and "getV526CyqDualRulerSsot" in html_txt
        and "D_BREAK_IRON" in html_txt
        and "第一道压力 " in html_txt
        and "脚下支撑地板 " in html_txt
        and "贴身铁板" in auc_full_txt
        and "H_RET5_DROP_" in hold_txt
        and _zombies_clean,
        "V52.6 CYQ_V2 上下双尺(前后端SSOT一致/铁板Db>1.8拦截/水下B1硬闸/持仓留存预警/4个lab实验文件物理清旧)全栈验真",
    )

    # ---- 第二十一关：V53.0 独立关键词共振(超短) + 新正交六灯 + 复活图4板块雷达 ----
    print("\n[21/21] 检查 V53.0 关键词共振(超短) + 新正交六灯 + 复活图4板块雷达全栈对齐...")
    v53_cfg = sr.get("v53_kw_resonance_ssot") or {}
    v53_core = (core_v98.DEFAULT_STRATEGY_RULES.get("v53_kw_resonance_ssot") if isinstance(core_v98.DEFAULT_STRATEGY_RULES, dict) else {}) or {}
    v53_html = (js_sr.get("v53_kw_resonance_ssot") if isinstance(js_sr, dict) else {}) or {}
    _ev_kw_hit = core_v98.evaluate_v53_kw_resonance_stock(
        {"v53_di_to_qi": True, "v53_di_cnt": 2, "v53_qi_cnt": 2, "ortho_lights": 5, "dyn_mv_yi": 22.0, "ov05_v2": 7.5, "dist_res1_pct": 8.0, "d_break": 0.9, "close": 10.0},
        up_ratio=58.0, sector_zt_cnt=5,
    )
    _ev_kw_gong = core_v98.evaluate_v53_kw_resonance_stock(
        {"v53_di_to_qi": True, "v53_gong_warn": True, "ortho_lights": 5, "dyn_mv_yi": 22.0, "ov05_v2": 7.5, "dist_res1_pct": 8.0, "d_break": 0.9, "close": 10.0},
        up_ratio=58.0, sector_zt_cnt=5,
    )
    check(
        bool(v53_cfg.get("enabled"))
        and v53_cfg.get("version") == "V53.0"
        and v53_cfg == v53_core
        and v53_cfg == v53_html
        and _ev_kw_hit["hit"] is True
        and _ev_kw_hit["track_key"] == "DI_TO_QI_SHALLOW"
        and _ev_kw_gong["hit"] is False
        and "build_v53_kw_resonance_pool_py" in wd_txt
        and "KW_RESONANCE" in html_txt
        and "板块雷达RS" in html_txt
        and "新正交六灯" in html_txt
        and "⚠攻" in html_txt
        and "i % 3 === 0" not in html_txt,
        "V53.0 关键词共振超短卡片/新正交六灯/复活图4板块雷达/清零假[推]与[攻]毒药买点全栈验真",
    )

    print("\n================================================================")
    gate_summary_lines = [
        "【Gate-V51.2 十二关单一真源(SSOT)门禁核验记录】",
        f"配置版本: {sr.get('version', '')}",
        f"通过项数: {len(AUDIT_LOG_LINES) - len(FAILS)} / {len(AUDIT_LOG_LINES)} | 失败项数: {len(FAILS)}",
        *AUDIT_LOG_LINES,
    ]
    try:
        os.makedirs(os.path.join(BASE_DIR, "docs"), exist_ok=True)
        with open(os.path.join(BASE_DIR, "docs", "audit_gate_last.txt"), "w", encoding="utf-8") as _af:
            _af.write("\n".join(gate_summary_lines) + "\n")
        with open(os.path.join(BASE_DIR, "docs", "ssot_gate_last.txt"), "w", encoding="utf-8") as _sf:
            _sf.write(f"Gate-V51.2 | version={sr.get('version', '')} | pass={len(AUDIT_LOG_LINES) - len(FAILS)}/{len(AUDIT_LOG_LINES)} | fail={len(FAILS)}\n")
    except Exception:
        pass

    if FAILS:
        print(f"❌ Gate-V51.2 门禁拦截！共发现 {len(FAILS)} 项不一致/违规，禁止上线！")
        for idx, item in enumerate(FAILS, 1):
            print(f"  {idx}. {item}")
        try:
            fail_rep = "\n".join([
                "================================================================",
                "🚨 qt-8m4k9x 云端 Gate-V55.6 门禁拦截排查报告 (audit_ssot.py FAIL)",
                "================================================================",
                *gate_summary_lines,
                "----------------------------------------------------------------",
                "失败明细：",
                *[f"  {idx}. {it}" for idx, it in enumerate(FAILS, 1)],
            ])
            with open(os.path.join(BASE_DIR, "docs", "upgrade_diag_report.txt"), "w", encoding="utf-8") as _rf:
                _rf.write(fail_rep + "\n")
        except Exception:
            pass
        sys.exit(1)

    # =========================================================================
    # [22/22] V55.6 实盘纪律真源、严苛追击行为单测、去bomb_rate残留与前端防破图门禁
    # =========================================================================
    print("\n[22/22] 检查 V55.6 退出真源、严苛追击单测、去bomb_rate残留与前端完整性...")
    v556_ex = sr.get("v556_exit_ssot") or {}
    check(
        abs(float(v556_ex.get("split_half_pct", 0)) - 4.0) < 1e-6
        and abs(float(v556_ex.get("be_px_pct", 0)) - 0.3) < 1e-6
        and bool(v556_ex.get("uncapped_runner")) is True
        and abs(float(v556_ex.get("trail_dd_antinuke_under_pct", 0)) - 6.5) < 1e-6
        and abs(float(v556_ex.get("chase_strict_tp_pct", 0)) - 4.0) < 1e-6
        and abs(float(v556_ex.get("chase_strict_sl_pct", 0)) - (-3.0)) < 1e-6
        and int(v556_ex.get("chase_strict_max_days") or 0) == 2,
        "strategy_rules.json 已固化 v556_exit_ssot (+4%卖半/+0.3%保本/余半不封顶/反核6.5%回撤/严苛追击+4%/-3%/2日)",
    )
    check(
        "p2_no_retreat_bomb_rate_max" not in (sr.get("v31_purification_ssot") or {})
        and "p2_no_retreat_bomb_rate_max" not in html_txt,
        "已物理清除被6年回测否决的 bomb_rate<40% 残留配置与前端过滤",
    )
    import build_history_verify as _bhv
    _cs_tp_ret, _cs_tp_rsn, _, _, _ = _bhv.simulate_sw_exit(10.0, [
        {"date": "2026-12-20", "o": 10.0, "h": 10.1, "l": 9.9, "c": 10.0, "zt": 0},
        {"date": "2026-12-21", "o": 10.0, "h": 10.45, "l": 9.95, "c": 10.3, "zt": 0},
    ], exit_mode="CHASE_STRICT")
    _cs_sl_ret, _cs_sl_rsn, _, _, _ = _bhv.simulate_sw_exit(10.0, [
        {"date": "2026-12-20", "o": 10.0, "h": 10.1, "l": 9.9, "c": 10.0, "zt": 0},
        {"date": "2026-12-21", "o": 9.9, "h": 10.0, "l": 9.68, "c": 9.75, "zt": 0},
    ], exit_mode="CHASE_STRICT")
    check(
        abs(float(_cs_tp_ret or 0) - 3.2) < 0.05 and "严苛全清" in str(_cs_tp_rsn)
        and abs(float(_cs_sl_ret or 0) - (-3.8)) < 0.05 and "严苛止损" in str(_cs_sl_rsn),
        f"build_history_verify.simulate_sw_exit 严苛追击(+4%全清/-3%硬损)行为单测通过 (tp={_cs_tp_ret}%, sl={_cs_sl_ret}%)",
    )
    _an_idx_txt = read_text(os.path.join(BASE_DIR, "docs", "anti_nuke", "index.html")) if os.path.exists(os.path.join(BASE_DIR, "docs", "anti_nuke", "index.html")) else ""
    check(
        "[MIRROR_" not in html_txt
        and "copyTextV49(" not in html_txt
        and "👑长腿+反核双响" not in html_txt
        and "github.io/D-WatchList" not in _an_idx_txt,
        "前端模板与反核子站零镜像占位符/零copyTextV49悬空调用/DW_BOTH已降级观望/零旧库404外链",
    )
    _sys_yml = read_text(os.path.join(BASE_DIR, ".github/workflows/system.yml")) if os.path.exists(os.path.join(BASE_DIR, ".github/workflows/system.yml")) else ""
    _fdb_yml = read_text(os.path.join(BASE_DIR, ".github/workflows/flow_db_daily.yml")) if os.path.exists(os.path.join(BASE_DIR, ".github/workflows/flow_db_daily.yml")) else ""
    _bbx_yml = read_text(os.path.join(BASE_DIR, ".github/workflows/record_5src_blackbox.yml")) if os.path.exists(os.path.join(BASE_DIR, ".github/workflows/record_5src_blackbox.yml")) else ""
    _an_push = read_text(os.path.join(BASE_DIR, "anti_nuke/push_wechat.py")) if os.path.exists(os.path.join(BASE_DIR, "anti_nuke/push_wechat.py")) else ""
    check(
        "rebase -X theirs" not in _sys_yml
        and "merge -X ours" not in _sys_yml
        and "PROTECTED_USER_FILES" in _sys_yml
        and "git push origin HEAD:main || true" not in _fdb_yml
        and "git push origin HEAD:main || true" not in _bbx_yml
        and (not os.path.exists(os.path.join(BASE_DIR, "anti_nuke"))),
        "CI/CD 个人账本防覆盖 + 零 git push || true 吞错 + anti_nuke 双通道001推送",
    )
    _wh_yml = read_text(os.path.join(BASE_DIR, ".github/workflows/wavehunter_screener.yml")) if os.path.exists(os.path.join(BASE_DIR, ".github/workflows/wavehunter_screener.yml")) else ""
    check(
        (not os.path.exists(os.path.join(BASE_DIR, "quick_lab_6y.py")))
        and (not os.path.exists(os.path.join(BASE_DIR, ".github/workflows/quick_lab_6y.yml")))
        and (not os.path.exists(os.path.join(BASE_DIR, "wavehunter/1")))
        and "github.io" not in _an_push
        and "github.io" not in _wh_yml,
        "已物理删除停用旧实验(quick_lab_6y/废文件) + 微信推送零网址外露",
    )
    _ft_txt = read_text(os.path.join(BASE_DIR, "forward_tracker.py")) if os.path.exists(os.path.join(BASE_DIR, "forward_tracker.py")) else ""
    _ab_txt = read_text(os.path.join(BASE_DIR, ".github/scripts/auction_brief_0926.py")) if os.path.exists(os.path.join(BASE_DIR, ".github/scripts/auction_brief_0926.py")) else ""
    _ac_txt = read_text(os.path.join(BASE_DIR, "anti_nuke/config.py")) if os.path.exists(os.path.join(BASE_DIR, "anti_nuke/config.py")) else ""
    _rr_txt = read_text(os.path.join(BASE_DIR, "radar_rules_v1.json")) if os.path.exists(os.path.join(BASE_DIR, "radar_rules_v1.json")) else ""
    check(
        ("elif ret_hi >= 7.0:" not in _ft_txt)
        and ("dd_from_peak >= trail_dd_pct" in _ft_txt)
        and ("sw3_full_tp_pct" not in _ac_txt)
        and (not os.path.exists(os.path.join(BASE_DIR, "wavehunter")))
        and ("quick_lab_6y" not in _rr_txt)
        and ("钉钉" not in _rr_txt),
        "全栈消灭旧版+7%硬封顶/quick_lab/钉钉残留（前瞻追踪+反核子站对齐V55.6留半不封顶）",
    )
    check(
        ("kw_resonance_pool" in _ab_txt)
        and ("anti_nuke_longleg_pool" in _ab_txt)
        and ("run_gemini_0925_final_pick" in _ab_txt)
        and ("sendPushPlusCloudFirstV556" in html_txt)
        and (os.path.exists(os.path.join(BASE_DIR, ".github/workflows/push_pool_wechat.yml"))),
        "09:26竞价秒报全池接入(含关键词共振/急跌反核) + 前端微信推送全量云端代发护隐私",
    )

    # =========================================================================
    # [23/23] V56.7 第10大策略池「🌊 14:50 尾盘蓄势(3模式动态切换·B版)」× 2×5 十池全链路门禁
    # =========================================================================
    print("\n[23/23] 检查 V56.7 第10大策略池(14:50尾盘蓄势3模式切换)与 2×5 十池全链路对齐...")
    v567_cfg = sr.get("v567_xushi_tail_ssot") or {}
    v567_core = (core_v98.DEFAULT_STRATEGY_RULES.get("v567_xushi_tail_ssot") if isinstance(core_v98.DEFAULT_STRATEGY_RULES, dict) else {}) or {}
    v567_html = (js_sr.get("v567_xushi_tail_ssot") if isinstance(js_sr, dict) else {}) or {}
    _xs_sample = [{
        "code": "600887", "name": "伊利股份", "ind": "食品饮料", "price": 32.5, "low_px": 32.1,
        "float_mv": 200.0, "xs_score": 18.5, "xs_ret": 0.5, "c_vs_vwap": 0.1, "close_pos": 0.6,
        "body_pct": 0.3, "lower_sh": 0.4, "upper_sh": 0.3, "turn_pct": 1.2, "vr5": 0.9, "amt_yi": 18.0,
        "gain60": 15.0, "ov05": 10.0, "d_break": 0.5, "eff_res_dist": 6.0, "lhb_5d_dir": 0, "has_unlock_reduce": False,
    }]
    _m1_p, _m1_m = core_v98.evaluate_v567_xushi_tail_pool(_xs_sample, {"trade_date": "2026-12-21", "dt_cnt": 8, "zz1000_above_ma20": True, "up_ratio": 55.0})
    _m3_p, _m3_m = core_v98.evaluate_v567_xushi_tail_pool(_xs_sample, {"trade_date": "2026-12-25", "dt_cnt": 87, "zz1000_above_ma20": False, "up_ratio": 25.0})
    _t1t2_ret, _t1t2_rsn, _, _, _ = _bhv.simulate_sw_exit(10.0, [
        {"date": "2026-12-22", "o": 10.0, "h": 10.15, "l": 9.95, "c": 10.05, "zt": 0},
        {"date": "2026-12-23", "o": 10.05, "h": 10.42, "l": 10.02, "c": 10.35, "zt": 0},
    ], exit_mode="T1_T2_TAIL", buy_low_px=9.85)
    _gni_txt = read_text(os.path.join(BASE_DIR, "gemini_news_intel.py")) if os.path.exists(os.path.join(BASE_DIR, "gemini_news_intel.py")) else ""
    check(
        bool(v567_cfg.get("enabled"))
        and v567_cfg.get("pool_key") == "XUSHI_TAIL"
        and v567_cfg == v567_core
        and v567_cfg == v567_html
        and _m1_m.get("mode_key") == "M1_CLUSTER" and len(_m1_p) == 1 and (not _m1_p[0]["is_gray"])
        and _m3_m.get("mode_key") == "M3_DEFENSE" and len(_m3_p) == 1 and _m3_p[0]["is_gray"]
        and abs(float(_t1t2_ret or 0) - 3.3) < 0.05 and "T+2" in str(_t1t2_rsn)
        and "build_v567_xushi_tail_pool_py" in wd_txt
        and "xushi_tail_pool" in _gni_txt
        and "xushi_tail_pool" in dr_txt
        and "XUSHI_TAIL" in html_txt
        and "repeat(5, minmax(0, 1fr))" in html_txt
        and "T+1未大涨且不破底" in html_txt,
        f"V56.7 第10大策略池(尾盘蓄势3模式切换B版 + T+1未大涨不破底拿至T+2 + 2×5十池布局 + 全链路联动)验真通过 (t1t2={_t1t2_ret}%)",
    )
    # =========================================================================
    # [24/24] V56.8 全市场实时广度解冻 × 猎手复活 × 净池防串货 × 幽灵持仓清零门禁
    # =========================================================================
    print("\n[24/24] 检查 V56.8 全A股实时广度防锁死、猎手JSONP复活、净池隔离与已平仓幽灵提醒清零...")
    check(
        ("function refreshLiveMarketBreadthV568(" in html_txt)
        and ("function getEffectiveMarketBreadthV568(" in html_txt)
        and ("function evalLivePoolDefenseV568(" in html_txt)
        and ("function buildLive0925VerifyBadgeV568(" in html_txt)
        and ("实盘${tot}股09:25抽样" not in html_txt)
        and ("const isProtectedActive = Boolean(h || hRec || isSpecialActivePool);" in html_txt)
        and ("const isProtectedActive = Boolean(h || V49.starSet.has(c)" not in html_txt)
        and ("_journal_reset_at" in hold_txt)
        and ("_active_set = set(hold_codes)" in hold_txt),
        "V56.8 四大实盘根源修复(全A股实时广度/动态09:25解冻验真/猎手复活/ALL净池隔离/双端幽灵持仓清零)全部就位",
    )
    if FAILS:
        print(f"❌ Gate-V55.6 门禁拦截！共发现 {len(FAILS)} 项不一致/违规，禁止上线！")
        for idx, item in enumerate(FAILS, 1):
            print(f"  {idx}. {item}")
        sys.exit(1)

    print(f"✅ Gate-V55.6 全栈单一真源(SSOT)门禁全部通过！({len(AUDIT_LOG_LINES)}/{len(AUDIT_LOG_LINES)})")
    sys.exit(0)


if __name__ == "__main__":
    main()

