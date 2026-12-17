"""Command line:  python -m medtech <command>

  init-db                     create the database (if missing), run migrations, load every country config
  run --country X --source Y  run one source's scraper through the pipeline   [--refetch: re-download all]
  import-folder --country X --path P   load local files (e.g. samples/) through the same pipeline
  status [--country X]        last run and counts per source
"""

from __future__ import annotations

import argparse
import logging
import sys

from sqlalchemy import func, select

from medtech.config import get_settings, load_country
from medtech.core.http import HttpClient, HttpConfig
from medtech.core.pipeline import Pipeline, sync_country
from medtech.core.storage import FileStore
from medtech.db.models import Country, Document, ScrapeRun, Source, SourceItem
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
    print(f"run {r.run_id}: {r.status}  found={c['items_found']} new={c['items_new']} changed={c['items_changed']} "
          f"unchanged={c['items_unchanged']} failed={c['items_failed']} files_new={c['files_new']} "
          f"documents_new={c['documents_new']}")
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
    source = load_scraper(src_cfg["scraper"])(cfg, src_cfg, http)
    r = pipe.run_source(source, refetch=args.refetch)
    _print_result(r)
    return 0 if r.status in ("success", "partial") else 1


def cmd_import_folder(args) -> int:
    cfg, pipe = _pipeline(args.country)
    r = pipe.run_source(LocalFolderSource(cfg, args.path, args.pattern))
    _print_result(r)
    return 0 if r.status in ("success", "partial") else 1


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
        docs = s.execute(select(Country.code, func.count(Document.id),
                                func.count(Document.id).filter(Document.review_status == "needs_review"))
                         .join(Document, Document.country_id == Country.id, isouter=True).group_by(Country.code)).all()
        for code, n, review in docs:
            print(f"{code}: {n} documents, {review} need review")
    return 0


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
    a.set_defaults(fn=cmd_run)
    a = sub.add_parser("import-folder", help="load local files through the pipeline")
    a.add_argument("--country", required=True)
    a.add_argument("--path", required=True)
    a.add_argument("--pattern", default="*.pdf")
    a.set_defaults(fn=cmd_import_folder)
    a = sub.add_parser("status", help="show runs and counts")
    a.add_argument("--country")
    a.set_defaults(fn=cmd_status)
    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
