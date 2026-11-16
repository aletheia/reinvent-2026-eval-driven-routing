# COM322 Benchmark: Routed vs Sonnet and Routed vs Opus

Measured held-out numbers only. No new Bedrock calls. Differences are Routed minus the baseline: a negative accuracy Δpp is points given up; a negative cost or latency Δ% is money or time saved. USD saved per 1,000 answers is scaled from held-out `answers_usd` and n; a negative dollar figure is extra spend. The exchange rate is computed only when both the accuracy point estimate and the cost point estimate are lower for Routed.

This report is about the difference, not about winning or losing. An automatically tuned router — Luna or Opus, never Sonnet, with rules frozen from 40 dev items — is compared with always-Sonnet and always-Opus on nine held-out datasets. For each dataset the tables show how many accuracy points Routed gives up (Δpp, with a 95% CI), how much cost changes (Δ%, and dollars saved per 1,000 answers), and how much latency changes (p50 and p95 Δ%). Where Routed is both less accurate and cheaper, an exchange rate is given: the percent of cost saved per accuracy point given up. Elsewhere that cell is n/a. Whether a few points of accuracy are worth the saving is for the reader to decide.

## Points given up vs money saved

One point per dataset. Horizontal and vertical whiskers are the paired-bootstrap 95% CI on cost Δ% and accuracy Δpp. The shaded region is where accuracy is given up and money is saved. Left of the vertical axis is a cost saving; below the horizontal axis is a lower pass rate.

![Points given up vs money saved](docs/benchmark/scatter-accuracy-vs-cost.png)

Exchange rate: percent of cost saved per accuracy point given up. n/a when Routed is not both less accurate and cheaper.

### Routed vs Sonnet

| dataset | Acc. Δpp | Cost Δ% | USD saved / 1,000 answers | % cost saved per pp given up |
|---|---:|---:|---:|---|
| ARC (Easy+Challenge) | −2.67 | −98.2% | +$1.72 | 36.8% / pp |
| SQuAD 2.0 | +3.67 | +67.2% | −$1.29 | n/a |
| IFEval | +0.33 | −11.6% | +$0.84 | n/a |
| BigCodeBench (instruct, v0.1.4) | +22.22 | +245.0% | −$13.53 | n/a |
| MMLU-Pro | −9.00 | −68.6% | +$2.18 | 7.6% / pp |
| BIG-Bench Hard | −14.67 | +40.2% | −$0.89 | n/a |
| DROP | −1.67 | +129.3% | −$2.93 | n/a |
| CLINC150 (plus) | +0.67 | +49.2% | −$1.35 | n/a |
| Banking77 | +1.00 | −18.2% | +$0.48 | n/a |

### Routed vs Opus

| dataset | Acc. Δpp | Cost Δ% | USD saved / 1,000 answers | % cost saved per pp given up |
|---|---:|---:|---:|---|
| ARC (Easy+Challenge) | −2.33 | −99.3% | +$4.14 | 42.5% / pp |
| SQuAD 2.0 | −7.33 | −39.6% | +$2.10 | 5.4% / pp |
| IFEval | −6.00 | −71.9% | +$16.31 | 12.0% / pp |
| BigCodeBench (instruct, v0.1.4) | −4.04 | −12.7% | +$2.77 | 3.1% / pp |
| MMLU-Pro | −14.33 | −89.1% | +$8.20 | 6.2% / pp |
| BIG-Bench Hard | −16.67 | −48.8% | +$2.94 | 2.9% / pp |
| DROP | −2.00 | −11.8% | +$0.70 | 5.9% / pp |
| CLINC150 (plus) | −4.33 | −35.8% | +$2.28 | 8.3% / pp |
| Banking77 | −4.00 | −69.7% | +$4.93 | 17.4% / pp |

## Routed vs Sonnet, per dataset

Held-out answer cost only. USD saved per 1,000 answers = (Sonnet cost − Routed cost) / n × 1,000.

