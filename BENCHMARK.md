# COM322 Benchmark: Routed vs Sonnet and Routed vs Opus

Measured held-out numbers only. No new Bedrock calls. Accuracy, cost, and latency have equal weight. A Δ whose paired-bootstrap 95% CI spans 0 is a tie (“as good” / “similar cost” / “similar” latency). The latency scorecard uses median (p50); p95 is reported alongside it.

Always picking the most powerful model is a habit that comes from flat-rate desktop plans, where Opus and Luna feel like they cost the same. Under pay-as-you-go they do not. This benchmark puts an automatically tuned router — Luna or Opus, never Sonnet, with rules frozen from 40 dev items — next to always-Sonnet and always-Opus on nine held-out datasets. Accuracy, cost, and latency are given equal weight. Against Opus, routing is cheaper and faster on every dataset; it trails on accuracy on eight of nine, with DROP the exception (a 2-point gap whose 95% confidence interval includes zero). Against Sonnet the tradeoff depends on the dataset: Banking77 is cheaper and faster with no measurable accuracy loss; IFEval is faster with no measurable difference in accuracy or cost; BigCodeBench is 22 points more accurate but more than three times as expensive and more than twice as slow; MMLU-Pro and BIG-Bench Hard show where a router tuned on 40 dev items goes wrong.

## Scorecard

Per dataset, win / tie / loss on each of the three dimensions, against each baseline. Accuracy: win if the Δpp CI is entirely above 0, loss if entirely below 0, otherwise tie. Cost: win if the cost Δ% CI is entirely below 0 (cheaper), loss if entirely above 0, otherwise tie. Latency: the same rule on p50 Δ% (negative = faster).

![Scorecard](docs/benchmark/scorecard.png)

| baseline | accuracy | cost | latency (p50) |
|---|---|---|---|
| Routed vs Sonnet | 1 win / 5 tie / 3 loss | 3 win / 1 tie / 5 loss | 4 win / 1 tie / 4 loss |
| Routed vs Opus | 0 win / 1 tie / 8 loss | 9 win / 0 tie / 0 loss | 9 win / 0 tie / 0 loss |

| dataset | vs Sonnet accuracy | cost | latency p50 | vs Opus accuracy | cost | latency p50 |
|---|---|---|---|---|---|---|
| ARC (Easy+Challenge) | loss | win | win | loss | win | win |
| SQuAD 2.0 | tie | loss | loss | loss | win | win |
| IFEval | tie | tie | win | loss | win | win |
| BigCodeBench (instruct, v0.1.4) | win | loss | loss | loss | win | win |
| MMLU-Pro | loss | win | win | loss | win | win |
| BIG-Bench Hard | loss | loss | tie | loss | win | win |
| DROP | tie | loss | loss | tie | win | win |
| CLINC150 (plus) | tie | loss | loss | loss | win | win |
| Banking77 | tie | win | win | loss | win | win |

## Accuracy

Paired-bootstrap 95% CI on Routed − baseline, in percentage points. A CI that spans 0 is a tie, even when the point estimate is not zero.

![Accuracy Δpp](docs/benchmark/accuracy-delta.png)

### Routed vs Sonnet

| dataset | n | Routed | Sonnet | Δ | 95% CI | call |
|---|---:|---:|---:|---:|---|---|
| ARC (Easy+Challenge) | 300 | 97.3% | 100.0% | −2.67 | [−4.67, −1.00] | worse |
| SQuAD 2.0 | 300 | 80.7% | 77.0% | +3.67 | [−1.33, +8.33] | as good |
| IFEval | 300 | 88.0% | 87.7% | +0.33 | [−4.33, +4.67] | as good |
| BigCodeBench (instruct, v0.1.4) | 297 | 88.9% | 66.7% | +22.22 | [+16.84, +27.61] | better |
| MMLU-Pro | 300 | 78.3% | 87.3% | −9.00 | [−13.33, −4.67] | worse |
| BIG-Bench Hard | 300 | 81.7% | 96.3% | −14.67 | [−19.00, −10.33] | worse |
| DROP | 300 | 87.7% | 89.3% | −1.67 | [−4.67, +1.00] | as good |
| CLINC150 (plus) | 300 | 92.3% | 91.7% | +0.67 | [−2.33, +3.67] | as good |
| Banking77 | 300 | 82.0% | 81.0% | +1.00 | [−2.33, +4.33] | as good |

