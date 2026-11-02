"""Whiteboard drawings for the chalk talk: board/*.svg (self-contained) and board/*.png (headless Chrome).

  python3 make_drawings.py              -> every drawing + the board plan
  python3 make_drawings.py d4 board     -> only the named drawings (function names)

One style for every drawing: 1600x900 canvas, Kalam handwriting font (SIL OFL, board/fonts/) embedded in each SVG
as a subset, so the output does not depend on the fonts installed on the machine. Glyphs Kalam lacks (arrows, ticks,
crosses, the padlock) are drawn as strokes. Every text and line is checked for overlaps and clipping before saving.
Marker colors match the talk: black = structure, green = quality, red = cost, blue = human decisions only.
"""
from __future__ import annotations

import base64
import io
import os
import pathlib
import random
import shutil
import subprocess
import sys
from html import escape

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "board"
FONTS = OUT / "fonts"
CHROME = os.environ.get("CHROME") or next(
    (c for c in ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                 shutil.which("google-chrome") or "", shutil.which("chromium") or ""] if c and os.path.exists(c)), "")

W, H = 1600, 900
K, R, G, B = "#1f1f1f", "#d62828", "#2a9d3a", "#1d4ed8"   # black, red, green, blue markers
GREY, PAPER, EDGE = "#7a7a7a", "#fbfbf8", "#d9d9d2"
FILL_R = "#fde2e2"
SW = 4.5                                   # default marker width
FAMILY = "KalamBoard"
SYMBOLS = {"→": 1.05, "✓": 0.95, "✗": 0.85}  # drawn as strokes; value = advance in em

_FONT_FILES = {400: FONTS / "Kalam-Regular.ttf", 700: FONTS / "Kalam-Bold.ttf"}
_FONTS = {w: TTFont(p) for w, p in _FONT_FILES.items()}
_ADV = {w: (f.getBestCmap(), f["hmtx"].metrics, f["head"].unitsPerEm) for w, f in _FONTS.items()}


def text_width(s: str, size: float, weight: int = 400) -> float:
    cmap, hm, upm = _ADV[weight]
    w = 0.0
    for ch in s:
        if ch in SYMBOLS:
            w += SYMBOLS[ch] * size
        elif ord(ch) in cmap:
            w += hm[cmap[ord(ch)]][0] / upm * size
        else:
            raise ValueError(f"glyph {ch!r} (U+{ord(ch):04X}) not in Kalam: draw it as a stroke")
    return w


def font_face(chars: set[str]) -> str:
    css = []
    for weight, path in _FONT_FILES.items():
        opts = subset.Options()
        opts.flavor = None
        opts.layout_features = ["kern", "liga"]
        opts.name_IDs = ["*"]           # keep the OFL copyright/licence records in the embedded subset
        f = TTFont(path)
        sub = subset.Subsetter(opts)
        sub.populate(text="".join(sorted(chars | {" "})))
        sub.subset(f)
        buf = io.BytesIO(); f.save(buf)
        b64 = base64.b64encode(buf.getvalue()).decode()
        css.append(f"@font-face{{font-family:'{FAMILY}';font-weight:{weight};"
                   f"src:url(data:font/ttf;base64,{b64}) format('truetype');}}")
    return "".join(css)


