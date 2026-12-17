"""Read-only figures for docs/step4_report.md (main database and stored files; no web requests).

    .venv\\Scripts\\python -m checks.step4_report_data <section>
sections: sections | known | cross | before2017 | sample20 | totals
"""

from __future__ import annotations

import random
import re
import sys
from collections import Counter

from sqlalchemy import text

from medtech.db.session import make_engine

sys.stdout.reconfigure(encoding="utf-8")
E = make_engine()


def q(sql: str, **p):
    with E.connect() as c:
        return c.execute(text(sql), p).all()


def sections():
    print("| Source | Section | Listed on page | Handed to pipeline | Stored (ok) | Failed | Newest release date | "
          "Types | Pages needing OCR |")
    print("|---|---|---|---|---|---|---|---|---|")
    wins = {(r[0], r[1]): (r[2], r[3]) for r in q(
        "SELECT s.key, substr(w.window_key, 9), w.rows_expected, w.rows_listed FROM source_window w "
        "JOIN source s ON s.id = w.source_id WHERE w.window_key LIKE 'section:%'")}
    rows = q("""
      SELECT s.key, si.raw->>'section' AS sec, count(*) FILTER (WHERE si.download_status = 'ok'),
             count(*) FILTER (WHERE si.download_status <> 'ok'),
             max(to_date(si.raw_dates->>'release_date', 'YYYY-Mon-DD'))
      FROM source_item si JOIN source s ON s.id = si.source_id WHERE s.key LIKE 'cdsco%' GROUP BY 1, 2 ORDER BY 1, 2""")
    for key, sec, ok, failed, newest in rows:
        types = q("""SELECT d.doc_type, count(DISTINCT d.id) FROM source_item si JOIN source s ON s.id = si.source_id
                     JOIN document d ON d.id = si.document_id
                     WHERE s.key = :k AND si.raw->>'section' = :sec GROUP BY 1 ORDER BY 2 DESC""", k=key, sec=sec)
        ocr = q("""SELECT count(*) FROM file_page fp WHERE fp.needs_ocr AND fp.file_id IN (
                     SELECT si.last_file_id FROM source_item si JOIN source s ON s.id = si.source_id
                     WHERE s.key = :k AND si.raw->>'section' = :sec)""", k=key, sec=sec)[0][0]
        shown, handed = wins.get((key, sec), (None, None))
        print(f"| {key} | {sec} | {shown} | {handed} | {ok} | {failed} | {newest or '-'} | "
              f"{', '.join(f'{t} {n}' for t, n in types)} | {ocr} |")
    other = q("""SELECT s.key, f.mime_type, f.text_status, count(*) FROM source_item si JOIN source s ON s.id = si.source_id
                 JOIN file f ON f.id = si.last_file_id WHERE s.key LIKE 'cdsco%' GROUP BY 1, 2, 3 ORDER BY 1, 4 DESC""")
    print("\nFiles by type:", other)


KNOWN = [
    ("Neutral Code for exports, 9 Apr 2025", r"neutral\s*code"),
    ("Cardiovascular classification list, Apr 2025", r"cardio"),
    ("Subsequent importer circular, 15 Sep 2025", r"subsequent\s+importer"),
    ("Merged classification list, 15 Oct 2025", r"merged"),
    ("Draft medical device software guidance, 21 Oct 2025", r"software"),
    ("Risk Classification Module circular, 4 Dec 2025", r"risk\s+classification\s+module|new\s+provision\s+for\s+risk"),
    ("S.O. 6380(E), 20 Nov 2026", r"6380"),
]


def known():
    for label, pat in KNOWN:
        rows = q("""SELECT s.key, si.raw->>'section', si.title_clean, si.raw_dates->>'release_date', d.id, d.doc_type,
                           d.is_draft, d.notification_date, d.relevance, d.number_display,
                           (SELECT string_agg(DISTINCT s2.key, ', ') FROM source_item si2 JOIN source s2
                              ON s2.id = si2.source_id WHERE si2.document_id = d.id OR si2.id IN
                              (SELECT df2.source_item_id FROM document_file df2 WHERE df2.document_id = d.id))
                    FROM source_item si JOIN source s ON s.id = si.source_id LEFT JOIN document d ON d.id = si.document_id
                    WHERE s.key LIKE 'cdsco%' AND si.title_clean ~* :p ORDER BY si.raw_dates->>'release_date' DESC""",
                 p=pat)
        print(f"## {label}: {len(rows)} row(s)")
        for r in rows[:8]:
            print(f"   {r[0]} | {r[1]} | {r[2][:90]} | release {r[3]} | doc {r[4]} {r[9] or ''} type {r[5]} draft {r[6]} "
                  f"date {r[7]} {r[8]} | sources: {r[10]}")


