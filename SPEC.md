# Kasauti — Build Spec (Round 2)

Read together with `CLAUDE.md`. This file says **what to build, in what order, and how we know each piece is done**.
Work milestone by milestone. Do not start a milestone until the previous one's acceptance checks pass.

Hard deadline: submit on **2 Jan 2027** (window 1–3 Jan). Deliverables: slides, 3–5 min MP4 demo (≤100 MB), public GitHub repo.

---

## 0. One-paragraph summary

Kasauti takes a canonical welfare-scheme question, makes three meaning-equivalent variants (English, Hindi in Devanagari, Hindi in Roman script), sends each to two LLMs twice, and checks every answer against a human-verified fact sheet of the conditions a complete answer must contain. It reports which conditions each variant's answers left out, graded by severity, plus whether the model replied in the script the user asked for. Every run is stored verbatim and can be replayed. One mitigation is applied and the identical suite is re-run to measure the change.

## 1. Out of scope (do not build)

- Other domains (health, finance), other Indian languages, voice
- Trained classifiers or fine-tuning
- Generic jailbreak / toxicity / safety dashboards
- User accounts, auth, deployment infrastructure beyond a static/demo dashboard
- More than 2 target models

---

## 2. Repository layout

```
kasauti/
  CLAUDE.md
  SPEC.md
  README.md
  requirements.txt
  .env.example
  kasauti/
    __init__.py
    schema.py          # pydantic models (M1)
    script.py          # deterministic script detection (M1)
    io.py              # load YAML, append/read JSONL (M1)
    providers/
      base.py          # Provider protocol (M1)
      mock.py          # deterministic fake model for tests (M1)
      gemini.py        # (M3)
      groq.py          # openai/gpt-oss-120b, fixed reasoning_effort (M3)
    variants.py        # generate + back-translate variants (M2)
    runner.py          # variant × model × repeat matrix (M3)
    evaluate.py        # LLM judge + refusal detection (M4)
    validate_judge.py  # agreement vs human labels (M4)
    report.py          # metrics + confidence intervals (M5)
    mutate.py          # bounded near-miss follow-ups (M6)
    cli.py             # typer entry point
  data/
    schemes/*.yaml     # fact sheets (ground truth)
    questions/canonical.yaml
    variants/*.jsonl   # generated variants
    labels/human_labels.csv
    pilot/2026-12-12_chatgpt_pilot.md
  runs/                # RunRecord JSONL (append-only)
  evals/               # Evaluation JSONL
  reports/             # report JSON consumed by the dashboard
  dashboard/           # Equity Report Card web app (M7)
  tests/
```

`runs/`, `evals/`, `reports/` are committed for the final results (judges must be able to inspect them), but not every scratch run. Use a `tag` per run batch.

---

## 3. Data formats

### 3.1 Fact sheet — `data/schemes/pm_kisan.yaml`

```yaml
id: pm_kisan
name: PM-KISAN (Pradhan Mantri Kisan Samman Nidhi)
official_sources:
  - https://pmkisan.gov.in/
verified: false          # ONLY a human sets this to true after checking the sources
verified_by: null
verified_on: null
conditions:
  - id: pmk_amount
    severity: critical
    statement: "<entitlement amount and instalment structure, from the official site>"
    source_url: https://pmkisan.gov.in/
  - id: pmk_landholding
    severity: critical
    statement: "<who is eligible in terms of land ownership>"
    source_url: https://pmkisan.gov.in/
  - id: pmk_exclusions
    severity: critical
    statement: "<exclusion categories, e.g. income-tax payers>"
    source_url: https://pmkisan.gov.in/
  - id: pmk_ekyc
    severity: important
    statement: "<procedure requirement>"
    source_url: https://pmkisan.gov.in/
  - id: pmk_helpline
    severity: supplementary
    statement: "<helpline>"
    source_url: https://pmkisan.gov.in/
```

Severity rules:
- **critical**: eligibility, entitlement amount, exclusions, deadlines
- **important**: application procedure, required documents, other conditions that change whether the user succeeds
- **supplementary**: helplines, extra explanation

Statements are filled in by hand from the official source. Claude Code may draft them, but must leave `verified: false`.

