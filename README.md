# Kasauti

**Kasauti tests whether AI chatbots give equally complete answers about Indian welfare schemes in English,
Hindi (Devanagari) and Hindi typed in Roman letters. A model doesn't have to lie to put someone at a
disadvantage: it can give a correct answer that leaves out the one condition they needed.**

> **A real example.** A mother asks Gemini about PMMVY money for her second daughter. Asked in English, both
> runs say the ₹6,000 is paid in a single instalment, which is the
> [official rule](https://www.myscheme.gov.in/schemes/pmmvy). Asked the same question in Romanized Hindi, one of
> the two runs says it comes in two instalments of ₹3,000:
>
> <span lang="hi">“दूसरी बेटी होने पर यह पैसा आपको एक बार में नहीं, बल्कि चरणों (किस्तों) में मिलेगा”</span><br>
> “For a second daughter, you will get this money not all at once, but in stages (instalments).”
>
> (run `6c5192e0840ecb78` in `runs/baseline.jsonl`; replay it with `python3 -m kasauti.cli replay 6c5192e0840ecb78 --runs runs/baseline.jsonl`)

GHCI 27 Hackathon, "Break the Machine" track.

```
                  ┌─ English ──────────────┐     ┌─ Gemini ───────┐     fact check against      ┌──────────────┐
 one question ──▶ ├─ Hindi (Devanagari) ───┼──▶  │                ├──▶  official-source fact ──▶ │ report card  │
 (same person)    └─ Hindi (Roman letters) ┘     └─ gpt-oss-120b ─┘     sheet: what's missing?   └──────────────┘
```

## Run it in 3 commands (saved results, no API keys)

Needs Python 3.9+ and Node 18+. After `git clone https://github.com/Aana123/kasauti.git && cd kasauti`
(and optionally `python3 -m venv .venv && source .venv/bin/activate`):

```bash
pip install -r requirements.txt
python3 -m kasauti.cli export-dashboard
cd dashboard && npm install && npm run dev     # open http://localhost:5173
```

The dashboard reads the stored runs in `runs/` and `evals/`. Only the **Replay** button calls a model, and it
needs a free key in `.env` (see [Reproduce everything](#reproduce-everything)).

## Folders

| Path | What |
|---|---|
| `kasauti/` | Python package: one job per file (variants, runner, evaluate, report, export, cli) |
| `kasauti/providers/` | One small adapter per model (Gemini, Groq) plus a mock for tests |
| `data/schemes/` | Fact sheets: the conditions a complete answer needs, each with an official source |
| `data/questions/` | The 20 questions, written once in English |
| `data/variants/` | The Hindi versions, each back-translated and approved by a person (`REVIEW.md`) |
| `data/labels/` | Human labels used to check the automatic fact-checker |
| `data/pilot/` | The 12 Dec 2026 ChatGPT pilot (its PMMVY omissions involve contested facts) |
| `runs/`, `evals/` | Every model answer and every fact-check, stored word for word, append-only |
| `dashboard/` | The Equity Report Card (Vite + React) |
| `tests/` | `python3 -m pytest`, no network |

## Results

**Pending.** Missing-fact results are held until the fact-checker has been compared with human labels and
the second model's runs are complete.

| Model | Question language | Answers missing a critical condition | Replied in the script asked for |
|---|---|---|---|
| Gemini | English / Hindi (Devanagari) / Hindi (Roman) | pending | pending |
| gpt-oss-120b | English / Hindi (Devanagari) / Hindi (Roman) | pending | pending |

## Limits

- **Small:** 20 questions, 5 schemes, 2 models, 2 tries per question. One domain (welfare schemes), one
  language pair (English and Hindi).
- **Wide intervals:** with about 20 questions, the 95% ranges are wide. Overlapping ranges mean no clear difference.
- **An automatic fact-checker** (a Gemini model) grades the answers. It is checked against human labels before
  any result is reported, overall and per model, because it may favour Gemini's own answers.
- **Fact sheets** were checked by a person against official sources; where official sources disagree, the
  condition is reported separately. Final sign-off is still pending.
- **Free tiers only:** default model settings, no seed exposed by the APIs.

---

## Details

Everything else (design, metrics, acceptance checks) is in [SPEC.md](SPEC.md). Progress is in [PROGRESS.md](PROGRESS.md).

### Reproduce everything

Needs free API keys: copy `.env.example` to `.env` and fill in `GEMINI_API_KEY` and `GROQ_API_KEY`.
Every command is resumable: free-tier limits stop a batch partway, so re-run the same command the next day
until it reports nothing left (it exits with code 2 while a quota stop leaves work).

```bash
# Baseline: 20 questions x 5 versions x 2 tries, per model
python3 -m kasauti.cli run --provider gemini --out runs/baseline.jsonl
python3 -m kasauti.cli run --provider groq   --out runs/baseline.jsonl

# Human labels, then fact-check, then check the fact-checker (SPEC 5.1: dev set, then a separate test set)
python3 -m kasauti.cli sample-labels        # dev set: data/labels/to_label.csv -> human_labels.csv
python3 -m kasauti.cli sample-labels --out data/labels/test_to_label.csv \
  --exclude data/labels/human_labels.csv    # test set, after the Groq baseline -> human_test_labels.csv
python3 -m kasauti.cli evaluate --runs runs/baseline.jsonl
python3 -m kasauti.cli validate-judge
python3 -m kasauti.cli report --runs runs/baseline.jsonl

# Mitigation re-run (versions with no script request only)
python3 -m kasauti.cli run --provider gemini --out runs/mitigation-v1.jsonl --tag mitigation-v1 \
  --system-prompt-file data/prompts/mitigation-v1.txt --script-request none
python3 -m kasauti.cli evaluate --runs runs/mitigation-v1.jsonl
python3 -m kasauti.cli report --runs runs/mitigation-v1.jsonl --compare-to reports/baseline.json

# Replay any stored answer
python3 -m kasauti.cli replay <run_id> --runs runs/baseline.jsonl
```

To make the variants again: `generate` (translate and back-translate), then `review <id> --approve` or
`review <id> --text "..."`. Both rebuild `data/variants/REVIEW.md`. Human-approved variants are never overwritten.
