# AI2 ARC: Easy + Challenge (pre-registration, 16 Nov 2026)

Why: Luca (16 Nov, via TalksBot) asked to run the frozen plan D router on four public datasets, starting
with ARC, then stop and report before the other three. This file is **written before any ARC answer
exists**. Building the sets and the cost estimate cost $0. No Bedrock call is made here.

The Bedrock config is unchanged: AWS profile `hero-main`, region `us-east-1`, frozen router
`routed:sonnet-5.5:medium@0.98` (commit `312db42`, `router_config_sha256`
`201743fe3dfe43685adf3836bdb5bbf81bc2abb421031736c803787f3f024c27`), the same two cells (Sonnet 5.5
medium, Opus 5.5 medium), and the same generic system prompt. There is no per-dataset prompt tuning
and no Opus judge: ARC is scored by multiple-choice exact match.

## 1. What was built

| Subset | Dataset | Licence (checked 16 Nov 2026) | Dev | Held-out | Pass/fail metric |
|---|---|---|---|---|---|
| ARC-Easy | [AI2 ARC](https://huggingface.co/datasets/allenai/ai2_arc) (`ARC-Easy`) | CC BY-SA 4.0 | 20 (train + validation) | 150 (test) | local exact match on the choice letter |
| ARC-Challenge | same dataset (`ARC-Challenge`) | CC BY-SA 4.0 | 20 (train + validation) | 150 (test) | local exact match on the choice letter |
| **Total** | | | **40** | **300** | no judge |

Dev sizing follows plan D's "about 40 dev items for routing" (here 40 total, mixed Easy / Challenge,
not 40 per subset). Held-out is 300 (150 + 150) so a reported slice meets the ≥300 convention of
decision 3, while staying a short exact-match run. The frozen router is **not** retuned on dev; dev is
only for observing Decider predictions and for a paid smoke if Luca authorises one later.

Files: `demo/data/build_arc.py` (builder, pinned revision `210d026faf9955653af8916fad021475a3f00453` +
sha256), `demo/data/dev_arc.jsonl`, `demo/data/heldout_arc.jsonl`, `demo/data/arc.manifest.json`,
`demo/arc_run.py`, `demo/tests/test_arc.py`. `evalsets.py` gains `dev_arc` and `heldout_arc`.

Prompt wrapper is the same multiple-choice closer already used for QuALITY: the question and options,
then `End with one line: 'Final answer: <letter>'`. Official 1–5 labels are mapped to A–E in option
order; `official_answer_key` keeps the raw dataset key. The generic system prompt is not edited.

## 2. Split rule, seed

- Seed `20261116`, fixed before any ARC result exists (`build_arc.py`).
- Dev: official **train ∪ validation**, 20 Easy + 20 Challenge, shuffled with
  `random.Random(f"{seed}:dev:{subset}")` after sorting by source id.
- Held-out: official **test** only, 150 Easy + 150 Challenge, same scheme with salt `heldout`.
- Zero overlap is enforced by source id and by normalized prompt text (see the committed manifest).
- Easy and Challenge official ids do not overlap with each other on this revision.

## 3. Arms and scoring

Three arms, each with its own answers (no reuse), same as plan D part 1:

- **routed** — frozen `routed:sonnet-5.5:medium@0.98`. The local Decider ($0) predicts faq /
  extraction / reasoning / out_of_scope; the frozen policy then picks Sonnet 5.5 medium or Opus 5.5
  medium. Under that policy, faq / reasoning / out_of_scope always go to Sonnet; only
  Decider-predicted extraction with confidence &lt; 0.90 goes to Opus.
- **always-Opus** — Opus 5.5 medium.
- **always-Sonnet** — Sonnet 5.5 medium.

Pass/fail is `scorers_v2.score_letter` (A–E, with 1–5 accepted as A–E). Held-out results report
accuracy with a Wilson 95% interval, paired bootstrap CIs vs the other arms, answer cost and p50/p95
latency, overall and by Easy / Challenge. No judge cost is incurred.

## 4. Cost estimate (no calls)

`uv run python arc_run.py estimate` (and `dry-run`) writes `demo/data/estimate.arc.{json,md}`.

Input tokens are a linear fit of Bedrock `inputTokens` on prompt characters, from the v1 dev matrix
of the same cell (the `estimate_datasets_v2.py` method), applied to each actual ARC prompt. Output
tokens are the **measured** plan D heldout_v2 distributions on the `reasoning` slice (GSM8K: the
closest short-question / short-answer analogue under the same generic prompt and medium effort).
Low = p25, expected = mean, high = max(p95, mean × 1.3). Ten discarded warmup calls per arm are
included. Routed expected assumes the frozen `always_small` path (all Sonnet); high also prices a
sensitivity that mixes in the plan D overall Opus share (driven by extraction, not yet measured on
ARC). Worst case (every output at the frozen 6000-token cap) is reported separately.

The $500 cumulative cap and the current ledger are printed next to the projection. If expected
exceeds $50 the estimate sets `flag_expected_exceeds_50`.

## 5. How to run (after hero-main is logged in; not run in this change)

Dry-run, zero Bedrock calls:

```
cd demo
uv run python arc_run.py dry-run
```

Paid collect, once AWS SSO for `hero-main` is valid. The routed arm also needs the local Decider.
Do not run this until Luca has seen the ARC estimate and said go.

```
cd demo
uv run python arc_run.py verify
uv run python arc_run.py estimate
uv run python arc_run.py collect --set dev_arc --arm sonnet --confirm-paid --cap-usd 20
uv run python arc_run.py collect --set dev_arc --arm opus --confirm-paid --cap-usd 20
uv run python arc_run.py collect --set dev_arc --arm routed --confirm-paid --cap-usd 20
uv run python arc_run.py collect --set heldout_arc --arm sonnet --confirm-paid --heldout-authorised --confirm LUCA-AUTHORISED-HELDOUT-ONCE --cap-usd 20
uv run python arc_run.py collect --set heldout_arc --arm opus --confirm-paid --heldout-authorised --confirm LUCA-AUTHORISED-HELDOUT-ONCE --cap-usd 20
uv run python arc_run.py collect --set heldout_arc --arm routed --confirm-paid --heldout-authorised --confirm LUCA-AUTHORISED-HELDOUT-ONCE --cap-usd 20
uv run python arc_run.py analyse --set heldout_arc
```

`models.check_budget()` still stops every call at the $500 ledger cap. `--cap-usd` is an additional
per-arm stop. Do not run the other three shortlisted datasets until Luca has seen the ARC result.