| dataset | n | Acc. Δpp | 95% CI | Cost Δ% | 95% CI | USD saved / 1,000 answers | p50 Δ% | 95% CI | p95 Δ% | % cost saved per pp given up |
|---|---:|---:|---|---:|---|---:|---:|---|---:|---|
| ARC (Easy+Challenge) | 300 | −2.67 | [−4.67, −1.00] | −98.2% | [−98.3%, −98.2%] | +$1.72 | −63.9% | [−65.4%, −62.7%] | −57.8% | 36.8% / pp |
| SQuAD 2.0 | 300 | +3.67 | [−1.33, +8.33] | +67.2% | [+50.4%, +84.4%] | −$1.29 | +49.3% | [+28.2%, +60.5%] | +56.7% | n/a |
| IFEval | 300 | +0.33 | [−4.33, +4.67] | −11.6% | [−31.8%, +10.8%] | +$0.84 | −46.7% | [−53.4%, −34.5%] | +4.7% | n/a |
| BigCodeBench (instruct, v0.1.4) | 297 | +22.22 | [+16.84, +27.61] | +245.0% | [+226.5%, +263.7%] | −$13.53 | +126.1% | [+117.0%, +144.4%] | +132.1% | n/a |
| MMLU-Pro | 300 | −9.00 | [−13.33, −4.67] | −68.6% | [−77.9%, −58.6%] | +$2.18 | −60.1% | [−63.0%, −56.8%] | −26.6% | 7.6% / pp |
| BIG-Bench Hard | 300 | −14.67 | [−19.00, −10.33] | +40.2% | [+22.4%, +57.3%] | −$0.89 | −4.4% | [−32.6%, +8.0%] | +49.2% | n/a |
| DROP | 300 | −1.67 | [−4.67, +1.00] | +129.3% | [+118.0%, +140.2%] | −$2.93 | +55.7% | [+47.8%, +62.0%] | +93.3% | n/a |
| CLINC150 (plus) | 300 | +0.67 | [−2.33, +3.67] | +49.2% | [+36.5%, +62.0%] | −$1.35 | +45.2% | [+35.7%, +52.3%] | +32.0% | n/a |
| Banking77 | 300 | +1.00 | [−2.33, +4.33] | −18.2% | [−32.4%, −3.0%] | +$0.48 | −42.0% | [−48.7%, −34.0%] | +40.7% | n/a |

## Routed vs Opus, per dataset

Held-out answer cost only. USD saved per 1,000 answers = (Opus cost − Routed cost) / n × 1,000.

| dataset | n | Acc. Δpp | 95% CI | Cost Δ% | 95% CI | USD saved / 1,000 answers | p50 Δ% | 95% CI | p95 Δ% | % cost saved per pp given up |
|---|---:|---:|---|---:|---|---:|---:|---|---:|---|
| ARC (Easy+Challenge) | 300 | −2.33 | [−4.33, −0.67] | −99.3% | [−99.3%, −99.2%] | +$4.14 | −74.6% | [−75.8%, −73.8%] | −70.6% | 42.5% / pp |
| SQuAD 2.0 | 300 | −7.33 | [−11.33, −3.67] | −39.6% | [−45.7%, −33.6%] | +$2.10 | −16.9% | [−28.9%, −10.8%] | −1.7% | 5.4% / pp |
| IFEval | 300 | −6.00 | [−9.67, −2.33] | −71.9% | [−78.0%, −65.1%] | +$16.31 | −69.9% | [−73.8%, −63.5%] | −42.8% | 12.0% / pp |
| BigCodeBench (instruct, v0.1.4) | 297 | −4.04 | [−7.41, −0.67] | −12.7% | [−17.2%, −8.6%] | +$2.77 | −11.1% | [−14.1%, −5.1%] | −78.9% | 3.1% / pp |
| MMLU-Pro | 300 | −14.33 | [−18.67, −10.00] | −89.1% | [−92.4%, −85.6%] | +$8.20 | −75.5% | [−77.2%, −73.6%] | −55.4% | 6.2% / pp |
| BIG-Bench Hard | 300 | −16.67 | [−21.33, −12.33] | −48.8% | [−55.4%, −42.6%] | +$2.94 | −43.7% | [−59.9%, −35.7%] | −19.4% | 2.9% / pp |
| DROP | 300 | −2.00 | [−4.33, +0.33] | −11.8% | [−16.1%, −7.8%] | +$0.70 | −7.2% | [−11.3%, −4.4%] | −12.6% | 5.9% / pp |
| CLINC150 (plus) | 300 | −4.33 | [−7.00, −2.00] | −35.8% | [−41.4%, −30.5%] | +$2.28 | −16.2% | [−19.9%, −13.1%] | +2.9% | 8.3% / pp |
| Banking77 | 300 | −4.00 | [−7.67, −0.33] | −69.7% | [−75.0%, −64.2%] | +$4.93 | −69.7% | [−73.4%, −65.3%] | −25.5% | 17.4% / pp |

