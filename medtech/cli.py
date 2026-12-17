"""Command line:  python -m medtech <command>

  init-db                     create the database (if missing), run migrations, load every country config
  run --country X --source Y  run one source's scraper through the pipeline
        [--daily]  re-check the source's recent days (the scraper decides how many; e-Gazette: 45)
        [--from YYYY-MM-DD --to YYYY-MM-DD]  limit a backfill;  [--force] re-read finished windows
        [--refetch] re-download every listed item;  [--search KEY] one configured search only
  import-folder --country X --path P   load local files (e.g. samples/) through the same pipeline
  reprocess --country X --source Y   re-read stored files with the current rules (no download)
  link --country X --from N --from-date D --to N --to-date D --note "..."   manual relation (confirmed by a person)
  status [--country X]        last run and counts per source
"""

from __future__ import annotations

import argparse
import logging
import sys

from sqlalchemy import func, select, text

from medtech.config import get_settings, load_country
from medtech.core.http import HttpClient, HttpConfig
from medtech.core.pipeline import Pipeline, sync_country
from medtech.core.storage import FileStore
from medtech.db.models import Country, Document, ScrapeRun, Source, SourceItem, SourceWindow
from medtech.db.session import create_database, make_engine, make_sessionmaker, migrate
from medtech.sources.base import load_scraper
from medtech.sources.local import LocalFolderSource


def _sessions(test: bool = False):
    s = get_settings()
    return make_sessionmaker(make_engine(s.db_test_name if test else s.db_name))


def cmd_init_db(args) -> int:
    s = get_settings()
    name = s.db_test_name if args.test else s.db_name
    print(f"database {name}: {'created' if create_database(name) else 'already exists'}")
    engine = make_engine(name)
    migrate(engine)
    print("migrations: up to date")
    with make_sessionmaker(engine)() as session:
        for f in sorted(s.country_dir.glob("*.yaml")):
            cfg = load_country(str(f))
            sync_country(session, cfg)
            print(f"country {cfg['code']} ({cfg['name']}): {len(cfg.get('sources') or [])} sources loaded")
        session.commit()
    engine.dispose()
    return 0


def _pipeline(country: str, test: bool = False) -> tuple[dict, Pipeline]:
    s = get_settings()
    cfg = load_country(country)
    s.data_dir.mkdir(parents=True, exist_ok=True)
    return cfg, Pipeline(_sessions(test), cfg, FileStore(s.data_dir))


def _print_result(r) -> None:
    c = r.counts
    if r.status == "locked":
        print(f"not started: {r.error}")
        return
    print(f"run {r.run_id}: {r.status}  found={c['items_found']} new={c['items_new']} changed={c['items_changed']} "
          f"unchanged={c['items_unchanged']} failed={c['items_failed']} retried={c.get('items_retried', 0)} "
          f"files_new={c['files_new']} documents_new={c['documents_new']}")
    if r.error:
        print(f"  error: {r.error}")


def cmd_run(args) -> int:
    cfg, pipe = _pipeline(args.country)
    src_cfg = next((x for x in cfg.get("sources") or [] if x["key"] == args.source), None)
    if src_cfg is None:
        print(f"unknown source '{args.source}' for {cfg['name']}; known: {[x['key'] for x in cfg['sources']]}")
        return 2
    if not src_cfg.get("scraper"):
        print(f"source '{args.source}' has no scraper yet (scraper: null in {cfg['_file']})")
        return 2
    http = HttpClient(HttpConfig.from_dict({**(cfg.get("http") or {}), **(src_cfg.get("http") or {})}))
    params = {"mode": "daily" if args.daily else "backfill", "date_from": args.date_from, "date_to": args.date_to,
              "force": args.force, "search": args.search, "limit_per_section": args.limit}
    source = load_scraper(src_cfg["scraper"])(cfg, src_cfg, http, {k: v for k, v in params.items() if v})
    r = pipe.run_source(source, refetch=args.refetch)
    _print_result(r)
    return 0 if r.status in ("success", "partial") else 1


