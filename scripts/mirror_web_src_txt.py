#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
将 web_src/ 下的 .css / .js / .html / .json 分片无损同步为
docs/web_src_mirror/<原文件名>.txt 并生成 00_INDEX.txt 索引。
"""

from pathlib import Path


def main() -> int:
    src = Path("web_src")
    dst = Path("docs/web_src_mirror")
    dst.mkdir(parents=True, exist_ok=True)

    for old in dst.glob("*.txt"):
        old.unlink()

    copied = []
    for p in sorted(src.iterdir()):
        if not p.is_file():
            continue
        if p.suffix.lower() in (".css", ".js", ".html", ".json"):
            out_name = f"{p.name}.txt"
            (dst / out_name).write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
            sz = p.stat().st_size
            copied.append((p.name, out_name, sz))

    index_lines = [
        "# web_src 云盘可读 TXT 镜像索引",
        "# 原路径 web_src/<文件名> -> 镜像路径 docs/web_src_mirror/<文件名>.txt",
        "",
    ]
    for orig_name, txt_name, sz in copied:
        index_lines.append(f"- {orig_name} -> {txt_name} ({sz:,} B / {sz / 1024:.1f} KB)")

    (dst / "00_INDEX.txt").write_text("\n".join(index_lines) + "\n", encoding="utf-8")
    print("\n".join(index_lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
