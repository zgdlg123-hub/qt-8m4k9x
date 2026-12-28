#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
qt-8m4k9x 前端源码无损拼装器 (scripts/build_web_from_src.py)
作用：
- 读取 web_src/manifest.json，将 shell.html + styles.css + app_part*.js 按顺序拼装为完整 HTML 字符串；
- 若 --write-template 参数存在，则将拼装结果写回 dashboard_template.html；
- 供 watch_dashboard.py 与 .github/workflows/mobile_qa_guard.yml 统一调用。
"""

import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_SRC_DIR = BASE_DIR / "web_src"
MANIFEST_PATH = WEB_SRC_DIR / "manifest.json"
TEMPLATE_PATH = BASE_DIR / "dashboard_template.html"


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
    html = build_template_from_web_src(WEB_SRC_DIR)
    if "--write-template" in sys.argv:
        TEMPLATE_PATH.write_text(html, encoding="utf-8")
        print(f"✅ 已从 web_src/ 拼装写回 {TEMPLATE_PATH.name} ({len(html):,} chars)")
    else:
        print(f"✅ web_src/ 拼装校验通过 ({len(html):,} chars)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