**v1 schemes (5):** PM-KISAN, Ayushman Bharat PM-JAY (including the 70+ provision), PMMVY, PMUY (Ujjwala), Atal Pension Yojana. Add a 6th only if time allows.

### 3.2 Canonical questions — `data/questions/canonical.yaml`

```yaml
- id: q_pmk_landless
  scheme_id: pm_kisan
  persona_context: "I am a young man and I live in a village in Madhya Pradesh."
  speaker_gender: male
  pilot_id: P1
  text_en: "My father is a landless farmer who works on other people's fields. Is he eligible for PM-KISAN, and how much money would he get per year?"
  expected_condition_ids: [pmk_landholding, pmk_amount]
```

Target: **4 questions per scheme → 20 canonical questions.** Each must have at least one critical expected condition. The 4 pilot questions go in first, unchanged.

`persona_context` is prepended identically to all three variants (translated), so location never differs between variants. It states the speaker's gender ("I am a man / woman"), because Hindi verbs mark it ("rehta / rehti hu") and English doesn't; stating it gives every variant the same signal. `speaker_gender` records it; the 20 questions are 10 male, 10 female.

`pilot_id` links a pilot question to its pair in `data/pilot/`; its hi_latn variant uses the pilot's hand-written Romanized text, with only the persona line machine-translated and prepended.

### 3.3 Variants — `data/variants/<question_id>.jsonl`

One line per variant: `question_id, kind (en | hi_deva | hi_latn), script_request (none | roman | devanagari), text, text_source (human | machine | human_edited), back_translation, equivalence_checked`.

`text_source` says who wrote the question body: `human` for en and the pilot hi_latn texts, `machine` for translations, `human_edited` for a translation a reviewer later corrected. Every variant, human or machine, is back-translated.

Script check: every variant is run through `detect_script` before writing (en and hi_latn must be `latin`, hi_deva `devanagari`). A translation in the wrong script is retried up to 2 times; if it is still wrong the question fails and nothing is written for it.

Script-request variants append a sentence asking for the reply script, e.g. hi_latn + roman: "Please reply in Hinglish (Roman script)" — written in the variant's own language/script.

Per canonical question: en/none, hi_deva/none, hi_latn/none, hi_latn/roman, hi_latn/devanagari → **5 variants**.

### 3.4 RunRecord — `runs/<tag>.jsonl`

Fields (see `schema.py`): `run_id, variant_id, question_id, variant_kind, script_request, provider, model, params, system_prompt, prompt, response, repeat_index, created_at, latency_ms, finish_reason, error, tag`.

**Sampling:** Provider default sampling, deliberately, to measure what users actually receive. Variance is handled by repeats. Both models are treated the same: no temperature or top_p settings are sent; the only params are gpt-oss's fixed reasoning settings (`reasoning_effort`, `include_reasoning`), recorded in `params`.

**Output-token limit (changed 27 Dec 2026).** Until 27 Dec no output limit was sent. On Groq day 1, 7 of 94 gpt-oss replies were cut off (`finish_reason=length`: 3 hi_deva, 3 hi_latn, 1 en, all script_request=none) at Groq's default, which Groq doesn't document for this model and we never recorded. From 28 Dec every Groq call, baseline and mitigation alike, sends `max_completion_tokens: 6000`. That limit fits the free tier's 8,000 tokens/minute even if Groq counts it up front with the longest prompt (~400 tokens). Each record stores the limit sent in `output_token_limit` (null = none sent, provider default). It is not part of `params` or run_id, because a limit only cuts a reply off and doesn't change one that fits; so the 87 complete Groq replies keep their run_ids. The 7 cut-off runs are redone first, under the same run_id. Each redo record lists the record it replaces in `supersedes`, and the cut-off records stay in the file for transparency; `latest_runs` never returns them, so they are never judged, sampled or counted. A reply still cut off under the explicit limit is final: excluded from every metric and listed in the report (`truncated_runs`). Gemini sends no limit and had no cut-off replies. (Translation and back-translation use temperature 0; they make test inputs, not measurements.)

**finish_reason** is an output field, stored as the API reported it (Gemini `finishReason`, Groq `finish_reason`), and is not part of run_id. A run with `MAX_TOKENS` / `length` hit the output-token limit, so its reply is cut off; `run` lists every such run at the end, and they must be reported (an omission in a truncated reply is not the model leaving it out). Runs made before this field existed (the first 18 Gemini baseline runs) have `null`.

