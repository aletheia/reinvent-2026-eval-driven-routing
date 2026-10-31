## Generic-prompt matrix: dev cost estimate (ESTIMATE, $0)

ESTIMATE, no model called. Dev only (360 items). Token proxies and reasoning-token assumptions as in the module docstring.

Ledger $27.41 of $65.00; remaining $37.59.

| model | class | level | access | answers | Sol judge | Ministral | DeepSeek | typical (360) | reasoning slice only (80) | +1k reasoning | worst |
|---|---|---|---|---|---|---|---|---|---|---|---|
| nova-micro | small | none | invocable | $0.01 | $0.95 | $0.024 | - | **$0.98** | $0.12 | $0.05 | $1.00 |
| gpt-5.6-luna | small | none | needs_access | $0.04 | $0.95 | $0.024 | $0.11 | **$1.12** | $0.15 | $0.43 | $1.28 |
| gpt-5.6-luna | small | low | needs_access | $0.17 | $0.95 | $0.024 | $0.11 | **$1.25** | $0.18 | $0.43 | $1.97 |
| gpt-5.6-luna | small | medium | needs_access | $0.47 | $0.95 | $0.024 | $0.11 | **$1.55** | $0.24 | $0.43 | $2.83 |
| gpt-5.6-luna | small | high | needs_access | $1.34 | $0.95 | $0.024 | $0.11 | **$2.42** | $0.44 | $0.43 | $4.56 |
| gpt-6-luna | small | none | needs_access | $0.02 | $0.95 | $0.024 | $0.11 | **$1.10** | $0.14 | $0.18 | $1.16 |
| gpt-6-luna | small | low | needs_access | $0.07 | $0.95 | $0.024 | $0.11 | **$1.15** | $0.16 | $0.18 | $1.45 |
| gpt-6-luna | small | medium | needs_access | $0.20 | $0.95 | $0.024 | $0.11 | **$1.28** | $0.18 | $0.18 | $1.81 |
| gpt-6-luna | small | high | needs_access | $0.56 | $0.95 | $0.024 | $0.11 | **$1.64** | $0.26 | $0.18 | $2.53 |
| haiku-4.5 | small | off | needs_access | $0.18 | $0.95 | $0.024 | - | **$1.16** | $0.15 | $1.80 | $1.80 |
| haiku-4.5 | small | budget_1024 | needs_access | $2.03 | $0.95 | $0.024 | - | **$3.00** | $0.56 | $1.80 | $3.64 |
| haiku-4.5 | small | budget_4096 | needs_access | $5.58 | $0.95 | $0.024 | - | **$6.56** | $1.35 | $1.80 | $9.17 |
| sonnet-5.5 | medium | low | needs_access | $1.66 | $1.08 | $0.035 | - | **$2.78** | $0.27 | $3.60 | $8.62 |
| sonnet-5.5 | medium | medium | needs_access | $1.66 | $1.08 | $0.035 | - | **$2.78** | $0.27 | $3.60 | $15.82 |
| sonnet-5.5 | medium | high | needs_access | $8.86 | $1.08 | $0.035 | - | **$9.98** | $1.87 | $3.60 | $30.22 |
| gpt-5.6-terra | medium | none | needs_access | $1.94 | $1.08 | $0.035 | $0.13 | **$3.18** | $0.32 | $4.32 | $10.19 |
| gpt-5.6-terra | medium | low | needs_access | $3.23 | $1.08 | $0.035 | $0.13 | **$4.48** | $0.61 | $4.32 | $10.19 |
| gpt-5.6-terra | medium | medium | needs_access | $6.26 | $1.08 | $0.035 | $0.13 | **$7.50** | $1.28 | $4.32 | $18.83 |
| gpt-5.6-terra | medium | high | needs_access | $14.90 | $1.08 | $0.035 | $0.13 | **$16.14** | $3.20 | $4.32 | $36.11 |
| opus-5.5 | large | low | invocable | $3.66 | $1.08 | $0.035 | - | **$4.77** | $0.45 | $7.92 | $17.62 |
| opus-5.5 | large | medium | invocable | $3.66 | $1.08 | $0.035 | - | **$4.77** | $0.45 | $7.92 | $33.46 |
| opus-5.5 | large | high | invocable | $19.50 | $1.08 | $0.035 | - | **$20.61** | $3.97 | $7.92 | $65.14 |
| gpt-5.6-sol | large | none | invocable | $3.33 | $1.08 | $0.035 | $0.13 | **$4.57** | $0.44 | $7.20 | $16.26 |
| gpt-5.6-sol | large | low | invocable | $5.49 | $1.08 | $0.035 | $0.13 | **$6.73** | $0.92 | $7.20 | $16.26 |
| gpt-5.6-sol | large | medium | invocable | $10.53 | $1.08 | $0.035 | $0.13 | **$11.77** | $2.04 | $7.20 | $30.66 |
| gpt-5.6-sol | large | high | invocable | $24.93 | $1.08 | $0.035 | $0.13 | **$26.17** | $5.24 | $7.20 | $59.46 |

Total (26 cells): typical **$149.46** (answers $120.26, Sol $26.47, Ministral $0.78, DeepSeek $1.95); worst $402.06. Invocable today (no new agreement): 8 cells, typical $80.40.
### Options vs the remaining $37.59 (PROPOSALS; typical only, worst cases exceed it)

- A. All 26 cells on the 80 dev reasoning items only: typical $25.25.
- B. Each model at its base level on all 360 dev items ($19.66) + every other level on the 80 reasoning items ($23.21) = typical $42.87; worst (scaled) $116.98. Part runnable without new agreements (Nova, Opus, Sol): $22.94.
- C. B without Opus high and Sol high: typical $33.66.

Every pass would stop at the $65 ledger cap (models.check_budget) whatever the estimate says.
