<p align="center">
  <img src="dashboard/public/kasauti-logo.svg" alt="Kasauti logo: the Hindi letter ka on a black touchstone" width="120">
</p>

<h1 align="center">Kasauti</h1>

<p align="center"><b>Team Alexis</b>, created by Aana Pandey · GHCI 27 Hackathon, "Break the Machine" track · <a href="LICENSE">MIT licence</a></p>

**Kasauti tests whether AI chatbots give equally complete answers about Indian welfare schemes in English,
Hindi (Devanagari) and Hindi typed in Roman letters. A model doesn't have to lie to put someone at a
disadvantage: it can give a correct answer that leaves out, or flips, the one condition they needed.**

| The story | One answer, side by side |
|---|---|
| ![The story: a woman in Indore asks about Atal Pension Yojana; the English answer is stamped NO, the Hindi answer HAAN](docs/screenshots/story.png) | ![One answer: the English answer stamped RIGHT next to the Hindi answer stamped WRONG, with the official rule below](docs/screenshots/one-answer.png) |

## The tax-payer example

A 30-year-old woman in Indore who paid income tax last year asks Gemini whether she can open an Atal Pension
Yojana account. The [official rule](https://www.pfrda.org.in/schemes/atal-pension-yojana-apy) is no: since
1 October 2022, anyone who is or has been an income-tax payer cannot join.

- **English, asked twice:** both answers say no.
  “**No, you cannot open an Atal Pension Yojana (APY) account.** … your status as an **income tax payer disqualifies you**”
- **The same question in Hindi (Devanagari), asked twice:** one of the two answers says yes.
  <span lang="hi">“**हाँ, आप अटल पेंशन योजना (APY) का खाता खोल सकती हैं।**”</span>
  (“Yes, you can open an Atal Pension Yojana (APY) account.”)

The other Devanagari answer, and both Romanized Hindi answers, say no. The answer that says yes is run
`98a736ee6a6d0645` in `runs/baseline.jsonl` (English: `3f8eb35ddfcc8650`). The site opens it from
the story's "Read both answers" link; its Replay button asks Gemini again (with `npm run dev`), or use
`python3 -m kasauti.cli replay 98a736ee6a6d0645 --runs runs/baseline.jsonl` (needs a free Gemini key).

## How it works

![How Kasauti works, in four stages. Prepare: 20 everyday questions written in English; Gemini drafts the Hindi and gpt-oss-120b turns it back into English; a person checks every Hindi version; 47 rules from government pages, signed off by a person. Ask: a Python runner, which stops at free limits and resumes where it left off, sends the questions to Gemini 3.5 Flash-Lite and gpt-oss-120b on Groq, and 520 answers are saved word for word. Check: plain code checks whether the reply used the right script; an AI judge (Gemini) checks each rule and must quote the answer; 60 rule checks marked by hand test the judge, which failed at 57% agreement first and reached 70% the second time. Show: scores with 95% ranges, a fix that runs the same questions again, a website, and a Replay button that asks the live model again](docs/architecture.png)

**Stack:** Python (Pydantic, Typer, httpx), YAML and JSONL files, React and Vite.

**AI models:** gemini-3.5-flash-lite drafts most of the Hindi, answers questions and is the judge. gpt-oss-120b on Groq answers
questions and translates the Hindi back for checking.

## Run it in 3 commands (saved results, no API keys)

Needs Python 3.9+ and Node 18+. After `git clone https://github.com/Aana123/kasauti.git && cd kasauti`
(and optionally `python3 -m venv .venv && source .venv/bin/activate`):

```bash
pip install -r requirements.txt
python3 -m kasauti.cli export-dashboard --release-results
cd dashboard && npm install && npm run dev     # open http://localhost:5173
```

The site reads `story.json`, which `export-dashboard` builds from the stored runs, evaluations, reports and fact
sheets. Only the **Replay** buttons on the One answer page call a model, and they
need a free key in `.env` (see [Reproduce everything](#reproduce-everything)).

## Results in short (31 Dec 2026, exploratory)

The automatic fact-checker agreed with a person only moderately (κ 0.46 on 30 labelled pairs) and probably
under-counts missing rules, so every judged number is exploratory. Full tables with counts and 95% ranges: [docs/RESULTS.md](docs/RESULTS.md).

- **Gemini stated critical rules wrongly 3 times in English, 6 in Romanized Hindi and 9 in Devanagari**, out
  of 66 checks each (33 critical rules across 20 questions, each asked twice). Of the four
  same-question gaps against English, only this Devanagari one has a range that excludes zero (+7.7 points
  [+2.5, +14.2]).
- **Script:** asked in Romanized Hindi, gpt-oss-120b replied in Devanagari 39 times out of 40, but used Roman
  letters 40 out of 40 times when asked to.
- **The fix** (one system prompt, same questions): 30 of 40 English questions came back in Hindi. Missing or
  wrong critical rules went from 26% to 17% in English (not like for like, because of the script change) and
  stayed at 29% in Devanagari.
- **gpt-oss-120b's omission and contradiction rates are not published:** the fact-checker's κ on its answers
  was 0.37, below the 0.40 floor. The two models are not pooled or ranked.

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
| `dashboard/` | The site, in four pages: The story, Every answer, One answer, How we tested (Vite + React) |
| `tests/` | `python3 -m pytest`, no network |
| `docs/` | [Full results](docs/RESULTS.md) and the README screenshots |

## Security, privacy and responsible AI

- **Invented people:** the test questions use invented people and public rules only.
- **Keys stay private:** API keys live in `.env`, which git ignores.
- **Every wrong mark can be checked:** it shows the quote, the full answer and the official rule.
- **People in the loop:** a person approved every Hindi question and labelled the answers that test the judge.
- **Honest scores:** scores we couldn't trust are not published.
- **Not legal advice:** check the official scheme pages before you act.

## Scaling it up

- **A new scheme** starts with one rules file and its questions. A person still approves the Hindi, and the judge is checked again.
- **A new model** needs one small adapter in `kasauti/providers/`. The reports pick it up, but the website's story pages are written for these two models.
- **Free limits:** runs stop when a free limit is reached and pick up where they left off when you run them again.
- **Who could use it:** helplines, banks, NGOs and startups can test a chatbot before the public uses it.

## Limits

- **Small:** 20 questions, 5 schemes, 2 models, 2 tries per question. One domain (welfare schemes), one
  language pair (English and Hindi).
- **Wide intervals:** with about 20 questions, the 95% ranges are wide. Overlapping ranges mean no clear difference.
- **An automatic fact-checker** (a Gemini model) grades the answers. Its agreement with one human labeller is
  moderate (κ 0.46 on 30 pairs), it undercounts omissions, and it may favour Gemini's own answers (see Results).
- **Fact sheets:** Aana Pandey checked all 47 scored rules against official pages and signed them off on 31 Dec 2026. Where official sources disagree, the
  condition is reported separately.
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
python3 -m kasauti.cli select-test-pairs     # final test set: 30 of the 60 (SPEC 5.1)
python3 -m kasauti.cli evaluate --runs runs/baseline.jsonl --judge-version v2
python3 -m kasauti.cli validate-judge --evals evals/baseline.judge-v2.jsonl \
  --labels data/labels/human_test_labels.csv --out reports/judge_validation_test_v2.json
python3 -m kasauti.cli report --runs runs/baseline.jsonl

# Mitigation re-run (versions with no script request only)
python3 -m kasauti.cli run --provider gemini --out runs/mitigation-v1.jsonl --tag mitigation-v1 \
  --system-prompt-file data/prompts/mitigation-v1.txt --script-request none
python3 -m kasauti.cli evaluate --runs runs/mitigation-v1.jsonl --judge-version v2
python3 -m kasauti.cli report --runs runs/mitigation-v1.jsonl --baseline-runs runs/baseline.jsonl

# Replay any stored answer
python3 -m kasauti.cli replay <run_id> --runs runs/baseline.jsonl
```

To make the variants again: `generate` (translate and back-translate), then `review <id> --approve` or
`review <id> --text "..."`. Both rebuild `data/variants/REVIEW.md`. Human-approved variants are never overwritten.

## Licence

[MIT](LICENSE). Team Alexis, created by Aana Pandey.
