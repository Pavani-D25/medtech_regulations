"""Test fixtures. Tests only ever touch DB_TEST_NAME; a guard refuses to run against the main database."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import text

from medtech.config import get_settings, load_country
from medtech.core.pipeline import Pipeline
from medtech.core.storage import FileStore
from medtech.db.models import Base
from medtech.db.session import create_database, make_engine, make_sessionmaker, migrate

ROOT = Path(__file__).resolve().parent.parent
FIXTURE_COUNTRIES = Path(__file__).parent / "fixtures" / "countries"


@pytest.fixture(scope="session")
def test_engine():
    s = get_settings()
    assert s.db_test_name and s.db_test_name != s.db_name, "DB_TEST_NAME must be set and differ from DB_NAME"
    create_database(s.db_test_name)
    engine = make_engine(s.db_test_name)
    assert engine.url.database == s.db_test_name
    with engine.begin() as c:  # fresh schema every session, built by the real migrations
        c.execute(text("DROP SCHEMA public CASCADE"))
        c.execute(text("CREATE SCHEMA public"))
    migrate(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def sessions(test_engine):
    tables = ", ".join(t.name for t in Base.metadata.sorted_tables)
    with test_engine.begin() as c:
        c.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    return make_sessionmaker(test_engine)


@pytest.fixture
def store(tmp_path) -> FileStore:
    return FileStore(tmp_path / "data")


@pytest.fixture
def india_cfg() -> dict:
    return load_country("india")


@pytest.fixture
def testland_cfg() -> dict:
    return load_country("testland", FIXTURE_COUNTRIES)


@pytest.fixture
def india_pipeline(sessions, store, india_cfg) -> Pipeline:
    return Pipeline(sessions, india_cfg, store)


def table_counts(sessions) -> dict[str, int]:
    with sessions() as s:
        return {t.name: s.execute(text(f"SELECT count(*) FROM {t.name}")).scalar() for t in Base.metadata.sorted_tables}
