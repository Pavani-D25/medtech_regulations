"""Alembic environment. Uses a connection handed over by medtech.db.session.migrate, or builds one from .env
(DB_NAME; set ALEMBIC_DB=test to target DB_TEST_NAME)."""

import os

from alembic import context
from sqlalchemy import create_engine

from medtech.config import get_settings
from medtech.db.models import Base

target_metadata = Base.metadata


def run_online() -> None:
    conn = context.config.attributes.get("connection")
    if conn is not None:
        context.configure(connection=conn, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()
        return
    s = get_settings()
    name = s.db_test_name if os.getenv("ALEMBIC_DB") == "test" else s.db_name
    engine = create_engine(s.db_url(name))
    with engine.connect() as c:
        context.configure(connection=c, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


run_online()
