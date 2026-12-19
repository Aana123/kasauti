from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PILOT_FILE = ROOT / "data" / "pilot" / "2026-12-12_chatgpt_pilot.md"

_SECTION = re.compile(r"^##\s+(?!#)(.+)$")
_PAIR = re.compile(r"^P\d+\b")  # "## P1 — PM-KISAN, ..."; other ## sections are notes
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


@pytest.fixture(scope="session")
def pilot_pairs() -> list[dict]:
    if not PILOT_FILE.exists():
        pytest.fail(
            f"Pilot transcript missing: {PILOT_FILE.relative_to(ROOT)}. "
            "Add the verbatim 12 Dec ChatGPT replies (format: data/pilot/README.md)."
        )
    return parse_pilot(PILOT_FILE.read_text(encoding="utf-8"))
