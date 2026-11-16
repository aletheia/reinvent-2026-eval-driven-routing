# SQuAD 2.0 / IFEval / BigCodeBench: run status (16 Nov 2026, ~15:25 Europe/Rome)

Method and pre-registrations: DATASETS-squad.md, DATASETS-ifeval.md, DATASETS-bigcodebench.md (committed in 6d51d16
before any answer). Interim numbers (always-arms only, no routed arm yet): `demo/data/more_datasets.interim.json`.

## Measured spend by step (ledger on this branch)

| dataset | phase A | dev Luna | dev Opus | dev Sonnet | held-out Luna | held-out Opus | held-out Sonnet | total |
|---|---|---|---|---|---|---|---|---|
| SQuAD 2.0 | 0.0327 | 0.0021 | 0.2366 | 0.0880 | 0.0138 | 1.6357 | 0.5908 | 2.60 |
| IFEval | 0.0087 | 0.0064 | 1.2855 | 0.3549 | not run | not run | not run | 1.66 |
| BigCodeBench | 0.0243 | 0.0070 | 1.0876 | 0.2676 | not run | not run | not run | 1.39 |

## $10 rule, re-projected from MEASURED dev cost (held-out = dev arm x 300/40)

- **SQuAD 2.0:** spent $2.60; still to run dev routed (<= $0.24) + held-out routed (<= $1.64): total <= ~$4.5. Runs.
  Blocked only on the Mac Decider labels (`/workspace/squad_decider.tgz`).
- **IFEval: STOPPED.** Spent $1.66. Held-out Opus ~$9.64 + Sonnet ~$2.66 + Luna ~$0.05 = ~$14.0 before the routed arm
  (routed adds $0.05 to $9.64 + dev routed <= $1.29); ~$11.4 even without always-Sonnet. Opus answers averaged 1,180
  output tokens (analogue estimate assumed ~611). Needs Luca's go and a ceiling.
- **BigCodeBench: STOPPED.** Spent $1.39. Held-out Opus ~$8.16 + Sonnet ~$2.01 + Luna ~$0.05 = ~$11.6 before routed;
  dev Opus beat Luna 36 vs 21 of 39, so the routed arm will be Opus-heavy (up to +$8.2 held-out, +$1.1 dev).
  Opus averaged 938 output tokens (analogue estimate ~456). Needs Luca's go and a ceiling.
