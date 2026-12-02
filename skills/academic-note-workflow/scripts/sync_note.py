#!/usr/bin/env python3
"""安全写入 Obsidian Markdown 笔记与附件（避免 Shell 对 LaTeX 公式转义）。"""

from __future__ import annotations

import argparse
import os
import secrets
import shutil
import sys
from pathlib import Path


def _is_within(root: Path, target: Path) -> bool:
    try:
        root_real = os.path.normcase(os.path.realpath(root))
        target_real = os.path.normcase(os.path.realpath(target))
        return os.path.commonpath([root_real, target_real]) == root_real
    except ValueError:
        return False


def _resolve_in_vault(vault: Path, relative: str) -> Path:
    clean = str(relative or "").strip().replace("\\", "/")
    if not clean or clean.startswith("/") or ".." in Path(clean).parts:
        raise ValueError(f"非法相对路径: {relative!r}")
    target = (vault / clean).resolve()
    if not _is_within(vault, target):
        raise ValueError(f"路径越界: {relative!r}")
    return target


def write_note(vault: Path, note_rel: str, content: str, append: bool = False) -> Path:
    target = _resolve_in_vault(vault, note_rel)
    target.parent.mkdir(parents=True, exist_ok=True)
    if append:
        needs_gap = target.is_file() and target.stat().st_size > 0
        with open(target, "a", encoding="utf-8") as handle:
            if needs_gap:
                handle.write("\n\n")
            handle.write(content.rstrip("\n") + "\n")
        return target

    temp = target.with_name(f".{target.name}.tmp-{os.getpid()}-{secrets.token_hex(4)}")
    try:
        temp.write_text(content.rstrip("\n") + "\n", encoding="utf-8")
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)
    return target


def copy_attachment(vault: Path, source: Path, attachment_dir: str = "attachments") -> Path:
    src = source.expanduser().resolve()
    if not src.is_file():
        raise FileNotFoundError(f"附件不存在: {src}")
    dest_dir = _resolve_in_vault(vault, attachment_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = _resolve_in_vault(vault, f"{attachment_dir.rstrip('/')}/{src.name}")
    shutil.copy2(src, dest)
    return dest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="安全写入 Obsidian 笔记与附件")
    parser.add_argument("--vault", required=True, help="Obsidian 笔记库根目录（工具读写目录）")
    parser.add_argument("--note", required=True, help="相对笔记库的 Markdown 路径")
    parser.add_argument("--content-file", help="正文来源文件；省略时从标准输入读取")
    parser.add_argument("--append", action="store_true", help="追加写入而非覆盖")
    parser.add_argument(
        "--attachment", action="append", default=[], help="同步复制到 attachments/ 的附件"
    )
    parser.add_argument(
        "--attachment-dir", default="attachments", help="附件目录（默认 attachments）"
    )
    args = parser.parse_args(argv)

    vault = Path(args.vault).expanduser().resolve()
    if args.content_file:
        content = Path(args.content_file).read_text(encoding="utf-8")
    else:
        content = sys.stdin.read()

    for item in args.attachment:
        copied = copy_attachment(vault, Path(item), args.attachment_dir)
        print(f"Copied attachment: {copied.relative_to(vault).as_posix()}")

    written = write_note(vault, args.note, content, append=args.append)
    print(f"Wrote note: {written.relative_to(vault).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
