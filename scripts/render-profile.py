#!/usr/bin/env python3
"""Render shell-style profile SVGs with a blinking block cursor (snowf14k3-style)."""

from __future__ import annotations

import html
import json
import time
from itertools import groupby
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOT = int((ROOT / ".profile" / "boot_epoch").read_text().strip())
BLOCK = (ROOT / ".profile" / "fastfetch_block.txt").read_text()
PORTRAIT = (ROOT / ".profile" / "klee.txt").read_text().splitlines()
PALETTES = json.loads((ROOT / ".profile" / "klee-palette.json").read_text())

THEMES = {
    "light": {
        "bg": "#ffffff",
        "text": "#24292f",
        "muted": "#57606a",
        "green": "#1a7f37",
        "blue": "#0969da",
        "cyan": "#0550ae",
        "red": "#cf222e",
    },
    "dark": {
        "bg": "#0d1117",
        "text": "#c9d1d9",
        "muted": "#8b949e",
        "green": "#3fb950",
        "blue": "#58a6ff",
        "cyan": "#79c0ff",
        "red": "#f85149",
    },
}


def format_uptime(seconds: int) -> str:
    seconds = max(seconds, 0)
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    mins = rem // 60
    parts: list[str] = []
    if days:
        parts.append(f"{days} day{'s' if days != 1 else ''}")
    if hours:
        parts.append(f"{hours} hour{'s' if hours != 1 else ''}")
    parts.append(f"{mins} min{'s' if mins != 1 else ''}")
    return ", ".join(parts)


def prompt_lines(theme: dict, command: str, y: float, show_cursor: bool = False) -> str:
    """zsh/bash box prompt: ┌─[user@host]─[~] / └─$"""
    user = "kleelovelife"
    host = "KleeLoveLife-PC"
    # line 1
    t1 = (
        f'<text x="18" y="{y:.1f}" class="body">'
        f'<tspan fill="{theme["muted"]}">┌─[</tspan>'
        f'<tspan fill="{theme["green"]}">{html.escape(user)}</tspan>'
        f'<tspan fill="{theme["muted"]}">@</tspan>'
        f'<tspan fill="{theme["green"]}">{html.escape(host)}</tspan>'
        f'<tspan fill="{theme["muted"]}">]─[</tspan>'
        f'<tspan fill="{theme["blue"]}">~</tspan>'
        f'<tspan fill="{theme["muted"]}">]</tspan>'
        f"</text>"
    )
    # line 2
    cursor = (
        f'<tspan fill="{theme["text"]}" class="cursor">█</tspan>' if show_cursor else ""
    )
    cmd = html.escape(command)
    t2 = (
        f'<text x="18" y="{y + 18:.1f}" class="body">'
        f'<tspan fill="{theme["muted"]}">└─</tspan>'
        f'<tspan fill="{theme["text"]}">$ {cmd}</tspan>'
        f"{cursor}"
        f"</text>"
    )
    return t1 + "\n  " + t2


def render_portrait(mode: str) -> str:
    """Draw the portrait on a denser grid than the shell text."""
    palette = PALETTES[mode]
    rows = []
    for index, line in enumerate(PORTRAIT):
        spans = []
        for symbol, run in groupby(line):
            count = len(list(run))
            if symbol == " ":
                spans.append(" " * count)
                continue
            glyph, color = palette[symbol]
            spans.append(f'<tspan color="{color}">{html.escape(glyph) * count}</tspan>')
        # Keep columns aligned even if the browser substitutes a different monospace font.
        rows.append(
            f'<text x="12" y="{63 + index * 6}" class="klee" '
            f'textLength="{len(line) * 3.6:.1f}" lengthAdjust="spacingAndGlyphs">'
            f"{''.join(spans)}</text>"
        )
    return "\n  ".join(rows)


def colorize_fastfetch_line(line: str, theme: dict) -> str:
    key, separator, value = line.partition(": ")
    if separator:
        return (
            f'<tspan fill="{theme["text"]}">{html.escape(key)}: </tspan>'
            f'<tspan fill="{theme["muted"]}">{html.escape(value)}</tspan>'
        )
    if line.startswith("---"):
        return f'<tspan fill="{theme["muted"]}">{html.escape(line)}</tspan>'
    user, _, host = line.partition("@")
    return (
        f'<tspan fill="{theme["green"]}">{html.escape(user)}</tspan>'
        f'<tspan fill="{theme["text"]}">@</tspan>'
        f'<tspan fill="{theme["green"]}">{html.escape(host)}</tspan>'
    )


def render_shell(mode: str, uptime: str) -> tuple[str, int]:
    theme = THEMES[mode]
    fetch_lines = BLOCK.replace("{{UPTIME}}", uptime).splitlines()
    line_h = 18.0
    y = 28.0
    parts: list[str] = []

    parts.append(prompt_lines(theme, "fastfetch", y))
    y += 18 * 2 + 6

    parts.append(render_portrait(mode))
    for line in fetch_lines:
        content = colorize_fastfetch_line(line, theme)
        parts.append(f'<text x="362" y="{y:.1f}" class="mono">{content}</text>')
        y += line_h

    y += 10
    parts.append(prompt_lines(theme, "pacman -Syu", y))
    y += 18 * 2
    parts.append(
        f'<text x="18" y="{y:.1f}" class="mono">'
        f'<tspan fill="{theme["red"]}">bash: pacman: command not found</tspan>'
        f"</text>"
    )
    y += line_h + 10
    parts.append(prompt_lines(theme, "xdg-open https://zqat.asia", y))
    y += 18 * 2 + 8
    # idle prompt with blinking cursor — the snowf14k3 trick
    parts.append(prompt_lines(theme, "", y, show_cursor=True))
    y += 18 * 2 + 16

    return "\n  ".join(parts), int(y)


def render_svg(mode: str, uptime: str) -> str:
    theme = THEMES[mode]
    body, height = render_shell(mode, uptime)
    width = 920
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">
  <title id="title">MikkoAbudo shell profile ({mode})</title>
  <desc id="desc">A color ASCII portrait of Klee from Genshin Impact beside a Debian shell profile.</desc>
  <style>
    .body {{ font-family: ui-monospace, "Cascadia Mono", "SFMono-Regular", Menlo, Consolas, "Liberation Mono", monospace; font-size: 14px; font-variant-ligatures: none; }}
    .mono {{ font-family: ui-monospace, "Cascadia Mono", "SFMono-Regular", Menlo, Consolas, "Liberation Mono", monospace; font-size: 13px; font-variant-ligatures: none; white-space: pre; }}
    .klee {{ font: bold 6px "Liberation Mono", Consolas, monospace; white-space: pre; text-rendering: geometricPrecision; font-variant-ligatures: none; fill: currentColor; stroke: currentColor; stroke-width: 0.46px; }}
    .cursor {{ animation: blink 1.1s step-end infinite; }}
    @keyframes blink {{ 50% {{ opacity: 0; }} }}
    @media (prefers-reduced-motion: reduce) {{ .cursor {{ animation: none; }} }}
  </style>
  <rect width="100%" height="100%" fill="{theme["bg"]}"/>
  {body}
</svg>
'''


def main() -> None:
    out = ROOT / "assets"
    out.mkdir(parents=True, exist_ok=True)
    uptime = format_uptime(int(time.time()) - BOOT)
    for mode in ("light", "dark"):
        path = out / f"profile-{mode}.svg"
        path.write_text(render_svg(mode, uptime), encoding="utf8")
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
