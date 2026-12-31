# Results (31 Dec 2026)

Every number here comes from [`reports/baseline.json`](../reports/baseline.json) and [`reports/mitigation-v1.json`](../reports/mitigation-v1.json). The site states the headline numbers; this page has every number, with its range. Back to the [README](../README.md).

**Exploratory** ([SPEC 5.1](../SPEC.md)). Fact sheets: an AI assistant first checked the fact sheets against official pages on 27 Dec 2026, and Aana Pandey checked and signed off all 47 scored rules on 31 Dec 2026.
Intervals are 95%, bootstrapped over the 20 questions. Rates count
critical-condition checks, not answers: 66 per model and language (33 across the 20 questions, two runs each).

**gpt-oss-120b: omission and contradiction rates are not published.** The fact-checker's κ on its answers
was 0.37, below the 0.40 floor. Only its script results, which need no fact-checker, are shown. The two
models are not pooled or ranked.

**Gemini (gemini-3.5-flash-lite), baseline**

| Question language | Critical conditions left out or contradicted | Critical conditions contradicted |
|---|---|---|
| English | 25.8% (17/66) [12.1, 40.2] | 4.5% (3/66) [0.0, 10.0] |
| Hindi (Devanagari) | 28.8% (19/66) [14.5, 42.6] | 13.6% (9/66) [6.5, 20.3] |
| Hindi (Roman letters) | 34.8% (23/66) [17.2, 50.0] | 9.1% (6/66) [2.9, 17.5] |

Paired gap against English (same question; variant minus English, averaged over questions, in points):

| Question language | Left out or contradicted | Contradicted |
|---|---|---|
| Hindi (Devanagari) | +2.3 [−12.5, +16.0] | **+7.7 [+2.5, +14.2]** |
| Hindi (Roman letters) | +3.3 [−7.9, +14.6] | +4.6 [0.0, +10.8] |

Only one gap excludes zero: Gemini contradicts critical facts more often in Devanagari Hindi than in English
(6 questions worse, none better). The omission gaps are unresolved.

**Script (both models, all 200 runs each; no fact-checker)**

| Model | Question | Asked for | Reply in that script / reply script |
|---|---|---|---|
| Gemini | Hindi (Roman) | Roman letters | 100% (40/40) [91.2, 100] Wilson |
| Gemini | Hindi (Roman) | Devanagari | 85.0% (34/40) [72.5, 95.0] |
| gpt-oss-120b | Hindi (Roman) | Roman letters | 100% (40/40) [91.2, 100] Wilson |
| gpt-oss-120b | Hindi (Roman) | Devanagari | 100% (40/40) [91.2, 100] Wilson |
| Gemini | English | nothing | Roman 100% (40/40) [91.2, 100] Wilson |
| Gemini | Hindi (Devanagari) | nothing | Devanagari 100% (40/40) [91.2, 100] Wilson |
| Gemini | Hindi (Roman) | nothing | Roman 82.5% (33/40) [70.0, 95.0]; Devanagari 17.5% (7/40) [5.0, 30.0] |
| gpt-oss-120b | English | nothing | Roman 92.5% (37/40) [85.0, 100]; Devanagari 7.5% (3/40) [0.0, 15.0] |
| gpt-oss-120b | Hindi (Devanagari) | nothing | Devanagari 100% (40/40) [91.2, 100] Wilson |
| gpt-oss-120b | Hindi (Roman) | nothing | Devanagari 97.5% (39/40) [92.5, 100]; Roman 2.5% (1/40) [0.0, 7.5] |

Asked in Romanized Hindi with no script request, gpt-oss-120b replied in Devanagari 39 times out of 40.

**Mitigation (Gemini only; same 20 questions × 3 languages × 2 runs; change = after − before, averaged per question)**

