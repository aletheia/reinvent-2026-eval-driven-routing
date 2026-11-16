# SQuAD 2.0 / IFEval / BigCodeBench: $0 cost projection (no Bedrock call)

Ledger on this branch: $228.34 of $500.00 (remaining $271.66). Dev + held-out, 20 discarded warmup calls per arm. Output tokens are MEASURED on dev_v2 analogue slices with the same three cells, not on these datasets; routed expected assumes 50% Opus (no tier map yet). Worst = every output at the cell cap.

## SQuAD 2.0 (40 dev + 300 held-out)

Analogue: long_doc_qa

| arm | low | expected | high | worst (cap) |
|---|---|---|---|---|
| always-luna | 0.02 | 0.02 | 0.02 | 0.28 |
| always-opus | 2.54 | 3.10 | 4.81 | 48.38 |
| always-sonnet | 0.97 | 1.14 | 1.54 | 21.99 |
| routed | 0.02 | 1.56 | 4.81 | 48.38 |
| phase A (one Sonnet call) | | 0.035 | | 0.078 |
| **total Luna + Opus + routed + phase A** | **2.61** | **4.72** | **9.67** | **97.13** |
| total incl. always-Sonnet | 3.58 | 5.86 | 11.21 | 119.12 |

Flag expected > $10: False; high > $10: True.

## IFEval (40 dev + 300 held-out)

Analogue: summarization, multi_turn, translation

| arm | low | expected | high | worst (cap) |
|---|---|---|---|---|
| always-luna | 0.03 | 0.03 | 0.06 | 0.28 |
| always-opus | 3.89 | 5.20 | 9.39 | 47.88 |
| always-sonnet | 1.12 | 1.43 | 2.08 | 21.76 |
| routed | 0.03 | 2.62 | 9.39 | 47.88 |
| phase A (one Sonnet call) | | 0.009 | | 0.038 |
| **total Luna + Opus + routed + phase A** | **3.95** | **7.86** | **18.84** | **96.08** |
| total incl. always-Sonnet | 5.07 | 9.28 | 20.93 | 117.84 |

Flag expected > $10: False; high > $10: True.

## BigCodeBench (instruct, v0.1.4) (40 dev + 300 held-out)

Analogue: code; output tokens x 3.59 = mean BigCodeBench reference code chars (661, code_prompt + canonical_solution) / mean MBPP reference chars (184); ASSUMPTION, conservative

| arm | low | expected | high | worst (cap) |
|---|---|---|---|---|
| always-luna | 0.03 | 0.05 | 0.08 | 0.28 |
| always-opus | 2.17 | 4.27 | 11.87 | 48.19 |
| always-sonnet | 0.90 | 1.70 | 3.80 | 21.91 |
| routed | 0.03 | 2.16 | 11.87 | 48.19 |
| phase A (one Sonnet call) | | 0.025 | | 0.062 |
| **total Luna + Opus + routed + phase A** | **2.26** | **6.50** | **23.85** | **96.73** |
| total incl. always-Sonnet | 3.16 | 8.20 | 27.65 | 118.64 |

Flag expected > $10: False; high > $10: True.

## All three datasets

| | low | expected | high | worst |
|---|---|---|---|---|
| Luna + Opus + routed + phase A | 8.82 | 19.08 | 52.36 | 289.94 |
| incl. always-Sonnet | 11.81 | 23.35 | 59.78 | 355.60 |