class Svg:
    def __init__(self, title: str, sub: str = "", w: int = W, h: int = H):
        self.w, self.h, self.parts = w, h, []
        self.texts: list[tuple] = []      # (x0, y0, x1, y1, label)
        self.segs: list[tuple] = []       # line segments to check against text
        self.rects: list[tuple] = []      # box outlines (x, y, w, h, label)
        self.chars: set[str] = set()
        self.rng = random.Random(title)
        self.parts.append(f'<rect width="{w}" height="{h}" fill="{PAPER}"/>')
        self.parts.append(f'<rect x="10" y="10" width="{w-20}" height="{h-20}" rx="18" fill="none" stroke="{EDGE}" stroke-width="3"/>')
        # caption strip: what the drawing is. Grey = notes for the speakers, never drawn on the board.
        self.text(44, 62, title, 32, GREY, "start", weight=700, check=False)
        if sub:
            self.text(w - 44, 62, sub, 26, GREY, "end", check=False)
        self.line(44, 84, w - 44, 84, EDGE, 2, rough=False, check=False)

    # ---------------------------------------------------------------- primitives
    def _j(self, a=1.6):
        return self.rng.uniform(-a, a)

    def _stroke(self, d, color, sw, dash=False, fill="none", opacity=None):
        ds = ' stroke-dasharray="16 12"' if dash else ""
        op = f' opacity="{opacity}"' if opacity else ""
        self.parts.append(f'<path d="{d}" stroke="{color}" stroke-width="{sw}" fill="{fill}" stroke-linecap="round" '
                          f'stroke-linejoin="round"{ds}{op}/>')

    def _rough_seg(self, x1, y1, x2, y2, a=1.6):
        """A slightly bowed stroke, like a marker line (deterministic)."""
        mx, my = (x1 + x2) / 2 + self._j(a), (y1 + y2) / 2 + self._j(a)
        return f"M{x1:.1f},{y1:.1f} Q{mx:.1f},{my:.1f} {x2:.1f},{y2:.1f}"

    def line(self, x1, y1, x2, y2, color=K, sw=SW, dash=False, rough=True, check=True):
        d = self._rough_seg(x1, y1, x2, y2) if rough and not dash else f"M{x1},{y1} L{x2},{y2}"
        self._stroke(d, color, sw, dash)
        if check:
            self.segs.append((x1, y1, x2, y2))

    def _head(self, x1, y1, x2, y2, color, sw):
        import math
        a = math.atan2(y2 - y1, x2 - x1)
        L = 10 + sw * 3.2
        pts = [(x2 - L * math.cos(a + s * 0.5), y2 - L * math.sin(a + s * 0.5)) for s in (-1, 1)]
        self._stroke(f"M{pts[0][0]:.1f},{pts[0][1]:.1f} L{x2:.1f},{y2:.1f} L{pts[1][0]:.1f},{pts[1][1]:.1f}", color, sw)

    def arrow(self, x1, y1, x2, y2, color=K, sw=SW, dash=False, check=True):
        self.line(x1, y1, x2, y2, color, sw, dash, check=check)
        self._head(x1, y1, x2, y2, color, sw)

    def poly_arrow(self, pts, color=K, sw=SW, dash=False):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            self.line(x1, y1, x2, y2, color, sw, dash)
        self._head(*pts[-2], *pts[-1], color, sw)

    def rect(self, x, y, w, h, color=K, sw=SW, fill="none", dash=False, r=16):
        j = self._j
        d = (f"M{x+r},{y+j()} Q{x+w/2},{y+j()} {x+w-r},{y+j()} Q{x+w},{y} {x+w+j()},{y+r} "
             f"Q{x+w+j()},{y+h/2} {x+w+j()},{y+h-r} Q{x+w},{y+h} {x+w-r},{y+h+j()} "
             f"Q{x+w/2},{y+h+j()} {x+r},{y+h+j()} Q{x},{y+h} {x+j()},{y+h-r} "
             f"Q{x+j()},{y+h/2} {x+j()},{y+r} Q{x},{y} {x+r},{y+j()} Z")
        self._stroke(d, color, sw, dash, fill)

    def box(self, x, y, w, h, label="", color=K, size=36, fill="none", dash=False, sw=SW, text_color=None,
            weight=400, sub="", sub_size=26, sub_color=GREY):
        self.rect(x, y, w, h, color, sw, fill, dash)
        self.rects.append((x, y, w, h, label))
        lines = [(l, size, text_color or color, weight) for l in label.split("\n")] if label else []
        lines += [(l, sub_size, sub_color, 400) for l in sub.split("\n")] if sub else []
        if not lines:
            return
        gap = 1.18
        total = sum(sz * gap for _, sz, _, _ in lines)
        yy = y + h / 2 - total / 2
        for l, sz, c, wt in lines:
            yy += sz * gap
            self.text(x + w / 2, yy - sz * 0.32, l, sz, c, weight=wt, inside=(x, y, w, h))

    def text(self, x, y, s, size=36, color=K, anchor="middle", weight=400, check=True, inside=None):
        tw = text_width(s, size, weight)
        x0 = x - tw / 2 if anchor == "middle" else (x - tw if anchor == "end" else x)
        # split into font runs and stroked symbols
        cur, runs = "", []
        for ch in s:
            if ch in SYMBOLS:
                if cur:
                    runs.append(("t", cur)); cur = ""
                runs.append(("s", ch))
            else:
                cur += ch
        if cur:
            runs.append(("t", cur))
        xx = x0
        for kind, val in runs:
            if kind == "t":
                self.chars |= set(val)
                self.parts.append(
                    f'<text x="{xx:.1f}" y="{y:.1f}" font-family="{FAMILY}" font-size="{size}" fill="{color}" '
                    f'font-weight="{weight}" xml:space="preserve">{escape(val)}</text>')
                xx += text_width(val, size, weight)
            else:
                self._symbol(val, xx, y, size, color, weight)
                xx += SYMBOLS[val] * size
        if check:
            self.texts.append((x0, y - size * 0.78, x0 + tw + size * 0.08, y + size * 0.22, s, inside))  # + slant overhang
        return x0, x0 + tw

    def _symbol(self, ch, x, y, s, color, weight):
        sw = max(3.0, s * (0.10 if weight == 700 else 0.08))
        m = y - s * 0.33
        if ch == "→":
            self._stroke(f"M{x+s*0.12:.1f},{m:.1f} L{x+s*0.9:.1f},{m:.1f}", color, sw)
            self._stroke(f"M{x+s*0.62:.1f},{m-s*0.2:.1f} L{x+s*0.92:.1f},{m:.1f} L{x+s*0.62:.1f},{m+s*0.2:.1f}", color, sw)
        elif ch == "✓":
            self._stroke(f"M{x+s*0.1:.1f},{y-s*0.36:.1f} L{x+s*0.35:.1f},{y-s*0.06:.1f} L{x+s*0.85:.1f},{y-s*0.72:.1f}", color, sw)
        elif ch == "✗":
            self._stroke(f"M{x+s*0.12:.1f},{y-s*0.66:.1f} L{x+s*0.72:.1f},{y-s*0.04:.1f}", color, sw)
            self._stroke(f"M{x+s*0.72:.1f},{y-s*0.66:.1f} L{x+s*0.12:.1f},{y-s*0.04:.1f}", color, sw)

    def circle(self, cx, cy, r, color=K, sw=SW, fill="none"):
        self.parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" stroke="{color}" stroke-width="{sw}" fill="{fill}"/>')

    def ellipse(self, cx, cy, rx, ry, color=K, sw=SW):
        # a hand-drawn loop: slightly open, overlapping ends
        self.parts.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" stroke="{color}" stroke-width="{sw}" '
                          f'fill="none" transform="rotate({self._j(2.5):.1f} {cx} {cy})"/>')

    def stick(self, x, y, color=B, k=1.25):
        self.circle(x, y, 18 * k, color)
        self.line(x, y + 18 * k, x, y + 70 * k, color, check=False)
        self.line(x - 28 * k, y + 38 * k, x + 28 * k, y + 38 * k, color, check=False)
        self.line(x, y + 70 * k, x - 22 * k, y + 106 * k, color, check=False)
        self.line(x, y + 70 * k, x + 22 * k, y + 106 * k, color, check=False)
        self.rects.append((x - 30 * k, y - 18 * k, 60 * k, 124 * k, "stick"))

    def lock(self, x, y, s=34, color=K):
        """Padlock icon, top-left at (x, y)."""
        self.rect(x, y + s * 0.45, s * 0.9, s * 0.62, color, 3.5, r=5)
        self._stroke(f"M{x+s*0.18:.1f},{y+s*0.45:.1f} L{x+s*0.18:.1f},{y+s*0.25:.1f} "
                     f"A{s*0.27:.1f},{s*0.27:.1f} 0 0 1 {x+s*0.72:.1f},{y+s*0.25:.1f} L{x+s*0.72:.1f},{y+s*0.45:.1f}", color, 3.5)

    def step(self, x, y, n):
        """Grey stroke-order badge: draw in this order (not drawn on the board)."""
        self.circle(x, y, 20, GREY, sw=2.5, fill=PAPER)
        self.text(x, y + 9, str(n), 26, GREY, weight=700, check=False)

    def note(self, s, y=H - 38):
        """Grey footer note for the speakers."""
        self.text(self.w / 2, y, s, 26, GREY)

    # ---------------------------------------------------------------- checks + save
    def check(self, name):
        problems = []
        M = 26
        for t in self.texts:
            x0, y0, x1, y1, s, inside = t
            if x0 < M or y0 < M or x1 > self.w - M or y1 > self.h - M:
                problems.append(f"clipped/outside canvas: {s!r} ({x0:.0f},{y0:.0f})-({x1:.0f},{y1:.0f})")
            if inside:
                bx, by, bw, bh = inside
                if x0 < bx + 10 or x1 > bx + bw - 10 or y0 < by + 4 or y1 > by + bh - 4:
                    problems.append(f"label does not fit its box: {s!r} width {x1-x0:.0f} vs box {bw}")
        for i, a in enumerate(self.texts):
            for b in self.texts[i + 1:]:
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                    problems.append(f"text overlaps text: {a[4]!r} / {b[4]!r}")
            for (x, y, w, h, lab) in self.rects:
                if a[5] == (x, y, w, h):
                    continue
                inter = a[0] < x + w and x < a[2] and a[1] < y + h and y < a[3]
                within = a[0] >= x and a[2] <= x + w and a[1] >= y and a[3] <= y + h
                if inter and not (within and lab == ""):
                    problems.append(f"text overlaps box {lab!r}: {a[4]!r}")
            for (x1, y1, x2, y2) in self.segs:
                for k in range(41):
                    px, py = x1 + (x2 - x1) * k / 40, y1 + (y2 - y1) * k / 40
                    if a[0] - 4 < px < a[2] + 4 and a[1] - 4 < py < a[3] + 2:
                        problems.append(f"line crosses text: {a[4]!r}")
                        break
        if problems:
            raise SystemExit(f"{name}: layout problems\n  " + "\n  ".join(dict.fromkeys(problems)))

    def save(self, name):
        self.check(name)
        style = f"<defs><style>{font_face(self.chars)}</style></defs>"
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
               f'viewBox="0 0 {self.w} {self.h}">' + style + "".join(self.parts) + "</svg>")
        p = OUT / f"{name}.svg"
        p.write_text(svg)
        png = OUT / f"{name}.png"
        if not CHROME:
            raise SystemExit("Chrome/Chromium not found: set CHROME=/path/to/chrome")
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--screenshot={png}",
                        f"--window-size={self.w},{self.h}", "--force-device-scale-factor=1",
                        "--virtual-time-budget=2000", p.resolve().as_uri()],
                       check=True, capture_output=True)
        return png