def _header(doc_id: int) -> str:
    rows = q("""SELECT fp.text FROM document_file df JOIN file_page fp ON fp.file_id = df.file_id
                WHERE df.document_id = :d ORDER BY df.file_id, fp.page_no LIMIT 2""", d=doc_id)
    return re.sub(r"\s+", " ", " ".join(r[0] for r in rows))


def cross():
    """CDSCO gazette-page notifications (2017+) vs e-Gazette."""
    rows = q("""
      SELECT DISTINCT d.id, d.number_display, d.notification_date, d.relevance, si.title_clean,
             EXISTS (SELECT 1 FROM source_item si2 JOIN source s2 ON s2.id = si2.source_id WHERE s2.key = 'egazette'
                     AND (si2.document_id = d.id OR si2.id IN (SELECT df2.source_item_id FROM document_file df2
                                                               WHERE df2.document_id = d.id)))
      FROM source_item si JOIN source s ON s.id = si.source_id JOIN document_file df ON df.source_item_id = si.id
      JOIN document d ON d.id = df.document_id
      WHERE s.key = 'cdsco_gazette' AND d.number IS NOT NULL AND d.notification_date >= '2017-01-01'
      ORDER BY d.notification_date""")
    missing = [r for r in rows if not r[5]]
    print(f"CDSCO gazette copies with a number, dated 2017+: {len(rows)}; also on e-Gazette: "
          f"{len(rows) - len(missing)}; NOT in our e-Gazette data: {len(missing)}")
    print("| Number | Date | Relevance | CDSCO title | Ministry / part / edition in the PDF header |")
    print("|---|---|---|---|---|")
    for r in missing:
        h = _header(r[0])
        ministry = re.search(r"MINISTRY OF [A-Z ,&]+?(?=\s*\(|\s+NOTIFICATION|\s+ORDER|\s+CORRIGEND)", h)
        part = re.search(r"PART\s+II\W+(?:SECTION|SEC\.)\s*3\W*(?:SUB-SECTION|Sub-section)?\s*\(?(i{1,3})\)?", h, re.I)
        edition = "WEEKLY" if re.search(r"\bWEEKLY\b", h) else "EXTRAORDINARY" if re.search(r"EXTRAORDINARY", h) else "?"
        print(f"| {r[1]} | {r[2]} | {r[3]} | {(r[4] or '')[:70]} | {ministry.group(0) if ministry else '?'} / "
              f"{'3(' + part.group(1) + ')' if part else '?'} / {edition} |")
    ins = q("""SELECT d.number_display, d.notification_date, left(coalesce(d.title, d.title_raw), 80) FROM document d
               WHERE d.relevance = 'in_scope' AND EXISTS (SELECT 1 FROM document_file df JOIN source_item si ON
                 si.id = df.source_item_id JOIN source s ON s.id = si.source_id WHERE df.document_id = d.id
                 AND s.key = 'egazette')
               AND NOT EXISTS (SELECT 1 FROM source_item si JOIN source s ON s.id = si.source_id
                 WHERE s.key LIKE 'cdsco%' AND (si.document_id = d.id OR si.id IN
                   (SELECT df.source_item_id FROM document_file df WHERE df.document_id = d.id)))
               ORDER BY d.notification_date""")
    print(f"\nin_scope on e-Gazette but not on CDSCO (hub or gazette page): {len(ins)}")
    for r in ins:
        print(f"| {r[0]} | {r[1]} | {r[2]} |")