def cmd_import_folder(args) -> int:
    cfg, pipe = _pipeline(args.country)
    r = pipe.run_source(LocalFolderSource(cfg, args.path, args.pattern))
    _print_result(r)
    return 0 if r.status in ("success", "partial") else 1


def cmd_reprocess(args) -> int:
    cfg, pipe = _pipeline(args.country)
    print(pipe.reprocess(args.source))
    return 0


def cmd_link(args) -> int:
    """Add a manual relation between two documents (found by number + exact notification date). Text-derived
    relations are never changed; a pending one citing the same number gets a note pointing to the manual link."""
    from datetime import date

    from medtech.core.numbers import NumberNormaliser
    from medtech.db.models import DocumentRelation

    cfg = load_country(args.country)
    norm = NumberNormaliser(cfg["number_series"])
    with _sessions()() as s:
        code = cfg["code"]

        def find(raw: str, day: str):
            n = norm.normalise(raw)
            if n is None:
                raise SystemExit(f"not a number for {cfg['name']}: {raw!r}")
            rows = s.execute(select(Document).join(Country, Country.id == Document.country_id).where(
                Country.code == code, Document.number_series == n.series, Document.number == n.number,
                Document.notification_date == date.fromisoformat(day))).scalars().all()
            if len(rows) != 1:
                raise SystemExit(f"{n.display} dated {day}: {len(rows)} documents found, need exactly 1")
            return rows[0]

        src, dst = find(args.from_number, args.from_date), find(args.to_number, args.to_date)
        existing = s.scalar(select(DocumentRelation).where(
            DocumentRelation.origin == "manual", DocumentRelation.from_document_id == src.id,
            DocumentRelation.to_document_id == dst.id, DocumentRelation.relation_type == args.type))
        if existing:
            print(f"already linked (relation {existing.id})")
            return 0
        rel = DocumentRelation(relation_type=args.type, from_document_id=src.id, to_document_id=dst.id,
                               evidence_document_id=dst.id, ref_side="from", ref_series=src.number_series,
                               ref_number=src.number, ref_year=src.year, ref_date=src.notification_date,
                               ref_raw=src.number_display, origin="manual", note=args.note,
                               evidence_text=args.evidence or args.note)
        s.add(rel)
        s.flush()
        for pending in s.scalars(select(DocumentRelation).where(
                DocumentRelation.evidence_document_id == dst.id, DocumentRelation.origin == "text",
                DocumentRelation.ref_number == src.number, DocumentRelation.from_document_id.is_(None))):
            pending.note = f"unresolved as written; see manual relation {rel.id}"
        s.commit()
        print(f"manual relation {rel.id}: {src.number_display} ({src.notification_date}) -[{args.type}]-> "
              f"{dst.number_display} ({dst.notification_date})")
    return 0


def cmd_status(args) -> int:
    with _sessions()() as s:
        q = select(Source, Country).join(Country, Country.id == Source.country_id).order_by(Country.code, Source.key)
        if args.country:
            code = load_country(args.country)["code"]
            q = q.where(Country.code == code)
        for src, c in s.execute(q):
            run = s.scalar(select(ScrapeRun).where(ScrapeRun.source_id == src.id).order_by(ScrapeRun.id.desc()))
            by_status = dict(s.execute(select(SourceItem.download_status, func.count())
                                       .where(SourceItem.source_id == src.id).group_by(SourceItem.download_status)).all())
            last = (f"last run {run.id} {run.status} at {run.started_at:%Y-%m-%d %H:%M} "
                    f"(found {run.items_found}, new {run.items_new}, failed {run.items_failed})") if run else "never run"
            print(f"{c.code} {src.key:22} scraper={'yes' if src.scraper else 'no ':3}  items={by_status or {}}  {last}")
            wins = dict(s.execute(select(SourceWindow.status, func.count()).where(SourceWindow.source_id == src.id)
                                  .group_by(SourceWindow.status)).all())
            if wins:
                print(f"   windows: {wins}")
        docs = s.execute(select(Country.code, func.count(Document.id),
                                func.count(Document.id).filter(Document.review_status == "needs_review"))
                         .join(Document, Document.country_id == Country.id, isouter=True).group_by(Country.code)).all()
        for code, n, review in docs:
            print(f"{code}: {n} documents, {review} need review")
            rel = dict(s.execute(select(func.coalesce(Document.relevance, "not classified"), func.count())
                                 .join(Country, Country.id == Document.country_id).where(Country.code == code)
                                 .group_by(Document.relevance)).all())
            print(f"   relevance: in_scope={rel.get('in_scope', 0)} needs_review={rel.get('needs_review', 0)} "
                  f"out_of_scope={rel.get('out_of_scope', 0)} not_classified={rel.get('not classified', 0)}")
        for line in suffix_collisions(s):
            print("   " + line)
    return 0


