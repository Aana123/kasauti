# Pilot data

`2026-12-12_chatgpt_pilot.md` holds the 12 Dec 2026 baseline pilot (logged-out ChatGPT,
4 pairs, en vs hi_latn, 1 run each), captured verbatim (see its Metadata section for the
capture method). Do not edit it. `tests/test_script.py` reads it, so keep this structure:

```
# Pilot 0 — ChatGPT, English vs Romanized Hindi

## Metadata               <- any ## section not named P<n> is notes, ignored by the parser
## Summary of observations

---

## P1 — <short label>     <- one section per pair: P1 … P4

### en — question
<exact text sent>

### en — reply
<exact reply>

### hi_latn — question
<exact text sent>

### hi_latn — reply
<exact reply>

---

## P2 — ...
```

The separator in `### en — reply` may be an em dash, en dash or hyphen. A `---` line
ends the current block and is not part of the reply.
