"""Shared settings for every part of the chalk-talk video.

Keep the look and the voices here so all parts stay consistent.
"""
from __future__ import annotations

import pathlib

ROOT = pathlib.Path(__file__).parent
BUILD = ROOT / "build"
CASTS = ROOT / "casts"   # real terminal recordings of the demo (capture_term.py), replayed in Part 7

# ---- video
WIDTH, HEIGHT = 1920, 1080
OUT_FPS = 30            # final video frame rate
ANIM_FPS = 15           # drawn frames per second while a stroke is animating (held between)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# ---- talk
TALK_TITLE = "Eval-Driven LLM Routing"
TALK_SUBTITLE = "AWS re:Invent 2026 · chalk talk"

# ---- speakers (both male). Change a voice here and re-run build.py; other settings stay the same.
# engine "generative" is Polly's most natural engine. gain_db evens out loudness between the two voices.
SPEAKERS = {
    "LUCA": {"name": "Luca", "voice": "Matthew", "engine": "generative", "gain_db": 7.0, "color": "#e07a1f"},
    "OLIVIER": {"name": "Olivier", "voice": "Brian", "engine": "generative", "gain_db": 5.6, "color": "#1b8a8f"},
}

# Polly region, pinned so a stray AWS region in the shell can't break builds (voices verified here 2026-10-27)
POLLY_REGION = "us-east-1"

# ---- pacing (seconds)
TITLE_CARD = 3.0         # title card before the part starts
GAP_SENTENCE = 0.30      # between sentences of one paragraph
GAP_PARAGRAPH = 0.55     # between paragraphs, same speaker
GAP_SPEAKER = 0.75       # when the speaker changes
END_HOLD = 2.0           # still frame at the end

# ---- drawing speed
STROKE_PX_PER_SEC = 520.0
TEXT_CHARS_PER_SEC = 13.0
MIN_ELEMENT_SEC = 0.25
STEP_GAP = 0.15