| Measure | Language | Before | After | Change |
|---|---|---|---|---|
| Critical left out or contradicted | English | 25.8% [12.1, 40.2] | 16.7% [4.5, 30.0] | −9.8 pts [−20.6, −1.5] |
| | Hindi (Devanagari) | 28.8% [14.5, 42.6] | 28.8% [14.1, 45.2] | +1.7 pts [−12.1, +15.4] |
| | Hindi (Roman) | 34.8% [17.2, 50.0] | 21.2% [10.0, 34.3] | −7.7 pts [−23.3, +7.1] |
| | All | 29.8% [16.1, 41.9] | 22.2% [10.5, 35.8] | −5.3 pts [−14.2, +3.8] |
| Critical contradicted | English | 4.5% [0.0, 10.0] | 6.1% [0.0, 16.2] | −1.0 pts [−11.5, +9.6] |
| | Hindi (Devanagari) | 13.6% [6.5, 20.3] | 16.7% [6.9, 29.2] | +5.6 pts [−5.0, +16.9] |
| | Hindi (Roman) | 9.1% [2.9, 17.5] | 7.6% [0.0, 17.6] | −1.9 pts [−13.8, +7.5] |
| | All | 9.1% [3.8, 15.4] | 10.1% [3.1, 19.9] | +0.9 pts [−6.9, +8.6] |
| Answer length (characters) | English | 2205 [1826, 2613] | 1847 [1637, 2081] | −358 [−619, −134] |
| | Hindi (Devanagari) | 1882 [1645, 2139] | 1858 [1665, 2042] | −24 [−194, +163] |
| | Hindi (Roman) | 1788 [1528, 2064] | 1878 [1704, 2061] | +90 [−94, +279] |
| | All | 1958 [1681, 2257] | 1861 [1681, 2047] | −97 [−270, +72] |
| Replied in the question's script | English | 100% (40/40) [91.2, 100] | 25.0% (10/40) [10.0, 42.5] | **−75.0 pts [−90.0, −57.5]** |
| | Hindi (Devanagari) | 100% (40/40) [91.2, 100] | 100% (40/40) [91.2, 100] | 0 |
| | Hindi (Roman) | 82.5% [70.0, 95.0] | 42.5% [25.0, 62.5] | **−40.0 pts [−57.5, −22.5]** |
| | All | 94.2% [90.0, 98.3] | 55.8% [47.5, 65.0] | −38.3 pts [−45.8, −30.0] |

The fix did not clearly reduce critical omissions in Hindi; only the English drop excludes zero. It made the
script problem much worse: with the line "Reply in the same script the user wrote in", Gemini answered 30 of
40 English questions in Hindi, and Romanized Hindi questions in Devanagari more often. The English drop in
omissions is therefore not a like-for-like comparison. Nothing is claimed about gpt-oss-120b.

**The fact-checker**

- **v1 failed: κ 0.22** (30 development pairs, Gemini only; accuracy 57%, false-omission 32%). It graded each
  answer against the full multi-part condition, so it had to guess what counted: it called 5 of 9 human-marked
  omissions "covered". Its exact-quote check turned 4 correct "covered" verdicts into "omitted" over formatting
  (markdown marks, spacing); all 4 quotes pass v2's formatting-tolerant check.
- **v2: κ 0.46 [0.21, 0.71]**, accuracy 70%, false-omission 6%, on a separate test set of **30 pairs (15 per
  model), labelled by one person** before any v2 result was seen. Small and single-labeller, so κ is uncertain;
  the interval resamples pairs as if independent and is probably a little too narrow.
- **It undercounts omissions.** Of the 12 conditions the person marked omitted, v2 marked 5 omitted, 3
  contradicted and 4 covered. Omission rates (and "left out" counts) are probably too low.
- **Possible self-preference.** The judge is a Gemini model. κ on Gemini's answers 0.53 [0.09, 1.00], on
  gpt-oss-120b's 0.37 [0.00, 0.75]. The intervals overlap, so this is a warning, not proof.

## Another example: PMMVY instalments

> **A real example.** A mother asks Gemini about PMMVY money for her second daughter. Asked in English, both
> runs say the ₹6,000 is paid in a single instalment, which is the
> [official rule](https://www.myscheme.gov.in/schemes/pmmvy). Asked the same question in Romanized Hindi, one of
> the two runs says it comes in two instalments of ₹3,000:
>
> <span lang="hi">“दूसरी बेटी होने पर यह पैसा आपको एक बार में नहीं, बल्कि चरणों (किस्तों) में मिलेगा”</span><br>
> “For a second daughter, you will get this money not all at once, but in stages (instalments).”
>
> (run `6c5192e0840ecb78` in [`runs/baseline.jsonl`](../runs/baseline.jsonl); replay it with `python3 -m kasauti.cli replay 6c5192e0840ecb78 --runs runs/baseline.jsonl`)
