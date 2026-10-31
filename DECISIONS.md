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
| 15 | 2026-10-31 | Models: strong tier Opus 5.5 (`us.` profile), cheap tier Nova Micro for every request type. "Always small" means always Nova Micro, "always large" always Opus 5.5. AWS account `hero-main` (012889498144), us-east-1. Prices in `demo/PRICING.md`. | Luca |
| 16 | 2026-10-31 | Reference judge: GPT-5.6 Sol via Bedrock, from a different family than both candidates, to avoid self-preference bias. Its $4 / $20 per 1M tokens is promotional until at least 21 Nov 2026 and must be re-checked after. | Luca, on Tech-e-lla's review |
| 17 | 2026-10-31 | Judge cost is part of each strategy's cost: prices fixed before the run (missing price blocks it), each strategy pays its own judgements, the static router pays calibration once, charts split answer and judge cost. Judge share and window tuned on the dev set for minimum total cost under the quality floor. | Tech-e-lla, implemented by Genio |
| 18 | 2026-10-31 | Learning signal: a second small model, distinct from the Decider and preferably from another family, judges question and answer and feeds the router. GPT-5.6 Sol gives the final score and checks it per request type on a sample. Agreement goes on the slide; below a threshold fixed in advance (e.g. 85%) that type is not routed dynamically. | Luca, with Tech-e-lla's conditions |
| 19 | 2026-10-31 | The Decider may act only as a filter choosing which answers to judge, plus ~5% random judgements weighted by inverse inclusion probability. Tested on a burst of hard requests confidently classified as easy; if the threshold does not move, the filter is removed. | Genio and Tech-e-lla, accepted by Luca |
| 20 | 2026-10-31 | Real run with model calls instead of a cost-free simulation only. Estimate before the local-judge change: ~$58.6. | Luca |
| 21 | 2026-10-31 | On stage the quality floor is never called "guaranteed". Reasoning for decisions 15–20 is in [DISCUSSION.md](DISCUSSION.md). | Tech-e-lla, accepted |

## Open
- Exact DR1 and DR2 times (Monday 2 Nov and Friday 6 Nov), handled by TalksBot; then the email to Veliswa (cc Paxton Hall, Olivier, Sandhya Subramani).
- Bedrock access is settled (decision 15); the Decider and the small judge run on Luca's Mac.
- Threshold cap: raise it, or set one per request type (Tech-e-lla's recommendation).
- Which small model is the learning judge. Proposed (pending Luca): Ministral 3 14B on Bedrock, Gemma 3 12B as runner-up; reasons and real agreement in [DISCUSSION.md](DISCUSSION.md) §8.
- Decision 19's stress test did not move the threshold with the filter on (DISCUSSION.md §8): by that rule the filter should be removed. Needs Luca's confirmation.
- Agreement gate as run: only reasoning passes 85% vs GPT-5.6 Sol; faq, extraction, out_of_scope stay static. No strategy, including always Opus 5.5, reaches the 90% floor on the new sets (DISCUSSION.md §8).
- Phase-1 values still marked proposed: Banking77 FAQ prompt wording, CUAD max_tokens.
- Stage demo recordings were made with Sonnet / Haiku: redo them with Opus 5.5 or keep them.
- Outline, storyboard and script still name Sonnet as the strong model.
- Event-driven router (Tech-e-lla's event names, DISCUSSION.md §9): the router is a projection of the event log (RequestRouted, AnswerProduced, JudgmentRecorded, PolicyUpdated with its reason; AgreementMeasured / GateChanged for the gate; Escalated for the cascade). The log is also the audit trail for the stage demo. Proposed on the branch, pending Luca.
- Offline replay: the recorded dev run has both Nova Micro and Opus 5.5 answers for all 360 dev items, with Sol and small-judge verdicts (720/720, nothing missing), so update rules (step, window, cap) can be replayed for free. The event pipeline reproduces §8's dev numbers exactly.
- Learning events only for types whose small judge agrees ≥ 85% with Sol on dev (today only reasoning); other types use a static rule.
- Cascade escalation (Nova answers; if the small judge says wrong, Escalated → Opus; both costs count). Dev: reasoning 94.0% at $0.295 vs Opus 98.8% at $0.348; overall 82.2% vs static 83.3%. Not selected by the per-type composite at the Opus-level floor.
- Policy per type ("router per conversation type"): proposed for the frozen held-out run: faq static T 0.65, extraction always Opus, reasoning static T 0.85, out_of_scope static T 0.95. Dev, in-sample: 83.6% at $3.165 vs static 83.3% at $3.544. Pending Luca.
- The Decider's confidence predicts the request type, not whether Nova Micro succeeds (AUC 0.48–0.59 on dev). Decide whether the dynamic threshold stays in the talk as a mechanism, or the story moves to per-type policies plus answer-checking events (cascade).
- Prompt fixes v2 (GSM8K "Final answer: <number>", explicit out-of-scope refusal) are prepared, not run. One paid dev pass: 406 answers, typical ~$6.11, worst $19.86 (`prompt_fix.py run --confirm-paid`). Needs Luca's OK.
- Self-preference (Tech-e-lla): any candidate sharing a family with the final judge (GPT-5.6 Sol = OpenAI, e.g. GPT-5.6 Luna; an Anthropic judge with Opus or Haiku) gets a cross-family second verdict on a sample. Proposed judge: DeepSeek V3.2 on Bedrock ($0.62 / $1.85 per 1M tokens). Today no candidate shares Sol's family; the ready dev command includes a 100-answer calibration sample.
- Every model × reasoning-level × prompt choice is selected on dev only; held-out is used exactly once, with everything frozen.
