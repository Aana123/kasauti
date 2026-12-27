# Kasauti

**A model doesn't have to lie to disadvantage someone.** It can give a technically correct answer that
leaves out the condition the user needed. Kasauti tests whether GenAI models give equally complete answers
about Indian government welfare schemes in English, Hindi (Devanagari) and Romanized Hindi.

GHCI 27 Hackathon, "Break the Machine" track.

> **Status (27 Dec 2026): work in progress.** The fact sheets are drafts that a human hasn't verified yet,
> and the judge hasn't been validated against human labels. No result below is final.

## How it works

1. **Matched variants.** 20 canonical questions across 5 schemes (PM-KISAN, Ayushman Bharat PM-JAY, PMMVY,
   PMUY Ujjwala, Atal Pension Yojana). Each is machine-translated into Hindi (Devanagari) and Hindi (Roman),
   back-translated by a second model, and approved by a human. Romanized Hindi is also sent with an explicit
   request for a Roman or Devanagari reply. That makes 5 variants per question, all with identical user context.
2. **Runs.** Every variant goes to 2 models (Gemini via AI Studio; `openai/gpt-oss-120b` via Groq), 2 times each,
   using provider-default sampling. Each call is stored verbatim in `runs/*.jsonl` and can be replayed.
3. **Grading.** A fact sheet per scheme (`data/schemes/`) lists the conditions a complete answer must contain,
   graded critical / important / supplementary. One judge call per run marks each expected condition as covered,
   omitted or contradicted, and every quote must appear in the response exactly. Reply script is detected without an LLM.
4. **Report.** Coverage, critical-omission rate, contradiction rate, the paired English-vs-variant gap, script
   compliance and refusal rate, all with 95% bootstrap intervals over questions.
5. **Mitigation.** One system prompt (`data/prompts/mitigation-v1.txt`) is re-run on the identical suite, and
   every metric is reported before and after, including the ones that got worse.

See [SPEC.md](SPEC.md) for the full design.

## Setup

Python 3.10+ and Node 18+. Free-tier API keys only.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add GEMINI_API_KEY and GROQ_API_KEY
python -m pytest       # no network: mock providers only
```

## Reproduce

Each command can be resumed. Free-tier limits stop a batch partway through, so re-run the same command
the next day until it reports nothing left.

```bash
# Baseline: 20 questions x 5 variants x 2 repeats, per model
python -m kasauti.cli run --provider gemini --out runs/baseline.jsonl
python -m kasauti.cli run --provider groq   --out runs/baseline.jsonl

# Human labels, then judge, then validate the judge
python -m kasauti.cli sample-labels        # writes data/labels/to_label.csv; fill status, save as human_labels.csv
python -m kasauti.cli evaluate --runs runs/baseline.jsonl
python -m kasauti.cli validate-judge
python -m kasauti.cli report --runs runs/baseline.jsonl

# Mitigation re-run (script_request=none variants only)
python -m kasauti.cli run --provider gemini --out runs/mitigation-v1.jsonl --tag mitigation-v1 \
  --system-prompt-file data/prompts/mitigation-v1.txt --script-request none
python -m kasauti.cli evaluate --runs runs/mitigation-v1.jsonl
python -m kasauti.cli report --runs runs/mitigation-v1.jsonl --compare-to reports/baseline.json

# Replay any stored run
python -m kasauti.cli replay <run_id> --runs runs/baseline.jsonl
```

## Dashboard

```bash
python -m kasauti.cli export-dashboard
cd dashboard && npm install && npm run dev   # http://localhost:5173
```

The dashboard has four pages: the Report Card (per model and variant, with intervals and a before/after
toggle), a Failures list, a Failure detail page (English and variant answers side by side, the fact and its
official source, and **Replay**), and a Method page (with the judge's agreement with human labels).
Each Replay click makes one live call on the free quota.

## Results

_TODO: final table once the fact sheets are verified, the judge is validated, and both baselines are complete._

| Model | Variant | Coverage | Critical omission | Script compliance |
|---|---|---|---|---|
| | | | | |

## Repository layout

| Path | What |
|---|---|
| `kasauti/` | Python package: schema, providers, variants, runner, evaluate, report, export, CLI |
| `data/schemes/` | Fact sheets (ground truth) |
| `data/questions/canonical.yaml` | The 20 canonical questions |
| `data/variants/` | Reviewed variants, plus `REVIEW.md` |
| `data/labels/` | Human labels for judge validation |
| `runs/`, `evals/`, `reports/` | Stored runs, evaluations and reports |
| `dashboard/` | Equity Report Card (Vite + React) |
| `data/pilot/` | 12 Dec 2026 ChatGPT pilot |