# ====================================================================== drawings (talk order)

def d1():
    s = Svg("Drawing 1 · The problem", "Part 1 · B draws, column 1 top")
    s.box(230, 150, 250, 600, color=R, fill=FILL_R)
    s.text(355, 485, "$$$", 96, R, weight=700)
    s.step(210, 150, 1)
    s.text(600, 250, "100% of traffic", 56, K, "start", weight=700)
    s.text(600, 325, "→ frontier model", 56, K, "start", weight=700)
    s.step(565, 450, 2)
    s.text(600, 470, "“to be safe”?", 56, R, "start", weight=700)
    s.text(600, 525, "never measured", 36, GREY, "start")
    s.step(565, 640, 3)
    s.text(600, 660, "room guess: ~ ____ %", 56, K, "start", weight=700)
    s.text(600, 720, "really needs it", 40, K, "start")
    s.note("Keep the room’s guess on the board: you come back to it in Part 5.")
    return s.save("d1-problem")


def d2():
    s = Svg("Drawing 2 · The idea", "Part 2 · B draws, column 1 bottom")
    y = 380
    s.text(150, y + 14, "request", 44)
    s.arrow(240, y, 330, y)
    s.box(330, y - 75, 270, 150, "router", K, 52, weight=700)
    s.step(330, y - 75, 1)
    for ty, lab, cost in [(190, "small", "$"), (380, "medium", "$$"), (570, "large", "$$$")]:
        s.arrow(600, y, 860, ty)
        s.text(895, ty + 16, lab, 48, K, "start")
        s.text(1135, ty + 16, cost, 52, R, "start", weight=700)
    s.step(420, 700, 2)
    s.text(500, 770, "?", 150, K, weight=700)
    s.text(590, 745, "which branch is SAFE?", 56, K, "start", weight=700)
    return s.save("d2-idea")


