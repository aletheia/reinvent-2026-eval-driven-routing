# Decisions log — COM322 "Eval-driven LLM routing" (re:Invent 2026)

Decisions taken in the project room. Newest last. Times are Europe/Rome.

| # | Date | Decision | Decided by |
|---|------|----------|------------|
| 1 | 2026-10-31 | Pull upstream (tagazok) into our fork and merge everything into `main` (merge commit `8856251`). | Luca |
| 2 | 2026-10-31 | No LIDIA or other company data in the demo. Use public labelled datasets only. | Luca |
| 3 | 2026-10-31 | Held-out evaluation set (~1,350 items) drawn only from the official **test** splits: Banking77 450 (stratified across intents), CLINC150 out-of-scope 300, GSM8K 300, CUAD clause extraction 300. Each slice shown on slides has at least 300 items. | Luca, with review by Tech-e-lla and TalksBot |
| 4 | 2026-10-31 | Calibration/dev set drawn from the **train** splits of the same four datasets, same proportions as the test set, zero overlap with the test set. Calibration is never done on the test set. Split and seed are fixed before looking at results. | Luca, on Tech-e-lla's review |
| 5 | 2026-10-31 | The 50 current synthetic items are used only for the live demo on stage, not for calibration or reported numbers. The "held-out" label on them is removed (storyboard item C-1). | Luca |
| 6 | 2026-10-31 | GSM8K kept, with a contamination caveat stated on the slide (models have likely seen it in training). | Luca, on Tech-e-lla's review |
| 7 | 2026-10-31 | Before the full run, check judge agreement with CUAD annotations on a sample of ~50 items. | Tech-e-lla, accepted |
| 8 | 2026-10-31 | The router becomes **dynamic**, balancing **cost and quality**: guarantee a minimum quality at the lowest cost. Latency/throttling fallback is an optional extra, only if time allows. | Luca |
| 9 | 2026-10-31 | Dynamic router mechanism: per-request-type threshold, updated over a sliding window from the judge's scores on a ~10% sample; small steps, clamped to 0.30–0.70; ~5% fixed exploration. Dataset labels are used only for final scoring, never as the router's learning signal. Initial parameters tuned on the dev set only. | Proposed by Genio, accepted by Luca |
| 10 | 2026-10-31 | Evaluation is sequential: fixed order and seed, decide before feedback. Compared on the same order: static calibrated router, dynamic router, always small model, always Sonnet. Slide shows cost and quality curves over time, plus a traffic-shift scenario (FAQ, then GSM8K burst, then FAQ). | Tech-e-lla and TalksBot, accepted by Luca |
| 11 | 2026-10-31 | DR1 on Monday 2 Nov reviews the talk structure and may use provisional numbers (current 50 items, clearly marked) with the dynamic router shown as work in progress. Final benchmark and calibration on the new datasets by Friday 6 Nov. | Luca |
| 12 | 2026-10-31 | Current numbers (cost −63%, p50 latency −72%, 88% pass rate vs 90% floor, 50 synthetic items) are provisional, shown at DR1 only and marked as such. Router latency is 291 ms, not 270 ms. All slide numbers change after the run on the new test set. | Luca |
| 13 | 2026-10-31 | Timeline: dynamic router working and calibrated on the dev set on Monday 2 Nov afternoon, branch `feat/dynamic-router`. Commands and estimated number of model calls are shared before any model call. | Luca, with Genio |
| 14 | 2026-10-31 | Dry-run constraints: Veliswa unavailable Wed 4 Nov, Olivier unavailable on Tuesdays, Thu 5 Nov blocked. Candidate slots: DR1 Mon 2 Nov 09:30 or 11:00; DR2 Fri 6 Nov 09:00 or 13:30. Rejected: Mon 17:00, Fri 15:00. Deck due Fri 6 Nov. | Luca |

## Open
- Exact DR1 and DR2 times (Monday 2 Nov and Friday 6 Nov), handled by TalksBot; then the email to Veliswa (cc Paxton Hall, Olivier, Sandhya Subramani).
- Bedrock access, judge key, and where the Decider router runs (Luca's Mac or a GPU machine) for the full run. Needed by Sunday 1 Nov.