def before2017():
    rows = q("""
      SELECT DISTINCT d.id, d.number_display, d.notification_date, d.relevance, si.title_clean,
             si.raw_dates->>'release_date', (SELECT f.text_status FROM file f WHERE f.id = si.last_file_id)
      FROM source_item si JOIN source s ON s.id = si.source_id JOIN document d ON d.id = si.document_id
      WHERE s.key IN ('cdsco_gazette', 'cdsco_hub')
        AND coalesce(d.notification_date, to_date(si.raw_dates->>'release_date', 'YYYY-Mon-DD')) < '2017-01-01'
        AND (d.relevance IN ('in_scope', 'needs_review'))
      ORDER BY 6""")
    print(f"{len(rows)} documents before 2017 that are in_scope or need review")
    for r in rows:
        print(f"| {r[1] or '-'} | {r[2] or '-'} | release {r[5]} | {r[3]} | {r[6]} | {(r[4] or '')[:90]} |")


def sample20(seed: int = 4):
    docs = q("""SELECT DISTINCT d.id, d.relevance FROM document d JOIN document_file df ON df.document_id = d.id
                JOIN source_item si ON si.id = df.source_item_id JOIN source s ON s.id = si.source_id
                WHERE s.key LIKE 'cdsco%' AND EXISTS (SELECT 1 FROM file_page fp WHERE fp.file_id = df.file_id
                AND fp.has_text) ORDER BY d.id""")
    rnd = random.Random(seed)
    ins = [d for d, r in docs if r == "in_scope"]
    rest = [d for d, r in docs if r != "in_scope"]
    picked = rnd.sample(ins, min(12, len(ins))) + rnd.sample(rest, min(8, len(rest)))
    months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
              "November", "December"]
    print("| # | Doc | Number | Stored date | Type | Draft | Relevance | Number in PDF? | Date in PDF? | Relevance "
          "evidence in PDF? | Result |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for k, did in enumerate(picked, 1):
        num, d, typ, draft, rel, ev = q("""SELECT number_display, notification_date, doc_type, is_draft, relevance,
                                           relevance_evidence FROM document WHERE id = :d""", d=did)[0]
        t = re.sub(r"\s+", " ", " ".join(r[0] for r in q(
            """SELECT fp.text FROM document_file df JOIN file_page fp ON fp.file_id = df.file_id
               WHERE df.document_id = :d ORDER BY df.file_id, fp.page_no""", d=did)))
        n_ok = None if not num else bool(re.search(
            r"(?:G\.?\s*S\.?\s*R|S\.?\s*O)\.?\s*" + re.sub(r"\D", "", num) + r"\s*\(\s*E\s*\)", t))
        d_ok = None
        if d:
            m = months[d.month - 1]
            d_ok = bool(re.search(rf"\b0?{d.day}(?:st|nd|rd|th)?\b[^0-9]{{0,12}}(?:{m}|{m[:3].upper()}|0?{d.month}\b)"
                                  rf"|{m}\s+0?{d.day}\b", t, re.I)) and str(d.year) in t
        ev_ok = None if not ev or ev.startswith(("no ", "only ")) else (re.sub(r"\s+", " ", ev)[:60] in t)
        ok = n_ok is not False and d_ok is not False and ev_ok is not False
        print(f"| {k} | {did} | {num or '-'} | {d or 'NULL'} | {typ} | {draft} | {rel} | "
              f"{'yes' if n_ok else 'n/a' if n_ok is None else 'NO'} | {'yes' if d_ok else 'n/a' if d_ok is None else 'NO'} "
              f"| {'yes' if ev_ok else 'n/a' if ev_ok is None else 'NO'} | {'match' if ok else 'CHECK'} |")


def totals():
    print(q("SELECT relevance, count(*) FROM document GROUP BY 1 ORDER BY 1"))
    print(q("SELECT review_status, count(*) FROM document GROUP BY 1"))
    for t in ("country", "source", "scrape_run", "source_window", "source_item", "document", "file", "document_file",
              "file_page", "document_relation"):
        print(t, q(f"SELECT count(*) FROM {t}")[0][0])
    print("needs_ocr pages (CDSCO files):", q("""SELECT count(*) FROM file_page fp WHERE fp.needs_ocr AND fp.file_id IN
        (SELECT si.last_file_id FROM source_item si JOIN source s ON s.id = si.source_id WHERE s.key LIKE 'cdsco%')""")[0][0])
    print("types:", Counter(dict(q("SELECT coalesce(doc_type,'-'), count(*) FROM document GROUP BY 1"))).most_common())


if __name__ == "__main__":
    globals()[sys.argv[1]]()