def d3():
    s = Svg("Drawing 3 · Evidence: data + judge", "Part 3 · B draws left to right, column 2 top")
    s.box(60, 140, 250, 120, "prod logs", K, 40); s.step(60, 140, 1)
    s.arrow(310, 200, 380, 200)
    s.box(380, 140, 220, 120, "sample", K, 40)
    s.arrow(600, 200, 680, 200)
    s.box(680, 120, 860, 160)
    s.text(1110, 165, "slices", 28, GREY)
    s.step(680, 120, 3)
    for cx, lab in [(825, "FAQ"), (1110, "Extract"), (1395, "Reason")]:
        s.text(cx, 240, lab, 40)
    s.line(967, 190, 967, 262); s.line(1253, 190, 1253, 262)
    s.step(80, 340, 2)
    s.lock(115, 312, 40)
    s.text(170, 352, "PII scrub", 40, K, "start")
    s.step(700, 330, 4)
    s.box(720, 330, 340, 100, "select", K, 38)
    s.box(1150, 330, 340, 100, "final test", K, 38)
    s.text(1105, 480, "split now: prove on the untouched set", 26, GREY)
    s.arrow(1105, 500, 1105, 560)
    s.box(830, 560, 550, 150, "rubric + judge", K, 44, weight=700, sub="other family than the candidates")
    s.step(830, 560, 5)
    s.arrow(1380, 635, 1440, 635)
    s.text(1455, 615, "pass", 34, G, "start"); s.text(1455, 668, "fail", 34, R, "start")
    s.stick(560, 590, B)
    s.step(480, 590, 6)
    s.arrow(1105, 800, 1105, 718, B)
    s.text(1000, 852, "humans check the judge → count FALSE PASSES", 38, B, weight=700)
    return s.save("d3-evidence")


