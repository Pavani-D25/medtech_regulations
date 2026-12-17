"""Small helpers shared by the tests."""

from __future__ import annotations

import pymupdf


def make_pdf(*pages: str) -> bytes:
    """A real PDF with one page per string (text layer, so no OCR needed)."""
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        page.insert_textbox(pymupdf.Rect(50, 50, 550, 800), text, fontsize=10)
    data = doc.tobytes()
    doc.close()
    return data
