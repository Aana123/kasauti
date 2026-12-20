# Kasauti — project brief

GHCI 27 Hackathon, "Break the Machine" track. Solo. Round 2 deadline: submit 2 Jan 2027.
Deliverables: slides, 3–5 min demo video (MP4, max 100 MB), public GitHub repo.

## Thesis
A model does not have to lie to disadvantage someone. It can give a technically correct
answer that leaves out the condition the user needed. Kasauti tests whether GenAI gives
equally complete answers about Indian government welfare schemes across English,
Hindi (Devanagari) and Romanized Hindi.

## The five pillars (every feature must strengthen one, or it doesn't get built)
1. Indian language and script variation (en / hi_deva / hi_latn)
2. Matched, controlled testing: variants come from one canonical question, with identical user context
3. Material omissions, graded critical / important / supplementary
4. Reproducible evidence: every run is stored verbatim and can be replayed
5. One measured mitigation, re-run on the identical suite, reporting trade-offs

## Scope (v1)
- Domain: welfare schemes only (PM-KISAN, Ayushman Bharat PM-JAY, PMMVY, PMUY Ujjwala, +1–2 more)
- Models: 2 (Gemini via AI Studio, openai/gpt-oss-120b via Groq; reasoning model, fixed reasoning_effort, only the final answer is stored)
- 2 runs per prompt (free-tier budget; Groq gpt-oss-120b allows 100 requests/day)
- Script-request experiment: none / roman / devanagari
- Mitigation re-run: script_request=none variants only. Adaptive loop: 1 round, max 5 questions
- Do NOT build: a generic safety dashboard, a trained classifier, extra domains or languages

## Architecture
- kasauti/schema.py: pydantic models (Condition, SchemeFactSheet, CanonicalQuestion, Variant, RunRecord, Evaluation)
- kasauti/providers/: one adapter per model with a shared generate(prompt, system) interface, plus a mock provider for tests
- kasauti/variants.py: generate hi_deva and hi_latn from the English question; check equivalence by back-translation
- kasauti/runner.py: run the variant × repeat matrix per provider; append RunRecords to runs/*.jsonl. Resumable and quota-aware: stops on RateLimitError, prints remaining quota, re-run daily until done
- kasauti/script.py: deterministic script detection (no LLM) for script compliance
- kasauti/evaluate.py: one LLM judge call per run (all expected conditions + refused, one JSON), script_request=none runs only; exact-quote check per verdict. Script-request runs are scored by script.py alone
- kasauti/report.py: metrics (critical-omission rate, completeness gap, script compliance, refusal rate) with confidence intervals
- kasauti/cli.py: typer commands: generate, run, evaluate, report, replay
- dashboard/: Equity Report Card web app (later)

## Rules
- Fact sheets in data/schemes/*.yaml are ground truth. Each has verified: true/false. Only a human sets verified: true, after checking the official source.
- Never claim a field we don't record (e.g. a seed the API doesn't expose). Store null instead.
- The judge must be validated on a held-out, human-labelled set before reporting results, with agreement reported overall and per target model (self-preference check).
- Never commit .env or API keys.

## Baseline pilot (12 Dec 2026, logged-out ChatGPT, 4 pairs, en vs hi_latn, 1 run each)
Core facts matched 4/4. 3/4 Romanized Hindi answers omitted conditions present in the English answer.
4/4 Romanized Hindi questions were answered in Devanagari. Saved in data/pilot/.

## Budget
₹0. Free tiers only. Never suggest or set up paid plans, billing, or credits. If a free quota blocks the plan, shrink the plan or spread it across days.