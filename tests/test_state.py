from __future__ import annotations

import os
import threading
import time
from pathlib import Path

import pytest

from csvftps import runner, state
from csvftps.cli import main
from csvftps.config import Config
from csvftps.excel import write_rows
from csvftps.runner import RunError, preview, run_forever, run_once


@pytest.fixture(autouse=True)
def password(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CSVFTPS_PASSWORD", "secret")


# ------------------------------------------------------------- only_changed


def test_only_changed_files_are_sent(project: Config, fake_ftps) -> None:
    project.only_changed = True
    assert len(run_once(project).upload.uploaded) == 3

    result = run_once(project).upload
    assert result.uploaded == [] and len(result.unchanged) == 3
    assert len(fake_ftps.instances) == 1  # did not even connect

    (project.base_dir / "prices.csv").write_text("a;b\n1;99\n", encoding="utf-8")
    assert [p.name for p in run_once(project).upload.uploaded] == ["prices.csv"]


def test_everything_is_sent_by_default(project: Config, fake_ftps) -> None:
    run_once(project)
    assert len(run_once(project).upload.uploaded) == 3


def test_other_server_or_folder_gets_its_own_copy(project: Config, fake_ftps) -> None:
    project.only_changed = True
    run_once(project)
    project.server.remote_dir = "/other"
    assert len(run_once(project).upload.uploaded) == 3


def test_files_sent_before_a_failure_are_remembered(project: Config, fake_ftps, monkeypatch) -> None:
    project.only_changed = True
    project.server.retries = 0
    store = fake_ftps.storbinary

    def fail_on_stock(self, command, fh):
        if "stock" in command:
            raise ConnectionResetError("reset")
        store(self, command, fh)

    monkeypatch.setattr(fake_ftps, "storbinary", fail_on_stock)
    with pytest.raises(RunError):
        run_once(project)
    monkeypatch.setattr(fake_ftps, "storbinary", store)
    assert [p.name for p in run_once(project).upload.uploaded] == ["stock.csv", "output.csv"]


def test_workbook_fingerprint_ignores_the_save_time(tmp_path: Path, monkeypatch) -> None:
    first, second, other = (tmp_path / f"{n}.xlsx" for n in "abc")
    write_rows(first, [["a", "1"]])
    real = time.time()
    monkeypatch.setattr(time, "time", lambda: real + 3600)
    write_rows(second, [["a", "1"]])
    write_rows(other, [["a", "2"]])
    assert state.fingerprint(first) == state.fingerprint(second) != state.fingerprint(other)


def test_damaged_state_is_ignored(project: Config, fake_ftps) -> None:
    project.only_changed = True
    state.uploads_path().parent.mkdir(parents=True, exist_ok=True)
    state.uploads_path().write_text("{broken", encoding="utf-8")
    state.history_path().write_text('{"nope": 1}\nbroken\n', encoding="utf-8")
    assert len(run_once(project).upload.uploaded) == 3
    assert len(state.read_history(10)) == 1


# ------------------------------------------------------------------ history


def test_history(project: Config, fake_ftps, capsys) -> None:
    assert main(["history"]) == 0
    assert "No runs yet" in capsys.readouterr().out
    run_once(project)
    (project.base_dir / "stock.csv").unlink()
    run_once(project)
    project.input = "gone.csv"
    with pytest.raises(RunError):
        run_once(project)

    ok, partial, failed = state.read_history(10)
    assert (ok.status, ok.converted, ok.uploaded) == ("ok", 7, 3)
    assert (partial.status, partial.uploaded) == ("partial", 2)
    assert failed.status == "failed" and "not found" in failed.error
    assert [e.status for e in state.read_history(1)] == ["failed"]

    main(["history", "-n", "2"])
    out = capsys.readouterr().out
    assert "partial" in out and "failed" in out and " ok " not in out


def test_history_is_capped(monkeypatch) -> None:
    monkeypatch.setattr(state, "MAX_HISTORY", 3)
    for number in range(5):
        state.add_history(state.HistoryEntry(time=str(number), input="x", status="ok"))
    assert [e.time for e in state.read_history(10)] == ["2", "3", "4"]


# ------------------------------------------------------------------ preview


def test_preview_writes_nothing(project: Config) -> None:
    result = preview(project, limit=3)
    assert [(r.number, r.before, r.after) for r in result.rows] == [
        (2, "1.5", "None"),
        (3, "2", "2-5 inch"),
        (4, "5.9", "2-5 inch"),
    ]
    assert result.stats.labels == {"None": 2, "2-5 inch": 2, "6-10 inch": 2, "> 10 inch": 2}
    assert not project.output_path.exists()
    assert state.read_history(10) == []


def test_preview_marks_kept_rows(project: Config) -> None:
    project.input_path.write_text("a;b;c;d;Size\n1;2;3;4;big\nshort\n", encoding="utf-8")
    assert [(r.before, r.after) for r in preview(project).rows] == [("big", None), ("", None)]


def test_preview_command(project: Config, capsys) -> None:
    assert main(["preview", "-n", "2", "-c", str(project.base_dir / "csvftps.toml")]) == 0
    out = capsys.readouterr().out
    assert "2-5 inch" in out and "6 more row(s)" in out


# -------------------------------------------------------------------- watch


@pytest.mark.parametrize(("watch", "runs"), [(True, 2), (False, 1)])
def test_watch_runs_when_the_input_changes(project: Config, monkeypatch, watch: bool, runs: int) -> None:
    monkeypatch.setattr(runner, "SETTLE_SECONDS", 0.2)
    project.watch = watch
    stop, done = threading.Event(), []

    def on_wait(_when) -> None:
        done.append(1)
        if len(done) == 1:
            os.utime(project.input_path, (1, 1))
        else:
            stop.set()

    timer = threading.Timer(4, stop.set)
    timer.start()
    run_forever(project, do_upload=False, stop=stop, on_wait=on_wait)
    timer.cancel()
    assert len(done) == runs
