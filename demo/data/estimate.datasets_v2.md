# Datasets v2: dev cost estimate (no calls; `uv run --group data python estimate_datasets_v2.py`)

Prices from config.json only. Missing prices: none. Opus judge at models.large $4.4/$22.0 per 1M. MATH L5 official solutions are 3.03x GSM8K's (866 vs 286 chars), used to scale math output. Typical = assumptions in the module docstring; worst = every answer at its max_tokens cap and every verdict at 1,200 tokens.

| cell | math_hard (n=90) | code (n=80) | long_doc_qa (n=60) | multi_turn (n=78) | summarization (n=60) | translation (n=60) | answers $ | Opus judge $ | total $ | worst $ |
|---|---|---|---|---|---|---|---|---|---|---|
| always Opus 5.5 medium (reference) | 0.97 | 0.65 | 2.42 | 1.97 | 2.85 | 1.31 | 7.35 | 2.81 | 10.16 | 76.69 |
| always Sonnet 5.5 medium (baseline) | 0.40 | 0.19 | 1.08 | 1.25 | 1.72 | 0.73 | 2.74 | 2.63 | 5.37 | 44.00 |
| always GPT-6 Luna none (cheap) | 0.11 | 0.01 | 0.03 | 0.74 | 1.13 | 0.49 | 0.08 | 2.43 | 2.50 | 11.43 |
| always Haiku 4.5 off | 0.31 | 0.07 | 0.38 | 0.86 | 1.31 | 0.57 | 1.00 | 2.50 | 3.50 | 14.81 |
| router (config a, ASSUMED class mapping) | 0.11 | 0.01 | 1.08 | 1.25 | 1.96 | 0.90 | 2.56 | 2.73 | 5.29 | 42.66 |

Per-type cells = answers + Opus judge for that cell. Judge only on summarization, translation, multi_turn and 30% of math (local metrics elsewhere).

Mean tokens per item (input fit / assumed output):

| cell | math_hard | code | long_doc_qa | multi_turn | summarization | translation |
|---|---|---|---|---|---|---|
| always Opus 5.5 medium (reference) | 238 / 377 | 283 / 310 | 8529 / 125 | 470 / 533 | 2667 / 701 | 454 / 472 |
| always Sonnet 5.5 medium (baseline) | 238 / 269 | 283 / 184 | 8529 / 89 | 470 / 416 | 2667 / 415 | 454 / 280 |
| always GPT-6 Luna none (cheap) | 168 / 152 | 196 / 113 | 5243 / 50 | 311 / 67 | 1655 / 257 | 300 / 173 |
| always Haiku 4.5 off | 173 / 376 | 204 / 127 | 5777 / 124 | 331 / 167 | 1815 / 288 | 319 / 194 |
| router (config a, ASSUMED class mapping) | 168 / 152 | 196 / 113 | 8529 / 96 | 470 / 411 | 2667 / 691 | 454 / 465 |
