"""Animatable whiteboard scene.

Same drawing vocabulary as ../make_drawings.py (box, line, arrow, circle, stick, text...), but every
element belongs to a named *step* so the renderer can draw it progressively, like a marker on a board.

    s = Board(1200, 760)
    s.begin("owner")           # all elements added until the next begin() belong to this step
    s.stick(110, 110, B)
    ...
"""
from __future__ import annotations

import math
from html import escape

import config

K, R, G, B = "#1f1f1f", "#d62828", "#2a9d3a", "#1d4ed8"   # black, red, green, blue markers
GREY = "#8a8a8a"
FONT = "'Chalkboard SE', 'Marker Felt', 'Bradley Hand', sans-serif"


class Board:
    def __init__(self, w: int, h: int):
        self.w, self.h = w, h
        self.elems: list[dict] = []     # {id, step, kind, markup, seconds, geom}
        self.steps: list[str] = []
        self.static: set[str] = set()   # steps that are already on the board when the part starts
        self._cur: str | None = None
        self._n = 0

    # ------------------------------------------------------------------ plumbing
    def begin(self, step: str, static: bool = False):
        if step in self.steps:
            raise ValueError(f"duplicate step {step}")
        self.steps.append(step)
        if static:
            self.static.add(step)
        self._cur = step

    def _id(self) -> str:
        self._n += 1
        return f"e{self._n}"

    def _stroke_secs(self, length: float) -> float:
        return max(config.MIN_ELEMENT_SEC, length / config.STROKE_PX_PER_SEC)

    def _add_stroke(self, tag: str, attrs: str, sw: float, length: float, dash: bool = False,
                    fill_follow: bool = False, color: str = K):
        assert self._cur, "call begin(step) first"
        eid = self._id()
        common = f'stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"'
        if dash:
            # Dashed strokes are revealed through a mask that is drawn along the same geometry.
            mid = f"m{eid}"
            markup = (
                f'<mask id="{mid}" maskUnits="userSpaceOnUse" x="0" y="0" width="{self.w}" height="{self.h}">'
                f'<{tag} id="{eid}" {attrs} pathLength="1" fill="none" stroke="#fff" stroke-width="{sw + 18}" '
                f'stroke-linecap="round" style="stroke-dasharray:1 1;stroke-dashoffset:1"/></mask>'
                f'<{tag} {attrs} fill="none" {common} stroke-dasharray="12 10" mask="url(#{mid})"/>')
        else:
            fill = f'fill="{color}"' if fill_follow else 'fill="none"'
            style = "stroke-dasharray:1 1;stroke-dashoffset:1;" + ("fill-opacity:0" if fill_follow else "")
            markup = f'<{tag} id="{eid}" {attrs} pathLength="1" {fill} {common} style="{style}"/>'
        self.elems.append(dict(id=eid, step=self._cur, kind="stroke", markup=markup,
                               seconds=self._stroke_secs(length), color=color, fill=fill_follow))
        return eid

    # ------------------------------------------------------------------ primitives (same names as make_drawings.Svg)
    def text(self, x, y, s, size=28, color=K, anchor="middle", weight="normal", italic=False):
        assert self._cur, "call begin(step) first"
        st = ' font-style="italic"' if italic else ""
        for i, line in enumerate(str(s).split("\n")):
            eid = self._id()
            markup = (f'<text id="{eid}" class="atext" x="{x}" y="{y + i * size * 1.25}" font-family="{FONT}" '
                      f'font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}"{st}>'
                      f'{escape(line)}</text>')
            secs = max(0.6, len(line) / config.TEXT_CHARS_PER_SEC)
            self.elems.append(dict(id=eid, step=self._cur, kind="text", markup=markup, seconds=secs, color=color))

    def box(self, x, y, w, h, label="", color=K, size=28, fill="none", dash=False, sw=4, text_color=None):
        self._add_stroke("rect", f'x="{x}" y="{y}" width="{w}" height="{h}" rx="12"', sw, 2 * (w + h), dash, color=color)
        if label:
            n = label.count("\n") + 1
            self.text(x + w / 2, y + h / 2 - (n - 1) * size * 0.62 + size * 0.35, label, size, text_color or color)

    def line(self, x1, y1, x2, y2, color=K, sw=4, dash=False):
        self._add_stroke("line", f'x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"', sw, math.hypot(x2 - x1, y2 - y1), dash, color=color)

    def arrow(self, x1, y1, x2, y2, color=K, sw=4, dash=False):
        ang = math.atan2(y2 - y1, x2 - x1)
        hl, spread = 18, math.radians(28)
        h1 = (x2 - hl * math.cos(ang - spread), y2 - hl * math.sin(ang - spread))
        h2 = (x2 - hl * math.cos(ang + spread), y2 - hl * math.sin(ang + spread))
        d = f"M{x1},{y1} L{x2},{y2} M{h1[0]:.1f},{h1[1]:.1f} L{x2},{y2} L{h2[0]:.1f},{h2[1]:.1f}"
        self._add_stroke("path", f'd="{d}"', sw, math.hypot(x2 - x1, y2 - y1) + 2 * hl, dash, color=color)

    def path(self, d, color=K, sw=4, dash=False, length=300):
        self._add_stroke("path", f'd="{d}"', sw, length, dash, color=color)

    def poly(self, pts, color=K, sw=4, arrow=False, dash=False):
        """Open polyline through pts; optional arrow head on the last segment."""
        d = "M" + " L".join(f"{x},{y}" for x, y in pts)
        length = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))
        if arrow:
            (x1, y1), (x2, y2) = pts[-2], pts[-1]
            ang = math.atan2(y2 - y1, x2 - x1)
            hl, spread = 18, math.radians(28)
            h1 = (x2 - hl * math.cos(ang - spread), y2 - hl * math.sin(ang - spread))
            h2 = (x2 - hl * math.cos(ang + spread), y2 - hl * math.sin(ang + spread))
            d += f" M{h1[0]:.1f},{h1[1]:.1f} L{x2},{y2} L{h2[0]:.1f},{h2[1]:.1f}"
            length += 2 * hl
        self._add_stroke("path", f'd="{d}"', sw, length, dash, color=color)

    def circle(self, cx, cy, r, color=K, sw=4, fill=None):
        self._add_stroke("circle", f'cx="{cx}" cy="{cy}" r="{r}"', sw, 2 * math.pi * r, fill_follow=bool(fill), color=color)

    def ellipse(self, cx, cy, rx, ry, color=K, sw=4):
        self._add_stroke("ellipse", f'cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}"', sw, 2 * math.pi * max(rx, ry), color=color)

    def stick(self, x, y, color=B):
        self.circle(x, y, 16, color)
        self.line(x, y + 16, x, y + 62, color)
        self.line(x - 24, y + 34, x + 24, y + 34, color)
        self.line(x, y + 62, x - 18, y + 92, color)
        self.line(x, y + 62, x + 18, y + 92, color)

    # ------------------------------------------------------------------ output
    def svg_inner(self) -> str:
        w, h = self.w, self.h
        bg = (f'<rect width="{w}" height="{h}" fill="#fbfbf8"/>'
              f'<rect x="8" y="8" width="{w - 16}" height="{h - 16}" rx="14" fill="none" stroke="#d9d9d2" stroke-width="3"/>')
        return bg + "".join(e["markup"] for e in self.elems)

    def step_seconds(self, step: str) -> float:
        return sum(e["seconds"] for e in self.elems if e["step"] == step)
