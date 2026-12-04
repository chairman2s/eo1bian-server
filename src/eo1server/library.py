"""Reading the library: the one folder of albums the server plays from. Never writes to it.

An album is a folder directly under the library root; files in its subfolders belong to it too. Loose files at
the top of the library form the album "Unsorted".
"""

from __future__ import annotations

import logging
import os
from collections.abc import Iterator
from pathlib import Path

from .media import is_candidate
from .models import UNSORTED, SourceFile

log = logging.getLogger(__name__)

# Folders that NAS software, Windows, macOS and Samba leave behind. Hidden folders (".…") are skipped as well.
_SKIP_DIRS = {"@eadir", "#recycle", "#snapshot", "$recycle.bin", "system volume information", "lost+found"}


def _skip_dir(name: str) -> bool:
    return name.startswith(".") or name.lower() in _SKIP_DIRS


def _walk(path: str, rel: str) -> Iterator[tuple[str, os.DirEntry[str]]]:
    """Every candidate file below `path`, as (path relative to the library root, entry). Doesn't follow links."""
    try:
        with os.scandir(path) as it:
            entries = sorted(it, key=lambda e: e.name)
    except OSError as e:
        log.warning("cannot read %s: %s", path, e)
        return
    for entry in entries:
        child = f"{rel}/{entry.name}" if rel else entry.name
        try:
            if entry.is_dir(follow_symlinks=False):
                if not _skip_dir(entry.name):
                    yield from _walk(entry.path, child)
            elif entry.is_file(follow_symlinks=False) and is_candidate(entry.name):
                yield child, entry
        except OSError as e:  # a file vanishing mid-scan, a permission problem
            log.warning("cannot read %s: %s", entry.path, e)


def scan(root: Path) -> list[SourceFile]:
    """All source files in the library, sorted by path."""
    found: list[SourceFile] = []
    for rel, entry in _walk(str(root), ""):
        try:
            st = entry.stat(follow_symlinks=False)
        except OSError:
            continue
        album = rel.split("/", 1)[0] if "/" in rel else UNSORTED
        found.append(SourceFile(rel=rel, album=album, size=st.st_size, mtime_ns=st.st_mtime_ns))
    return found
