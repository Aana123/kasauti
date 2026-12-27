from __future__ import annotations

from typing import Optional

from kasauti.providers.base import Provider
from kasauti.providers.mock import MockProvider


def get_provider(name: str, model: Optional[str] = None, params: Optional[dict] = None) -> Provider:
    if name == "mock":
        p = MockProvider(model) if model else MockProvider()
        p.params = dict(params or {})
        return p
    if name in ("gemini", "groq"):
        from dotenv import load_dotenv

        load_dotenv()
        if name == "gemini":
            from kasauti.providers.gemini import GeminiProvider
            return GeminiProvider(model, params)
        from kasauti.providers.groq import GroqProvider
        return GroqProvider(model, params)
    raise ValueError(f"unknown provider: {name!r}")


def label(p: Provider) -> str:
    """"provider/model", as stored in Variant.translator and Evaluation.judge."""
    return f"{p.name}/{p.model}"


__all__ = ["Provider", "MockProvider", "get_provider", "label"]