### Routed vs Opus

| dataset | n | Routed | Opus | Δ | 95% CI | call |
|---|---:|---:|---:|---:|---|---|
| ARC (Easy+Challenge) | 300 | 97.3% | 99.7% | −2.33 | [−4.33, −0.67] | worse |
| SQuAD 2.0 | 300 | 80.7% | 88.0% | −7.33 | [−11.33, −3.67] | worse |
| IFEval | 300 | 88.0% | 94.0% | −6.00 | [−9.67, −2.33] | worse |
| BigCodeBench (instruct, v0.1.4) | 297 | 88.9% | 92.9% | −4.04 | [−7.41, −0.67] | worse |
| MMLU-Pro | 300 | 78.3% | 92.7% | −14.33 | [−18.67, −10.00] | worse |
| BIG-Bench Hard | 300 | 81.7% | 98.3% | −16.67 | [−21.33, −12.33] | worse |
| DROP | 300 | 87.7% | 89.7% | −2.00 | [−4.33, +0.33] | as good |
| CLINC150 (plus) | 300 | 92.3% | 96.7% | −4.33 | [−7.00, −2.00] | worse |
| Banking77 | 300 | 82.0% | 86.0% | −4.00 | [−7.67, −0.33] | worse |

## Cost

Held-out answer cost only (the 300 answers, or 297 on BigCodeBench), not phase-A or dev spend. Δ% is Routed relative to the baseline, with a paired-bootstrap 95% CI. IFEval vs Sonnet is a tie: the point estimate is cheaper, but the CI includes both a saving and an increase.

![Cost Δ%](docs/benchmark/cost-delta.png)

### Routed vs Sonnet

| dataset | n | Routed $ | Sonnet $ | Δ | 95% CI | call |
|---|---:|---:|---:|---:|---|---|
| ARC (Easy+Challenge) | 300 | $0.0094 | $0.52 | −98.2% | [−98.3%, −98.2%] | cheaper |
| SQuAD 2.0 | 300 | $0.96 | $0.57 | +67.2% | [+50.4%, +84.4%] | pricier |
| IFEval | 300 | $1.91 | $2.17 | −11.6% | [−31.8%, +10.8%] | similar cost |
| BigCodeBench (instruct, v0.1.4) | 297 | $5.66 | $1.64 | +245.0% | [+226.5%, +263.7%] | pricier |
| MMLU-Pro | 300 | $0.30 | $0.96 | −68.6% | [−77.9%, −58.6%] | cheaper |
| BIG-Bench Hard | 300 | $0.93 | $0.66 | +40.2% | [+22.4%, +57.3%] | pricier |
| DROP | 300 | $1.56 | $0.68 | +129.3% | [+118.0%, +140.2%] | pricier |
| CLINC150 (plus) | 300 | $1.23 | $0.82 | +49.2% | [+36.5%, +62.0%] | pricier |
| Banking77 | 300 | $0.64 | $0.79 | −18.2% | [−32.4%, −3.0%] | cheaper |

### Routed vs Opus

| dataset | n | Routed $ | Opus $ | Δ | 95% CI | call |
|---|---:|---:|---:|---:|---|---|
| ARC (Easy+Challenge) | 300 | $0.0094 | $1.25 | −99.3% | [−99.3%, −99.2%] | cheaper |
| SQuAD 2.0 | 300 | $0.96 | $1.59 | −39.6% | [−45.7%, −33.6%] | cheaper |
| IFEval | 300 | $1.91 | $6.81 | −71.9% | [−78.0%, −65.1%] | cheaper |
| BigCodeBench (instruct, v0.1.4) | 297 | $5.66 | $6.48 | −12.7% | [−17.2%, −8.6%] | cheaper |
| MMLU-Pro | 300 | $0.30 | $2.76 | −89.1% | [−92.4%, −85.6%] | cheaper |
| BIG-Bench Hard | 300 | $0.93 | $1.81 | −48.8% | [−55.4%, −42.6%] | cheaper |
| DROP | 300 | $1.56 | $1.77 | −11.8% | [−16.1%, −7.8%] | cheaper |
| CLINC150 (plus) | 300 | $1.23 | $1.91 | −35.8% | [−41.4%, −30.5%] | cheaper |
| Banking77 | 300 | $0.64 | $2.12 | −69.7% | [−75.0%, −64.2%] | cheaper |

