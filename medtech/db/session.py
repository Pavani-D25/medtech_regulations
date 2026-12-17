"""Engines, sessions, database creation and migrations."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from medtech.config import ROOT, Settings, get_settings


def make_engine(database: str | None = None, settings: Settings | None = None) -> Engine:
    s = settings or get_settings()
    return create_engine(s.db_url(database), pool_pre_ping=True, future=True)


def make_sessionmaker(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(engine, expire_on_commit=False)


def create_database(name: str, settings: Settings | None = None) -> bool:
    """CREATE DATABASE if missing. Returns True if it was created."""
    s = settings or get_settings()
    eng = create_engine(s.db_url("postgres"), isolation_level="AUTOCOMMIT")
    try:
        with eng.connect() as c:
            if c.execute(text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": name}).scalar():
                return False
            ident = c.dialect.identifier_preparer.quote(name)
            c.execute(text(f"CREATE DATABASE {ident} ENCODING 'UTF8' TEMPLATE template0"))
            return True
    finally:
        eng.dispose()


def migrate(engine: Engine, revision: str = "head") -> None:
    """Run Alembic migrations on the given engine (the engine is passed in, so no URL with a password is
    ever written into alembic.ini or a log)."""
    from alembic import command
    from alembic.config import Config

    cfg = Config(str(Path(ROOT) / "alembic.ini"))
    cfg.set_main_option("script_location", str(Path(ROOT) / "medtech" / "db" / "migrations"))
    with engine.begin() as conn:
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, revision)
