"""Generate whiteboard-style board drawings for the chalk talk as SVG, then PNG (via headless Chrome).

  python3 make_drawings.py          -> board/*.svg and board/*.png
  python3 make_drawings.py d7b board -> only the named drawings (function names)

Marker colors match the talk: black = structure, green = quality, red = cost, blue = human decisions.
"""
from __future__ import annotations

import os
import pathlib
import shutil
import subprocess
import sys
from html import escape

OUT = pathlib.Path(__file__).parent / "board"
OUT.mkdir(exist_ok=True)
CHROME = os.environ.get("CHROME") or next(
    (c for c in ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                 shutil.which("google-chrome") or "", shutil.which("chromium") or ""] if c and os.path.exists(c)),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

K, R, G, B = "#1f1f1f", "#d62828", "#2a9d3a", "#1d4ed8"   # black, red, green, blue markers
GREY = "#8a8a8a"
FONT = "'Chalkboard SE', 'Marker Felt', 'Bradley Hand', 'Comic Neue', 'Comic Relief', sans-serif"  # last two: Linux fallback


class Svg:
    def __init__(self, w: int, h: int, title: str):
        self.w, self.h, self.parts = w, h, []
        # whiteboard background + caption strip (caption = what the drawing is; not drawn on the board)
        self.parts.append(f'<rect width="{w}" height="{h}" fill="#fbfbf8"/>')
        self.parts.append(f'<rect x="8" y="8" width="{w-16}" height="{h-16}" rx="14" fill="none" stroke="#d9d9d2" stroke-width="3"/>')
        self.text(24, 44, title, size=22, color=GREY, anchor="start")

    def text(self, x, y, s, size=28, color=K, anchor="middle", weight="normal", italic=False):
        st = ' font-style="italic"' if italic else ""
        for i, line in enumerate(str(s).split("\n")):
            self.parts.append(
                f'<text x="{x}" y="{y + i * size * 1.25}" font-family="{FONT}" font-size="{size}" fill="{color}" '
                f'text-anchor="{anchor}" font-weight="{weight}"{st}>{escape(line)}</text>')

    def box(self, x, y, w, h, label="", color=K, size=28, fill="none", dash=False, sw=4, text_color=None):
        d = ' stroke-dasharray="14 10"' if dash else ""
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill}" stroke="{color}" stroke-width="{sw}"{d}/>')
        if label:
            n = label.count("\n") + 1
            self.text(x + w / 2, y + h / 2 - (n - 1) * size * 0.62 + size * 0.35, label, size, text_color or color)

    def line(self, x1, y1, x2, y2, color=K, sw=4, dash=False):
        d = ' stroke-dasharray="12 10"' if dash else ""
        self.parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{sw}" stroke-linecap="round"{d}/>')

    def arrow(self, x1, y1, x2, y2, color=K, sw=4, dash=False):
        mid = f"a{len(self.parts)}"
        self.parts.append(
            f'<defs><marker id="{mid}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker></defs>')
        d = ' stroke-dasharray="12 10"' if dash else ""
        self.parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{sw}" '
                          f'stroke-linecap="round" marker-end="url(#{mid})"{d}/>')

    def path(self, d, color=K, sw=4, dash=False, fill="none", arrow=False):
        mid = f"p{len(self.parts)}"
        m = ""
        if arrow:
            self.parts.append(
                f'<defs><marker id="{mid}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">'
                f'<path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker></defs>')
            m = f' marker-end="url(#{mid})"'
        ds = ' stroke-dasharray="12 10"' if dash else ""
        self.parts.append(f'<path d="{d}" stroke="{color}" stroke-width="{sw}" fill="{fill}" stroke-linecap="round" stroke-linejoin="round"{ds}{m}/>')

    def circle(self, cx, cy, r, color=K, sw=4, fill="none"):
        self.parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" stroke="{color}" stroke-width="{sw}" fill="{fill}"/>')

    def ellipse(self, cx, cy, rx, ry, color=K, sw=4):
        self.parts.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" stroke="{color}" stroke-width="{sw}" fill="none"/>')

    def stick(self, x, y, color=B):
        self.circle(x, y, 16, color)
        self.line(x, y + 16, x, y + 62, color)
        self.line(x - 24, y + 34, x + 24, y + 34, color)
        self.line(x, y + 62, x - 18, y + 92, color)
        self.line(x, y + 62, x + 18, y + 92, color)

    def step(self, x, y, n):
        """Small grey stroke-order badge: draw in this order."""
        self.circle(x, y, 17, GREY, sw=2.5, fill="#fbfbf8")
        self.text(x, y + 7, str(n), 20, GREY)

    def save(self, name):
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}">'
               + "".join(self.parts) + "</svg>")
        p = OUT / f"{name}.svg"
        p.write_text(svg)
        png = OUT / f"{name}.png"
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--screenshot={png}",
                        f"--window-size={self.w},{self.h}", "--force-device-scale-factor=1", p.resolve().as_uri()],
                       check=True, capture_output=True)
        return png


