#!/usr/bin/env python3
"""使用 ReportLab 绘制基础电路示意图并输出 PNG。"""

from __future__ import annotations

import sys
from pathlib import Path

from reportlab.graphics import renderPM
from reportlab.graphics.shapes import Drawing, Line, String


def draw_simple_circuit(filename: str | Path) -> Path:
    target = Path(filename).expanduser().resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    drawing = Drawing(400, 200)
    # 画一个简单的基础回路示意图
    drawing.add(Line(50, 150, 350, 150))
    drawing.add(Line(50, 50, 350, 50))
    drawing.add(Line(50, 50, 50, 150))
    drawing.add(Line(350, 50, 350, 150))
    drawing.add(String(150, 160, "R = 1 Ω", fontSize=12))
    renderPM.saveToFile(drawing, str(target), "PNG")
    return target


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("Usage: plot_circuit.py <output.png>", file=sys.stderr)
        return 1
    draw_simple_circuit(args[0])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
