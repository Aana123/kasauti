"""Read the hand-captured pilot transcript in data/pilot/.

The pilot's Romanized Hindi questions were typed by a person, so generation
uses them verbatim instead of machine-translating those four questions.
"""

from __future__ import annotations

import re
from pathlib import Path

PILOT_FILE = Path(__file__).resolve().parent.parent / "data" / "pilot" / "2026-12-12_chatgpt_pilot.md"

_SECTION = re.compile(r"^##\s+(?!#)(.+)$")
_PAIR = re.compile(r"^(P\d+)\b")  # "## P1 — PM-KISAN, ..."; other ## sections are notes
_BLOCK = re.compile(r"^###\s+(en|hi_latn|hi_deva)\s*[—–-]\s*(question|reply)\s*$", re.I)
_RULE = re.compile(r"^\s*---+\s*$")


def parse_pilot(text: str) -> list[dict]:
    """Parse the pilot transcript (format in data/pilot/README.md).

    Returns one dict per pair: {"label": ..., ("en", "reply"): "...", ...}.
    """
    pairs: list[dict] = []
    key = None
    in_pair = False
    for line in text.splitlines():
        if m := _SECTION.match(line):
            title = m.group(1).strip()
            in_pair = bool(_PAIR.match(title))
            if in_pair:
                pairs.append({"label": title})
            key = None
        elif _RULE.match(line):
            key = None
        elif m := _BLOCK.match(line):
            if not in_pair:
                raise ValueError(f"'{line}' appears outside a '## P<n>' pair section")
            key = (m.group(1).lower(), m.group(2).lower())
            pairs[-1][key] = ""
        elif key is not None:
            pairs[-1][key] += line + "\n"
    for p in pairs:
        for k in list(p):
            if isinstance(k, tuple):
                p[k] = p[k].strip()
    return pairs


def pilot_questions(path: Path = PILOT_FILE, kind: str = "hi_latn") -> dict[str, str]:
    """{"P1": <exact question text>, ...} for one variant kind."""
    pairs = parse_pilot(Path(path).read_text(encoding="utf-8"))
    return {_PAIR.match(p["label"]).group(1): p[(kind, "question")] for p in pairs if (kind, "question") in p}
