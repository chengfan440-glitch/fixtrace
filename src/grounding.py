"""Grounding check: verify each extracted quote really appears in the note.

A quote only counts as verified when it is an exact substring of the
original text (whitespace-normalised fallback included). Unverified facts
are marked "needs verification" and must not enter the final message.
"""

import re

from .schemas import ExtractedFact, ExtractionResult


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def quote_is_grounded(quote: str, note: str) -> bool:
    """True when ``quote`` appears verbatim in ``note``."""
    if not quote or not quote.strip():
        return False
    if quote in note:
        return True
    return _normalise(quote) in _normalise(note)


def verify(result: ExtractionResult, note: str) -> list[dict]:
    """Return one row per fact: label, detail, quote, verified flag."""
    rows = []
    for fact in result.facts:
        rows.append(
            {
                "label": fact.label,
                "detail": fact.detail,
                "quote": fact.quote,
                "verified": quote_is_grounded(fact.quote, note),
            }
        )
    return rows


def verified_facts(result: ExtractionResult, note: str) -> list[ExtractedFact]:
    """Facts whose quotes were found in the original note."""
    return [f for f in result.facts if quote_is_grounded(f.quote, note)]