## Latency

Median (p50) and 95th percentile (p95) latency, as Δ% of the baseline, with paired-bootstrap 95% CI. The scorecard uses p50 only. Negative means Routed is faster.

![Latency Δ% for p50 and p95](docs/benchmark/latency-delta.png)

### Routed vs Sonnet

| dataset | n | Routed p50 | Sonnet p50 | p50 Δ% | 95% CI | call | Routed p95 | Sonnet p95 | p95 Δ% | 95% CI |
|---|---:|---:|---:|---:|---|---|---:|---:|---:|---|
| ARC (Easy+Challenge) | 300 | 0.55 s | 1.52 s | −63.9% | [−65.4%, −62.7%] | faster | 0.96 s | 2.28 s | −57.8% | [−65.5%, −51.2%] |
| SQuAD 2.0 | 300 | 1.73 s | 1.16 s | +49.3% | [+28.2%, +60.5%] | slower | 3.44 s | 2.19 s | +56.7% | [+8.7%, +90.1%] |
| IFEval | 300 | 2.74 s | 5.14 s | −46.7% | [−53.4%, −34.5%] | faster | 15.2 s | 14.5 s | +4.7% | [−14.9%, +25.9%] |
| BigCodeBench (instruct, v0.1.4) | 297 | 7.09 s | 3.14 s | +126.1% | [+117.0%, +144.4%] | slower | 13.2 s | 5.68 s | +132.1% | [+75.2%, +157.9%] |
| MMLU-Pro | 300 | 0.81 s | 2.03 s | −60.1% | [−63.0%, −56.8%] | faster | 3.56 s | 4.85 s | −26.6% | [−41.2%, −11.7%] |
| BIG-Bench Hard | 300 | 1.46 s | 1.52 s | −4.4% | [−32.6%, +8.0%] | similar | 3.98 s | 2.67 s | +49.2% | [+37.0%, +65.9%] |
| DROP | 300 | 1.72 s | 1.11 s | +55.7% | [+47.8%, +62.0%] | slower | 3.77 s | 1.95 s | +93.3% | [+60.6%, +116.3%] |
| CLINC150 (plus) | 300 | 1.50 s | 1.03 s | +45.2% | [+35.7%, +52.3%] | slower | 3.02 s | 2.29 s | +32.0% | [−6.7%, +58.1%] |
| Banking77 | 300 | 0.62 s | 1.06 s | −42.0% | [−48.7%, −34.0%] | faster | 3.08 s | 2.19 s | +40.7% | [−94.4%, +61.1%] |

### Routed vs Opus

