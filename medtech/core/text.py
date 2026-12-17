"""Page text extraction (no OCR in this phase: pages without a text layer are only flagged needs_ocr)."""

from __future__ import annotations

import re
from dataclasses import dataclass

import pymupdf

MIN_CHARS_FOR_TEXT = 50  # a page with fewer visible characters is treated as image-only


@dataclass
class PageText:
    page_no: int  # 1-based
    text: str
    char_count: int
    has_text: bool

    @property
    def needs_ocr(self) -> bool:
        return not self.has_text


@dataclass
class Extracted:
    pages: list[PageText]
    text_status: str  # text | partial | needs_ocr | not_extracted | failed
    error: str | None = None

    @property
    def page_count(self) -> int | None:
        return len(self.pages) if self.pages else None

    @property
    def full_text(self) -> str:
        return "\n".join(p.text for p in self.pages)


def extract_pdf(data: bytes) -> Extracted:
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception as e:  # noqa: BLE001  a broken PDF is recorded, not fatal
        return Extracted([], "failed", f"{type(e).__name__}: {e}")
    pages = []
    for i, page in enumerate(doc):
        t = page.get_text().replace("\x00", "")  # PostgreSQL text cannot hold NUL
        n = len(re.sub(r"\s", "", t))
        pages.append(PageText(i + 1, t, n, n >= MIN_CHARS_FOR_TEXT))
    doc.close()
    with_text = sum(p.has_text for p in pages)
    status = "text" if pages and with_text == len(pages) else "partial" if with_text else "needs_ocr"
    return Extracted(pages, status)


def flatten(text: str) -> str:
    """Collapse all whitespace (incl. line breaks) to single spaces, for sentence-level patterns."""
    return re.sub(r"\s+", " ", text).strip()


_MOJIBAKE = re.compile(r"[\u00c2-\u00f4][\u0080-\u00bf]{1,3}")
_INVISIBLE = re.compile(r"[\u200b-\u200f\u2060\ufeff\u00ad]")


def clean_title(raw: str | None) -> str | None:
    """A copy of a listing title with encoding damage repaired: UTF-8 text that was decoded as Latin-1 somewhere
    ("â\x80\x8b" -> zero-width space), invisible characters removed, spaces collapsed. The raw title is always kept
    separately; this only feeds display and matching."""
    if raw is None:
        return None

    def fix(m: re.Match) -> str:
        try:
            return m.group(0).encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return m.group(0)

    s = _MOJIBAKE.sub(fix, raw)
    s = _INVISIBLE.sub("", s)
    return re.sub(r"\s+", " ", s).strip() or None
