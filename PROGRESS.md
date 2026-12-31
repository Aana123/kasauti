# Progress

- **M1 (19 Dec 2026)**: schema, script detector, io, Provider protocol + mock, CLI skeleton (`run`, `replay`; others stubbed); 31 tests pass.
  Script detector labels all 4 pilot en replies Latin and all 4 hi_latn replies Devanagari (lowest Devanagari share 0.93); mock round-trips through `run` → `replay`.
- **M2 (20 Dec; finished 27 Dec)**: 5 fact sheets drafted, 20 canonical questions, 100 variants with back-translations, review sheet + `review` command.
  All 80 translated variants approved (q_pmmvy_first_child's hi_latn edited and approved 27 Dec).
  Fact sheets signed off 31 Dec (see Fact sheets below).
- **M3 (20–27 Dec)**: Gemini (`gemini-3.5-flash-lite`) and Groq (`openai/gpt-oss-120b`, reasoning_effort medium) adapters, free-tier quota-aware resumable runner.
  Gemini baseline complete: 200/200 runs, 0 errors. Groq baseline day 1 (27 Dec): 94/200 ok, stopped by the 200K tokens/day limit (~94 runs/day, not the 100 requests/day);
  1 rate-limit error record to retry. **7 of 94 Groq replies hit finish_reason=length** (3 hi_deva, 3 hi_latn, 1 en; all script_request=none), cut off at Groq's undocumented default (no limit was sent).
  **Output-limit change (27 Dec, offline):** from 28 Dec every Groq call (baseline and mitigation) sends `max_completion_tokens: 6000`, which fits the 8K tokens/minute limit. It is recorded per run in `output_token_limit` and kept out of run_id, so the 87 complete replies keep their ids.
  The 7 are redone first under the same run_id; each redo lists the cut-off record in `supersedes`. The old records stay but are never judged, sampled or counted. A reply still cut off at 6000 is excluded and listed in the report. Plan: 7 redos + 106 new = 113 Groq calls (~2 days at ~90/day).
- **Fact sheets (27 Dec)**: checked against official pages by an AI assistant (an earlier version of this line wrongly said a human); conditions carry `status: confirmed | contested | unconfirmed` (+ `conflicting_sources`).
  **Signed off (31 Dec):** Aana Pandey checked and signed off all 47 scored (confirmed) rules; all 5 sheets now `verified: true`, `verified_by: Aana Pandey`, `verified_on: 2026-12-31`.
  Expected conditions added: pmk_land_after_2019 (q_pmk_new_registration), pmmvy_second_girl_conditions (q_pmmvy_second_daughter).
- **M4 (27 Dec)**: `evaluate` (one Gemini judge call per none run, strict JSON, exact-quote check, headline-contradiction rule; unconfirmed conditions never judged;
  script-request runs scored by detect_script), `sample-labels`, `validate-judge` (kappa, accuracy, false-omission rate, overall and per target model).
  30 Gemini label pairs in `data/labels/to_label.csv`, drawn from confirmed conditions only; Groq's 30 to add once its baseline is complete.
  Judge run on the Gemini baseline: 120 calls, 119 judged, 1 JudgeError (invented condition id; q_pmuy_existing_connection en #0, retry not yet approved). 80 script-request runs scored.
  **pmuy refill split (27 Dec, after label sampling):** pmuy_refill_subsidy (now confirmed) split from pmuy_refill_cap (contested); q_pmuy_refill expects both;
  its 6 Gemini none runs re-judged. None of the 30 sampled label pairs is on q_pmuy_refill, so the sample is unaffected.
  **Open:** human labels (`human_labels.csv`); validation; Groq judge. Verdicts not yet reviewed (held until labels exist).
  **Gemini labels (27 Dec):** 30 pairs in `data/labels/human_labels.csv` (final) and `human_labels_first_pass.csv`. Labels were made by one person. After an AI assistant raised possible problems, two were rechecked and one changed (188f693ef491e8e9 / apy_age, covered to contradicted). 416493dc4d5bd2e1 / pmuy_adult_woman was changed and then restored. All of this happened before any judge results were seen.
  **Judge v2 (27 Dec, draft):** key points for all 47 confirmed conditions (approved with edits; per-question override for pmmvy_second_girl), reading rules shared by judge and labeller, loose quote check for v2 only (SPEC 5.1). These key points were written after seeing the 30 development labels, which is why v2 is tested only on new pairs: 60 test pairs, 30 per model, drawn after the Groq baseline. v1 κ 0.22 on the development set is published regardless.
  **28 Dec:** three condition/question pairs set to not graded in v2 (null key point; SPEC 5.1), before any full v2 run. Key points and v2 prompt frozen.
- **M5 (27 Dec, code)**: `report` → `reports/<tag>.json`: every SPEC §4 metric with 95% bootstrap CIs over questions, contested conditions separate,
  paired en-vs-variant gap in both directions, truncated runs excluded and listed, `--compare-to` for before/after.
  Interim `reports/baseline.json` has script metrics only (no judged runs yet).
- **M6 (27 Dec, code)**: `run --system-prompt-file data/prompts/mitigation-v1.txt --tag mitigation-v1 --script-request none`. Adaptive loop marked optional in SPEC.
  **Open:** the re-run itself (120 calls per model + 240 judge calls).
- **M7 (27 Dec)**: Vite + React dashboard (Report Card, Failures, Failure detail with Replay, Method). Shows real Gemini baseline data now; omission views fill in once the judge runs.
- **M8**: README skeleton (setup, reproduce-all commands, results table placeholder). Slides and video not started.

- **Test set reduced (31 Dec, before any judge v2 result)**: 60 → 30 pairs (15 per target model), because of the time one human labeller has. Rule: per model, the 15 pairs in `test_to_label.csv` with the lowest sha256("run_id:condition_id"); no answer content or judge result used.
  Written to `data/labels/test_selection_30.csv` (sha256 04c00ae9…b5c9, pinned by a test); `validate-judge` counts only these pairs and reports κ with a 95% bootstrap interval. Labelling page: answer opening + fixed keyword-search lines, whole answer one click away. Thresholds unchanged. No v2 judge calls made.

- **Judge v2 test result (31 Dec)**: labels committed first (dbc837f), then v2 run on the 28 answers behind the 30 test pairs only (`evaluate --run-ids-from`). Overall κ 0.46 [95% CI 0.21–0.71], accuracy 70%, false-omission 6%; Gemini κ 0.53 [0.09–1.00], Groq κ 0.37 [0.00–0.75] (`reports/judge_validation_test_v2.json`).
  0.40 ≤ κ < 0.60, so omission rates are reported as **exploratory** (SPEC 5.1). Judge, key points, labels and thresholds unchanged. Full v2 run done: Gemini + Groq baseline (240 none runs) and Gemini mitigation (120); 6 malformed judge replies retried successfully. Dashboard results still held.

- **Final reports (31 Dec, no API calls)**: `reports/baseline.json` and `reports/mitigation-v1.json` from the v2 evals; exploratory (κ 0.46). gpt-oss-120b judge rates withheld (its κ 0.37 < 0.40; SPEC 5.1). New: critical-contradiction rate, paired gaps vs English, paired mitigation changes incl. reply script. Gemini contradicts critical facts more in hi_deva (+7.7 pts [+2.5, +14.2]); the mitigation prompt made English questions get Hindi replies (100% → 25% in English).
  Dashboard exported with `--release-results`. Results in README, docs/RESULTS.md and SPEC 5.2. History scanned for secrets before going public.

- **Fact-sheet sign-off (31 Dec, no API calls)**: an AI assistant first checked the fact sheets against official pages on 27 Dec 2026, and Aana Pandey checked and signed off all 47 scored rules on 31 Dec 2026. Reports and dashboard export regenerated: all 3,503 numbers identical to before; only the sign-off fields and the "provisional" warning changed. No rule wording, key point, label, run, eval or score changed.

- **Site rebuilt (31 Dec, no API calls)**: the dashboard is now the approved story design in four pages (The story, Every answer, One answer, How we tested), fonts bundled (Khand, Mukta, Rozha One). `export-dashboard` writes `story.json` (Gemini baseline answers with critical-rule verdicts, and every number the story states, read from the reports); tests pin 3/6/9 wrong of 66 and every status against the evals. Replay on each answer of the One answer page. Full tables stay in docs/RESULTS.md.

164 tests pass (31 Dec).
