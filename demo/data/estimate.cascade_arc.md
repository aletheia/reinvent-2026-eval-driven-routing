# ARC cascade projection (estimate, $0, no Bedrock call)

ESTIMATE ($0, no Bedrock call). Cascade Haiku 4.5 (off) -> Sonnet 5.5 medium -> Opus 5.5 medium on ARC dev 40 + held-out 300, with an independent DeepSeek V3.2 check. Haiku and check figures are ESTIMATES; escalation rates are ASSUMED scenarios.

| scenario | tokens | e1 (H->S) | e2 (S->O given escalated) | dev USD | warmup USD | held-out USD | total USD | check share of held-out |
|---|---|---|---|---|---|---|---|---|
| low | p25 | 5.00% | 0% | 0.0651 | 0.0081 | 0.3961 | 0.4693 | 33% |
| expected | mean | 19.52% | 25% | 0.0772 | 0.0104 | 0.6382 | 0.7259 | 26% |
| high | p95 | 40.00% | 50% | 0.1058 | 0.0158 | 1.4121 | 1.5337 | 16% |

Worst case (every call at its cap, every item escalates to Opus): $72.21
Break-even e1 vs measured always-Sonnet per answer (mean tokens, e2 = 25%): 7.6%

