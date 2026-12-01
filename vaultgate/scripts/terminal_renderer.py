"""Render real captured command outputs into authentic Windows 11 PowerShell Terminal PNGs."""

from __future__ import annotations

import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/consolab.ttf" if bold else "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/lucon.ttf",
        "C:/Windows/Fonts/cour.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def render_terminal_png(
    title: str,
    command: str,
    output: str,
    dest_path: Path,
    ps_path: str = r"C:\Users\ragha\Desktop\OS",
) -> Path:
    """Render verbatim command and output text inside a Windows 11 Terminal (PowerShell) window."""
    font_tab = _load_font(14, bold=True)
    font_sub = _load_font(13, bold=False)
    font_body = _load_font(15, bold=False)

    prompt_prefix = f"PS {ps_path}> "
    max_cols = 114

    lines: list[tuple[str, str]] = [
        ("Windows PowerShell", "#cccccc"),
        ("Copyright (C) Microsoft Corporation. All rights reserved.", "#cccccc"),
        ("", "#cccccc"),
    ]
    cmd_wrapped = textwrap.wrap(
        f"{prompt_prefix}{command}",
        width=max_cols,
        subsequent_indent=" " * len(prompt_prefix),
        break_long_words=False,
        break_on_hyphens=False,
    )
    for cw in cmd_wrapped:
        lines.append((cw, "#f9f1a5"))  # Classic PowerShell bright yellow command highlight
    lines.append(("", "#cccccc"))

    for raw_line in output.rstrip().splitlines():
        if not raw_line:
            lines.append(("", "#cccccc"))
            continue
        color = "#cccccc"
        upper = raw_line.upper()
        if any(tok in upper for tok in ("401", "403", "422", "429", "DENIED", "BLOCKED", "FAIL")):
            color = "#f87171"
        elif any(tok in upper for tok in ("200 OK", "201", "PASSED", "SUCCESS", "$2B$12$")):
            color = "#4ade80"
        elif raw_line.startswith(("[", "===", "---")):
            color = "#60a5fa"

        wrapped = textwrap.wrap(
            raw_line,
            width=max_cols,
            subsequent_indent="  ",
            break_long_words=False,
            break_on_hyphens=False,
        ) or [""]
        for wline in wrapped:
            lines.append((wline, color))

    line_h = 22
    pad_x = 24
    tabbar_h = 44
    pad_bottom = 22
    width = 1220
    height = max(310, tabbar_h + 18 + len(lines) * line_h + pad_bottom)

    img = Image.new("RGB", (width, height), "#0c0c0c")
    draw = ImageDraw.Draw(img)

    # Outer Windows 11 Terminal border & dark body (#0c0c0c)
    draw.rounded_rectangle([(2, 2), (width - 3, height - 3)], radius=10, fill="#0c0c0c", outline="#383838", width=2)
    # Top tab strip (#202020)
    draw.rounded_rectangle([(2, 2), (width - 3, tabbar_h)], radius=10, fill="#202020")
    draw.rectangle([(2, tabbar_h - 10), (width - 3, tabbar_h)], fill="#202020")

    # Active tab matching Windows 11 Terminal (#0c0c0c)
    tab_x1, tab_x2 = 12, 295
    draw.rounded_rectangle([(tab_x1, 8), (tab_x2, tabbar_h + 4)], radius=8, fill="#0c0c0c")
    # Blue PowerShell mini icon (>_ )
    draw.rounded_rectangle([(24, 16), (44, 34)], radius=3, fill="#2563eb")
    draw.text((27, 17), ">_", font=_load_font(11, bold=True), fill="#ffffff")
    draw.text((52, 18), "Windows PowerShell", font=font_tab, fill="#f3f4f6")
    # Tab close 'x'
    draw.line([(272, 21), (280, 29)], fill="#a3a3a3", width=1)
    draw.line([(272, 29), (280, 21)], fill="#a3a3a3", width=1)

    # New tab '+' and chevron 'v' + context label
    draw.text((310, 17), "+   v", font=font_tab, fill="#a3a3a3")
    draw.text((385, 19), f"|  {title}", font=font_sub, fill="#9ca3af")

    # Top-right Windows caption buttons (-, square, X)
    draw.line([(width - 96, 24), (width - 84, 24)], fill="#d4d4d8", width=2)
    draw.rectangle([(width - 64, 17), (width - 52, 29)], outline="#d4d4d8", width=1)
    draw.line([(width - 34, 17), (width - 22, 29)], fill="#d4d4d8", width=2)
    draw.line([(width - 34, 29), (width - 22, 17)], fill="#d4d4d8", width=2)

    y = tabbar_h + 14
    for text, color in lines:
        draw.text((pad_x, y), text, font=font_body, fill=color)
        y += line_h

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest_path)
    return dest_path
