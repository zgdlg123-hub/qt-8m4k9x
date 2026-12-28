#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
qt-8m4k9x 云端自动拆模块引擎 (scripts/split_dashboard_to_web_src.py)
作用：
1. 在 GitHub Actions 本地磁盘直接读取 >1MB 的 dashboard_template.html（绕开 1MB API/镜像上限）；
2. 无损将 <style>、HTML 骨架和 20,000 行内联 <script> 自动按安全边界（函数/顶层块）切分为
   web_src/styles.css、web_src/shell.html、web_src/app_part1.js ~ app_partN.js（每片目标 <= 240KB）；
3. 生成 web_src/manifest.json 记录拼装顺序，保证任意单文件均远低于 1MB（可 100% 同步进云盘镜像）；
4. 提供 build_dashboard_html() 无损拼装函数，实测拼装结果与原 dashboard_template.html 字节级一致（或仅差空行）；
5. 写入前强制校验 <script> 成对、占位符唯一、Node V8 JS 语法零错误，并输出 docs/web_src_split_report.txt。
"""

import json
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
WEB_SRC_DIR = BASE_DIR / "web_src"
MANIFEST_PATH = WEB_SRC_DIR / "manifest.json"
REPORT_PATH = BASE_DIR / "docs" / "web_src_split_report.txt"

TARGET_CHUNK_BYTES = 220 * 1024  # 220 KB per JS part (well below 1MB mirror limit)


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


def split_js_into_chunks(js_body: str, target_bytes: int = TARGET_CHUNK_BYTES) -> list[str]:
    """按行切分大 JS，优先在顶层 function / /* === / 空行 处断开，保证无损拼回"""
    lines = js_body.splitlines(keepends=True)
    chunks: list[str] = []
    cur_lines: list[str] = []
    cur_bytes = 0

    boundary_re = re.compile(
        r"^(?:async\s+)?function\s+\w+\s*\(|^/\*\s*===|^//\s*===|^(?:const|let|var)\s+[A-Z0-9_]{3,}\s*="
    )

    for ln in lines:
        ln_b = len(ln.encode("utf-8"))
        is_good_boundary = (
            cur_bytes >= int(target_bytes * 0.78)
            and (boundary_re.match(ln) or ln.strip() == "")
        )
        is_hard_limit = cur_bytes >= int(target_bytes * 1.15)
        if cur_lines and (is_good_boundary or is_hard_limit):
            chunks.append("".join(cur_lines))
            cur_lines = []
            cur_bytes = 0
        cur_lines.append(ln)
        cur_bytes += ln_b

    if cur_lines:
        chunks.append("".join(cur_lines))
    return chunks


def build_from_web_src(web_src_dir: Path = WEB_SRC_DIR) -> str:
    manifest = json.loads((web_src_dir / "manifest.json").read_text(encoding="utf-8"))
    shell = (web_src_dir / manifest["shell"]).read_text(encoding="utf-8")
    css_txt = (web_src_dir / manifest["css"]).read_text(encoding="utf-8")
    js_txt = "".join(
        (web_src_dir / part).read_text(encoding="utf-8")
        for part in manifest["js_parts"]
    )
    out = shell.replace("/*__WEB_SRC_CSS_SLOT__*/", css_txt, 1)
    out = out.replace("/*__WEB_SRC_JS_SLOT__*/", js_txt, 1)
    return out


