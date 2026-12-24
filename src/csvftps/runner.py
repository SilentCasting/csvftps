"""One run = convert the CSV, then upload it with the extra files. Repeat on a schedule."""

from __future__ import annotations

import csv
import logging
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from csvftps import state
from csvftps.config import Config
from csvftps.credentials import PASSWORD_ENV, get_password
from csvftps.excel import ExcelError
from csvftps.transform import Preview, Stats, convert_file, preview_file
from csvftps.upload import UploadError, UploadResult, upload

log = logging.getLogger(__name__)

# How long a changed file must stay the same before it counts as fully written.
SETTLE_SECONDS = 2.0


class RunError(RuntimeError):
    pass


@dataclass
class RunResult:
    stats: Stats
    upload: UploadResult | None  # None when uploading was turned off

    @property
    def complete(self) -> bool:
        """False if some files to upload were missing."""
        return self.upload is None or not self.upload.missing


def resolve_password(config: Config, password: str | None = None) -> str:
    if password is None:
        password = get_password(config.server)
    if password is None:
        raise RunError(
            f"no password for {config.server.user}@{config.server.host}: "
            f"run `csvftps set-password` or set {PASSWORD_ENV}"
        )
    return password


@contextmanager
def _readable_errors(config: Config) -> Iterator[None]:
    """Turn the ways reading and converting can fail into a :class:`RunError`."""
    source, target = config.input_path, config.output_path
    try:
        yield
    except FileNotFoundError as exc:
        raise RunError(f"input file not found: {exc.filename}") from exc
    except PermissionError as exc:
        # Anything but the input is the output or its temp file, which is not worth naming.
        locked = source if exc.filename and Path(exc.filename) == source else target
        raise RunError(f"cannot access {locked.name}: it may be open in Excel or another program") from exc
    except ExcelError as exc:
        raise RunError(str(exc)) from exc
    except UnicodeDecodeError as exc:
        raise RunError(
            f"{source.name} is not valid {config.rules.input_encoding} text "
            f"(byte {exc.start}); change csv.input_encoding"
        ) from exc
    except (OSError, csv.Error, LookupError) as exc:
        raise RunError(f"could not convert {source.name}: {exc}") from exc


def preview(config: Config, limit: int = 20) -> Preview:
    """What a run would change, without writing or uploading anything."""
    with _readable_errors(config):
        return preview_file(config.input_path, config.rules, limit)


def convert(config: Config) -> Stats:
    source, target = config.input_path, config.output_path
    if source == target:
        raise RunError("the input and output must be different files")
    with _readable_errors(config):
        stats = convert_file(source, target, config.rules)
    log.info(
        "Converted %s -> %s: %d row(s), %d converted, %d empty, %d kept as is",
        source.name,
        target.name,
        stats.rows - stats.headers,
        stats.converted,
        stats.empty,
        stats.skipped,
    )
    return stats


def run_once(
    config: Config,
    password: str | None = None,
    *,
    do_upload: bool = True,
    stop: threading.Event | None = None,
) -> RunResult:
    """Convert, then upload, and note the outcome in the run history.

    Raises :class:`RunError` with a readable reason on failure.
    """
    started = time.monotonic()
    entry = state.HistoryEntry(
        time=datetime.now().isoformat(sep=" ", timespec="seconds"), input=config.input_path.name, status="ok"
    )
    try:
        result = _run(config, password, do_upload=do_upload, stop=stop)
    except RunError as exc:
        if not (stop and stop.is_set()):  # stopping is not a failure
            entry.status, entry.error = "failed", str(exc)
            _record(entry, started)
        raise
    entry.converted = result.stats.converted
    if result.upload is not None:
        entry.uploaded, entry.unchanged = len(result.upload.uploaded), len(result.upload.unchanged)
    if not result.complete:
        entry.status = "partial"
    _record(entry, started)
    return result


def _record(entry: state.HistoryEntry, started: float) -> None:
    entry.seconds = round(time.monotonic() - started, 1)
    state.add_history(entry)


def _run(config: Config, password: str | None, *, do_upload: bool, stop: threading.Event | None) -> RunResult:
    if do_upload:
        password = resolve_password(config, password)
    stats = convert(config)
    if not do_upload:
        return RunResult(stats, None)
    try:
        uploaded = upload(
            config.server, password, config.upload_paths, stop=stop, only_changed=config.only_changed
        )
    except UploadError as exc:
        raise RunError(f"upload failed: {exc}") from exc
    log.info("Uploaded %d file(s) to %s", len(uploaded.uploaded), config.server.host)
    return RunResult(stats, uploaded)


def run_forever(
    config: Config,
    password: str | None = None,
    *,
    do_upload: bool = True,
    stop: threading.Event | None = None,
    on_run: Callable[[RunResult | None, str | None], None] | None = None,
    on_wait: Callable[[datetime], None] | None = None,
) -> None:
    """Run every ``config.interval`` seconds until ``stop`` is set.

    With ``config.watch`` a run also starts as soon as the input or an extra
    file has changed.

    A failed run is logged and the next one happens on time: a network outage
    or a locked input file must not end the loop. ``on_run`` gets the result
    or the error text; ``on_wait`` gets the time of the next run.
    """
    stop = stop or threading.Event()
    if do_upload:
        password = resolve_password(config, password)
    while not stop.is_set():
        started = time.monotonic()
        before = _signature(config)  # taken first, so a change during the run is noticed too
        try:
            result = run_once(config, password, do_upload=do_upload, stop=stop)
        except RunError as exc:
            if stop.is_set():
                break
            log.error("%s", exc)
            if on_run:
                on_run(None, str(exc))
        else:
            if on_run:
                on_run(result, None)

        if stop.is_set():
            break
        delay = max(0.0, config.interval - (time.monotonic() - started))
        next_run = datetime.now() + timedelta(seconds=delay)
        log.info("Next run at %s", next_run.strftime("%H:%M:%S"))
        if on_wait:
            on_wait(next_run)
        if _wait(stop, delay, config if config.watch else None, before):
            log.info("A file has changed, running now")


def _signature(config: Config) -> list[tuple[int, int] | None]:
    """Modification time and size of the files a run reads."""
    signature: list[tuple[int, int] | None] = []
    for path in (config.input_path, *config.upload_paths[:-1]):  # the last one is our own output
        try:
            stat = path.stat()
            signature.append((stat.st_mtime_ns, stat.st_size))
        except OSError:
            signature.append(None)
    return signature


def _wait(stop: threading.Event, seconds: float, watched: Config | None, before: list) -> bool:
    """Wait in short steps, so Ctrl+C works on Windows too.

    Returns True early if a file of ``watched`` differs from ``before`` and has
    stopped changing, i.e. the program writing it is done.
    """
    deadline = time.monotonic() + seconds
    latest, since = before, 0.0
    while not stop.is_set():
        now = time.monotonic()
        if now >= deadline:
            return False
        if watched is not None:
            current = _signature(watched)
            if current != latest:
                latest, since = current, now
            # current[0] is the input: while it is being replaced it may be gone for a moment.
            elif current != before and current[0] is not None and now - since >= SETTLE_SECONDS:
                return True
        stop.wait(min(deadline - now, 0.5))
    return False
