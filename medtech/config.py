"""Settings from .env, and the per-country YAML configs.

The database URL is built with sqlalchemy.URL.create, so any character in the password works, and it is never
rendered with the password (repr/str of the URL hide it; nothing here logs it).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from dotenv import load_dotenv
from sqlalchemy import URL

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_COUNTRY_DIR = ROOT / "config" / "countries"
USER_AGENT = "MedTechRegCollector/0.1 (+regulatory document research)"  # neutral: no personal details


@dataclass(frozen=True)
class Settings:
    db_host: str
    db_port: int
    db_name: str
    db_test_name: str
    db_user: str
    db_password: str = field(repr=False)
    data_dir: Path
    country_dir: Path

    def db_url(self, database: str | None = None) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=self.db_user,
            password=self.db_password or None,
            host=self.db_host,
            port=self.db_port,
            database=database or self.db_name,
        )


def get_settings(env_file: Path | None = None) -> Settings:
    load_dotenv(env_file or ROOT / ".env", override=False)
    return Settings(
        db_host=os.getenv("DB_HOST", "localhost"),
        db_port=int(os.getenv("DB_PORT", "5433")),
        db_name=os.getenv("DB_NAME", "medtech_regulations"),
        db_test_name=os.getenv("DB_TEST_NAME", "medtech_regulations_test"),
        db_user=os.getenv("DB_USER", "postgres"),
        db_password=os.getenv("DB_PASSWORD", ""),
        data_dir=Path(os.getenv("DATA_DIR", r"D:\Medtech_Documents")),
        country_dir=Path(os.getenv("COUNTRY_CONFIG_DIR", str(DEFAULT_COUNTRY_DIR))),
    )


def load_country(code_or_file: str, country_dir: Path | None = None) -> dict:
    """Load config/countries/<name>.yaml (by file stem, e.g. 'india') or a direct path to a YAML file."""
    p = Path(code_or_file)
    if not p.suffix:
        p = (country_dir or get_settings().country_dir) / f"{code_or_file.lower()}.yaml"
    cfg = yaml.safe_load(p.read_text(encoding="utf-8"))
    for key in ("code", "name", "number_series", "sources"):
        if key not in cfg:
            raise ValueError(f"{p}: missing required key '{key}'")
    cfg["_file"] = str(p)
    return cfg
