"""Content-addressed file store under DATA_DIR. Writes are atomic: temp file in the same folder, fsync, rename."""

from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path

MAGIC = [
    (b"%PDF-", "application/pdf", "pdf"),
    (b"PK\x03\x04", "application/zip", "zip"),
    (b"\xd0\xcf\x11\xe0", "application/x-ole-storage", "bin"),  # old .doc/.xls/.ppt
]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


OOXML = {"word/": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", "docx"),
         "xl/": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "xlsx"),
         "ppt/": ("application/vnd.openxmlformats-officedocument.presentationml.presentation", "pptx")}
OLE_BY_NAME = {"doc": "application/msword", "xls": "application/vnd.ms-excel", "ppt": "application/vnd.ms-powerpoint"}


def sniff(data: bytes, name: str | None = None) -> tuple[str, str]:
    """(mime type, extension) from the content; PDFs may have a little junk before %PDF-. Office files are told
    apart by their inside (docx/xlsx/pptx) or, for old binary ones, by the file name (doc/xls/ppt)."""
    head = data[:1024]
    for magic, mime, ext in MAGIC:
        if head.startswith(magic) or (magic == b"%PDF-" and magic in head):
            if ext == "zip":
                import io
                import zipfile

                try:
                    names = zipfile.ZipFile(io.BytesIO(data)).namelist()
                except zipfile.BadZipFile:
                    return mime, ext
                for prefix, found in OOXML.items():
                    if any(n.startswith(prefix) for n in names):
                        return found
            if ext == "bin" and name:
                suffix = name.rsplit(".", 1)[-1].lower()
                if suffix in OLE_BY_NAME:
                    return OLE_BY_NAME[suffix], suffix
            return mime, ext
    low = head.lstrip().lower()
    if low.startswith((b"<!doctype html", b"<html")) or b"<html" in low[:300]:
        return "text/html", "html"
    return "application/octet-stream", "bin"


def is_expected_type(data: bytes, expected, name: str | None = None) -> bool:
    """expected: an extension like 'pdf', a list of them, or None (= anything except an HTML page)."""
    got = sniff(data, name)[1]
    if not expected:
        return got != "html"
    return got in ([expected] if isinstance(expected, str) else list(expected))


class FileStore:
    def __init__(self, root: Path):
        self.root = Path(root)

    def relpath(self, digest: str, ext: str) -> str:
        return f"files/{digest[:2]}/{digest[2:4]}/{digest}.{ext}"

    def save(self, data: bytes, ext: str) -> tuple[str, str]:
        """Store bytes; returns (sha256, path relative to root). Existing identical files are not rewritten."""
        digest = sha256(data)
        rel = self.relpath(digest, ext)
        dest = self.root / rel
        if dest.exists() and dest.stat().st_size == len(data):
            return digest, rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=dest.parent, prefix=".tmp-", suffix=f".{ext}")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, dest)  # atomic on the same volume
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise
        return digest, rel

    def read(self, rel: str) -> bytes:
        return (self.root / rel).read_bytes()
