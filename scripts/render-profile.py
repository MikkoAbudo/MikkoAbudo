#!/usr/bin/env python3
"""Render shell-style profile SVGs with a blinking block cursor (snowf14k3-style)."""

from __future__ import annotations

import html
import time
from itertools import groupby
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOT = int((ROOT / ".profile" / "boot_epoch").read_text().strip())
BLOCK = (ROOT / ".profile" / "fastfetch_block.txt").read_text()
PORTRAIT = (ROOT / ".profile" / "klee.txt").read_text().splitlines()

THEMES = {
    "light": {
        "bg": "#ffffff",
        "text": "#24292f",
        "muted": "#57606a",
        "green": "#1a7f37",
        "blue": "#0969da",
        "cyan": "#0550ae",
        "red": "#cf222e",
        "klee": {
            "r": "#e96555",
            "m": "#704048",
            "o": "#b7744c",
            "y": "#ffda93",
            "w": "#fff2db",
            "s": "#ffe2cf",
            "p": "#ff947c",
            "k": "#594959",
            "z": "#9d91a0",
        },
    },
    "dark": {
        "bg": "#0d1117",
        "text": "#c9d1d9",
        "muted": "#8b949e",
        "green": "#3fb950",
        "blue": "#58a6ff",
        "cyan": "#79c0ff",
        "red": "#f85149",
        "klee": {
            "r": "#ee7261",
            "m": "#733d42",
            "o": "#bc7a4d",
            "y": "#ffdd9d",
            "w": "#fff4de",
            "s": "#ffe4d2",
            "p": "#ff9982",
            "k": "#584e62",
            "z": "#9e95a9",
        },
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


def render_portrait(theme: dict) -> str:
    """Place runs of terminal blocks on a square grid so font widths cannot shift the face."""
    size = 6
    palette = theme["klee"]
    blocks = []
    for row, line in enumerate(PORTRAIT):
        x = 45
        for symbol, run in groupby(line):
            count = len(list(run))
            width = count * size
            if symbol != " ":
                blocks.append(
                    f'<text x="{x}" y="{103 + row * size}" fill="{palette[symbol]}" '
                    f'textLength="{width}" lengthAdjust="spacingAndGlyphs">{"█" * count}</text>'
                )
            x += width
    return f'<g class="klee" font-size="{size}">' + "".join(blocks) + "</g>"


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

    parts.append(render_portrait(theme))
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
  <desc id="desc">Klee rests her cheek on her sleeve, eyes closed and one hand on the keyboard, beside a Debian shell profile.</desc>
  <style>
    .body {{ font-family: ui-monospace, "Cascadia Mono", "SFMono-Regular", Menlo, Consolas, "Liberation Mono", monospace; font-size: 14px; font-variant-ligatures: none; }}
    .mono {{ font-family: ui-monospace, "Cascadia Mono", "SFMono-Regular", Menlo, Consolas, "Liberation Mono", monospace; font-size: 13px; font-variant-ligatures: none; white-space: pre; }}
    .klee {{ font-family: "Liberation Mono", Consolas, monospace; text-rendering: geometricPrecision; }}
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
