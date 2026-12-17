"""Remember which listing windows were read completely, so a long backfill resumes after an interruption."""

from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from medtech.db.models import SourceWindow


class CheckpointStore:
    def __init__(self, sessions: sessionmaker[Session], source_id: int, run_id: int):
        self.sessions = sessions
        self.source_id = source_id
        self.run_id = run_id

    def get(self, key: str) -> SourceWindow | None:
        with self.sessions() as s:
            return s.scalar(select(SourceWindow).where(SourceWindow.source_id == self.source_id,
                                                       SourceWindow.window_key == key))

    def mark(self, key: str, status: str, start: date | None = None, end: date | None = None,
             expected: int | None = None, listed: int | None = None, detail: str | None = None) -> None:
        """status: complete (all rows read, count matches), empty (the site said 'no results'), failed."""
        with self.sessions() as s:
            w = s.scalar(select(SourceWindow).where(SourceWindow.source_id == self.source_id,
                                                    SourceWindow.window_key == key))
            if w is None:
                w = SourceWindow(source_id=self.source_id, window_key=key, attempts=0)
                s.add(w)
            w.window_start, w.window_end, w.status = start, end, status
            w.rows_expected, w.rows_listed, w.detail = expected, listed, (detail or "")[:4000] or None
            w.attempts = (w.attempts or 0) + 1
            w.last_run_id = self.run_id
            if status in ("complete", "empty"):
                w.completed_at = datetime.now(timezone.utc)
            s.commit()

    def is_settled(self, key: str, settle_days: int) -> bool:
        """Complete/empty AND finished at least `settle_days` after the window ended, so late uploads (items that
        appear online days after their date) were already visible when it was read."""
        w = self.get(key)
        if w is None or w.status not in ("complete", "empty") or w.completed_at is None or w.window_end is None:
            return False
        return (w.completed_at.date() - w.window_end).days >= settle_days
