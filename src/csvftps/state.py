"""What csvftps remembers between runs: uploaded file versions and the run history.

Both live next to the default settings file. Losing them is harmless: every
file is simply uploaded once more, and the history starts over.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import zipfile
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path

from csvftps import excel
from csvftps.config import Server, default_config_path

log = logging.getLogger(__name__)

MAX_HISTORY = 1000


@dataclass
class HistoryEntry:
    time: str  # local time, ISO format
    input: str
    status: str  # "ok", "partial" (some files were missing) or "failed"
    converted: int = 0
    uploaded: int = 0
    unchanged: int = 0
    seconds: float = 0
    error: str = ""


def uploads_path() -> Path:
    return default_config_path().parent / "uploads.json"


def history_path() -> Path:
    return default_config_path().parent / "history.jsonl"


# ---------------------------------------------------------- uploaded versions


def fingerprint(path: Path) -> str:
    """A hash that changes when the content does.

    A workbook stores the time it was saved, so two identical exports differ
    in their raw bytes. Its parts are hashed without that time.
    """
    digest = hashlib.sha256()
    if excel.is_excel(path):
        try:
            with zipfile.ZipFile(path) as archive:
                for name in sorted(archive.namelist()):
                    if name != "docProps/core.xml":
                        digest.update(name.encode() + b"\0" + hashlib.sha256(archive.read(name)).digest())
            return digest.hexdigest()
        except zipfile.BadZipFile:
            digest = hashlib.sha256()  # not really a workbook: hash it like any other file
    with path.open("rb") as fh:
        while chunk := fh.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def load_uploads() -> dict[str, str]:
    try:
        data = json.loads(uploads_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def remember_uploads(server: Server, versions: dict[Path, str]) -> None:
    """Record the fingerprints of files that are now on the server."""
    data = load_uploads()
    data.update({remote_key(server, path): version for path, version in versions.items()})
    try:
        _write(uploads_path(), json.dumps(data, indent=1, ensure_ascii=False))
    except OSError as exc:
        log.warning("Could not remember the uploaded files: %s", exc)


def remote_key(server: Server, path: Path) -> str:
    return f"{server.user}@{server.host}:{server.port}/{server.remote_dir.strip('/')}/{path.name}"


# -------------------------------------------------------------------- history


def add_history(entry: HistoryEntry) -> None:
    lines = [json.dumps(asdict(e), ensure_ascii=False) for e in [*read_history(MAX_HISTORY - 1), entry]]
    try:
        _write(history_path(), "\n".join(lines) + "\n")
    except OSError as exc:
        log.warning("Could not write the run history: %s", exc)


def read_history(limit: int) -> list[HistoryEntry]:
    """The last ``limit`` runs, oldest first. Lines that cannot be read are skipped."""
    try:
        lines = history_path().read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        return []
    return list(_parse(lines))[-limit:] if limit > 0 else []


def _parse(lines: Iterable[str]) -> Iterable[HistoryEntry]:
    for line in lines:
        try:
            yield HistoryEntry(**json.loads(line))
        except (ValueError, TypeError):
            continue


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(text, encoding="utf-8")
    os.replace(temp, path)
