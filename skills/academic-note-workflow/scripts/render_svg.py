#!/usr/bin/env python3
"""将 SVG 矢量图渲染为高分辨率 PNG（优先 rsvg-convert，其次无头 Chromium）。"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

_CHROMIUM_CANDIDATES = ("chromium", "chromium-browser", "google-chrome")


def _parse_dpi(raw: str | None, default: int = 300) -> int:
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError:
        return default
    return max(72, min(1200, value))


def render(svg_path: str | Path, png_path: str | Path, dpi: int = 300) -> bool:
    source = Path(svg_path).expanduser().resolve()
    target = Path(png_path).expanduser().resolve()
    if not source.is_file():
        return False
    target.parent.mkdir(parents=True, exist_ok=True)

    # 方案 1: 极速超轻量 rsvg-convert
    rsvg = shutil.which("rsvg-convert")
    if rsvg:
        cmd = [rsvg, "-d", str(dpi), "-p", str(dpi), str(source), "-o", str(target)]
        result = subprocess.run(cmd, check=False)  # noqa: S603 - 可执行路径由 shutil.which 解析
        if result.returncode == 0 and target.is_file():
            return True

    # 方案 2: 无头 Chromium 兜底
    browser = next((shutil.which(name) for name in _CHROMIUM_CANDIDATES if shutil.which(name)), "")
    if browser:
        cmd = [
            browser,
            "--headless",
            "--disable-gpu",
            "--no-sandbox",
            f"--screenshot={target}",
            source.as_uri(),
        ]
        result = subprocess.run(  # noqa: S603 - 可执行路径由 shutil.which 解析
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        if result.returncode == 0 and target.is_file():
            return True

    return False


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) < 2:
        print("Usage: render_svg.py <input.svg> <output.png> [dpi=300]", file=sys.stderr)
        return 1
    dpi = _parse_dpi(args[2] if len(args) >= 3 else None)
    return 0 if render(args[0], args[1], dpi=dpi) else 1


if __name__ == "__main__":
    raise SystemExit(main())