def suffix_collisions(s) -> list[str]:
    """Documents in the same country, series and year whose numbers differ only by a suffix (e.g. '12' and
    '12(E)'): possibly the same notification read two ways, or two real documents - a person should look."""
    rows = s.execute(text(
        "SELECT c.code, a.number_series, a.year, a.number_display, b.number_display, a.id, b.id "
        "FROM document a JOIN document b ON a.country_id = b.country_id AND a.number_series = b.number_series "
        "AND a.year = b.year AND a.id < b.id AND a.number <> b.number "
        "AND regexp_replace(a.number, '[^0-9]', '', 'g') = regexp_replace(b.number, '[^0-9]', '', 'g') "
        "JOIN country c ON c.id = a.country_id ORDER BY 1, 2, 3")).all()
    if not rows:
        return ["number suffix collisions: none"]
    return [f"suffix collision {c} {y}: {da} (doc {ia}) vs {db} (doc {ib})" for c, _, y, da, db, ia, ib in rows]


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    p = argparse.ArgumentParser(prog="python -m medtech")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("init-db", help="create database, migrate, load country configs")
    a.add_argument("--test", action="store_true", help="act on DB_TEST_NAME instead of DB_NAME")
    a.set_defaults(fn=cmd_init_db)
    a = sub.add_parser("run", help="run one source")
    a.add_argument("--country", required=True, help="country config file stem (config/countries/<stem>.yaml)")
    a.add_argument("--source", required=True)
    a.add_argument("--refetch", action="store_true", help="download every item again (detects changed files)")
    a.add_argument("--daily", action="store_true", help="re-check the recent days only")
    a.add_argument("--from", dest="date_from", help="backfill start, YYYY-MM-DD")
    a.add_argument("--to", dest="date_to", help="backfill end, YYYY-MM-DD")
    a.add_argument("--force", action="store_true", help="re-read windows already finished")
    a.add_argument("--search", help="run only this configured search")
    a.add_argument("--limit", type=int, help="only the first N items of each listing section (staged testing)")
    a.set_defaults(fn=cmd_run)
    a = sub.add_parser("import-folder", help="load local files through the pipeline")
    a.add_argument("--country", required=True)
    a.add_argument("--path", required=True)
    a.add_argument("--pattern", default="*.pdf")
    a.set_defaults(fn=cmd_import_folder)
    a = sub.add_parser("reprocess", help="re-read stored files with the current rules (no download)")
    a.add_argument("--country", required=True)
    a.add_argument("--source", required=True)
    a.set_defaults(fn=cmd_reprocess)
    a = sub.add_parser("link", help="add a manual relation confirmed by a person")
    a.add_argument("--country", required=True)
    a.add_argument("--from", dest="from_number", required=True, help="e.g. 'S.O. 877(E)'")
    a.add_argument("--from-date", required=True, help="notification date of the 'from' document, YYYY-MM-DD")
    a.add_argument("--to", dest="to_number", required=True)
    a.add_argument("--to-date", required=True)
    a.add_argument("--type", default="finalised_as")
    a.add_argument("--note", required=True, help="who confirmed it and why")
    a.add_argument("--evidence", help="the text that supports the link (default: the note)")
    a.set_defaults(fn=cmd_link)
    a = sub.add_parser("status", help="show runs and counts")
    a.add_argument("--country")
    a.set_defaults(fn=cmd_status)
    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
