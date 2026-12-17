"""File store: content-addressed, atomic writes, file-type checks."""

import os

import pytest

from medtech.core.storage import FileStore, is_expected_type, sha256, sniff
from tests.helpers import make_pdf


def test_save_is_content_addressed_and_idempotent(tmp_path):
    store = FileStore(tmp_path)
    data = make_pdf("hello")
    d1, rel1 = store.save(data, "pdf")
    d2, rel2 = store.save(data, "pdf")
    assert d1 == d2 == sha256(data) and rel1 == rel2
    assert store.read(rel1) == data
    assert not list(tmp_path.rglob(".tmp-*"))


def test_crash_during_write_leaves_no_partial_file(tmp_path, monkeypatch):
    store = FileStore(tmp_path)
    data = make_pdf("hello")

    def boom(*a, **k):
        raise OSError("disk pulled out")

    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(OSError):
        store.save(data, "pdf")
    assert not (tmp_path / store.relpath(sha256(data), "pdf")).exists()
    assert not list(tmp_path.rglob(".tmp-*"))  # temp file cleaned up


def test_type_sniffing():
    assert sniff(make_pdf("x")) == ("application/pdf", "pdf")
    assert sniff(b"\r\n%PDF-1.7 junk first")[1] == "pdf"
    assert sniff(b"<!DOCTYPE html><html><body>Error</body></html>") == ("text/html", "html")
    assert is_expected_type(make_pdf("x"), "pdf")
    assert not is_expected_type(b"<html>moved</html>", "pdf")
    assert is_expected_type(b"anything", None)