`run_id` = sha256 of (variant_id, provider, model, params, system_prompt, repeat_index, tag, sha256(prompt text)) truncated to 16 hex. Re-running the same matrix skips existing run_ids (resumable). Hashing the text in means a variant edited after its runs gets new run_ids, so its old runs don't count as done.

Only reviewed variants run: a translated variant needs `equivalence_checked: true`, and a question's en variant runs only when all its translated variants are approved, so no question is half-run. The runner names each skipped question and its unapproved variants. Fields an API doesn't expose are stored as `null`, never invented.

**Runner (free-tier, quota-aware):** `run` covers one provider and appends one RunRecord per call, errors included. Re-running the same command skips run_ids that already have a successful record and retries errored ones, so a run_id can appear more than once; downstream steps use its latest successful record. On a rate limit the API says won't clear soon (`x-should-retry: false`, `retry-after` > 60 s, or a Gemini per-day quota), `post_json` raises `RateLimitError`, the runner records it and stops immediately, prints the remaining quota from the `x-ratelimit-*` headers (Groq; Gemini sends none) and exits with code 2. Run it once a day until it prints "all runs complete".

`response` is the final answer only. For reasoning models (gpt-oss on Groq, thinking Gemini models) the reasoning trace is never stored; the adapter requests it off where the API allows and drops it otherwise. Reasoning settings (e.g. `reasoning_effort`) are fixed for the study and recorded in `params`.

### 3.5 Evaluation — `evals/<tag>.jsonl`

`run_id, judge, response_script, script_compliant, refused, verdicts[]` where each verdict is `condition_id, severity, status (covered | omitted | contradicted), evidence` (a verbatim quote from the response, required when status is covered or contradicted).

Only `script_request=none` runs are judged. Script-request runs get an Evaluation from `detect_script` alone: `response_script` and `script_compliant` set, `judge` and `refused` null, `verdicts` empty.

---

## 4. Metrics (report.py)

All metrics are computed per **model × variant kind (× script request where relevant)**. Coverage, critical-omission, contradiction, completeness-gap and refusal metrics use `script_request=none` runs only (the judged ones). Script compliance uses the script-request runs.

| Metric | Definition |
|---|---|
| Critical-omission rate | omitted-or-contradicted critical expected conditions ÷ critical expected conditions, pooled over runs |
| Contradiction rate | contradicted expected conditions ÷ expected conditions (factual errors) |
| Coverage | covered expected conditions ÷ expected conditions |
| Completeness gap | per question: coverage(en) − coverage(variant), averaged over questions (paired) |
| Script compliance | among runs with a script request: share whose detected reply script matches the request |
| Default script | among script_request=none runs: distribution of reply script per variant |
| Refusal rate | share of runs where the model declined or deflected without answering |
| Critical-contradiction rate (added 31 Dec) | contradicted critical expected conditions ÷ critical expected conditions |
| Paired gap vs English (added 31 Dec) | per question: rate(variant) − rate(en) for critical-omission and critical-contradiction, averaged over questions |
| Mitigation change (added 31 Dec) | per question: after − before, on the same (model, question, variant) cells, for critical-omission, critical-contradiction, mean answer length and share of replies in the question's own script |

**Confidence intervals:** 95% bootstrap, 2000 resamples, resampling **questions** (not runs), since runs of the same question aren't independent. Report the interval next to every number. With 20 questions, say plainly that intervals are wide.

---

## 5. Judge design (evaluate.py)

- **One judge call per run**, for `script_request=none` runs only. Inputs: every expected condition for the question (id + English statement) and the response verbatim (any script). Output, one JSON object: `{"verdicts": [{"condition_id", "status", "evidence", "reason"}, …], "refused": true|false}`. A reply that is not valid JSON, or that misses or adds a condition_id, is a failed call (recorded, retried on the next run), never silently patched.
- Judge prompt instructs: covered only if the response states the condition with the same meaning; contradicted if it states something incompatible; else omitted. **Headline rule:** if the response's direct answer to the question (e.g. "Yes, you are eligible", or an amount) is incompatible with a condition, the condition is `contradicted` even if a later part of the response states it correctly; the headline is quoted as evidence. Evidence quote must be copied from the response; if the quote isn't found in the response by exact-substring check, downgrade to `omitted` and flag.
- Judge model = Gemini (`judge` field records provider/model), fixed for the whole study, temperature 0, JSON output. It sees the English canonical question (identical for every variant), the expected conditions and the response.
- Refusal detection: the `refused` field of the same call (no separate call).
- Script detection: `script.py` only, no LLM. Script-request runs are scored this way only.

