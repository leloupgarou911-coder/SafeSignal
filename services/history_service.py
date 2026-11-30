"""Application services for consent-based local analysis history."""
from __future__ import annotations

from db.storage import (
    clear_history as _clear_history,
    list_history as _list_history,
    save_analysis as _save_analysis,
)


def save_consented_analysis(report: dict, original_text: str, *, consent: bool = False) -> bool:
    """Persist an analysis only when the caller passes explicit consent."""
    return _save_analysis(report, original_text, consent=consent)


def get_recent_history() -> list[dict]:
    """Return the latest locally saved analyses."""
    return _list_history()


def erase_history() -> None:
    """Delete all locally saved analyses."""
    _clear_history()