| dataset | n | Routed p50 | Opus p50 | p50 Δ% | 95% CI | call | Routed p95 | Opus p95 | p95 Δ% | 95% CI |
|---|---:|---:|---:|---:|---|---|---:|---:|---:|---|
| ARC (Easy+Challenge) | 300 | 0.55 s | 2.15 s | −74.6% | [−75.8%, −73.8%] | faster | 0.96 s | 3.26 s | −70.6% | [−75.2%, −66.3%] |
| SQuAD 2.0 | 300 | 1.73 s | 2.08 s | −16.9% | [−28.9%, −10.8%] | faster | 3.44 s | 3.49 s | −1.7% | [−20.6%, +5.0%] |
| IFEval | 300 | 2.74 s | 9.10 s | −69.9% | [−73.8%, −63.5%] | faster | 15.2 s | 26.5 s | −42.8% | [−53.8%, −32.2%] |
| BigCodeBench (instruct, v0.1.4) | 297 | 7.09 s | 7.97 s | −11.1% | [−14.1%, −5.1%] | faster | 13.2 s | 62.6 s | −78.9% | [−82.1%, −9.1%] |
| MMLU-Pro | 300 | 0.81 s | 3.31 s | −75.5% | [−77.2%, −73.6%] | faster | 3.56 s | 7.98 s | −55.4% | [−65.5%, −46.3%] |
| BIG-Bench Hard | 300 | 1.46 s | 2.59 s | −43.7% | [−59.9%, −35.7%] | faster | 3.98 s | 4.93 s | −19.4% | [−29.5%, −5.0%] |
| DROP | 300 | 1.72 s | 1.85 s | −7.2% | [−11.3%, −4.4%] | faster | 3.77 s | 4.31 s | −12.6% | [−25.7%, +9.9%] |
| CLINC150 (plus) | 300 | 1.50 s | 1.79 s | −16.2% | [−19.9%, −13.1%] | faster | 3.02 s | 2.93 s | +2.9% | [−7.6%, +13.1%] |
| Banking77 | 300 | 0.62 s | 2.04 s | −69.7% | [−73.4%, −65.3%] | faster | 3.08 s | 4.13 s | −25.5% | [−45.4%, −12.0%] |

## Routed vs Sonnet, per dataset

Costs are the held-out answers only. Verdict combines the cost call and the accuracy call, both CI-based. Median latency is shown here; p95 is in the Latency section.

| dataset | n | Routed | Sonnet | Δpp | 95% CI | Routed $ | Sonnet $ | cost Δ% | 95% CI | Routed p50 | Sonnet p50 | p50 Δ% | 95% CI | verdict |
|---|---:|---:|---:|---:|---|---:|---:|---:|---|---:|---:|---:|---|---|
| ARC (Easy+Challenge) | 300 | 97.3% | 100.0% | −2.67 | [−4.67, −1.00] | $0.0094 | $0.52 | −98.2% | [−98.3%, −98.2%] | 0.55 s | 1.52 s | −63.9% | [−65.4%, −62.7%] | cheaper, worse |
| SQuAD 2.0 | 300 | 80.7% | 77.0% | +3.67 | [−1.33, +8.33] | $0.96 | $0.57 | +67.2% | [+50.4%, +84.4%] | 1.73 s | 1.16 s | +49.3% | [+28.2%, +60.5%] | pricier, as good |
| IFEval | 300 | 88.0% | 87.7% | +0.33 | [−4.33, +4.67] | $1.91 | $2.17 | −11.6% | [−31.8%, +10.8%] | 2.74 s | 5.14 s | −46.7% | [−53.4%, −34.5%] | similar cost, as good |
| BigCodeBench (instruct, v0.1.4) | 297 | 88.9% | 66.7% | +22.22 | [+16.84, +27.61] | $5.66 | $1.64 | +245.0% | [+226.5%, +263.7%] | 7.09 s | 3.14 s | +126.1% | [+117.0%, +144.4%] | pricier, better |
| MMLU-Pro | 300 | 78.3% | 87.3% | −9.00 | [−13.33, −4.67] | $0.30 | $0.96 | −68.6% | [−77.9%, −58.6%] | 0.81 s | 2.03 s | −60.1% | [−63.0%, −56.8%] | cheaper, worse |
| BIG-Bench Hard | 300 | 81.7% | 96.3% | −14.67 | [−19.00, −10.33] | $0.93 | $0.66 | +40.2% | [+22.4%, +57.3%] | 1.46 s | 1.52 s | −4.4% | [−32.6%, +8.0%] | pricier, worse |
| DROP | 300 | 87.7% | 89.3% | −1.67 | [−4.67, +1.00] | $1.56 | $0.68 | +129.3% | [+118.0%, +140.2%] | 1.72 s | 1.11 s | +55.7% | [+47.8%, +62.0%] | pricier, as good |
| CLINC150 (plus) | 300 | 92.3% | 91.7% | +0.67 | [−2.33, +3.67] | $1.23 | $0.82 | +49.2% | [+36.5%, +62.0%] | 1.50 s | 1.03 s | +45.2% | [+35.7%, +52.3%] | pricier, as good |
| Banking77 | 300 | 82.0% | 81.0% | +1.00 | [−2.33, +4.33] | $0.64 | $0.79 | −18.2% | [−32.4%, −3.0%] | 0.62 s | 1.06 s | −42.0% | [−48.7%, −34.0%] | cheaper, as good |