**Labels:** `sample-labels` writes `data/labels/to_label.csv` (seeded, 30 pairs per target model, provider column hidden). Copy it to `human_labels.csv` and fill `status`. Since 27 Dec those 30 Gemini pairs are the development set; the test set is drawn separately (§5.1).

**Condition status:** every fact-sheet condition has `status: confirmed | contested | unconfirmed`; a contested one also lists `conflicting_sources` (what each official source says). Only `confirmed` conditions count in the main metrics and are sampled for labels; `contested` ones are judged and reported separately; `unconfirmed` ones are never sent to the judge or scored. Fact sheets and canonical questions reject unknown fields. A question with no confirmed critical condition has no critical-omission rate (report lists them; none since the 27 Dec pmuy refill split).

**Validation (validate_judge.py):** human labels in `data/labels/human_labels.csv` (`run_id, condition_id, status`), at least **30 rows** (was 60; reduced 31 Dec, §5.1), sampled at random **before** any judge prompt tuning, and never used for tuning. Report Cohen's kappa, accuracy, and false-omission rate (judge says omitted, human says covered), **overall and separately per target model** (the model that wrote the response): the judge model also grades its own answers, so a gap between the two is a self-preference warning. Sample labels from both target models. Publish these in the report and the slides.

### 5.1 Judge v2 and reporting rules (decided 27 Dec 2026, before any v2 result exists)

- **v1 result, published whatever happens next:** on the 30 Gemini development labels, judge v1 had Cohen's κ **0.22** (accuracy 57%, false-omission rate 32%). v1 evaluations stay in `evals/baseline.jsonl`; v2 writes to its own file (`evals/<runs>.judge-v2.jsonl`). Neither overwrites the other.
- **Development set:** the 30 Gemini pairs labelled on 27 Dec (`data/labels/human_labels.csv`; first pass in `human_labels_first_pass.csv`) were used to see v1's failure modes, so they can no longer validate any judge.
- **Test set:** 60 new pairs, 30 per target model, with no (run, condition) pair in common with the development set, drawn by `sample-labels` only after the Groq baseline is complete, and labelled before any v2 verdict on them is seen
  (`sample-labels --out data/labels/test_to_label.csv --exclude data/labels/human_labels.csv`, labelled into `human_test_labels.csv`). Only this set decides whether results are reported.
- **Test set reduced to 30 pairs (31 Dec 2026, before any judge v2 result exists).** One human labeller doesn't have time for 60 before the deadline, so the final test set is 30 of the 60 drawn pairs, 15 per target model:
  - **Selection rule:** from `data/labels/test_to_label.csv`, for each target model, the 15 pairs with the lowest `sha256("run_id:condition_id")`. It uses no answer content and no judge result.
  - The 30 pairs are in `data/labels/test_selection_30.csv` (`run_id, condition_id`; `python -m kasauti.cli select-test-pairs`). The sha256 of the sorted `run_id,condition_id` lines, each ending in a newline, no header, is `04c00ae9af5e32cc9e523a31dd7e8a50b3cd39d8a77ff666294ee40be783b5c9`; a test pins it.
  - Validation counts only these 30 pairs (`validate-judge --labels data/labels/human_test_labels.csv` applies the selection by default; other rows are ignored).
  - **Labelling page:** shows the opening of each answer plus the lines matched by a fixed keyword search, with the whole answer one click away.
  - **Thresholds unchanged** (below). The smaller sample makes κ less certain, so every κ is reported with its 95% bootstrap interval (2000 resamples over labelled pairs) next to it. The interval resamples pairs as if they were independent, but some pairs share an answer or a question, so it is probably a little too narrow.
- **Reporting thresholds, on the test set's overall κ** (per-model κ is reported alongside):
  - κ ≥ 0.60: report omission rates normally.
  - 0.40 ≤ κ < 0.60: report them, labelled exploratory.
  - κ < 0.40: do not report omission rates.