## Accuracy

Paired-bootstrap 95% CI on Routed − baseline, in percentage points. A negative value is points given up.

![Accuracy Δpp](docs/benchmark/accuracy-delta.png)

### Routed vs Sonnet

| dataset | n | Routed | Sonnet | Δpp | 95% CI |
|---|---:|---:|---:|---:|---|
| ARC (Easy+Challenge) | 300 | 97.3% | 100.0% | −2.67 | [−4.67, −1.00] |
| SQuAD 2.0 | 300 | 80.7% | 77.0% | +3.67 | [−1.33, +8.33] |
| IFEval | 300 | 88.0% | 87.7% | +0.33 | [−4.33, +4.67] |
| BigCodeBench (instruct, v0.1.4) | 297 | 88.9% | 66.7% | +22.22 | [+16.84, +27.61] |
| MMLU-Pro | 300 | 78.3% | 87.3% | −9.00 | [−13.33, −4.67] |
| BIG-Bench Hard | 300 | 81.7% | 96.3% | −14.67 | [−19.00, −10.33] |
| DROP | 300 | 87.7% | 89.3% | −1.67 | [−4.67, +1.00] |
| CLINC150 (plus) | 300 | 92.3% | 91.7% | +0.67 | [−2.33, +3.67] |
| Banking77 | 300 | 82.0% | 81.0% | +1.00 | [−2.33, +4.33] |

### Routed vs Opus

| dataset | n | Routed | Opus | Δpp | 95% CI |
|---|---:|---:|---:|---:|---|
| ARC (Easy+Challenge) | 300 | 97.3% | 99.7% | −2.33 | [−4.33, −0.67] |
| SQuAD 2.0 | 300 | 80.7% | 88.0% | −7.33 | [−11.33, −3.67] |
| IFEval | 300 | 88.0% | 94.0% | −6.00 | [−9.67, −2.33] |
| BigCodeBench (instruct, v0.1.4) | 297 | 88.9% | 92.9% | −4.04 | [−7.41, −0.67] |
| MMLU-Pro | 300 | 78.3% | 92.7% | −14.33 | [−18.67, −10.00] |
| BIG-Bench Hard | 300 | 81.7% | 98.3% | −16.67 | [−21.33, −12.33] |
| DROP | 300 | 87.7% | 89.7% | −2.00 | [−4.33, +0.33] |
| CLINC150 (plus) | 300 | 92.3% | 96.7% | −4.33 | [−7.00, −2.00] |
| Banking77 | 300 | 82.0% | 86.0% | −4.00 | [−7.67, −0.33] |

## Cost

Held-out answer cost only (the 300 answers, or 297 on BigCodeBench), not phase-A or dev spend. A negative Δ% is money saved. USD saved per 1,000 answers is the same difference, scaled.

![Cost Δ%](docs/benchmark/cost-delta.png)

### Routed vs Sonnet

| dataset | n | Routed $ | Sonnet $ | Δ% | 95% CI | USD saved / 1,000 answers |
|---|---:|---:|---:|---:|---|---:|
| ARC (Easy+Challenge) | 300 | $0.0094 | $0.52 | −98.2% | [−98.3%, −98.2%] | +$1.72 |
| SQuAD 2.0 | 300 | $0.96 | $0.57 | +67.2% | [+50.4%, +84.4%] | −$1.29 |
| IFEval | 300 | $1.91 | $2.17 | −11.6% | [−31.8%, +10.8%] | +$0.84 |
| BigCodeBench (instruct, v0.1.4) | 297 | $5.66 | $1.64 | +245.0% | [+226.5%, +263.7%] | −$13.53 |
| MMLU-Pro | 300 | $0.30 | $0.96 | −68.6% | [−77.9%, −58.6%] | +$2.18 |
| BIG-Bench Hard | 300 | $0.93 | $0.66 | +40.2% | [+22.4%, +57.3%] | −$0.89 |
| DROP | 300 | $1.56 | $0.68 | +129.3% | [+118.0%, +140.2%] | −$2.93 |
| CLINC150 (plus) | 300 | $1.23 | $0.82 | +49.2% | [+36.5%, +62.0%] | −$1.35 |
| Banking77 | 300 | $0.64 | $0.79 | −18.2% | [−32.4%, −3.0%] | +$0.48 |