# ------------------------------------------------------------------ D1 problem
def d1():
    s = Svg(900, 620, "Drawing 1 — The problem (Part 1, B draws)")
    s.box(150, 110, 150, 420, color=R, fill="#fde2e2")
    s.text(225, 330, "$$$", 64, R, weight="bold")
    s.step(120, 110, 1)
    s.text(360, 170, "100% of traffic", 34, K, "start")
    s.text(360, 215, "→ frontier model", 34, K, "start")
    s.step(340, 280, 2)
    s.text(370, 295, "\"to be safe\" ?", 34, R, "start")
    s.text(370, 340, "never measured", 26, GREY, "start", italic=True)
    s.step(340, 420, 3)
    s.text(370, 435, "room guess: ~ ___ %", 32, K, "start")
    s.text(370, 478, "really needs it", 26, K, "start")
    s.text(450, 585, "Keep the room's guess on the board — you come back to it in Part 5.", 22, GREY)
    return s.save("d1-problem")


# ------------------------------------------------------------------ D2 the if-statement
def d2():
    s = Svg(1000, 560, "Drawing 2 — The idea (Part 2, B draws)")
    s.text(110, 290, "request", 32)
    s.arrow(180, 280, 300, 280)
    s.box(300, 230, 200, 100, "router", K, 34)
    s.step(400, 210, 1)
    for i, (y, lab, cost) in enumerate([(140, "small", "$"), (280, "medium", "$$"), (420, "large", "$$$")]):
        s.arrow(500, 280, 660, y - 8)
        s.text(680, y, lab, 32, K, "start")
        s.text(830, y, cost, 32, R, "start", weight="bold")
    s.step(330, 395, 2)
    s.text(400, 410, "?", 90, K, weight="bold")
    s.text(400, 490, "which branch is SAFE ?", 30, K)
    return s.save("d2-idea")


# ------------------------------------------------------------------ D3 evidence
def d3():
    s = Svg(1200, 720, "Drawing 3 — Evidence: data + judge (Part 3, B draws left → right)")
    s.box(50, 110, 200, 90, "prod logs", K, 30); s.step(50, 105, 1)
    s.arrow(250, 155, 330, 155)
    s.box(330, 110, 170, 90, "sample", K, 30)
    s.text(150, 250, "🔒 PII scrub", 26, K); s.step(60, 242, 2)
    s.arrow(500, 155, 580, 155)
    s.box(580, 100, 560, 110, "", K)
    s.text(860, 140, "slices", 24, GREY); s.step(590, 95, 3)
    s.text(680, 185, "FAQ", 30); s.line(760, 150, 760, 200); s.text(850, 185, "Extract", 30); s.line(940, 150, 940, 200); s.text(1040, 185, "Reason", 30)
    s.step(590, 260, 4)
    s.box(620, 240, 210, 70, "select", K, 26); s.box(860, 240, 250, 70, "final test", K, 26)
    s.text(865, 345, "split now — prove on the untouched set", 22, GREY)
    s.arrow(860, 365, 860, 425)
    s.box(660, 425, 400, 100, "rubric + judge ⚖", K, 32); s.step(670, 420, 5)
    s.arrow(1060, 475, 1120, 475)
    s.text(1130, 455, "pass", 26, G, "start"); s.text(1130, 495, "fail", 26, R, "start")
    s.arrow(860, 650, 860, 530, B)
    s.stick(560, 560, B); s.step(500, 560, 6)
    s.text(860, 690, "humans check the judge → count FALSE PASSES", 26, B)
    return s.save("d3-evidence")