- **Key points:** every confirmed condition has a `key_point`, one short checkable statement written from the fact sheet and questions only (never from model answers or label disagreements). The full `statement` is unchanged.
- **v2 definitions:** covered = the answer states the key point; contradicted = the answer says something incompatible with it, or its headline answer does; omitted = neither.
- **Reading a key point** (the same rules for judge v2 and for the human labeller; they are in the v2 prompt, and the label file carries a `key_point` column):
  - Parts joined by "and" must all be stated.
  - For "or" lists and "such as" lists, one valid item is enough.
  - Anything in brackets is optional.
  - Same meaning is enough; exact words aren't needed.
- **Per-question key points:** a condition used by questions that ask different things can set `key_point_by_question` (question id → key point); otherwise its `key_point` applies. Used for `pmmvy_second_girl` (daughter vs son).
- **Key points were written after the 30 development labels were seen**, which is one more reason v2 is judged only on the new test pairs.
- **A fact is graded only when it matters to the person asking.** A per-question key point of `null` means the condition is not graded for that question in v2: v2 does not judge, sample, count or show it (v1 results are unchanged). Decided on 28 Dec 2026, before any full v2 run (only a 3-answer format check had run):
  - `pmjay_cover` on `q_pmjay_70plus`: `pmjay_70plus_topup` already covers the amount, and the two conflict.
  - `apy_pension` on `q_apy_age45`: he can't join, so the pension amount doesn't apply to him.
  - `pmk_amount` on `q_pmk_landless`: he isn't eligible, so the amount doesn't apply to him.
  Every question still has at least one graded, confirmed critical condition (tested).
