"""Read-only figures for docs/step3_report.md, from the main database and the stored files (no web requests).

    .venv\\Scripts\\python -m checks.step3_report_data <section>
sections: years | known | sample20 | out10 | inscope | ocr | windows | failures | relations | suffix
"""

from __future__ import annotations

import random
import re
import sys

from sqlalchemy import text

from medtech.cli import suffix_collisions
from medtech.db.session import make_engine, make_sessionmaker

sys.stdout.reconfigure(encoding="utf-8")
E = make_engine()

KNOWN = [  # (label, series, number, year, expected note)
    ("G.S.R. 78(E) - Medical Devices Rules 2017", "GSR", "78(E)", 2017, "31 Jan 2017"),
    ("G.S.R. 748(E)", "GSR", "748(E)", 2025, "Oct 2025"),
    ("draft G.S.R. 883(E)", "GSR", "883(E)", 2025, "Dec 2025 (4 or 15 Dec?)"),
    ("S.O. 912(E)", "SO", "912(E)", 2026, "18 Feb 2026"),
    ("draft G.S.R. 269(E)", "GSR", "269(E)", 2026, "10 Apr 2026"),
    ("draft G.S.R. 270(E)", "GSR", "270(E)", 2026, "10 Apr 2026"),
    ("G.S.R. 743(E)", "GSR", "743(E)", 2026, "14 Aug 2026"),
    ("G.S.R. 744(E)", "GSR", "744(E)", 2026, "14 Aug 2026"),
    ("S.O. 6380(E)", "SO", "6380(E)", 2026, "20 Nov 2026"),
]


def q(sql: str, **p):
    with E.connect() as c:
        return c.execute(text(sql), p).all()


def years():
    rows = q("""
      WITH items AS (
        SELECT si.id, si.download_status, si.document_id,
               extract(year FROM to_date(si.raw_dates->>'issue_date', 'DD-Mon-YYYY'))::int AS y
        FROM source_item si JOIN source s ON s.id = si.source_id WHERE s.key = 'egazette'),
      docs AS (
        SELECT DISTINCT i.y, d.id, d.relevance FROM items i
        JOIN document_file df ON df.source_item_id = i.id JOIN document d ON d.id = df.document_id)
      SELECT i.y,
        count(*) AS listed,
        count(*) FILTER (WHERE i.download_status = 'ok') AS stored,
        (SELECT count(*) FROM docs WHERE docs.y = i.y) AS documents,
        (SELECT count(*) FROM docs WHERE docs.y = i.y AND relevance = 'in_scope') AS in_scope,
        (SELECT count(*) FROM docs WHERE docs.y = i.y AND relevance = 'needs_review') AS needs_review,
        (SELECT count(*) FROM docs WHERE docs.y = i.y AND relevance = 'out_of_scope') AS out_of_scope,
        count(*) FILTER (WHERE i.download_status <> 'ok') AS failed
      FROM items i GROUP BY i.y ORDER BY i.y""")
    print("| Year (issue date) | Listed | Stored | Documents | in_scope | needs_review | out_of_scope | Failed |")
    print("|---|---|---|---|---|---|---|---|")
    tot = [0] * 7
    for r in rows:
        print("| " + " | ".join(str(x) for x in r) + " |")
        tot = [a + b for a, b in zip(tot, r[1:])]
    print("| **Total** | " + " | ".join(f"**{x}**" for x in tot) + " |")


def known():
    print("| Known item | Expected | Found? | Number in PDF | Date in PDF | Draft | Relevance | Gazette ID | Listing subject |")
    print("|---|---|---|---|---|---|---|---|---|")
    for label, series, num, year, exp in KNOWN:
        r = q("""SELECT d.number_display, d.notification_date, d.is_draft, d.relevance, si.raw->>'gazette_id',
                        left(si.raw_title, 70), d.year
                 FROM document d LEFT JOIN document_file df ON df.document_id = d.id
                 LEFT JOIN source_item si ON si.id = df.source_item_id
                 WHERE d.number_series = :s AND d.number = :n ORDER BY abs(d.year - :y) LIMIT 1""",
              s=series, n=num, y=year)
        if r and r[0][6] == year:
            d = r[0]
            print(f"| {label} | {exp} | found | {d[0]} | {d[1]} | {'draft' if d[2] else 'final' if d[2] is False else '?'} "
                  f"| {d[3]} | {d[4]} | {d[5]} |")
        else:
            other = f" (only year {r[0][6]})" if r else ""
            print(f"| {label} | {exp} | **missing**{other} | | | | | | |")


def _pdf_text(doc_id: int) -> str:
    rows = q("""SELECT fp.text FROM document_file df JOIN file_page fp ON fp.file_id = df.file_id
                WHERE df.document_id = :d ORDER BY df.file_id, fp.page_no""", d=doc_id)
    return re.sub(r"\s+", " ", " ".join(r[0] for r in rows))


