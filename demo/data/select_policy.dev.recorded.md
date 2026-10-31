## Policy per type: 5-fold x 5 stratified CV on dev (source: recorded, $0)

Rule: cheapest policy per Decider type with quality >= 1.00 x always-Opus on that type; judge-dependent policies only where the agreement gate passes (reasoning).

| policy | quality, held-out folds (mean +- sd, range) | cost per 360 requests (mean +- sd, range) |
|---|---|---|
| composite | 82.8% +- 3.8% (72.2%-88.9%) | $3.047 +- 0.228 (2.630-3.395) |
| static | 83.3% +- 3.3% (76.4%-90.3%) | $3.544 +- 0.188 (3.183-3.949) |
| always_opus | 83.3% +- 3.1% (77.8%-88.9%) | $3.582 +- 0.184 (3.235-3.975) |

Composite - static per fold: quality -0.5% +- 1.6%; cost $-0.497 +- 0.183 per 360; composite cheaper in 25/25 folds.

Pick stability (share of the 25 fold selections):

- faq: static:0.65 64%, static:0.45 28%, always_small 8%
- extraction: always_large 100%
- reasoning: static:0.85 100%
- out_of_scope: static 84%, always_large 16%

Paired bootstrap (10,000 resamples of items), composite - static:

- in-sample (full-dev pick): quality +0.3% [95% CI -0.6%, +1.1%]; cost per 360 $-0.378 [95% CI $-0.508, $-0.258]
- out-of-fold (repeat 0, each item served by the pick made without its fold): quality -0.3% [95% CI -1.4%, +0.8%]; cost per 360 $-0.516 [95% CI $-0.668, $-0.375]

Full-dev pick: {'faq': 'static:0.65', 'extraction': 'always_large', 'reasoning': 'static:0.85', 'out_of_scope': 'static'}

- DEV only. Held-out has not been opened; the frozen pick goes there once.
- Dynamic policies' per-item outcomes come from one full-stream replay (controller state learned on all dev items): a small leakage. Static, always and cascade outcomes are per item and leak-free.
- The 85% agreement gate is measured on all dev items (not re-measured per fold).
- Cost is the running cost (candidate answers + learning judge), scaled to 360 requests; the Sol final vote is harness-only and not counted.
