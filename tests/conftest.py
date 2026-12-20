from __future__ import annotations

from pathlib import Path

import pytest

from kasauti.pilot import PILOT_FILE, parse_pilot  # noqa: F401  (re-exported for tests)

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def pilot_pairs() -> list[dict]:
    if not PILOT_FILE.exists():
        pytest.fail(
            f"Pilot transcript missing: {PILOT_FILE.relative_to(ROOT)}. "
            "Add the verbatim 12 Dec ChatGPT replies (format: data/pilot/README.md)."
        )
    return parse_pilot(PILOT_FILE.read_text(encoding="utf-8"))