### Routed vs Opus

| dataset | n | Routed $ | Opus $ | Δ% | 95% CI | USD saved / 1,000 answers |
|---|---:|---:|---:|---:|---|---:|
| ARC (Easy+Challenge) | 300 | $0.0094 | $1.25 | −99.3% | [−99.3%, −99.2%] | +$4.14 |
| SQuAD 2.0 | 300 | $0.96 | $1.59 | −39.6% | [−45.7%, −33.6%] | +$2.10 |
| IFEval | 300 | $1.91 | $6.81 | −71.9% | [−78.0%, −65.1%] | +$16.31 |
| BigCodeBench (instruct, v0.1.4) | 297 | $5.66 | $6.48 | −12.7% | [−17.2%, −8.6%] | +$2.77 |
| MMLU-Pro | 300 | $0.30 | $2.76 | −89.1% | [−92.4%, −85.6%] | +$8.20 |
| BIG-Bench Hard | 300 | $0.93 | $1.81 | −48.8% | [−55.4%, −42.6%] | +$2.94 |
| DROP | 300 | $1.56 | $1.77 | −11.8% | [−16.1%, −7.8%] | +$0.70 |
| CLINC150 (plus) | 300 | $1.23 | $1.91 | −35.8% | [−41.4%, −30.5%] | +$2.28 |
| Banking77 | 300 | $0.64 | $2.12 | −69.7% | [−75.0%, −64.2%] | +$4.93 |

## Latency

Median (p50) and 95th percentile (p95) latency as Δ% of the baseline, with paired-bootstrap 95% CI. A negative value is time saved.

![Latency Δ% for p50 and p95](docs/benchmark/latency-delta.png)

### Routed vs Sonnet

| dataset | n | Routed p50 | Sonnet p50 | p50 Δ% | 95% CI | Routed p95 | Sonnet p95 | p95 Δ% | 95% CI |
|---|---:|---:|---:|---:|---|---:|---:|---:|---|
| ARC (Easy+Challenge) | 300 | 0.55 s | 1.52 s | −63.9% | [−65.4%, −62.7%] | 0.96 s | 2.28 s | −57.8% | [−65.5%, −51.2%] |
| SQuAD 2.0 | 300 | 1.73 s | 1.16 s | +49.3% | [+28.2%, +60.5%] | 3.44 s | 2.19 s | +56.7% | [+8.7%, +90.1%] |
| IFEval | 300 | 2.74 s | 5.14 s | −46.7% | [−53.4%, −34.5%] | 15.2 s | 14.5 s | +4.7% | [−14.9%, +25.9%] |
| BigCodeBench (instruct, v0.1.4) | 297 | 7.09 s | 3.14 s | +126.1% | [+117.0%, +144.4%] | 13.2 s | 5.68 s | +132.1% | [+75.2%, +157.9%] |
| MMLU-Pro | 300 | 0.81 s | 2.03 s | −60.1% | [−63.0%, −56.8%] | 3.56 s | 4.85 s | −26.6% | [−41.2%, −11.7%] |
| BIG-Bench Hard | 300 | 1.46 s | 1.52 s | −4.4% | [−32.6%, +8.0%] | 3.98 s | 2.67 s | +49.2% | [+37.0%, +65.9%] |
| DROP | 300 | 1.72 s | 1.11 s | +55.7% | [+47.8%, +62.0%] | 3.77 s | 1.95 s | +93.3% | [+60.6%, +116.3%] |
| CLINC150 (plus) | 300 | 1.50 s | 1.03 s | +45.2% | [+35.7%, +52.3%] | 3.02 s | 2.29 s | +32.0% | [−6.7%, +58.1%] |
| Banking77 | 300 | 0.62 s | 1.06 s | −42.0% | [−48.7%, −34.0%] | 3.08 s | 2.19 s | +40.7% | [−94.4%, +61.1%] |