def d4():
    # Numbers: demo/data/generic/report.md (cells), REPORT.md §3 and §7.3 (always-Opus under both judges),
    # DECISIONS.md "Open" (no strategy reaches the 90% floor; decision 22: floor set relative to Opus).
    s = Svg("Drawing 4 · The floor + proving it", "Part 4 · A draws the top (blue), B the bottom · dev, 360 requests")
    s.stick(130, 135, B); s.step(70, 135, 1)
    s.text(130, 300, "owner", 30, B)
    s.arrow(185, 190, 300, 190, B)
    s.box(300, 120, 520, 140, "FLOOR ≥ 90% ?", B, 64, sw=5.5, weight=700)
    s.step(860, 130, 2)
    s.text(900, 175, "regulated →", 40, B, "start")
    s.text(900, 230, "pinned to Large", 40, B, "start")
    y = 520
    x0, x1, lo, hi = 200, 1400, 60, 100
    X = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)
    s.step(150, 345, 3)
    s.text(190, 360, "best of 26 cells, Sol judge:  Sonnet 5.5 high  76.7%", 40, K, "start", weight=700)
    s.line(x0, y, x1, y, GREY, 3)
    for v in [60, 70, 80, 90, 100]:
        s.line(X(v), y - 12, X(v), y + 12, GREY, 3, check=False)
        s.text(X(v), y + 52, f"{v}", 30, GREY)
    s.line(X(90), y - 110, X(90), y + 18, B, 5, dash=True, check=False)
    s.text(X(90) + 14, y - 82, "floor 90", 30, B, "start")
    s.circle(X(72.5), y - 28, 15, K, 5, fill=K)
    s.text(X(72.5) - 22, y - 62, "Opus 72.5", 30, K, "end")
    s.circle(X(76.7), y - 28, 15, G, 5, fill=G)
    s.text(X(76.7) + 4, y - 62, "Sonnet 76.7", 30, G, "start")
    s.text(X(90) + 14, y - 20, "nobody reaches it ✗", 36, R, "start", weight=700)
    s.step(150, 700, 4)
    s.box(180, 620, 1240, 160, "FLOOR = always-Opus medium", K, 52, sw=6, weight=700,
          sub="72.5% Sol judge · 72.2% Opus judge · $3.81 / 360 req · p50 4.2 s · p95 9.3 s", sub_size=30, sub_color=K)
    s.note("a floor nobody reaches cannot drive routing: the floor becomes the model you would have paid for", y=850)
    return s.save("d4-floor")


