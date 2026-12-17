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


def sniff(data: bytes) -> tuple[str, str]:
    """(mime type, extension) from the first bytes; PDFs may have a little junk before %PDF-."""
    head = data[:1024]
    for magic, mime, ext in MAGIC:
        if head.startswith(magic) or (magic == b"%PDF-" and magic in head):
            return mime, ext
    low = head.lstrip().lower()
    if low.startswith((b"<!doctype html", b"<html")) or b"<html" in low[:300]:
        return "text/html", "html"
    return "application/octet-stream", "bin"


def is_expected_type(data: bytes, expected: str | None) -> bool:
    """expected is an extension like 'pdf' (or None = accept anything)."""
    if not expected:
        return True
    return sniff(data)[1] == expected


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