### Routed vs Opus

| dataset | n | Routed p50 | Opus p50 | p50 Δ% | 95% CI | Routed p95 | Opus p95 | p95 Δ% | 95% CI |
|---|---:|---:|---:|---:|---|---:|---:|---:|---|
| ARC (Easy+Challenge) | 300 | 0.55 s | 2.15 s | −74.6% | [−75.8%, −73.8%] | 0.96 s | 3.26 s | −70.6% | [−75.2%, −66.3%] |
| SQuAD 2.0 | 300 | 1.73 s | 2.08 s | −16.9% | [−28.9%, −10.8%] | 3.44 s | 3.49 s | −1.7% | [−20.6%, +5.0%] |
| IFEval | 300 | 2.74 s | 9.10 s | −69.9% | [−73.8%, −63.5%] | 15.2 s | 26.5 s | −42.8% | [−53.8%, −32.2%] |
| BigCodeBench (instruct, v0.1.4) | 297 | 7.09 s | 7.97 s | −11.1% | [−14.1%, −5.1%] | 13.2 s | 62.6 s | −78.9% | [−82.1%, −9.1%] |
| MMLU-Pro | 300 | 0.81 s | 3.31 s | −75.5% | [−77.2%, −73.6%] | 3.56 s | 7.98 s | −55.4% | [−65.5%, −46.3%] |
| BIG-Bench Hard | 300 | 1.46 s | 2.59 s | −43.7% | [−59.9%, −35.7%] | 3.98 s | 4.93 s | −19.4% | [−29.5%, −5.0%] |
| DROP | 300 | 1.72 s | 1.85 s | −7.2% | [−11.3%, −4.4%] | 3.77 s | 4.31 s | −12.6% | [−25.7%, +9.9%] |
| CLINC150 (plus) | 300 | 1.50 s | 1.79 s | −16.2% | [−19.9%, −13.1%] | 3.02 s | 2.93 s | +2.9% | [−7.6%, +13.1%] |
| Banking77 | 300 | 0.62 s | 2.04 s | −69.7% | [−73.4%, −65.3%] | 3.08 s | 4.13 s | −25.5% | [−45.4%, −12.0%] |

## Pass rates, all four arms

![Pass rates for Luna, Sonnet, Opus, and Routed](docs/benchmark/pass-rates.png)

| dataset | n | Luna | Sonnet | Opus | Routed |
|---|---:|---:|---:|---:|---:|
| ARC (Easy+Challenge) | 300 | 97.3% | 100.0% | 99.7% | 97.3% |
| SQuAD 2.0 | 300 | 67.0% | 77.0% | 88.0% | 80.7% |
| IFEval | 300 | 85.0% | 87.7% | 94.0% | 88.0% |
| BigCodeBench (instruct, v0.1.4) | 297 | 49.2% | 66.7% | 92.9% | 88.9% |
| MMLU-Pro | 300 | 78.3% | 87.3% | 92.7% | 78.3% |
| BIG-Bench Hard | 300 | 76.3% | 96.3% | 98.3% | 81.7% |
| DROP | 300 | 50.7% | 89.3% | 89.7% | 87.7% |
| CLINC150 (plus) | 300 | 84.7% | 91.7% | 96.7% | 92.3% |
| Banking77 | 300 | 76.3% | 81.0% | 86.0% | 82.0% |

## Routing split

The router picks only Luna or Opus. Share sent to Opus 5.5 medium; the rest went to GPT-6 Luna (none).

![Share sent to Opus](docs/benchmark/routing-split.png)

| dataset | n | to Opus | to Luna | share to Opus |
|---|---:|---:|---:|---:|
| ARC (Easy+Challenge) | 300 | 0 | 300 | 0.0% |
| SQuAD 2.0 | 300 | 169 | 131 | 56.3% |
| IFEval | 300 | 99 | 201 | 33.0% |
| BigCodeBench (instruct, v0.1.4) | 297 | 251 | 46 | 84.5% |
| MMLU-Pro | 300 | 38 | 262 | 12.7% |
| BIG-Bench Hard | 300 | 154 | 146 | 51.3% |
| DROP | 300 | 264 | 36 | 88.0% |
| CLINC150 (plus) | 300 | 188 | 112 | 62.7% |
| Banking77 | 300 | 90 | 210 | 30.0% |

