"""Application service coordinating message analysis for user interfaces.

This module is the boundary between UI code, the detection engine and local
persistence. It deliberately contains no Streamlit dependency so it can also
be reused by a future API or another interface.
"""
from __future__ import annotations

from core.config import MAX_MESSAGE_LENGTH
from core.detector import analyze_message
from core.language import detect_language
from db.storage import get_custom_rules


def analyze_for_interface(message: str, language: str = "fr", *, use_custom_rules: bool = True) -> dict:
    """Validate and analyze a message, returning the shared report structure.

    Storage errors are intentionally allowed to propagate so each interface
    can present an appropriate error without coupling this service to UI code.
    """
    if not isinstance(message, str):
        raise TypeError("message must be a string")
    if not message.strip():
        raise ValueError("message must not be empty")
    if len(message) > MAX_MESSAGE_LENGTH:
        raise ValueError(f"message exceeds {MAX_MESSAGE_LENGTH} characters")

    custom_rules = get_custom_rules() if use_custom_rules else []
    report = analyze_message(message, language, custom_rules=custom_rules)
    report["detected_language"] = detect_language(message)
    return report
