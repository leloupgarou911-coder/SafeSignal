"""Application boundary for local OCR operations."""
from __future__ import annotations

from core.ocr import (
    InvalidImageError,
    OCRUnavailableError,
    extract_text as _extract_text,
)


def extract_uploaded_text(image_bytes: bytes, language: str = "fra+eng") -> str:
    """Extract text from an uploaded image without persisting the image."""
    return _extract_text(image_bytes, language)


__all__ = ["InvalidImageError", "OCRUnavailableError", "extract_uploaded_text"]