def d5():
    # Numbers: REPORT.md §7.3 (in-sample, no-Nova configs a and e, Sol only / Opus only) and §7.4
    # (out of fold, nested CV, Opus only); same figures in RESULTS.md §5 (PR #3).
    s = Svg("Drawing 5 · Decision table", "Part 5 · grid pre-drawn, numbers filled live · dev, 360 requests")
    cs, co, cc = 920, 1180, 1440                     # column centres: Sol judge, Opus judge, cost
    s.text(80, 140, "vs always-Opus medium:  72.5% Sol · 72.2% Opus · $3.81", 32, GREY, "start")
    s.text(cs, 200, "Sol judge", 36, G, weight=700)
    s.text(co, 200, "Opus judge", 36, G, weight=700)
    s.text(cc, 200, "cost", 36, R, weight=700)
    s.line(60, 225, 1560, 225, K, 3.5, check=False)
    s.line(780, 160, 780, 640, K, 3.5, check=False)
    s.step(70, 270, 1)
    s.text(105, 280, "IN-SAMPLE", 30, K, "start", weight=700)
    s.text(280, 280, "(chosen + scored on the same data)", 26, GREY, "start")
    rows = [(345, "a) per type", "FAQ Sonnet low · extract Sonnet high · reason + OOS Luna 6",
             "+6.1 pp", "−4.2 pp", "[−7.5, −0.8]", "−79%"),
            (450, "always Sonnet medium", "", "+2.5 pp", "−1.1 pp", "", "−65%")]
    for yy, name, sub, vs, vo, ci, cost in rows:
        s.text(105, yy, name, 38, K, "start", weight=700)
        if sub:
            s.text(105, yy + 36, sub, 24, GREY, "start")
        s.text(cs, yy, vs, 40, G, weight=700)
        s.text(co, yy, vo, 40, G, weight=700)
        if ci:
            s.text(co, yy + 38, ci, 26, GREY)
        s.text(cc, yy, cost, 40, R, weight=700)
    s.line(60, 495, 1560, 495, EDGE, 2.5, rough=False, check=False)
    s.step(70, 535, 2)
    s.text(105, 545, "OUT OF FOLD", 30, K, "start", weight=700)
    s.text(320, 545, "(nested CV)", 26, GREY, "start")
    s.text(105, 610, "routed Sonnet medium @0.98", 38, K, "start", weight=700)
    s.text(cs, 610, "—", 40, GREY)
    s.text(co, 610, "+0.8 pp", 40, G, weight=700)
    s.text(co, 668, "[−0.8, +2.5]", 26, GREY)
    s.text(cc, 610, "−50%", 40, R, weight=700)
    s.ellipse(co, 598, 100, 34, K)
    s.step(70, 735, 3)
    s.text(110, 735, "Opus quality at half the cost holds under the strict judge;", 38, K, "start", weight=700)
    s.text(110, 790, "−79% holds only under the lenient judge (in-sample).", 38, K, "start", weight=700)
    s.note("[ ] = 95% CI of the difference in points · Luna 6 = GPT-6 Luna none · OOS = out-of-scope", y=860)
    return s.save("d5-table")


def d6():
    s = Svg("Drawing 6 · Runtime: route first, or cascade", "Part 6 · B draws, column 4 top · grey AWS labels in Part 8")
    y = 220
    s.text(100, y + 14, "request", 38)
    s.arrow(180, y, 230, y)
    boxes = [(230, 220, "router", "Decider on SageMaker / ECS"), (510, 200, "policy", "AppConfig"),
             (770, 220, "S | M | L", "Amazon Bedrock"), (1050, 250, "guardrails", "Bedrock Guardrails")]
    for i, (x, w, lab, aws) in enumerate(boxes):
        s.box(x, y - 60, w, 120, lab, K, 40)
        s.text(x + w / 2, y + 108, aws, 26, GREY)
        nxt = boxes[i + 1][0] if i + 1 < len(boxes) else 1370
        s.arrow(x + w, y, nxt, y)
    s.text(1465, y + 14, "answer", 38)
    s.step(230, y - 60, 1)
    s.step(280, 400, 2)
    s.poly_arrow([(340, y + 130), (340, 395), (880, 395), (880, y + 130)], R)
    s.text(610, 455, "confidence low → fallback UP to L", 38, R, weight=700)
    s.line(60, 520, 1540, 520, EDGE, 3, dash=True, check=False)
    yc = 690
    s.step(80, 580, 3)
    s.text(115, 593, "alternative:  CASCADE  (no router)", 38, K, "start", weight=700)
    s.text(150, yc + 14, "request", 36)
    s.arrow(230, yc, 300, yc, K, dash=True)
    s.box(300, yc - 50, 120, 100, "S", K, 40, dash=True)
    s.arrow(420, yc, 500, yc, K, dash=True)
    s.box(500, yc - 50, 200, 100, "check", K, 38, dash=True)
    s.arrow(700, yc, 800, yc, G, dash=True)
    s.text(815, yc + 14, "✓ answer", 38, G, "start", weight=700)
    s.arrow(600, yc + 50, 600, yc + 125, R, dash=True)
    s.text(630, yc + 135, "✗ → L   (pays twice: cost + latency)", 34, R, "start", weight=700)
    return s.save("d6-runtime")