## Routed vs Opus, per dataset

| dataset | n | Routed | Opus | Δpp | 95% CI | Routed $ | Opus $ | cost Δ% | 95% CI | Routed p50 | Opus p50 | p50 Δ% | 95% CI | verdict |
|---|---:|---:|---:|---:|---|---:|---:|---:|---|---:|---:|---:|---|---|
| ARC (Easy+Challenge) | 300 | 97.3% | 99.7% | −2.33 | [−4.33, −0.67] | $0.0094 | $1.25 | −99.3% | [−99.3%, −99.2%] | 0.55 s | 2.15 s | −74.6% | [−75.8%, −73.8%] | cheaper, worse |
| SQuAD 2.0 | 300 | 80.7% | 88.0% | −7.33 | [−11.33, −3.67] | $0.96 | $1.59 | −39.6% | [−45.7%, −33.6%] | 1.73 s | 2.08 s | −16.9% | [−28.9%, −10.8%] | cheaper, worse |
| IFEval | 300 | 88.0% | 94.0% | −6.00 | [−9.67, −2.33] | $1.91 | $6.81 | −71.9% | [−78.0%, −65.1%] | 2.74 s | 9.10 s | −69.9% | [−73.8%, −63.5%] | cheaper, worse |
| BigCodeBench (instruct, v0.1.4) | 297 | 88.9% | 92.9% | −4.04 | [−7.41, −0.67] | $5.66 | $6.48 | −12.7% | [−17.2%, −8.6%] | 7.09 s | 7.97 s | −11.1% | [−14.1%, −5.1%] | cheaper, worse |
| MMLU-Pro | 300 | 78.3% | 92.7% | −14.33 | [−18.67, −10.00] | $0.30 | $2.76 | −89.1% | [−92.4%, −85.6%] | 0.81 s | 3.31 s | −75.5% | [−77.2%, −73.6%] | cheaper, worse |
| BIG-Bench Hard | 300 | 81.7% | 98.3% | −16.67 | [−21.33, −12.33] | $0.93 | $1.81 | −48.8% | [−55.4%, −42.6%] | 1.46 s | 2.59 s | −43.7% | [−59.9%, −35.7%] | cheaper, worse |
| DROP | 300 | 87.7% | 89.7% | −2.00 | [−4.33, +0.33] | $1.56 | $1.77 | −11.8% | [−16.1%, −7.8%] | 1.72 s | 1.85 s | −7.2% | [−11.3%, −4.4%] | cheaper, as good |
| CLINC150 (plus) | 300 | 92.3% | 96.7% | −4.33 | [−7.00, −2.00] | $1.23 | $1.91 | −35.8% | [−41.4%, −30.5%] | 1.50 s | 1.79 s | −16.2% | [−19.9%, −13.1%] | cheaper, worse |
| Banking77 | 300 | 82.0% | 86.0% | −4.00 | [−7.67, −0.33] | $0.64 | $2.12 | −69.7% | [−75.0%, −64.2%] | 0.62 s | 2.04 s | −69.7% | [−73.4%, −65.3%] | cheaper, worse |

## Accuracy Δpp vs cost Δ%

One point per dataset. The upper-left quadrant is cheaper and more accurate. No dataset vs Opus lands there. Vs Sonnet, Banking77 is the closest: cheaper, with an accuracy CI that includes zero.

![Accuracy Δpp vs cost Δ%](docs/benchmark/scatter-accuracy-vs-cost.png)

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