def sample20(seed: int = 20261217):
    docs = q("""SELECT id, year FROM document d WHERE EXISTS (SELECT 1 FROM document_file df JOIN source_item si
               ON si.id = df.source_item_id JOIN source s ON s.id = si.source_id WHERE df.document_id = d.id
               AND s.key = 'egazette') ORDER BY id""")
    by_year: dict = {}
    for i, y in docs:
        by_year.setdefault(y, []).append(i)
    rnd = random.Random(seed)
    picked: list[int] = []
    ys = sorted(by_year, key=lambda y: (y is None, y))
    while len(picked) < 20 and any(by_year.values()):  # round-robin over years
        for y in ys:
            if by_year[y] and len(picked) < 20:
                picked.append(by_year[y].pop(rnd.randrange(len(by_year[y]))))
    for did in picked:
        d = q("""SELECT number_display, notification_date, is_draft, relevance, relevance_evidence, title
                 FROM document WHERE id = :d""", d=did)[0]
        t = _pdf_text(did)
        num = re.escape(d[0].split(" ")[-1]) if d[0] else None
        m = re.search(r".{0,140}" + num + r".{0,120}", t) if num else None
        print(f"### doc {did}: {d[0]} | date {d[1]} | {'draft' if d[2] else 'final' if d[2] is False else 'draft?=NULL'} "
              f"| {d[3]} | {(d[5] or '')[:80]}")
        print("PDF:", (m.group(0) if m else t[:260]))
        drafty = re.search(r"(?i)following draft of certain rules|draft rules shall be taken|hereby makes the following", t)
        print("draft/final marker in PDF:", drafty.group(0) if drafty else None)
        print("relevance evidence:", (d[4] or "")[:160])
        print()


def out10(seed: int = 17):
    rows = q("""SELECT id, number_display, notification_date, left(coalesce(title_raw, title), 110)
                FROM document WHERE relevance = 'out_of_scope' ORDER BY id""")
    for r in random.Random(seed).sample(rows, min(10, len(rows))):
        print(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} |")


def inscope():
    rows = q("""SELECT number_display, notification_date, CASE WHEN is_draft THEN 'draft' WHEN is_draft = false
                THEN 'final' ELSE '?' END, left(coalesce(title, title_raw), 110), review_status
                FROM document WHERE relevance = 'in_scope' ORDER BY notification_date, number_display""")
    print(f"{len(rows)} in_scope documents")
    for r in rows:
        print(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} |")


def ocr():
    print(q("SELECT count(*) FILTER (WHERE needs_ocr), count(*) FROM file_page")[0], "pages needing OCR / all pages")
    print(q("SELECT text_status, count(*) FROM file GROUP BY 1 ORDER BY 1"))
    print(q("SELECT count(*) FROM document WHERE number IS NULL"), "documents without a readable number")
    print(q("""SELECT d.id, left(coalesce(d.title_raw,''),80), f.text_status FROM document d
               JOIN document_file df ON df.document_id = d.id JOIN file f ON f.id = df.file_id
               WHERE d.number IS NULL ORDER BY d.id"""))
    print(q("SELECT review_status, count(*) FROM document GROUP BY 1"))


def windows():
    print(q("SELECT status, count(*) FROM source_window GROUP BY 1"))
    for r in q("SELECT window_key, status, rows_expected, rows_listed, detail FROM source_window "
               "WHERE status NOT IN ('complete','empty') ORDER BY 1"):
        print(r)


def failures():
    for r in q("""SELECT source_key, download_status, download_attempts, left(download_error, 300), raw_title
                  FROM source_item WHERE download_status <> 'ok' ORDER BY 1"""):
        print(r)


def relations():
    for r in q("""SELECT r.relation_type, f.number_display, t.number_display, r.ref_series, r.ref_number, r.ref_year,
                         left(r.evidence_text, 90)
                  FROM document_relation r LEFT JOIN document f ON f.id = r.from_document_id
                  LEFT JOIN document t ON t.id = r.to_document_id ORDER BY r.ref_year, r.ref_number"""):
        print(r)


def suffix():
    with make_sessionmaker(E)() as s:
        for line in suffix_collisions(s):
            print(line)



def sample20_table(seed: int = 20261217):
    """Same 20 documents as sample20, checked automatically against the PDF text."""
    import io
    import contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sample20(seed)
    ids = [int(m) for m in re.findall(r"^### doc (\d+):", buf.getvalue(), re.M)]
    months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
              "November", "December"]
    print("| # | Doc | Year | Stored number | Stored date | Stored draft | Relevance | Number in PDF? | Date in PDF? "
          "| Draft marker in PDF | Result |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for k, did in enumerate(ids, 1):
        num, d, draft, rel, year = q("SELECT number_display, notification_date, is_draft, relevance, year FROM document "
                                     "WHERE id = :d", d=did)[0]
        t = _pdf_text(did)
        n_ok = None
        if num:
            digits = re.sub(r"\D", "", num)
            n_ok = bool(re.search(r"(?:G\.?\s*S\.?\s*R|S\.?\s*O)\.?\s*" + digits + r"\s*\(\s*E\s*\)", t))
        d_ok = None
        if d:
            mon = months[d.month - 1]
            d_ok = bool(re.search(rf"\b0?{d.day}(?:st|nd|rd|th)?\b[^0-9]{{0,12}}{mon}|{mon}\s+0?{d.day}(?:st|nd|rd|th)?\b",
                                  t)) and str(d.year) in t
        marker = ("draft" if re.search(r"(?i)following draft of certain rules|draft rules shall be taken", t) else
                  "final" if re.search(r"(?i)hereby makes the following", t) else "none")
        stored = "draft" if draft else "final" if draft is False else "NULL"
        draft_ok = stored == marker or (stored == "NULL" and marker == "none")
        ok = (n_ok is not False) and (d_ok is not False) and draft_ok
        print(f"| {k} | {did} | {year or '-'} | {num or 'NULL'} | {d or 'NULL'} | {stored} | {rel} | "
              f"{'yes' if n_ok else 'n/a' if n_ok is None else 'NO'} | {'yes' if d_ok else 'n/a' if d_ok is None else 'NO'} "
              f"| {marker} | {'match' if ok else 'CHECK'} |")


if __name__ == "__main__":
    globals()[sys.argv[1]]()