def d8():
    s = Svg("Drawing 8 · Offline loop on AWS", "Part 8 · B draws one line under Drawing 6, column 4 bottom")
    row1 = [("invocation\nlogs", K), ("S3 +\nAthena", K), ("human\nlabels", B), ("Bedrock\nEvaluations", K)]
    row2 = [("benchmark\n(Step Functions)", K), ("new\npolicy", K), ("reviewed\nAppConfig deploy", B)]
    w, h = 300, 160
    xs1 = [70, 450, 830, 1210]
    for i, (lab, c) in enumerate(row1):
        s.box(xs1[i], 200, w, h, lab, c, 38, weight=700 if c == B else 400)
        if i < 3:
            s.arrow(xs1[i] + w, 280, xs1[i + 1], 280)
    xs2 = [180, 640, 1100]
    w2 = 340
    s.poly_arrow([(1360, 360), (1360, 445), (350, 445), (350, 540)])
    for i, (lab, c) in enumerate(row2):
        s.box(xs2[i], 540, w2, h, lab, c, 38, weight=700 if c == B else 400)
        if i < 2:
            s.arrow(xs2[i] + w2, 620, xs2[i + 1], 620)
    s.step(70, 200, 1)
    s.note("blue = a human decides (labels, policy approval)", y=800)
    return s.save("d8-aws-offline")


def d7():
    s = Svg("Drawing 7 · Day 90: stay inside the floor", "Part 9 · A draws, column 5 top")
    y = 250
    items = [("observe", 70, 260), ("drift?", 420, 230), ("re-benchmark\n(shadow)", 740, 330), ("reviewed\nrollout", 1160, 300)]
    for i, (lab, x, w) in enumerate(items):
        s.box(x, y - 80, w, 160, lab, K, 42)
        if i < 3:
            s.arrow(x + w, y, items[i + 1][1], y)
    s.step(70, y - 80, 1)
    s.poly_arrow([(1310, y + 80), (1310, 470), (200, 470), (200, y + 88)], R)
    s.text(755, 545, "alarm → automatic rollback", 44, R, weight=700)
    s.step(70, 680, 2)
    s.text(110, 695, "versions:  data · rubric · judge · model+prompt · policy", 44, K, "start", weight=700)
    s.note("every routing decision traces back to the evidence that approved it", y=820)
    return s.save("d7-day90")


