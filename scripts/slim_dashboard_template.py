#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
qt-8m4k9x 云端自动瘦身器 (scripts/slim_dashboard_template.py)
作用：
1. 在 GitHub Actions 本地磁盘直接读取 >1MB 的 dashboard_template.html（彻底绕开 1MB API/镜像上限）；
2. 无损剥离已被 watch_dashboard.py 运行期从 app_custom_icon.json 自动注入的 6 处冗余 Base64 图标块，
   还原为原生编译占位符（/*__V457_DEFAULT_FAV_64__*/"" 等）与 1x1 合法占位 PNG；
3. 若仍存在其他超大内联图片 Base64（>=2KB），自动拆存至 docs/assets/ 并改为相对路径引用；
4. 写入前强制校验占位符唯一、<script> 成对、Node V8 JS 语法零错误、无 [MIRROR_ 污染；
5. 自动使用 watch_dashboard._inject_saved_custom_app_icon_html 原地重编 docs/index.html，
   并输出详细体检报告 docs/template_slim_report.txt。
"""

import base64
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
TPL_PATH = BASE_DIR / "dashboard_template.html"
DATA_PATH = BASE_DIR / "docs" / "data.json"
HTML_OUT = BASE_DIR / "docs" / "index.html"
REPORT_PATH = BASE_DIR / "docs" / "template_slim_report.txt"
ASSETS_DIR = BASE_DIR / "docs" / "assets"

TINY_PNG_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
    "YAAAAAYAAjCB0C8AAAAASUVORK5CYII="
)


def bj_now_str() -> str:
    return (datetime.now(timezone.utc) + timedelta(hours=8)).strftime(
        "%Y-%m-%d %H:%M:%S CST"
    )


def verify_html_js_integrity(html_text: str) -> tuple[bool, str]:
    if html_text.count("__INITIAL_DATA_JSON__") != 1:
        return False, f"__INITIAL_DATA_JSON__ count={html_text.count('__INITIAL_DATA_JSON__')}"
    if html_text.count("__REPO_FULL_NAME__") != 1:
        return False, f"__REPO_FULL_NAME__ count={html_text.count('__REPO_FULL_NAME__')}"
    if "[MIRROR_" in html_text:
        return False, "contains illegal [MIRROR_ placeholder"
    op_sc = len(re.findall(r"<script(?:\s+[^>]*)?>", html_text, re.I))
    cl_sc = len(re.findall(r"</script>", html_text, re.I))
    if op_sc != cl_sc or op_sc < 2:
        return False, f"unbalanced <script> tags: open={op_sc}, close={cl_sc}"

    scripts = []
    for m in re.finditer(r"<script(?P<attrs>[^>]*)>(?P<body>[\s\S]*?)</script>", html_text, re.I):
        attrs = m.group("attrs") or ""
        if re.search(r"\bsrc\s*=", attrs, re.I):
            continue
        body = m.group("body") or ""
        if body.strip():
            scripts.append(body)
    if not scripts:
        return False, "no inline scripts found"

    combined = "\n;\n".join(scripts)
    sanitized = (
        combined.replace("__INITIAL_DATA_JSON__", "{}")
        .replace("__REPO_FULL_NAME__", "owner/repo")
    )
    node_bin = shutil.which("node")
    if node_bin:
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tf:
            tf.write(sanitized)
            tmp_js = tf.name
        try:
            proc = subprocess.run([node_bin, "--check", tmp_js], capture_output=True, text=True, timeout=30)
            if proc.returncode != 0:
                return False, f"node --check failed: {(proc.stderr or proc.stdout).strip()[:300]}"
        finally:
            try:
                os.remove(tmp_js)
            except OSError:
                pass
    return True, f"OK (scripts={len(scripts)}, js_chars={len(combined):,})"


def analyze_size_breakdown(html_text: str) -> list[str]:
    lines = []
    total_b = len(html_text.encode("utf-8"))
    styles = re.findall(r"<style[^>]*>([\s\S]*?)</style>", html_text, re.I)
    scripts = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)</script>", html_text, re.I)
    b64_uris = re.findall(r"data:image/[a-zA-Z0-9.+-]+;base64,[A-Za-z0-9+/=]{100,}", html_text)
    long_b64_lits = re.findall(r'"[A-Za-z0-9+/]{1500,}={0,2}"', html_text)
    sr_m = re.search(r"const\s+DEFAULT_STRATEGY_RULES\s*=\s*\{.*?\};", html_text)

    style_b = sum(len(s.encode("utf-8")) for s in styles)
    script_b = sum(len(s.encode("utf-8")) for s in scripts)
    b64_uri_b = sum(len(s.encode("utf-8")) for s in b64_uris)
    b64_lit_b = sum(len(s.encode("utf-8")) for s in long_b64_lits)
    sr_b = len(sr_m.group(0).encode("utf-8")) if sr_m else 0

    lines.append(f"- 总体积: {total_b:,} B ({total_b / 1024:.1f} KB) | 总行数: {html_text.count(chr(10)) + 1}")
    lines.append(f"- <style> CSS: {style_b:,} B ({style_b / 1024:.1f} KB)")
    lines.append(f"- <script> 内联 JS: {script_b:,} B ({script_b / 1024:.1f} KB)")
    lines.append(f"- data:image Base64 URI ({len(b64_uris)} 处): {b64_uri_b:,} B ({b64_uri_b / 1024:.1f} KB)")
    lines.append(f"- 长 Base64 字符串字面量 ({len(long_b64_lits)} 处): {b64_lit_b:,} B ({b64_lit_b / 1024:.1f} KB)")
    lines.append(f"- DEFAULT_STRATEGY_RULES: {sr_b:,} B ({sr_b / 1024:.1f} KB)")
    return lines


def slim_template(html_text: str) -> tuple[str, list[str]]:
    actions = []
    out = html_text

    # 1) <link id="v457FaviconLink" ... href="data:image/png;base64,...">
    def _rep_tag_b64(pattern: str, label: str, text: str) -> str:
        def _fn(m):
            old_b64 = m.group(2)
            if len(old_b64) <= 200:
                return m.group(0)
            actions.append(f"{label}: {len(old_b64):,} B -> {len(TINY_PNG_B64)} B")
            return m.group(1) + TINY_PNG_B64 + m.group(3)
        return re.sub(pattern, _fn, text, count=1)

    out = _rep_tag_b64(
        r'(<link\s+id="v457FaviconLink"[^>]*href="data:image/png;base64,)([^"]+)(")',
        "v457FaviconLink",
        out,
    )
    out = _rep_tag_b64(
        r'(<link\s+id="v457AppleTouchLink"[^>]*href="data:image/png;base64,)([^"]+)(")',
        "v457AppleTouchLink",
        out,
    )
    out = _rep_tag_b64(
        r'(<img\s+id="v457TopBrandImg"[^>]*src="data:image/png;base64,)([^"]+)(")',
        "v457TopBrandImg",
        out,
    )

    # 2) const V457_DEFAULT_FAV_64 = "<long_b64>"; -> native watch_dashboard.py placeholder
    def _rep_fav(m):
        val = m.group(2)
        if len(val) <= 200:
            return m.group(0)
        actions.append(f"V457_DEFAULT_FAV_64: {len(val):,} B -> placeholder")
        return m.group(1) + '/*__V457_DEFAULT_FAV_64__*/""' + m.group(3)

    out = re.sub(
        r'(const\s+V457_DEFAULT_FAV_64\s*=\s*)"([A-Za-z0-9+/=]{200,})"(;)',
        _rep_fav,
        out,
        count=1,
    )

    # 3) const V457_DEFAULT_PWA_180 = "<long_b64>"; -> native watch_dashboard.py placeholder
    def _rep_pwa(m):
        val = m.group(2)
        if len(val) <= 200:
            return m.group(0)
        actions.append(f"V457_DEFAULT_PWA_180: {len(val):,} B -> placeholder")
        return m.group(1) + '/*__V457_DEFAULT_PWA_180__*/""' + m.group(3)

    out = re.sub(
        r'(const\s+V457_DEFAULT_PWA_180\s*=\s*)"([A-Za-z0-9+/=]{200,})"(;)',
        _rep_pwa,
        out,
        count=1,
    )

    # 4) const V457_DEFAULT_GOLD_PNGS = { ... }; -> native watch_dashboard.py placeholder
    def _rep_gold(m):
        body = m.group(2)
        if len(body) <= 500:
            return m.group(0)
        actions.append(f"V457_DEFAULT_GOLD_PNGS: {len(body):,} B -> placeholder")
        return m.group(1) + "/*__V457_DEFAULT_GOLD_PNGS__*/{}" + m.group(3)

    out = re.sub(
        r'(const\s+V457_DEFAULT_GOLD_PNGS\s*=\s*)(\{[^{}]*"fg_xxxhdpi"[^{}]*\})(;)',
        _rep_gold,
        out,
        count=1,
    )

    # 5) 兜底剥离任意其余超长 (>4KB) HTML 属性内联图片 data:image/...;base64,... 到 docs/assets/
    def _rep_other_img(m):
        prefix, ext, b64_data, suffix = m.group(1), m.group(2).lower(), m.group(3), m.group(4)
        if len(b64_data) < 4096:
            return m.group(0)
        ext_norm = "jpg" if ext == "jpeg" else ext
        try:
            raw_bytes = base64.b64decode(b64_data)
        except Exception:
            return m.group(0)
        ASSETS_DIR.mkdir(parents=True, exist_ok=True)
        h8 = hashlib.sha1(raw_bytes).hexdigest()[:10]
        fname = f"tpl_img_{h8}.{ext_norm}"
        (ASSETS_DIR / fname).write_bytes(raw_bytes)
        actions.append(f"externalized inline {ext_norm} ({len(b64_data):,} B) -> docs/assets/{fname}")
        return f"{prefix}./assets/{fname}{suffix}"

    out = re.sub(
        r'((?:src|href)=")data:image/(png|jpeg|jpg|webp|gif);base64,([A-Za-z0-9+/=]{4096,})(")',
        _rep_other_img,
        out,
    )

    return out, actions


def recompile_live_index(slimmed_tpl: str) -> str:
    if not DATA_PATH.is_file():
        return "skipped (docs/data.json missing)"
    sys.path.insert(0, str(BASE_DIR))
    import watch_dashboard as wd

    data_raw = DATA_PATH.read_text(encoding="utf-8")
    data_str = (
        data_raw.replace("</", "<\\/")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )
    repo = os.environ.get("GITHUB_REPOSITORY", "zgdlg123-hub/qt-8m4k9x")
    page = (
        slimmed_tpl.replace("__REPO_FULL_NAME__", repo, 1)
        .replace("__INITIAL_DATA_JSON__", data_str, 1)
    )
    if hasattr(wd, "_inject_saved_custom_app_icon_html"):
        page = wd._inject_saved_custom_app_icon_html(page)
    HTML_OUT.parent.mkdir(parents=True, exist_ok=True)
    HTML_OUT.write_text(page, encoding="utf-8")
    return f"OK ({len(page.encode('utf-8')):,} B, custom icons re-injected)"


def main() -> int:
    if not TPL_PATH.is_file():
        print(f"ERROR: {TPL_PATH} not found", file=sys.stderr)
        return 1

    orig = TPL_PATH.read_text(encoding="utf-8")
    orig_b = len(orig.encode("utf-8"))
    before_stats = analyze_size_breakdown(orig)

    slimmed, actions = slim_template(orig)
    new_b = len(slimmed.encode("utf-8"))
    saved_b = orig_b - new_b

    ok_chk, chk_msg = verify_html_js_integrity(slimmed)
    if not ok_chk:
        print(f"FATAL: integrity check failed after slimming: {chk_msg}", file=sys.stderr)
        return 1
    if new_b < 200_000:
        print(f"FATAL: slimmed template unexpectedly small ({new_b} B)", file=sys.stderr)
        return 1

    changed = saved_b > 0 and slimmed != orig
    if changed:
        TPL_PATH.write_text(slimmed, encoding="utf-8")
        compile_msg = recompile_live_index(slimmed)
    else:
        compile_msg = "unchanged (no slimming needed)"

    after_stats = analyze_size_breakdown(slimmed)
    under_1mb = new_b < 1_000_000

    report_lines = [
        "# dashboard_template.html 云端自动瘦身报告",
        f"- 执行时间: {bj_now_str()}",
        f"- 瘦身结论: {'✅ 已降至 1MB 以下' if under_1mb else '⚠️ 瘦身后仍超过 1MB，需进入 web_src 拆模块阶段'}",
        f"- 体积变化: {orig_b:,} B ({orig_b / 1024:.1f} KB) -> {new_b:,} B ({new_b / 1024:.1f} KB) | 净减 {saved_b:,} B ({saved_b / 1024:.1f} KB)",
        f"- 完整性校验: {chk_msg}",
        f"- docs/index.html 图标回注编译: {compile_msg}",
        "",
        "## 执行动作明细",
    ]
    if actions:
        report_lines.extend(f"- {a}" for a in actions)
    else:
        report_lines.append("- 未检出超过阈值的内联 Base64 冗余块（已干净）")

    report_lines.append("")
    report_lines.append("## 瘦身前结构拆解")
    report_lines.extend(before_stats)
    report_lines.append("")
    report_lines.append("## 瘦身后结构拆解")
    report_lines.extend(after_stats)

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    report_txt = "\n".join(report_lines) + "\n"
    REPORT_PATH.write_text(report_txt, encoding="utf-8")
    print(report_txt, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