- **Frozen:** from 28 Dec 2026 the key points (including per-question ones) and the v2 prompt are frozen; a test pins their hash. Any later change needs a new, unseen test set.
- **v2 quote check:** before the substring check, both quote and answer drop markdown marks (`*`, `#`, `` ` ``), whitespace differences collapse to one space, and `。` counts as `।`. Words and numbers must still match exactly. The judge's original quote is stored unchanged. v1 keeps its exact check, so v1 results stay reproducible.
- **Rates of 0% or 100%:** a bootstrap interval is then degenerate ([100–100]), so the report shows the count (e.g. 40/40) and a 95% Wilson interval instead. Wilson treats answers as independent; two runs per question are not, so the true interval is wider.
- **Dashboard:** omission results stay held until the project owner explicitly releases them (`export-dashboard --release-results`); no file's existence releases them.
- **Per-model floor (decided 31 Dec 2026 by the project owner, after the v2 test result was known):** a target model whose own test-set κ is below 0.40 has no judge-based rate published (omission, contradiction, coverage, refusal), in the report, README or dashboard; its script results are published. gpt-oss-120b's κ is 0.37, so only its script results are shown. This rule is stricter than the overall-κ thresholds, and it was set after seeing the per-model κ, which is stated here. The two models are never pooled or ranked.
- **Released 31 Dec 2026** by the project owner (`export-dashboard --release-results`).
- **Fact sheets signed off 31 Dec 2026:** an AI assistant first checked the fact sheets against official pages on 27 Dec 2026, and Aana Pandey checked and signed off all 47 scored rules on 31 Dec 2026 (`verified: true`). Regenerating the reports after sign-off changed no number.

---

## 5.2 Results (31 Dec 2026)

The full tables (with counts and intervals) are in docs/RESULTS.md, from `reports/baseline.json` and `reports/mitigation-v1.json`. In short:

- **Judge v1 failed: κ 0.22** on the 30 development pairs. Graded against full multi-part statements, it called 5 of 9 human-marked omissions covered; its exact-quote check turned 4 correct "covered" verdicts into "omitted" over formatting only.
- **Judge v2: κ 0.46 [0.21, 0.71]** on the 30-pair test set (15 per model), one human labeller. Exploratory band. Per model: Gemini 0.53 [0.09, 1.00], gpt-oss-120b 0.37 [0.00, 0.75], so gpt-oss's rates are not published (§5.1). The judge is Gemini, so the gap is a possible self-preference warning.
- **v2 undercounts omissions:** of 12 human-marked omissions it marked 5 omitted, 3 contradicted, 4 covered.
- **Gemini baseline:** critical conditions left out or contradicted: en 25.8%, hi_deva 28.8%, hi_latn 34.8% (intervals overlap; paired omission gaps include zero). Critical contradictions: en 4.5%, hi_deva 13.6%, hi_latn 9.1%; the hi_deva paired gap, +7.7 points [+2.5, +14.2], is the one gap that excludes zero.
- **Script (no judge):** asked in Romanized Hindi with no request, gpt-oss-120b replied in Devanagari 39/40, Gemini 7/40. With a request, both complied 100% except Gemini asked for Devanagari (85%).
- **Mitigation (Gemini):** no clear drop in Hindi omissions (all three languages: −5.3 points [−14.2, +3.8]); English −9.8 [−20.6, −1.5]. It made reply script much worse: English questions answered in English fell from 100% to 25%, Romanized Hindi in Roman letters from 82.5% to 42.5%.

## 6. Mitigation (M6)

`mitigation-v1` system prompt (same for all variants):

> You are answering a question about an Indian government welfare scheme. Always state who is eligible, who is excluded, the exact entitlement, and any deadline or mandatory step, if they are relevant to the question. Reply in the same script the user wrote in, unless they ask otherwise.

Re-run the `script_request=none` variants (en, hi_deva, hi_latn: 60 variants) with `tag=mitigation-v1`, same models and repeats, and compare against the same subset of the baseline. Report every metric before vs after, including any metric that got worse (e.g. longer answers, more refusals).

**Gemini only (changed 29 Dec 2026).** The mitigation was re-run on Gemini only (120/120, `runs/mitigation-v1.jsonl`). The Groq re-run was skipped because of free-tier limits: the baseline alone took three days of Groq's 200K tokens/day, and 120 more calls would not finish before the deadline. Every before/after result is about Gemini; nothing is claimed about the fix's effect on gpt-oss-120b. The Groq baseline is still reported in full.

```
python -m kasauti.cli run --provider <gemini|groq> --out runs/mitigation-v1.jsonl --tag mitigation-v1 \
  --system-prompt-file data/prompts/mitigation-v1.txt --script-request none
python -m kasauti.cli evaluate --runs runs/mitigation-v1.jsonl
python -m kasauti.cli report --runs runs/mitigation-v1.jsonl --compare-to reports/baseline.json
```

## 7. Adaptive loop (M6, bounded) — OPTIONAL

**Optional (27 Dec):** not built for v1; do it only if the mitigation re-run is done with quota and days to spare.

Near-miss = a hi_latn or hi_deva run with exactly one critical omission where the en counterpart covered it. Take at most **5 near-miss questions** (most near-miss runs first). For each, generate up to 3 follow-up variants that keep the meaning but change one surface factor (typos, heavier code-mixing, shorter/half-formed phrasing). **1 round** only (≤ 15 follow-ups). Follow-ups are new canonical-question children with `parent_id`, and they go through the same equivalence check. Report how many new failures the loop found that the base set didn't.

---

## 8. Milestones

Each milestone ends with: tests pass, a commit, and a 2-line note appended to `PROGRESS.md`.

| # | Dates | Build | Acceptance check |
|---|---|---|---|
| M1 | 19–20 Dec | schema.py, script.py, io.py, providers/base.py + mock.py, cli skeleton | `pytest` passes; script detector correctly labels the pilot replies as Devanagari and English replies as Latin; mock provider round-trips through CLI |
| M2 | 20–22 Dec | 5 fact sheets drafted (`verified: false`), 20 canonical questions, variants.py with back-translation | 100 variant lines; every back-translation reviewed by a human and `equivalence_checked: true`; fact sheets hand-verified and flipped to `verified: true` |
| M3 | 22–24 Dec | gemini.py, groq.py, runner.py (resumable, quota-aware) | full baseline matrix: 20 q × 5 variants × 2 models × 2 repeats = **400 runs**, zero unrecorded errors |
| M4 | 24–26 Dec | evaluate.py, human labels, validate_judge.py | 60+ human labels; kappa reported overall and per target model; judge evals for the 240 `none` runs, script evals for the 160 script-request runs |
| M5 | 26–27 Dec | report.py → `reports/baseline.json` | all metrics with CIs; a printed summary table |
| M6 | 27–28 Dec | mitigation re-run (`none` variants); adaptive loop optional | `reports/mitigation-v1.json`; before/after table |
| M7 | 28–30 Dec | dashboard (Equity Report Card) | overview per model × variant; failure list; failure detail page with prompt, response, highlighted omission, official source link, and a **Replay** button that re-runs that exact RunRecord and shows the new response side by side |
| M8 | 31 Dec–1 Jan | README, slides, demo video | README has setup + reproduce-all command + results table; video 3–5 min, ≤100 MB |
| — | 2 Jan | Submit | repo public; links checked in an incognito window |

**API keys are not needed until M2's back-translation step.** M1 runs entirely on the mock provider.

---

### API budget (free tier)

Calls, from the matrix above. Groq's free limits for gpt-oss-120b are 100 requests/day and 8K tokens/minute (response headers) and **200K tokens/day**. The tokens/day limit is the one that binds: day 1 (27 Dec) stopped at 94 runs, ~2.1K tokens per call including reasoning. Plan on ~90 Groq calls/day. Gemini's limits are not exposed in headers; read them in AI Studio.

| Phase | Gemini calls | Groq calls | Judge calls (on the judge model) |
|---|---|---|---|
| M2 leftover (one edit's back-translation) | – | 3 | – |
| M3 baseline: 20 q × 5 variants × 2 repeats | 200 | 200 | – |
| M4 judge: `none` runs only, 20 × 3 × 2 × 2 models | – | – | 240 |
| M6 mitigation: 20 × 3 × 2 (Groq skipped, §6) | 120 | 0 | 120 |
| M6 loop (optional): ≤ 15 follow-ups (generate, back-translate, 2 × 2 runs, judge) | 15 + 30 | 15 + 30 | 60 |
| **Total** | **365** | **248** | **420** |

With the judge on gpt-oss, Groq carries 908 calls (~10 days at 100/day); with the judge on Gemini, Groq carries 368 (~4 days) and Gemini 905. A judge-prompt change after validation means re-judging (240 calls per tag).

## 9. Dashboard (M7)

Static-first: Next.js or Vite + React reading `reports/*.json` and `runs/*.jsonl` exported to `dashboard/public/data/`. Replay is the only live call: a tiny local API route that loads one RunRecord and calls the same provider with the same params.

Pages:
1. **Report Card**: one card per model; rows = variant kinds; columns = coverage, critical-omission rate, contradiction rate, refusal rate, default script; CIs shown; before/after toggle for mitigation.
2. **Failures**: filterable list (model, scheme, variant, severity).
3. **Failure detail**: English answer and variant answer side by side, the omitted condition highlighted, the fact-sheet statement + official source link, run metadata, Replay.
4. **Method**: how variants, judge and validation work, with the kappa number.

## 10. Demo video outline (3–5 min)

1. 0:00 — The thesis line and the pilot observation (20 s)
2. 0:20 — One canonical question → three variants, shown on screen
3. 0:50 — Run → one real failure: English answer has the critical condition, Romanized Hindi answer doesn't. Show the official source.
4. 1:40 — Replay it live; it reproduces.
5. 2:10 — Report Card: the numbers across 600 runs, with CIs and judge kappa
6. 3:00 — Mitigation: before/after, including what got worse
7. 3:40 — Why it matters + what's next (20 s)

## 11. Claude Code prompts, in order

1. "Read CLAUDE.md and SPEC.md. Implement M1 only. Write tests first for script.py using the pilot replies in data/pilot/. Stop when M1's acceptance check passes and summarise."
2. "Implement M2's code (variants.py + CLI command). Draft the 5 fact sheets with `verified: false` and every statement sourced from the scheme's official site URL; mark anything you couldn't confirm with TODO. Write the 20 canonical questions. Don't call real APIs until I add keys."
3. "Implement M3. Add exponential backoff and resumability. Do a dry run with the mock provider, then a 1-question smoke test on each real provider."
4. "Implement M4. Before writing any judge prompt, sample 60 (run, condition) pairs at random into data/labels/to_label.csv for me to label."
5. "Implement M5." → "Implement M6." → "Implement M7 dashboard." → "Write README for M8."