# ------------------------------------------------------------------ D4 floor + proof
def d4():
    s = Svg(1200, 760, "Drawing 4 — The floor + proving it (Part 4: A draws the top in blue, B draws the bottom)")
    s.stick(110, 110, B); s.step(60, 110, 1)
    s.text(110, 240, "owner", 24, B)
    s.arrow(160, 160, 270, 160, B)
    s.box(270, 105, 360, 110, "FLOOR  ≥ 90 %", B, 44, sw=5)
    s.step(650, 120, 2)
    s.text(700, 150, "regulated →", 30, B, "start"); s.text(700, 195, "pinned to Large", 30, B, "start")
    # number line
    y = 480
    x0, x1, lo, hi = 150, 1050, 85, 100
    X = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)
    s.step(110, y - 130, 3)
    s.text(150, y - 120, "Small on FAQ:  93 %  on  n = 200", 32, K, "start")
    s.line(x0, y, x1, y, GREY, 3)
    for v in [85, 90, 95, 100]:
        s.line(X(v), y - 10, X(v), y + 10, GREY, 3); s.text(X(v), y + 45, f"{v}", 24, GREY)
    s.line(X(90), y - 70, X(90), y + 15, B, 5, dash=True); s.text(X(90) + 12, y - 55, "floor 90", 24, B, "start")
    s.line(X(89.4), y - 22, X(93), y - 22, K, 5); s.line(X(89.4), y - 40, X(89.4), y - 4, K, 5)
    s.circle(X(93), y - 22, 13, G, 5, fill=G); s.text(X(93) + 25, y - 12, "93 measured", 26, G, "start")
    s.text(X(89.4) - 20, y + 95, "lower bound 89.4  <  90   ✗", 30, R, "start")
    s.step(110, 660, 4)
    s.box(250, 610, 700, 100, "RULE:  LOWER BOUND  ≥  FLOOR", K, 42, sw=5)
    return s.save("d4-floor")


# ------------------------------------------------------------------ D5 decision table
def d5():
    s = Svg(1200, 820, "Drawing 5 — Decision table (Part 5; grid pre-drawn, numbers filled live)")
    cols = [420, 640, 860]
    s.text(cols[0], 140, "Large", 32); s.text(cols[1], 140, "Medium", 32); s.text(cols[2], 140, "Small", 32)
    rows = [("FAQ  60%", [97, 96, 93]), ("Extract  25%", [96, 94, 85]), ("Reason  15%", [95, 86, 70])]
    s.line(80, 165, 980, 165, K, 3); s.line(300, 100, 300, 470, K, 3)
    for i, (name, vals) in enumerate(rows):
        y = 230 + i * 75
        s.text(90, y, name, 30, K, "start")
        for c, v in zip(cols, vals):
            s.text(c, y, str(v), 34, G)
        s.line(80, y + 30, 980, y + 30, "#d9d9d2", 2)
    s.text(90, 455, "cost / req", 30, R, "start")
    for c, v in zip(cols, ["1.0", "0.2", "0.02"]):
        s.text(c, 455, v, 34, R)
    s.step(60, 120, 1)
    # round 1 circles (black)
    s.ellipse(cols[1], 220, 55, 32, K); s.ellipse(cols[1], 295, 55, 32, K); s.ellipse(cols[0], 370, 55, 32, K)
    # round 2: FAQ moves to Small (blue dashed arrow + circle)
    s.ellipse(cols[2], 220, 55, 32, B, 5)
    s.arrow(cols[1] + 60, 205, cols[2] - 60, 205, B, 4, dash=True)
    s.text(1010, 215, "n=500", 26, B, "start"); s.text(1010, 248, "LB 90.9 ✓", 26, B, "start")
    s.step(60, 560, 2)
    s.text(90, 575, "n = 200 :  0.6×0.2 + 0.25×0.2 + 0.15×1.0  =  0.32   →  −68 %", 30, R, "start")
    s.step(60, 650, 3)
    s.text(90, 665, "n = 500 :  0.6×0.02 + 0.25×0.2 + 0.15×1.0  =  0.212  →  −79 %", 30, R, "start")
    s.text(600, 760, "black circles = round 1 (n=200) · blue = round 2 after more FAQ data", 22, GREY)
    return s.save("d5-table")


