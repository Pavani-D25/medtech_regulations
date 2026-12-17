"""Generic, country-neutral source that imports files from a local folder (manual downloads, step-1 samples).

Each distinct file content is one listing row keyed by its SHA-256, so renaming or moving a file does not create a
new item, and identical copies in several folders are one item (all their names are kept in raw.file_names).
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from medtech.core.storage import sha256, sniff
from medtech.sources.base import BaseSource, ListedItem

LOCAL_SOURCE_KEY = "local_import"


class LocalFolderSource(BaseSource):
    retry_unlisted = False  # files are read from the folder given for this run only

    def __init__(self, country_cfg: dict, folder: str | Path, pattern: str = "*.pdf", recursive: bool = True):
        super().__init__(country_cfg, {"key": LOCAL_SOURCE_KEY, "name": "Local folder import"}, http=None)
        self.folder = Path(folder)
        self.pattern = pattern
        self.recursive = recursive
        self._paths: dict[str, Path] = {}

    def list_items(self) -> Iterable[ListedItem]:
        paths = self.folder.rglob(self.pattern) if self.recursive else self.folder.glob(self.pattern)
        groups: dict[str, list[Path]] = {}
        sizes: dict[str, int] = {}
        kinds: dict[str, str] = {}
        for p in sorted(paths):
            if not p.is_file():
                continue
            data = p.read_bytes()
            digest = sha256(data)
            groups.setdefault(digest, []).append(p)
            sizes[digest], kinds[digest] = len(data), sniff(data)[1]
        for digest, ps in groups.items():
            self._paths[digest] = ps[0]
            names = [p.relative_to(self.folder).as_posix() for p in ps]
            yield ListedItem(
                source_key=f"sha256:{digest}",
                url=None,
                raw_title=ps[0].stem,
                raw={"file_names": names, "size": sizes[digest], "sha256": digest},
                expected_type="pdf" if ps[0].suffix.lower() == ".pdf" else kinds[digest],
                original_name=ps[0].name,
            )

    def fetch(self, item: ListedItem) -> bytes:
        return self._paths[item.source_key.split(":", 1)[1]].read_bytes()
