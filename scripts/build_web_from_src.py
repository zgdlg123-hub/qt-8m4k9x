#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
qt-8m4k9x 前端源码无损拼装器 + SSOT 自动同步器 (scripts/build_web_from_src.py)
作用：
- 读取 strategy_rules.json（全栈唯一真源），自动同步写入 core_v98.py 与 web_src/app_part1.js 的 DEFAULT_STRATEGY_RULES；
- 读取 web_src/manifest.json，将 shell.html + styles.css + app_part*.js 按顺序拼装为完整 HTML 字符串；
- 若 --write-template 参数存在，默认先同步 SSOT（可用 --no-sync-ssot 跳过）再写回 dashboard_template.html；
- 支持 --sync-ssot 单独触发三端 DEFAULT_STRATEGY_RULES 字节级同步；
- 供 watch_dashboard.py、audit_ssot.py 与 GitHub Actions 统一调用。
"""

import json
import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_SRC_DIR = BASE_DIR / "web_src"
MANIFEST_PATH = WEB_SRC_DIR / "manifest.json"
TEMPLATE_PATH = BASE_DIR / "dashboard_template.html"
RULES_PATH = BASE_DIR / "strategy_rules.json"
CORE_PATH = BASE_DIR / "core_v98.py"
APP_PART1_PATH = WEB_SRC_DIR / "app_part1.js"


def sync_ssot_defaults(base_dir: Path | None = None) -> tuple[bool, bool]:
    """将 strategy_rules.json 同步写入 core_v98.py 与 web_src/app_part1.js 的 DEFAULT_STRATEGY_RULES"""
    root = base_dir or BASE_DIR
    rules_p = root / "strategy_rules.json"
    core_p = root / "core_v98.py"
    part1_p = root / "web_src" / "app_part1.js"
    if not rules_p.is_file():
        raise FileNotFoundError(f"strategy_rules.json not found: {rules_p}")

    rules_obj = json.loads(rules_p.read_text(encoding="utf-8"))
    core_changed = False
    js_changed = False

    if core_p.is_file():
        core_txt = core_p.read_text(encoding="utf-8")
        new_py_line = f"DEFAULT_STRATEGY_RULES = {repr(rules_obj)}"
        updated_core, n_py = re.subn(
            r"(?m)^DEFAULT_STRATEGY_RULES\s*=\s*.*$",
            lambda _m: new_py_line,
            core_txt,
            count=1,
        )
        if n_py != 1:
            raise RuntimeError(f"未能在 {core_p.name} 中唯一定位 DEFAULT_STRATEGY_RULES 定义行 (matched={n_py})")
        if updated_core != core_txt:
            core_p.write_text(updated_core, encoding="utf-8")
            core_changed = True

    if part1_p.is_file():
        js_txt = part1_p.read_text(encoding="utf-8")
        compact_json = json.dumps(rules_obj, ensure_ascii=False, separators=(",", ":"))
        new_js_line = f"const DEFAULT_STRATEGY_RULES = {compact_json};"
        updated_js, n_js = re.subn(
            r"(?m)^const DEFAULT_STRATEGY_RULES\s*=\s*.*$",
            lambda _m: new_js_line,
            js_txt,
            count=1,
        )
        if n_js != 1:
            raise RuntimeError(f"未能在 {part1_p.name} 中唯一定位 const DEFAULT_STRATEGY_RULES 定义行 (matched={n_js})")
        if updated_js != js_txt:
            part1_p.write_text(updated_js, encoding="utf-8")
            js_changed = True

    return core_changed, js_changed


def build_template_from_web_src(web_src_dir: Path | None = None) -> str:
    src_dir = web_src_dir or WEB_SRC_DIR
    manifest_p = src_dir / "manifest.json"
    if not manifest_p.is_file():
        raise FileNotFoundError(f"manifest not found: {manifest_p}")
    manifest = json.loads(manifest_p.read_text(encoding="utf-8"))
    shell = (src_dir / manifest["shell"]).read_text(encoding="utf-8")
    css_txt = (src_dir / manifest["css"]).read_text(encoding="utf-8")
    js_txt = "".join(
        (src_dir / part).read_text(encoding="utf-8")
        for part in manifest["js_parts"]
    )
    out = shell.replace("/*__WEB_SRC_CSS_SLOT__*/", css_txt, 1)
    out = out.replace("/*__WEB_SRC_JS_SLOT__*/", js_txt, 1)
    return out


def main() -> int:
    do_write = "--write-template" in sys.argv
    do_sync = ("--sync-ssot" in sys.argv) or (do_write and "--no-sync-ssot" not in sys.argv)
    if do_sync:
        c_chg, j_chg = sync_ssot_defaults(BASE_DIR)
        print(
            f"🔄 SSOT 同步完成: core_v98.py={'已更新' if c_chg else '已一致'}, "
            f"web_src/app_part1.js={'已更新' if j_chg else '已一致'}"
        )
    html = build_template_from_web_src(WEB_SRC_DIR)
    if do_write:
        TEMPLATE_PATH.write_text(html, encoding="utf-8")
        print(f"✅ 已从 web_src/ 拼装写回 {TEMPLATE_PATH.name} ({len(html):,} chars)")
    else:
        print(f"✅ web_src/ 拼装校验通过 ({len(html):,} chars)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