# ------------------------------------------------------------------ D6 runtime
def d6():
    s = Svg(1400, 780, "Drawing 6 — Runtime: route first, or cascade (Part 6, B draws; grey AWS labels added in Part 8)")
    y = 190
    s.text(90, y + 10, "request", 30); s.arrow(155, y, 215, y)
    boxes = [(215, 180, "router", "Decider on SageMaker/ECS"), (455, 170, "policy", "AppConfig"),
             (685, 160, "S | M | L", "Bedrock"), (905, 220, "guardrails", "Bedrock Guardrails")]
    for i, (x, w, lab, aws) in enumerate(boxes):
        s.box(x, y - 50, w, 100, lab, K, 32)
        s.text(x + w / 2, y + 85, aws, 21, GREY, italic=True)
        nxt = boxes[i + 1][0] if i + 1 < len(boxes) else 1185
        s.arrow(x + w, y, nxt, y)
    s.text(1250, y + 10, "answer", 30)
    s.step(220, y - 55, 1)
    # fallback, below the AWS labels
    s.step(250, 335, 2)
    s.path(f"M305,{y+105} L305,330 L765,330 L765,{y+105}", R, 4, arrow=True)
    s.text(535, 375, "confidence low → fallback UP to L", 28, R)
    # divider + cascade
    s.line(60, 440, 1340, 440, "#d9d9d2", 2, dash=True)
    yc = 600
    s.step(60, 495, 3)
    s.text(95, 505, "alternative:  CASCADE  (no router)", 28, K, "start")
    s.text(90, yc + 10, "request", 28, K, "start"); s.arrow(205, yc, 265, yc, K, dash=True)
    s.box(265, yc - 40, 90, 80, "S", K, 32, dash=True)
    s.arrow(355, yc, 425, yc, K, dash=True)
    s.box(425, yc - 40, 160, 80, "check", K, 30, dash=True)
    s.arrow(585, yc, 680, yc, G, dash=True); s.text(690, yc + 10, "✓  answer", 28, G, "start")
    s.arrow(505, yc + 40, 505, yc + 100, R, dash=True)
    s.text(540, yc + 100, "✗ → L   (pays twice: cost + latency)", 26, R, "start")
    return s.save("d6-runtime")


# ------------------------------------------------------------------ D7 day 90
def d7():
    s = Svg(1200, 560, "Drawing 7 — Day 90: stay inside the floor (Part 9, A draws under Drawing 6)")
    y = 170
    labels = [("observe", 70), ("drift?", 340), ("re-benchmark\n(shadow)", 590), ("reviewed\nrollout", 900)]
    w = [200, 170, 240, 220]
    for i, ((lab, x), ww) in enumerate(zip(labels, w)):
        s.box(x, y - 55, ww, 110, lab, K, 30)
        if i < 3:
            nx = labels[i + 1][1]
            s.arrow(x + ww, y, nx, y)
    s.step(70, y - 60, 1)
    s.path(f"M1010,{y+55} L1010,330 L170,330 L170,{y+57}", R, 4, arrow=True)
    s.text(590, 375, "alarm → automatic rollback", 30, R)
    s.step(70, 450, 2)
    s.text(110, 465, "versions:  data · rubric · judge · model+prompt · policy", 30, K, "start")
    s.text(600, 525, "every routing decision traces back to the evidence that approved it", 22, GREY)
    return s.save("d7-day90")


# ------------------------------------------------------------------ D8 AWS offline loop (Part 8)
def d8():
    s = Svg(1640, 330, "Drawing 6, Part 8 add-on — one line for the offline loop (B, small, under Drawing 6)")
    steps = ["invocation\nlogs", "S3 +\nAthena", "human\nlabels", "Bedrock\nEvaluations", "benchmark\n(Step Functions)", "new\npolicy", "reviewed\nAppConfig deploy"]
    x, w, gap, y = 30, 170, 34, 110
    for i, st in enumerate(steps):
        col = B if "human" in st or "reviewed" in st else K
        ww = w + (40 if "Step" in st or "AppConfig" in st else 0)
        s.box(x, y, ww, 110, st, col, 24)
        if i < len(steps) - 1:
            s.arrow(x + ww, y + 55, x + ww + gap, y + 55)
        x += ww + gap
    s.text(820, 290, "blue = a human decides (labels, policy approval)", 22, GREY)
    return s.save("d8-aws-offline")