## Aggregates across datasets

Total cost is the sum of held-out answer costs across all nine datasets (2,697 scorable items). Mean pass rate is unweighted: each dataset counts once, including BigCodeBench (n = 297).

| arm | total held-out answer cost | unweighted mean pass rate |
|---|---:|---:|
| Luna | $0.19 | 73.9% |
| Sonnet | $8.81 | 86.3% |
| Routed | $13.20 | 86.3% |
| Opus | $26.50 | 93.1% |

Relative to the summed baselines: Routed costs +49.8% vs Sonnet and −50.2% vs Opus, at an unweighted mean pass rate −0.01 pp vs Sonnet and −6.78 pp vs Opus.

## Caveats

- The router picks only Luna or Opus, never Sonnet. A three-way router is a different experiment.
- Each router was derived from 40 dev items and frozen before any held-out routed answer. Held-out ran once.
- MMLU-Pro and BIG-Bench Hard are routing failures: categories in which Opus has the held-out lead were tiered to Luna on the dev evidence, and Routed lost 14 to 17 points vs Opus.
- On CLINC150 the Decider labelled 188 of 300 items `out_of_scope`; the gold set has 55 out-of-scope items. The routed arm is therefore Opus-heavy.
- ARC is at ceiling: Sonnet 300/300, Opus 299/300, Luna and Routed 292/300. Routing can only trade a small accuracy gap for cost and latency.
- HotpotQA was stopped at dev because the measured full-run projection was $11.81, above the $10 cap. GPQA was skipped because the dataset is gated.
- BigCodeBench n = 297 of 300 held-out items. Three canonical solutions fail offline (network) and are masked in every arm.
- Model cells: Luna = GPT-6 Luna, effort none; Opus = Opus 5.5 medium; Sonnet = Sonnet 5.5 medium. All on Bedrock `us-east-1`.
- Total ledger spend: ARC ≈ $2.33; the other datasets $56.79; running ledger ≈ $285.13 of the $500 Bedrock budget (the branch ledger includes the ARC inheritance).
- Tables report held-out answer cost, which is only the always-arm and routed-arm answers, not criteria derivation or dev runs.

## Reproducibility

- Repo: `aletheia/reinvent-2026-eval-driven-routing` (fork).
- Result sources: `feat/more-datasets` at `140c1b7` for SQuAD 2.0, IFEval, BigCodeBench, MMLU-Pro, BIG-Bench Hard, DROP, CLINC150, and Banking77 (`demo/data/<ds>/heldout_<ds>.result.json`); ARC from `feat/arc-dataset` at `08c4744` (`demo/data/arc/heldout_arc/result.arc_v2.json`, copied to `demo/data/summary/arc.result.arc_v2.08c4744.json`).
- This report and the figures under `docs/benchmark/` are produced by `demo/benchmark_report.py` from those JSONs ($0).
- Analysis scripts: `demo/ds_run.py analyse --set heldout_<ds>` (paired bootstrap, 2,000 resamples; Wilson 95% CI on each arm) and, for ARC, `demo/arc_run.py analyse --criteria v2 --set heldout_arc`. Cross-dataset summary: `demo/summarise_more_datasets.py`.
- Frozen router config sha256: ARC (Easy+Challenge) `7440637c`, SQuAD 2.0 `1f215406`, IFEval `02c1931b`, BigCodeBench (instruct, v0.1.4) `18d7fb93`, MMLU-Pro `25e7be64`, BIG-Bench Hard `9c11991e`, DROP `9c727137`, CLINC150 (plus) `ee3ef796`, Banking77 `ab3654ed`.
- The plan D frozen router `201743fe…f024c27` was left untouched.
- Cheap tier: `gpt-6-luna:none`. Strong tier: `opus-5.5:medium`. Sonnet baseline: `sonnet-5.5:medium`. Region: Bedrock `us-east-1`.
- Pre-registrations: `DATASETS-arc.md` and `DATASETS-*.md` for the later datasets. Method notes: `RESULTS-arc.md`, `RESULTS-more-datasets.md`.