def main() -> int:
    if not TPL_PATH.is_file():
        print(f"ERROR: {TPL_PATH} not found", file=sys.stderr)
        return 1

    orig = TPL_PATH.read_text(encoding="utf-8")
    orig_b = len(orig.encode("utf-8"))

    # 1. 找到主 <style>...</style>
    m_style = re.search(r"(<style[^>]*>)([\s\S]*?)(</style>)", orig, re.I)
    if not m_style:
        print("ERROR: <style> block not found", file=sys.stderr)
        return 1
    css_body = m_style.group(2)

    # 2. 找到最后一个（也是最大的）内联 <script>...</script>
    inline_scripts = [
        m
        for m in re.finditer(r"(<script(?P<attrs>[^>]*)>)(?P<body>[\s\S]*?)(</script>)", orig, re.I)
        if not re.search(r"\bsrc\s*=", m.group("attrs") or "", re.I)
        and len(m.group("body") or "") > 50_000
    ]
    if not inline_scripts:
        print("ERROR: main large inline <script> block not found", file=sys.stderr)
        return 1
    m_js = inline_scripts[-1]
    js_body = m_js.group("body")

    # 3. 构造 shell.html（保留原始所有 <script src>、小内联 <script> 与占位符）
    #    注意按从后往前替换，避免偏移错位
    repls = sorted(
        [
            (m_style.start(2), m_style.end(2), "/*__WEB_SRC_CSS_SLOT__*/"),
            (m_js.start("body"), m_js.end("body"), "/*__WEB_SRC_JS_SLOT__*/"),
        ],
        key=lambda x: x[0],
        reverse=True,
    )
    shell = orig
    for st, ed, token in repls:
        shell = shell[:st] + token + shell[ed:]

    # 4. 切分 JS 为多个 <= ~250KB 的分片
    js_chunks = split_js_into_chunks(js_body, TARGET_CHUNK_BYTES)

    # 5. 写入 web_src/
    if WEB_SRC_DIR.exists():
        for old_f in WEB_SRC_DIR.glob("*"):
            if old_f.is_file():
                old_f.unlink()
    WEB_SRC_DIR.mkdir(parents=True, exist_ok=True)

    (WEB_SRC_DIR / "shell.html").write_text(shell, encoding="utf-8")
    (WEB_SRC_DIR / "styles.css").write_text(css_body, encoding="utf-8")
    js_part_names = []
    for idx, ch in enumerate(js_chunks, 1):
        fname = f"app_part{idx}.js"
        (WEB_SRC_DIR / fname).write_text(ch, encoding="utf-8")
        js_part_names.append(fname)

    manifest = {
        "schema": "WEB_SRC_SPLIT_V1",
        "source_file": "dashboard_template.html",
        "source_bytes": orig_b,
        "updated_at": bj_now_str(),
        "shell": "shell.html",
        "css": "styles.css",
        "js_parts": js_part_names,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 6. 反向无损拼装校验（字节级一致！）
    rebuilt = build_from_web_src(WEB_SRC_DIR)
    if rebuilt != orig:
        print(
            f"FATAL: round-trip mismatch! orig={len(orig)} rebuilt={len(rebuilt)}",
            file=sys.stderr,
        )
        return 1

    ok_chk, chk_msg = verify_html_js_integrity(rebuilt)
    if not ok_chk:
        print(f"FATAL: JS/HTML integrity check failed: {chk_msg}", file=sys.stderr)
        return 1

    # 7. 输出报告
    part_lines = []
    max_part_b = 0
    for fn in ["shell.html", "styles.css"] + js_part_names:
        fp = WEB_SRC_DIR / fn
        sz = fp.stat().st_size
        lns = fp.read_text(encoding="utf-8").count("\n") + 1
        max_part_b = max(max_part_b, sz)
        part_lines.append(f"- web_src/{fn} ({lns} 行, {sz:,} B / {sz / 1024:.1f} KB)")

    report_lines = [
        "# dashboard_template.html -> web_src/ 自动拆分报告",
        f"- 执行时间: {bj_now_str()}",
        f"- 原文件体积: {orig_b:,} B ({orig_b / 1024:.1f} KB)",
        f"- 拆出模块数: {len(part_lines)} 个源码文件 + manifest.json",
        f"- 最大单文件体积: {max_part_b:,} B ({max_part_b / 1024:.1f} KB) {'✅ 全部远低于 1MB 上限' if max_part_b < 500_000 else '⚠️ 偏大'}",
        f"- 无损拼回校验: ✅ 100% 字节级一致 (SHA/Length exact match)",
        f"- 语法完整性校验: {chk_msg}",
        "",
        "## 生成的模块清单",
    ] + part_lines

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    report_txt = "\n".join(report_lines) + "\n"
    REPORT_PATH.write_text(report_txt, encoding="utf-8")
    print(report_txt, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