## Aggregates, as differences

Total cost is the sum of held-out answer costs across all nine datasets (2,697 scorable items). Mean pass rate is unweighted: each dataset counts once, including BigCodeBench (n = 297). USD saved per 1,000 answers uses the same 2,697 items.

| arm | total held-out answer cost | unweighted mean pass rate |
|---|---:|---:|
| Luna | $0.19 | 73.9% |
| Sonnet | $8.81 | 86.3% |
| Routed | $13.20 | 86.3% |
| Opus | $26.50 | 93.1% |

| comparison | Acc. Δpp (unweighted mean) | Cost Δ% (summed) | USD saved / 1,000 answers | % cost saved per pp given up |
|---|---:|---:|---:|---|
| Routed vs Sonnet | −0.01 | +49.8% | −$1.63 | n/a |
| Routed vs Opus | −6.78 | −50.2% | +$4.93 | 7.4% / pp |

## Caveats

- The router picks only Luna or Opus, never Sonnet.
- Each router was derived from 40 dev items and frozen before any held-out routed answer. Held-out ran once.
- MMLU-Pro and BIG-Bench Hard have a taxonomy issue: categories in which Opus has the held-out lead were tiered to Luna on the dev evidence, and Routed is 14 to 17 points behind Opus.
- On CLINC150 the Decider labelled 188 of 300 items `out_of_scope`; the gold set has 55 out-of-scope items, so the routed arm is Opus-heavy.
- ARC is at ceiling (Sonnet 300/300, Opus 299/300, Luna and Routed 292/300), so the accuracy gap is small and the cost gap is large.
- HotpotQA was stopped at dev (projected $11.81, above the $10 cap). GPQA was skipped because the dataset is gated. BigCodeBench n = 297 of 300; three canonical solutions fail offline and are masked in every arm.
- Model cells: Luna = GPT-6 Luna, effort none; Opus = Opus 5.5 medium; Sonnet = Sonnet 5.5 medium. All on Bedrock `us-east-1`. Tables use held-out answer cost, not criteria or dev spend. Ledger: ARC ≈ $2.33, other datasets $56.79, running total ≈ $285.13 of $500.

## Reproducibility

- Repo: `aletheia/reinvent-2026-eval-driven-routing` (fork).
- Result sources: `feat/more-datasets` at `140c1b7` for SQuAD 2.0, IFEval, BigCodeBench, MMLU-Pro, BIG-Bench Hard, DROP, CLINC150, and Banking77 (`demo/data/<ds>/heldout_<ds>.result.json`); ARC from `feat/arc-dataset` at `08c4744` (`demo/data/arc/heldout_arc/result.arc_v2.json`, copied to `demo/data/summary/arc.result.arc_v2.08c4744.json`).
- This report and the figures under `docs/benchmark/` are produced by `demo/benchmark_report.py` from those JSONs ($0).
- Analysis scripts: `demo/ds_run.py analyse --set heldout_<ds>` (paired bootstrap, 2,000 resamples; Wilson 95% CI on each arm) and, for ARC, `demo/arc_run.py analyse --criteria v2 --set heldout_arc`. Cross-dataset summary: `demo/summarise_more_datasets.py`.
- Frozen router config sha256: ARC (Easy+Challenge) `7440637c`, SQuAD 2.0 `1f215406`, IFEval `02c1931b`, BigCodeBench (instruct, v0.1.4) `18d7fb93`, MMLU-Pro `25e7be64`, BIG-Bench Hard `9c11991e`, DROP `9c727137`, CLINC150 (plus) `ee3ef796`, Banking77 `ab3654ed`.
- The plan D frozen router `201743fe…f024c27` was left untouched.
- Cheap tier: `gpt-6-luna:none`. Strong tier: `opus-5.5:medium`. Sonnet baseline: `sonnet-5.5:medium`. Region: Bedrock `us-east-1`.
- Pre-registrations: `DATASETS-arc.md` and `DATASETS-*.md`. Method notes: `RESULTS-arc.md`, `RESULTS-more-datasets.md`.

