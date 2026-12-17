"""Read-only inspection helpers for the live runs (used for step reports)."""

import sys

from sqlalchemy import text

from medtech.db.session import make_engine

sys.stdout.reconfigure(encoding="utf-8")
QUERIES = {
    "windows": "SELECT window_key, status, rows_expected, rows_listed, attempts, left(coalesce(detail,''),120) "
               "FROM source_window ORDER BY window_key",
    "docs": "SELECT d.id, d.number_display, d.notification_date, d.issue_date, d.publish_date, d.is_draft, d.relevance, "
            "d.review_status, left(coalesce(d.title, ''), 70), left(coalesce(d.review_notes,''),150) "
            "FROM document d ORDER BY d.notification_date NULLS FIRST, d.id",
    "failed": "SELECT source_key, download_status, left(coalesce(download_error,''),200), raw->>'gazette_id' "
              "FROM source_item WHERE download_status <> 'ok'",
    "counts": "SELECT 'source_item', count(*) FROM source_item UNION ALL SELECT 'document', count(*) FROM document "
              "UNION ALL SELECT 'file', count(*) FROM file UNION ALL SELECT 'document_file', count(*) FROM document_file "
              "UNION ALL SELECT 'file_page', count(*) FROM file_page UNION ALL SELECT 'relation', count(*) FROM document_relation",
}
what = sys.argv[1]
sql = QUERIES.get(what, what)
with make_engine().connect() as c:
    for row in c.execute(text(sql)):
        print(" | ".join("" if v is None else str(v) for v in row))
