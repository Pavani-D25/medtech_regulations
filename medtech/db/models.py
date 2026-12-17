"""Database schema. Country-neutral: no country, ministry, URL or number format appears here.

Identity of an official document is (country, number_series, number, year): the same number is reused across
years (e.g. one series restarts every year), so the number alone is never unique. Documents without an official
number are allowed (number columns NULL). Rows are never deleted; files are content-addressed by SHA-256.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


def _now():
    return mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Country(Base):
    __tablename__ = "country"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(8), unique=True)  # ISO 3166-1 alpha-2 (or a test code)
    name: Mapped[str] = mapped_column(String(200))
    config_file: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = _now()


class Source(Base):
    __tablename__ = "source"
    __table_args__ = (UniqueConstraint("country_id", "key"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    country_id: Mapped[int] = mapped_column(ForeignKey("country.id"))
    key: Mapped[str] = mapped_column(String(100))
    name: Mapped[str] = mapped_column(String(300))
    base_url: Mapped[str | None] = mapped_column(Text)
    scraper: Mapped[str | None] = mapped_column(Text)  # "module:Class"; NULL = no scraper yet
    enabled: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    created_at: Mapped[datetime] = _now()
    country: Mapped[Country] = relationship()


class ScrapeRun(Base):
    __tablename__ = "scrape_run"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("source.id"), index=True)
    started_at: Mapped[datetime] = _now()
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20), server_default="running")  # running|success|partial|failed|blocked|interrupted
    items_found: Mapped[int] = mapped_column(Integer, server_default="0")
    items_new: Mapped[int] = mapped_column(Integer, server_default="0")
    items_changed: Mapped[int] = mapped_column(Integer, server_default="0")
    items_unchanged: Mapped[int] = mapped_column(Integer, server_default="0")
    items_failed: Mapped[int] = mapped_column(Integer, server_default="0")
    files_new: Mapped[int] = mapped_column(Integer, server_default="0")
    documents_new: Mapped[int] = mapped_column(Integer, server_default="0")
    items_retried: Mapped[int] = mapped_column(Integer, server_default="0")  # earlier failures retried this run
    error: Mapped[str | None] = mapped_column(Text)


class Document(Base):
    __tablename__ = "document"
    __table_args__ = (
        # official identity; partial so that documents without a number are allowed
        Index("uq_document_official_number", "country_id", "number_series", "number", "year", unique=True,
              postgresql_where=text("number IS NOT NULL AND year IS NOT NULL")),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    country_id: Mapped[int] = mapped_column(ForeignKey("country.id"), index=True)
    doc_type: Mapped[str | None] = mapped_column(String(50))
    number_series: Mapped[str | None] = mapped_column(String(30))  # series key from the country config
    number: Mapped[str | None] = mapped_column(String(50))  # normalised number within the series
    number_display: Mapped[str | None] = mapped_column(String(80))  # canonical printed form
    number_raw: Mapped[str | None] = mapped_column(Text)  # exactly as found
    year: Mapped[int | None] = mapped_column(Integer)
    title: Mapped[str | None] = mapped_column(Text)  # normalised / extracted title
    title_raw: Mapped[str | None] = mapped_column(Text)  # listing title as seen
    issuing_body: Mapped[str | None] = mapped_column(Text)
    is_draft: Mapped[bool | None] = mapped_column(Boolean)
    notification_date: Mapped[date | None] = mapped_column(Date)
    issue_date: Mapped[date | None] = mapped_column(Date)
    publish_date: Mapped[date | None] = mapped_column(Date)
    effective_date: Mapped[date | None] = mapped_column(Date)
    comment_deadline: Mapped[date | None] = mapped_column(Date)
    review_status: Mapped[str] = mapped_column(String(20), server_default="auto")  # auto|needs_review|reviewed
    review_notes: Mapped[str | None] = mapped_column(Text)
    # is it about the collector's subject (medical devices)? keywords come from the country config
    relevance: Mapped[str | None] = mapped_column(String(20), index=True)  # in_scope|needs_review|out_of_scope
    relevance_evidence: Mapped[str | None] = mapped_column(Text)  # sentence that decided it
    relevance_keywords: Mapped[list | None] = mapped_column(JSONB)  # keywords found
    extra: Mapped[dict] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))  # country-only fields
    created_at: Mapped[datetime] = _now()
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(),
                                                 onupdate=func.now())


class File(Base):
    __tablename__ = "file"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sha256: Mapped[str] = mapped_column(String(64), unique=True)
    path: Mapped[str] = mapped_column(Text)  # relative to DATA_DIR
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    mime_type: Mapped[str] = mapped_column(String(100))
    page_count: Mapped[int | None] = mapped_column(Integer)
    text_status: Mapped[str] = mapped_column(String(20))  # text|partial|needs_ocr|not_extracted|failed
    original_name: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str | None] = mapped_column(Text)  # where it was first downloaded from
    created_at: Mapped[datetime] = _now()


class DocumentFile(Base):
    """Many-to-many: a document can have several files (versions, languages); a file can back several documents."""

    __tablename__ = "document_file"
    document_id: Mapped[int] = mapped_column(ForeignKey("document.id"), primary_key=True)
    file_id: Mapped[int] = mapped_column(ForeignKey("file.id"), primary_key=True, index=True)
    source_item_id: Mapped[int | None] = mapped_column(ForeignKey("source_item.id"))
    added_at: Mapped[datetime] = _now()


class FilePage(Base):
    __tablename__ = "file_page"
    file_id: Mapped[int] = mapped_column(ForeignKey("file.id"), primary_key=True)
    page_no: Mapped[int] = mapped_column(Integer, primary_key=True)  # 1-based
    text: Mapped[str] = mapped_column(Text)
    char_count: Mapped[int] = mapped_column(Integer)
    has_text: Mapped[bool] = mapped_column(Boolean)
    needs_ocr: Mapped[bool] = mapped_column(Boolean)


class SourceItem(Base):
    """One listing row exactly as seen on the source, tracked across runs."""

    __tablename__ = "source_item"
    __table_args__ = (UniqueConstraint("source_id", "source_key"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("source.id"), index=True)
    source_key: Mapped[str] = mapped_column(Text)
    raw_title: Mapped[str | None] = mapped_column(Text)
    title_clean: Mapped[str | None] = mapped_column(Text)  # raw_title with encoding damage repaired (raw kept)
    raw_dates: Mapped[dict] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    url: Mapped[str | None] = mapped_column(Text)
    raw: Mapped[dict] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    listing_hash: Mapped[str] = mapped_column(String(64))
    first_seen: Mapped[datetime] = _now()
    last_seen: Mapped[datetime] = _now()
    last_changed: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    document_id: Mapped[int | None] = mapped_column(ForeignKey("document.id"), index=True)
    last_file_id: Mapped[int | None] = mapped_column(ForeignKey("file.id"))
    download_status: Mapped[str] = mapped_column(String(20), server_default="pending")  # pending|ok|failed
    download_error: Mapped[str | None] = mapped_column(Text)
    download_attempts: Mapped[int] = mapped_column(Integer, server_default="0")
    last_run_id: Mapped[int | None] = mapped_column(ForeignKey("scrape_run.id"))


class SourceWindow(Base):
    """A slice of a source's listing (e.g. one search over one month) and whether it was read completely, so an
    interrupted backfill resumes where it stopped. An error is never recorded as an empty window."""

    __tablename__ = "source_window"
    __table_args__ = (UniqueConstraint("source_id", "window_key"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("source.id"), index=True)
    window_key: Mapped[str] = mapped_column(Text)
    window_start: Mapped[date | None] = mapped_column(Date)
    window_end: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20))  # complete | empty | failed
    rows_expected: Mapped[int | None] = mapped_column(Integer)  # what the source says it has
    rows_listed: Mapped[int | None] = mapped_column(Integer)  # what we read
    detail: Mapped[str | None] = mapped_column(Text)
    attempts: Mapped[int] = mapped_column(Integer, server_default="0")
    last_run_id: Mapped[int | None] = mapped_column(ForeignKey("scrape_run.id"))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(),
                                                 onupdate=func.now())


class DocumentRelation(Base):
    """A link found in a document's text, e.g. 'final of draft'. One side may stay unresolved (NULL) until the
    referenced document is collected; ref_* describe that side so it can be resolved later."""

    __tablename__ = "document_relation"
    __table_args__ = (
        UniqueConstraint("evidence_document_id", "relation_type", "ref_series", "ref_number", "ref_year",
                         name="uq_relation_evidence_ref", postgresql_nulls_not_distinct=True),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    from_document_id: Mapped[int | None] = mapped_column(ForeignKey("document.id"), index=True)
    to_document_id: Mapped[int | None] = mapped_column(ForeignKey("document.id"), index=True)
    relation_type: Mapped[str] = mapped_column(String(50))
    evidence_document_id: Mapped[int] = mapped_column(ForeignKey("document.id"))  # whose text holds the evidence
    evidence_file_id: Mapped[int | None] = mapped_column(ForeignKey("file.id"))
    ref_side: Mapped[str] = mapped_column(String(4))  # 'from' or 'to': which side the cited number is
    ref_series: Mapped[str | None] = mapped_column(String(30))
    ref_number: Mapped[str | None] = mapped_column(String(50))
    ref_year: Mapped[int | None] = mapped_column(Integer)
    ref_raw: Mapped[str | None] = mapped_column(Text)
    ref_date: Mapped[date | None] = mapped_column(Date)  # date given with the citation ("dated the 10th April, 2026")
    evidence_text: Mapped[str] = mapped_column(Text)
    origin: Mapped[str] = mapped_column(String(10), server_default="text")  # text (found in a file) | manual
    note: Mapped[str | None] = mapped_column(Text)  # e.g. who confirmed a manual link and why
    created_at: Mapped[datetime] = _now()