def d7b():
    # Route = routed:sonnet-5.5:medium@0.98, the out-of-fold pick under the Opus judge (REPORT.md §7.4-7.5). Its full-dev
    # pick (demo/data/generic/frontier.dev.no_nova.opus_only.md): faq, reasoning, out_of_scope always_small (Sonnet
    # medium); extraction static:0.9 (event_router.route: Decider confidence >= 0.90 -> Sonnet medium, else Opus medium).
    # 0.98 is rel (frontier.py): per type, the cheapest policy with dev quality >= 0.98 x always-Opus; not a threshold.
    # Numbers: REPORT.md §5 (Sol vs Opus agreement, kappa, pass rates per type), §7.2 (Nova on the 42 misrouted FAQs);
    # same figures in RESULTS.md §3-4 (PR #3).
    # DECISIONS.md "Open": the Decider-uncertainty filter (decision 19) was dropped on 31 Oct; Nova Micro dropped 1 Nov.
    s = Svg("Drawing 7b · Who judges the judge? What does judging cost?", "Part 9 · B draws, A asks · dev, 360 requests")
    s.text(90, 194, "request", 36)
    s.arrow(160, 180, 200, 180)
    s.box(200, 125, 220, 110, "Decider", K, 40, weight=700); s.step(200, 125, 1)
    s.arrow(420, 160, 520, 138); s.arrow(420, 200, 520, 246)
    s.box(520, 92, 340, 92, "Sonnet 5.5 medium", K, 34, sub="FAQ · reasoning · OOS", sub_size=22)
    s.text(875, 150, "$$", 40, R, "start", weight=700)
    s.box(520, 200, 340, 92, "Opus 5.5 medium", K, 34, sub="extraction, confidence < 0.90", sub_size=22)
    s.text(875, 258, "$$$", 40, R, "start", weight=700)
    s.text(250, 322, "extraction with confidence ≥ 0.90 → Sonnet", 24, GREY, "start")
    s.arrow(950, 138, 1060, 165); s.arrow(980, 246, 1060, 205)
    s.box(1060, 125, 220, 110, "answer", K, 40)
    s.step(1300, 125, 2)
    s.arrow(1170, 235, 760, 380); s.arrow(1170, 235, 1240, 380)
    s.box(520, 380, 420, 110, "GPT-5.6 Sol", K, 40, weight=700, sub="judges every answer", sub_size=26)
    s.box(1000, 380, 420, 110, "Opus 5.5", K, 40, weight=700, sub="judges every answer", sub_size=26)
    s.step(70, 400, 3)
    s.text(105, 418, "agree?", 40, K, "start", weight=700)
    s.text(105, 470, "86.3%", 44, G, "start", weight=700)
    s.text(105, 512, "kappa 0.69", 30, G, "start")
    s.step(520, 555, 4)
    s.text(560, 570, "out-of-scope only:  agree 63.4%  ·  kappa 0.27", 38, R, "start", weight=700)
    s.text(560, 625, "OOS answers passed:  Sol 49.9%  ·  Opus 13.3%", 36, K, "start")
    s.text(560, 665, "Opus wants an explicit scope statement", 26, GREY, "start")
    s.box(50, 700, 690, 130, "", R, sw=5.5, fill=FILL_R); s.step(50, 700, 5)
    s.text(395, 755, "judge cost counts in total cost", 42, R, weight=700)
    s.text(395, 805, "total = $ answers + $ judging", 34, R)
    s.text(800, 745, "routed Sonnet medium @0.98: 0.98 = quality target", 28, GREY, "start")
    s.text(800, 783, "vs Opus per type, not a confidence cut", 28, GREY, "start")
    s.text(800, 821, "Nova Micro dropped: Opus passed 16.7% of its misrouted FAQs", 24, GREY, "start")
    s.note("where the two judges disagree is where the routing errors are", y=868)
    return s.save("d7b-judge")


# ====================================================================== board map
def board():
    s = Svg("Board plan · where each drawing goes", "pre-draw: title, 5 column lines, empty D5 grid")
    s.text(800, 140, "Eval-Driven LLM Routing", 48, K, weight=700)
    # columns follow the talk: left to right, top to bottom
    cols = [
        [("D1", "problem", "Part 1", K, 1), ("D2", "idea", "Part 2", K, 1)],
        [("D3", "evidence", "Part 3", K, 1), ("D4", "floor + proof", "Part 4", B, 1)],
        [("D5", "decision table", "Part 5\ngrid pre-drawn", K, 2)],
        [("D6", "runtime", "Part 6", K, 1.3), ("D8", "offline loop", "Part 8", K, 0.7)],
        [("D7", "day 90", "Part 9", K, 1), ("D7b", "who judges\nthe judge?", "Part 9", K, 1)],
    ]
    x, cw, gap, top, ch = 40, 288, 18, 175, 600
    for items in cols:
        s.rect(x, top, cw, ch, K, 3.5)
        total = sum(it[4] for it in items)
        yy = top + 14
        for code, name, part, col, wgt in items:
            h = (ch - 14 * (len(items) + 1)) * wgt / total
            s.box(x + 14, yy, cw - 28, h, code, col, 40, dash=True, sw=2.5, weight=700,
                  sub=name + "\n" + part, sub_size=30, sub_color=col)
            yy += h + 14
        x += cw + gap
    s.text(560, 850, "flip chart = parking lot · demo on the laptop screen (Part 7)", 28, GREY)
    s.box(1290, 805, 270, 66, "parking lot →", GREY, 30, sw=2.5)
    return s.save("board-plan")


ALL = [d1, d2, d3, d4, d5, d6, d8, d7, d7b, board]

if __name__ == "__main__":
    only = set(sys.argv[1:])
    for f in ALL:
        if not only or f.__name__ in only:
            print(f())
