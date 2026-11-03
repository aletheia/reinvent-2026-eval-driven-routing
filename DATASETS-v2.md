# Datasets v2: six new request types (pre-registration, 3 Nov 2026)

Why: on the v1 dev set (360 requests, 4 single-turn types) always-Sonnet 5.5 medium is statistically indistinguishable
from always-Opus 5.5 medium under the Opus judge (−1.1 pp [−3.3, +1.1], −65% cost). Luca, 3 Nov 22:28 Rome:
"Recuperiamo e proviamo altri dataset vari e differenti". The question is whether "Sonnet is always fine" survives
tasks that v1 lacks: harder reasoning, code, long documents in context, multi-turn, summarization and EN→IT legal
translation.

**Written before any v2 answer exists.** Nothing below has been run on a model. Building the sets cost $0.

## 1. What was built

| Type (`slice`) | Dataset | Licence (checked 3 Nov 2026) | Dev | Held-out (sealed) | Pass/fail metric |
|---|---|---|---|---|---|
| `math_hard` | [MATH](https://huggingface.co/datasets/EleutherAI/hendrycks_math) (Hendrycks), **Level 5 only**, equal per subject (7) | MIT | 90 (train) | 150 (test) | local exact match on the normalized `\boxed{}` / "Final answer"; a mismatch can go to the judge (`math_equiv` rubric), reported separately |
| `code` | [MBPP](https://huggingface.co/datasets/google-research-datasets/mbpp) (`full`) | CC BY 4.0 | 80 (train) | 150 (test) | local: the 3 MBPP asserts pass (subprocess, 10 s timeout) |
| `long_doc_qa` | [QuALITY v1.0.1](https://github.com/nyu-mll/quality) (whole article in context, ~5k words, 4 options), half from the `hard` subset | CC BY 4.0 (articles: Project Gutenberg, OANC, CC BY sources; licence kept per row) | 60 (train) | 115 (official dev; test labels are not public) | local exact match on the letter |
| `multi_turn` | [MT-Bench-101](https://github.com/mtbench101/mt-bench-101) (13 tasks; earlier turns given, answer the last one) | Apache-2.0 (repo) | 78 (6 per task) | 156 (12 per task) | Opus judge, `multi_turn` rubric, final turn in context; the dataset's last reply is "one acceptable reply" |
| `summarization` | [BillSum](https://huggingface.co/datasets/FiscalNote/billsum) (US bills, 3,000–12,000 characters) | CC0 1.0 | 60 (train) | 150 (test) | Opus judge, `summarization_bill` rubric; ROUGE-L reported next to it |
| `translation` | [JRC-Acquis v3.0](https://joint-research-centre.ec.europa.eu/language-technology-resources/jrc-acquis_en) EN→IT via [OPUS](https://opus.nlpl.eu/JRC-Acquis/corpus/version/JRC-Acquis), 3–6 aligned sentences per passage, documents from 2000 on | EU reuse (Decision 2011/833/EU), attribution required; see §4 | 60 | 150 | Opus judge, `translation_legal_it` rubric; chrF++ reported next to it |
| **Total** | | | **428** | **871** | |

Files: `demo/data/build_datasets_v2.py` (builder, pinned revisions + sha256), `demo/data/dev_v2.jsonl` (dev, committed),
`demo/data/datasets_v2.manifest.json` (sources, sha256s, counts, overlap checks), `demo/scorers_v2.py` (local $0
metrics: letter, math, unit tests, chrF++, ROUGE-L), `demo/estimate_datasets_v2.py` (cost estimate),
`demo/tests/test_datasets_v2.py`. `evalsets.py` gains `dev_v2` and `heldout_v3`.

Rows use the v1 request format (`id, slice, prompt, expected, label, set, split, source, source_split, source_id,
cluster, rubric, domain, difficulty`) plus `metric`; `multi_turn` rows also carry `messages` (the conversation), and
`prompt` holds the same conversation flattened so today's single-turn `ask()` runs it unchanged. Code rows carry `tests`.

## 2. Split rule, seed, held-out seal

- Seed **20261103**, one RNG stream per source and split (`f"{seed}:{source}:{split}"`), as in v1.
- Official splits where they exist: dev from TRAIN; held-out from TEST (MATH, MBPP, BillSum) or the official DEV
  split (QuALITY). MT-Bench-101 and JRC-Acquis have no split: whole dialogues / whole documents go to one side by a
  seeded hash of their id. JRC passages are also refused if any of their sentences occurs in a document on the other
  side (EU boilerplate repeats).
- Overlap dev × held-out by source id, by cluster (article / dialogue / document / task) and by normalized text: all 0.
- **Held-out v3 is sealed**: written to `demo/data/.cache/v2/out/heldout_v3.jsonl` (gitignored), never printed, never
  opened for tuning. Only its sha256, counts and an ids-hash are committed (manifest). It is evaluated once, with
  prompts, rubrics, router and policy frozen on dev, and only with Luca's explicit go.
- Reproducible: `uv run --group data python data/build_datasets_v2.py --check` (byte-identical).

## 3. Pre-registered expectations (before any result)

One generic system prompt (the approved v1 one), the same for every model; no model-tuned prompts. Judge = Opus 5.5,
PASS/FAIL, one generic rubric per type (`RUBRICS_V2`, DRAFT pending Luca). **All six types are kept and reported**,
including those where routing or Sonnet does not help; none is dropped after seeing results.

| Type | Why chosen | Expected Opus − Sonnet medium | Expected cheap model (GPT-6 Luna none) |
|---|---|---|---|
| `math_hard` | multi-step competition maths, far harder than GSM8K (official solutions are 3.0× longer) | **real margin: +5 to +15 pp** (CI excludes 0) | far below both |
| `long_doc_qa` | ~8.5k input tokens in context; the `hard` half defeats skimming | **margin on the hard half (+5 to +10 pp)**, small overall | well below on hard |
| `code` | executable pass/fail, no judge in the loop | parity (\|Δ\| < 5 pp); MBPP is near saturation and has some faulty asserts | close behind |
| `multi_turn` | context tracking across turns, which v1 lacks entirely | small margin (0 to +5 pp), judge-dependent | below (short answers) |
| `summarization` | long legal input, free-form output | parity under the judge; ROUGE-L no difference | slightly below |
| `translation` | EN→IT legal, an Italian-speaker use case | parity (chrF++ within 2 points) | slightly below |

Falsification rule: "Sonnet medium is always fine" fails if, on any type, the paired Opus − Sonnet difference has a
95% CI (cluster bootstrap, `bootstrap.py`) that excludes 0 in Opus's favour. With 60–90 items per type the CI is
roughly ±8–12 pp per type, so only large margins can show on dev; the held-out run (115–156 per type) narrows it.

## 4. Licences, gating, blockers

- No dataset here is gated. CC BY 4.0 / CC0 / MIT / Apache-2.0 allow redistribution and a public talk with attribution;
  the credits slide must add MATH (Hendrycks et al. 2021), MBPP (Austin et al. 2021), QuALITY (Pang et al. 2022),
  MT-Bench-101 (Bai et al. 2024), BillSum (Kornilova & Eidelman 2019), JRC-Acquis (Steinberger et al. 2006) and OPUS
  (Tiedemann 2012).
- **JRC-Acquis**: reuse under Commission Decision 2011/833/EU with attribution ("source: JRC-Acquis, European
  Commission, which retains ownership"; only the Official Journal text is authentic). The JRC page also says the
  Publications Office agreed to distribution "for non-commercial use"; a conference talk is fine, but flag it if the
  material is reused commercially. It is EU legislation, not private contracts.
- **QuALITY**: CC BY 4.0 for the annotations; each article keeps its own licence (`article_license` per row).
- **MT-Bench-101**: earlier "assistant" turns were written by GPT-4 and can contain errors on purpose (some tasks test
  self-correction); the reference reply is a guide for the judge, not ground truth.
- Not taken: **GPQA-diamond** (auto-gated behind an HF click-through; the authors ask that examples are not shown
  online in plain text, which clashes with a public talk); **ContractNLI** (the Hub mirror is CC BY-NC-SA); MultiWOZ
  (task-oriented, needs a dialogue-state metric).
- Code scoring runs model-written code: run `scorers_v2.score_code` in a throwaway container, not on the stage laptop.
- The Decider has no class for the new types; how it routes them is unknown until a $0 local Decider pass on dev_v2
  (needs the Mac / MPS box; not run here).

## 5. Cost estimate (dev only, no calls)

`uv run --group data python estimate_datasets_v2.py`; full table in `demo/data/estimate.datasets_v2.md`. Prices only
from `config.json` (none missing). Input tokens = per-model linear fit of measured Bedrock input tokens on prompt
characters (v1 dev); output = ASSUMED lengths scaled by each model's measured verbosity on the closest v1 slice;
judge output = measured Opus-judge means. Worst = every answer at its `max_tokens` cap.

| Cell (428 dev items) | Answers $ | Opus judge $ | Total $ | Worst $ |
|---|---|---|---|---|
| always Opus 5.5 medium (reference) | 7.35 | 2.81 | **10.16** | 76.69 |
| always Sonnet 5.5 medium (baseline) | 2.74 | 2.63 | **5.37** | 44.00 |
| always GPT-6 Luna none (cheap) | 0.08 | 2.43 | **2.50** | 11.43 |
| always Haiku 4.5 off | 1.00 | 2.50 | **3.50** | 14.81 |
| router, config a (ASSUMED class mapping) | 2.56 | 2.73 | **5.29** | 42.66 |

- Priority set (Opus + Sonnet + Luna + router + Opus judge): **≈ $23.3 typical**, fits the $43.95 left (ledger
  $156.05 of $200). Adding Haiku: ≈ $26.8. Worst cases do not fit; `models.check_budget()` stops at the cap.
- Minimal variant: Opus + Sonnet + Opus judge, 40 seeded items per type (240): **≈ $9.3 typical** ($6.08 + $3.24),
  worst $68 (`--per-type 40 --cells Opus Sonnet`). With 30 per type: ≈ $7.0.
- The judge is about half of the Sonnet / router cost, because summarization and multi-turn verdicts re-read the
  whole input. Exact-match / unit-test types need no judge.