# ------------------------------------------------------------------ D7b who judges the judge (Part 9)
def d7b():
    s = Svg(1600, 900, "Drawing 7b — Who judges the judge? What does judging cost? (Part 9, B draws, A asks; column 3 under Drawing 5)")
    # row 1: the router
    s.text(95, 180, "request", 30); s.arrow(160, 170, 210, 170)
    s.box(210, 120, 190, 100, "Decider", K, 32); s.step(215, 115, 1)
    s.arrow(400, 160, 500, 115); s.arrow(400, 180, 500, 225)
    s.box(500, 75, 230, 80, "Nova Micro", K, 28); s.text(745, 128, "$", 30, R, "start", weight="bold")
    s.box(500, 185, 230, 80, "Opus 5.5", K, 28); s.text(745, 238, "$$$", 30, R, "start", weight="bold")
    s.arrow(775, 115, 870, 160); s.arrow(810, 225, 870, 180)
    s.box(870, 120, 170, 100, "answer", K, 30)
    # which answers get judged
    s.arrow(955, 220, 955, 300)
    s.box(820, 300, 270, 90, "judge which?", K, 28); s.step(825, 295, 2)
    s.text(1110, 330, "low confidence (Decider as filter)", 23, K, "start")
    s.text(1110, 365, "+ ~5% at random, weighted", 23, K, "start")
    s.text(1110, 405, "random share: confident-and-wrong", 20, GREY, "start", italic=True)
    s.text(1110, 430, "requests are never judged without it", 20, GREY, "start", italic=True)
    s.arrow(955, 390, 955, 470)
    # cheap independent judge -> threshold -> back to the Decider
    s.box(780, 470, 350, 110, "cheap judge\nother family · sees Q + A", G, 28, sw=5); s.step(785, 465, 3)
    s.arrow(780, 525, 545, 525, G, 5)
    s.text(662, 505, "learning signal", 24, G)
    s.box(255, 475, 290, 100, "threshold\nper request type", K, 28)
    s.arrow(305, 475, 305, 220, G, 5)
    s.text(40, 300, "Decider can't", 24, R, "start"); s.text(40, 330, "judge itself:", 24, R, "start")
    s.text(40, 360, "circular ✗", 24, R, "start")
    # reference grader + agreement check on a sample
    s.box(780, 700, 350, 100, "GPT-5.6 Sol\nreference grader", K, 28, dash=True); s.step(785, 695, 4)
    s.line(955, 580, 955, 700, K, 4, dash=True)
    s.text(970, 645, "agreement per type, on a sample", 22, K, "start")
    s.text(1150, 735, "below a bar fixed in advance →", 24, B, "start")
    s.text(1150, 770, "no dynamic routing for that type", 24, B, "start")
    # cost callout
    s.box(60, 660, 600, 140, "", R, sw=5, fill="#fde2e2"); s.step(65, 655, 5)
    s.text(360, 718, "judge cost counts in total cost", 32, R, weight="bold")
    s.text(360, 765, "total = $ answers + $ judging", 28, R)
    s.text(800, 865, "green = learning signal · dashed = sample only · blue = decided before the run", 22, GREY)
    return s.save("d7b-judge")


# ------------------------------------------------------------------ board map
def board():
    s = Svg(1500, 700, "Board plan — where each drawing goes (pre-draw: title, 4 column lines, empty grid of D5)")
    s.text(750, 95, "Eval-Driven LLM Routing", 38, K, weight="bold")
    cols = [(40, 300, ["D1  problem", "D2  idea"]), (360, 400, ["D3  evidence", "D4  floor + proof"]),
            (780, 300, ["D5  decision table", "D7b  who judges\n the judge?"]), (1100, 360, ["D6  runtime", "D7  day 90"])]
    for x, w, items in cols:
        s.box(x, 130, w, 480, "", K, sw=3)
        for i, it in enumerate(items):
            h = 480 / len(items)
            s.box(x + 15, 145 + i * h, w - 30, h - 30, it, B if "floor" in it else K, 28, dash=True, sw=2)
    s.box(1250, 625, 210, 60, "parking lot →", GREY, 22, sw=2)
    s.text(600, 660, "flip chart for the parking lot · demo on the laptop screen (Part 7)", 22, GREY)
    return s.save("board-plan")


if __name__ == "__main__":
    fns = [d1, d2, d3, d4, d5, d6, d7, d7b, d8, board]
    only = set(sys.argv[1:])
    for f in fns:
        if not only or f.__name__ in only:
            print(f())
