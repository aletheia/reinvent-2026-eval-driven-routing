"""Replay a captured terminal session (capture_term.py) as HTML snapshots.

The program output is the REAL output of the command; only the typing of the command line is simulated.
"""
from __future__ import annotations

import bisect
import json
from html import escape

import pyte

import config

PROMPT = "demo % "
TYPE_CPS = 14.0        # simulated typing speed
ENTER_PAUSE = 0.45
HOLD = 1.0

# light terminal theme (the runbook asks for a light theme on stage)
FG, BG = "#1f1f1f", "#fdfdfb"
PALETTE = {
    "black": "#1f1f1f", "red": "#c62828", "green": "#1b7f2b", "brown": "#9a6700", "yellow": "#9a6700",
    "blue": "#1d4ed8", "magenta": "#a21caf", "cyan": "#0e7490", "white": "#5a5a5a",
    "brightblack": "#6b6b6b", "brightred": "#d62828", "brightgreen": "#2a9d3a", "brightbrown": "#b7791f",
    "brightyellow": "#b7791f", "brightblue": "#2563eb", "brightmagenta": "#c026d3", "brightcyan": "#0891b2",
    "brightwhite": "#1f1f1f",
}


def _color(c: str, default: str) -> str:
    if c == "default":
        return default
    if c in PALETTE:
        return PALETTE[c]
    if len(c) == 6:
        try:
            int(c, 16)
            return "#" + c
        except ValueError:
            pass
    return default


def screen_html(screen: pyte.Screen) -> str:
    rows = []
    for y in range(screen.lines):
        line = screen.buffer[y]
        out, cur, buf = [], None, []
        for x in range(screen.columns):
            ch = line[x]
            fg, bg = _color(ch.fg, FG), _color(ch.bg, BG) if ch.bg != "default" else None
            if ch.reverse:
                fg, bg = (bg or BG), _color(ch.fg, FG)
            key = (fg, bg, ch.bold, ch.italics)
            if key != cur:
                if buf:
                    out.append(_span(cur, "".join(buf)))
                cur, buf = key, []
            buf.append(ch.data if ch.data else "")
        if buf:
            out.append(_span(cur, "".join(buf)))
        rows.append("".join(out))
    return "\n".join(rows)


def _span(key, text):
    fg, bg, bold, italic = key
    if not text.strip() and not bg:
        return escape(text)
    st = f"color:{fg};"
    if bg:
        st += f"background:{bg};"
    if bold:
        st += "font-weight:700;"
    if italic:
        st += "font-style:italic;"
    return f'<span style="{st}">{escape(text)}</span>'


class TermReplay:
    def __init__(self, name: str):
        cast = json.loads((config.CASTS / f"{name}.cast.json").read_text())
        self.cols, self.rows, self.cmd = cast["cols"], cast["rows"], cast["cmd"]
        screen = pyte.Screen(self.cols, self.rows)
        stream = pyte.Stream(screen)
        self.times: list[float] = []
        self.htmls: list[str] = []

        def snap(t):
            h = screen_html(screen)
            if self.htmls and self.htmls[-1] == h:
                return
            self.times.append(round(t, 3))
            self.htmls.append(h)

        stream.feed("\x1b[1m" + PROMPT + "\x1b[0m")
        snap(0.0)
        for i in range(1, len(self.cmd) + 1):
            stream.feed(self.cmd[i - 1])
            snap(i / TYPE_CPS)
        t_enter = len(self.cmd) / TYPE_CPS + ENTER_PAUSE
        stream.feed("\r\n")
        snap(t_enter)
        dt = 1.0 / config.ANIM_FPS
        cur_q = None
        for t, data in cast["events"]:
            q = int((t_enter + t) / dt)
            if cur_q is not None and q != cur_q:
                snap((cur_q + 1) * dt)
            stream.feed(data)
            cur_q = q
        if cur_q is not None:
            snap((cur_q + 1) * dt)
        self.duration = (self.times[-1] if self.times else 0) + HOLD

    def html_at(self, lt: float) -> str:
        i = bisect.bisect_right(self.times, lt) - 1
        return self.htmls[max(i, 0)]

    @staticmethod
    def idle_html(cols: int, rows: int) -> str:
        s = pyte.Screen(cols, rows)
        pyte.Stream(s).feed("\x1b[1m" + PROMPT + "\x1b[0m")
        return screen_html(s)
