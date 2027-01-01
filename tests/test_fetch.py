"""Tests for krizky.fetch module."""

import http.client
import inspect
import sqlite3
import stat
import subprocess
import sys
import textwrap
import threading
from contextlib import closing
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

import krizky.fetch
from krizky.cli import cli
from krizky.fetch import (
    FetchError,
    TransformError,
    fetch_doc,
    fetch_sheet,
    fetch_sources,
    run_transform,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_mock_response(body: bytes) -> MagicMock:
    """Return a MagicMock that behaves like a urllib context-manager response."""
    mock_response = MagicMock()
    mock_response.__enter__ = lambda s: s
    mock_response.__exit__ = MagicMock(return_value=False)
    mock_response.read.return_value = body
    return mock_response


def _make_script(tmp_path: Path, content: str, name: str = "transform.sh") -> Path:
    """Write a bash script to *tmp_path* and make it executable."""
    script = tmp_path / name
    script.write_text(textwrap.dedent(content), encoding="utf-8")
    script.chmod(script.stat().st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)
    return script


# ---------------------------------------------------------------------------
# test_fetch_sheet_basic
# ---------------------------------------------------------------------------


def test_fetch_sheet_basic(tmp_path: Path) -> None:
    """fetch_sheet downloads CSV content and writes it to the output file."""
    csv_body = b"col1,col2\nval1,val2\n"
    mock_response = _make_mock_response(csv_body)

    output_path = tmp_path / "out" / "data.csv"

    with patch("urllib.request.urlopen", return_value=mock_response):
        fetch_sheet("SHEET_ID", "0", output_path)

    assert output_path.exists()
    assert output_path.read_text(encoding="utf-8") == "col1,col2\nval1,val2\n"


# ---------------------------------------------------------------------------
# test_fetch_sheet_skip_rows
# ---------------------------------------------------------------------------


def test_fetch_sheet_skip_rows(tmp_path: Path) -> None:
    """fetch_sheet with skip_rows=2 drops the first 2 lines of CSV content."""
    csv_body = b"header1\nheader2\ncol1,col2\nval1,val2\n"
    mock_response = _make_mock_response(csv_body)

    output_path = tmp_path / "data.csv"

    with patch("urllib.request.urlopen", return_value=mock_response):
        fetch_sheet("SHEET_ID", "0", output_path, skip_rows=2)

    content = output_path.read_text(encoding="utf-8")
    assert content == "col1,col2\nval1,val2\n"
    assert "header1" not in content
    assert "header2" not in content


# ---------------------------------------------------------------------------
# test_fetch_doc_basic
# ---------------------------------------------------------------------------


def test_fetch_doc_basic(tmp_path: Path) -> None:
    """fetch_doc downloads binary DOCX content and writes it to the output file."""
    docx_body = b"\x50\x4b\x03\x04fake_docx_binary_content"
    mock_response = _make_mock_response(docx_body)

    output_path = tmp_path / "out" / "doc.docx"

    with patch("urllib.request.urlopen", return_value=mock_response):
        fetch_doc("DOC_ID", output_path)

    assert output_path.exists()
    assert output_path.read_bytes() == docx_body


# ---------------------------------------------------------------------------
# test_run_transform_success
# ---------------------------------------------------------------------------


def test_run_transform_success(tmp_path: Path) -> None:
    """run_transform does not raise when the script exits with code 0."""
    script = _make_script(
        tmp_path,
        """\
        #!/usr/bin/env bash
        exit 0
        """,
    )
    db_path = tmp_path / "data.db"
    source_file = tmp_path / "source.csv"
    source_file.write_text("col1\nval1\n", encoding="utf-8")

    # Should not raise
    run_transform(script, source_file, db_path, "test_table")


# ---------------------------------------------------------------------------
# test_run_transform_failure
# ---------------------------------------------------------------------------


def test_run_transform_failure(tmp_path: Path) -> None:
    """run_transform raises TransformError when the script exits with code 1."""
    script = _make_script(
        tmp_path,
        """\
        #!/usr/bin/env bash
        exit 1
        """,
    )
    db_path = tmp_path / "data.db"
    source_file = tmp_path / "source.csv"
    source_file.write_text("col1\nval1\n", encoding="utf-8")

    with pytest.raises(TransformError, match="exited with code 1"):
        run_transform(script, source_file, db_path, "test_table")


# ---------------------------------------------------------------------------
# test_fetch_sheet_http_error
# ---------------------------------------------------------------------------


def test_fetch_sheet_http_error(tmp_path: Path) -> None:
    """fetch_sheet raises FetchError on HTTP errors."""
    import urllib.error

    output_path = tmp_path / "data.csv"

    with (
        patch(
            "urllib.request.urlopen",
            side_effect=urllib.error.HTTPError(
                url=None, code=403, msg="Forbidden", hdrs=None, fp=None
            ),
        ),
        pytest.raises(FetchError, match="403"),
    ):
        fetch_sheet("SHEET_ID", "0", output_path)


# ---------------------------------------------------------------------------
# test_fetch_doc_http_error
# ---------------------------------------------------------------------------


def test_fetch_doc_http_error(tmp_path: Path) -> None:
    """fetch_doc raises FetchError on HTTP errors."""
    import urllib.error

    output_path = tmp_path / "doc.docx"

    with (
        patch(
            "urllib.request.urlopen",
            side_effect=urllib.error.HTTPError(
                url=None, code=404, msg="Not Found", hdrs=None, fp=None
            ),
        ),
        pytest.raises(FetchError, match="404"),
    ):
        fetch_doc("DOC_ID", output_path)


def test_fetch_sources_has_no_pm_parameter() -> None:
    assert "pm" not in inspect.signature(fetch_sources).parameters


# ---------------------------------------------------------------------------
# fetch_sources with transform: data are replaced, database swapped on success
# ---------------------------------------------------------------------------

# Appends like `sqlite-utils insert`; no `set -e`, as in older projects.
_INSERT = f"""\
    #!/usr/bin/env bash
    {sys.executable} - "$1" "$2" "$3" <<'PY'
    import csv, sqlite3, sys
    source, db, table = sys.argv[1:]
    conn = sqlite3.connect(db)
    conn.execute(f"CREATE TABLE IF NOT EXISTS [{{table}}] (name TEXT)")
    with open(source) as fh:
        rows = [(r["name"],) for r in csv.DictReader(fh)]
    conn.executemany(f"INSERT INTO [{{table}}] VALUES (?)", rows)
    conn.commit()
    PY
    """


def _fetch(tmp_path: Path, tables: dict, body: bytes = b"name\na\nb\n") -> None:
    config = {"sources": {"output": "sources", "database": "data.db", "tables": tables}}
    with patch("urllib.request.urlopen", side_effect=lambda _: _make_mock_response(body)):
        fetch_sources(config, tmp_path, transform=True)


def _rows(tmp_path: Path, table: str) -> list:
    conn = sqlite3.connect(tmp_path / "sources" / "data.db")
    try:
        return [row[0] for row in conn.execute(f"SELECT * FROM [{table}]")]
    finally:
        conn.close()


def test_repeated_transform_replaces_data(tmp_path: Path) -> None:
    _make_script(tmp_path, _INSERT, "insert.sh")
    tables = {"places": {"id": "x", "gid": "0", "transform": "insert.sh"}}
    _fetch(tmp_path, tables)
    _fetch(tmp_path, tables, b"name\nc\n")
    assert _rows(tmp_path, "places") == ["c"]
    assert [p.name for p in (tmp_path / "sources").glob("data.db*")] == ["data.db"]


@pytest.mark.parametrize("script", ["exit 3", "true"])
def test_failed_transform_keeps_the_database(tmp_path: Path, script: str) -> None:
    """A failing script, or one that creates no table, leaves all tables as they were."""
    _make_script(tmp_path, _INSERT, "insert.sh")
    _make_script(tmp_path, f"#!/usr/bin/env bash\n{script}\n", "bad.sh")
    good = {"id": "x", "gid": "0", "transform": "insert.sh"}
    _fetch(tmp_path, {"places": good, "tags": good})
    db_path = tmp_path / "sources" / "data.db"
    before = db_path.read_bytes()

    with pytest.raises(TransformError, match=r"bad\.sh"):
        _fetch(tmp_path, {"places": good, "tags": {**good, "transform": "bad.sh"}}, b"name\nz\n")

    assert db_path.read_bytes() == before
    assert [p.name for p in db_path.parent.glob("data.db*")] == ["data.db"]


def test_table_without_id_is_skipped_and_kept(tmp_path: Path) -> None:
    _make_script(tmp_path, _INSERT, "insert.sh")
    (tmp_path / "sources").mkdir()
    with sqlite3.connect(tmp_path / "sources" / "data.db") as conn:
        conn.execute("CREATE TABLE own (name TEXT)")
        conn.execute("INSERT INTO own VALUES ('mine')")
    conn.close()

    _fetch(
        tmp_path,
        {"own": {"main": True}, "places": {"id": "x", "gid": "0", "transform": "insert.sh"}},
    )

    assert _rows(tmp_path, "own") == ["mine"]
    assert _rows(tmp_path, "places") == ["a", "b"]
    assert not (tmp_path / "sources" / "tables" / "own").exists()


def test_unreadable_database_is_reported(tmp_path: Path) -> None:
    _make_script(tmp_path, _INSERT, "insert.sh")
    (tmp_path / "sources").mkdir()
    (tmp_path / "sources" / "data.db").write_text("not a database, just some longer text")
    with pytest.raises(TransformError, match="Cannot read existing database"):
        _fetch(tmp_path, {"places": {"id": "x", "gid": "0", "transform": "insert.sh"}})


_TABLE = {"id": "x", "gid": "0", "transform": "insert.sh"}


def test_database_in_wal_mode_open_elsewhere(tmp_path: Path) -> None:
    """The file must not be replaced under a program that has it open."""
    _make_script(tmp_path, _INSERT, "insert.sh")
    _fetch(tmp_path, {"places": _TABLE})
    other = sqlite3.connect(tmp_path / "sources" / "data.db")
    other.execute("PRAGMA journal_mode = WAL")
    other.execute("CREATE TABLE own (name TEXT)")
    other.execute("INSERT INTO own VALUES ('mine')")
    other.commit()  # stays in data.db-wal
    try:
        _fetch(tmp_path, {"places": _TABLE}, b"name\nc\n")
        assert other.execute("SELECT name FROM places").fetchall() == [("c",)]
        assert _rows(tmp_path, "own") == ["mine"]
        assert other.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert other.execute("PRAGMA journal_mode").fetchone() == ("wal",)
    finally:
        other.close()
    assert _rows(tmp_path, "places") == ["c"]


def test_locked_database_is_reported(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(krizky.fetch, "_LOCK_TIMEOUT", 0)
    _make_script(tmp_path, _INSERT, "insert.sh")
    _fetch(tmp_path, {"places": _TABLE})
    reader = sqlite3.connect(tmp_path / "sources" / "data.db", isolation_level=None)
    reader.execute("BEGIN")
    reader.execute("SELECT * FROM places").fetchall()  # blocks writing, not reading
    try:
        with pytest.raises(TransformError, match="is locked"):
            _fetch(tmp_path, {"places": _TABLE}, b"name\nc\n")
    finally:
        reader.close()
    assert _rows(tmp_path, "places") == ["a", "b"]
    assert [p.name for p in (tmp_path / "sources").glob("data.db*")] == ["data.db"]


@pytest.mark.parametrize("transform", [True, False])
def test_second_run_at_the_same_time_is_an_error(tmp_path: Path, transform: bool) -> None:
    _make_script(tmp_path, _INSERT, "insert.sh")
    config = {"sources": {"output": "sources", "database": "data.db", "tables": {"places": _TABLE}}}
    errors = []

    def second_run(_url: str) -> MagicMock:
        try:
            fetch_sources(config, tmp_path, transform=transform)
        except FetchError as exc:
            errors.append(str(exc))
        return _make_mock_response(b"name\na\n")

    with patch("urllib.request.urlopen", side_effect=second_run):
        fetch_sources(config, tmp_path, transform=True)
    assert len(errors) == 1
    assert "already running" in errors[0]
    assert _rows(tmp_path, "places") == ["a"]


def test_lock_is_free_while_another_process_only_tries_it(tmp_path: Path) -> None:
    """Every attempt reads the lock file first; reading must not block the winner."""
    with krizky.fetch._fetch_lock(tmp_path):
        pass
    with closing(sqlite3.connect(tmp_path / ".fetch.lock", isolation_level=None)) as other:
        other.execute("BEGIN")
        other.execute("SELECT * FROM sqlite_master").fetchall()
        with krizky.fetch._fetch_lock(tmp_path):
            pass


def test_exactly_one_of_simultaneous_runs_gets_the_lock(tmp_path: Path) -> None:
    runs = 4
    for _ in range(25):
        start, tried = threading.Barrier(runs), threading.Barrier(runs)
        results = []

        def run(start: threading.Barrier, tried: threading.Barrier, results: list) -> None:
            start.wait()
            try:
                with krizky.fetch._fetch_lock(tmp_path):
                    results.append("ok")
                    tried.wait()
            except FetchError:
                results.append("rejected")
                tried.wait()

        threads = [threading.Thread(target=run, args=(start, tried, results)) for _ in range(runs)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        assert sorted(results) == ["ok"] + ["rejected"] * (runs - 1)


@pytest.mark.parametrize(
    ("error", "text"),
    [
        (ConnectionResetError("Connection reset by peer"), "Connection reset by peer"),
        (TimeoutError("The read operation timed out"), "The read operation timed out"),
        (http.client.IncompleteRead(b"abc"), "IncompleteRead"),
    ],
)
def test_connection_lost_while_reading_is_reported(
    tmp_path: Path, error: Exception, text: str
) -> None:
    response = _make_mock_response(b"")
    response.read.side_effect = error
    config = {"sources": {"output": "sources", "tables": {"places": {"id": "x", "gid": "0"}}}}
    with (
        patch("urllib.request.urlopen", return_value=response),
        pytest.raises(FetchError, match=text) as info,
    ):
        fetch_sources(config, tmp_path)
    assert "None" not in str(info.value)
    assert "sheet id='x'" in str(info.value)


def test_system_error_without_a_file_name(tmp_path: Path) -> None:
    config = {"sources": {"output": "sources", "tables": {}}}
    with (
        patch("krizky.fetch._fetch_all", side_effect=OSError("Too many open files")),
        pytest.raises(FetchError, match=r"^Too many open files$"),
    ):
        fetch_sources(config, tmp_path)


def test_killed_run_leaves_no_lock_and_its_copy_is_removed(tmp_path: Path) -> None:
    _make_script(tmp_path, "#!/usr/bin/env bash\nkill -9 $PPID\n", "kill.sh")
    code = """
import sys
from pathlib import Path
from unittest.mock import patch
from krizky.fetch import fetch_sources
table = {"id": "x", "gid": "0", "transform": "kill.sh"}
config = {"sources": {"output": "sources", "database": "data.db", "tables": {"places": table}}}
with patch("krizky.fetch.fetch_sheet"):
    fetch_sources(config, Path(sys.argv[1]), transform=True)
"""
    killed = subprocess.run([sys.executable, "-c", code, str(tmp_path)], check=False)
    assert killed.returncode == -9
    sources = tmp_path / "sources"
    assert len(list(sources.glob("data.db.krizky-*.new"))) == 1
    (sources / "data.db.20270101.new").write_text("mine")

    _make_script(tmp_path, _INSERT, "insert.sh")
    _fetch(tmp_path, {"places": _TABLE})
    assert sorted(p.name for p in sources.glob("data.db*")) == ["data.db", "data.db.20270101.new"]


@pytest.mark.parametrize("journal", ["DELETE", "WAL"])
def test_change_by_another_program_is_not_lost(tmp_path: Path, journal: str) -> None:
    _make_script(tmp_path, _INSERT, "insert.sh")
    _fetch(tmp_path, {"places": _TABLE})
    other = sqlite3.connect(tmp_path / "sources" / "data.db")
    other.execute(f"PRAGMA journal_mode = {journal}")
    other.execute("CREATE TABLE own (name TEXT)")
    other.commit()

    def write(_url: str) -> MagicMock:
        other.execute("INSERT INTO own VALUES ('mine')")
        other.commit()
        return _make_mock_response(b"name\nc\n")

    config = {"sources": {"output": "sources", "database": "data.db", "tables": {"places": _TABLE}}}
    try:
        with (
            patch("urllib.request.urlopen", side_effect=write),
            pytest.raises(TransformError, match="Another program has changed"),
        ):
            fetch_sources(config, tmp_path, transform=True)
    finally:
        other.close()
    assert _rows(tmp_path, "own") == ["mine"]
    assert _rows(tmp_path, "places") == ["a", "b"]
    _fetch(tmp_path, {"places": _TABLE}, b"name\nc\n")
    assert _rows(tmp_path, "places") == ["c"]
    assert _rows(tmp_path, "own") == ["mine"]


@pytest.mark.parametrize("journal", ["DELETE", "WAL"])
def test_change_committed_while_waiting_for_the_lock(tmp_path: Path, journal: str) -> None:
    """The other program is in the middle of its transaction when the data are ready."""
    _make_script(tmp_path, _INSERT, "insert.sh")
    _fetch(tmp_path, {"places": _TABLE})
    other = sqlite3.connect(tmp_path / "sources" / "data.db", check_same_thread=False)
    other.execute(f"PRAGMA journal_mode = {journal}")
    other.execute("CREATE TABLE own (name TEXT)")
    other.commit()
    commit = threading.Timer(1, other.commit)
    save = krizky.fetch._save_working_db

    def save_while_other_writes(*args: object) -> None:
        other.execute("INSERT INTO own VALUES ('mine')")
        commit.start()
        save(*args)

    try:
        with (
            patch("krizky.fetch._save_working_db", side_effect=save_while_other_writes),
            pytest.raises(TransformError, match="Another program has changed"),
        ):
            _fetch(tmp_path, {"places": _TABLE}, b"name\nc\n")
        commit.join()
    finally:
        other.close()
    assert _rows(tmp_path, "own") == ["mine"]
    assert _rows(tmp_path, "places") == ["a", "b"]


def test_database_created_by_another_program_is_kept(tmp_path: Path) -> None:
    _make_script(tmp_path, _INSERT, "insert.sh")
    db_path = tmp_path / "sources" / "data.db"

    def create(_url: str) -> MagicMock:
        with closing(sqlite3.connect(db_path)) as other:
            other.execute("CREATE TABLE own (name TEXT)")
        return _make_mock_response(b"name\nc\n")

    config = {"sources": {"output": "sources", "database": "data.db", "tables": {"places": _TABLE}}}
    with (
        patch("urllib.request.urlopen", side_effect=create),
        pytest.raises(TransformError, match="Another program has created"),
    ):
        fetch_sources(config, tmp_path, transform=True)
    assert _rows(tmp_path, "own") == []


@pytest.mark.parametrize("args", [["--transform"], []])
def test_read_only_sources_are_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, args: list[str]
) -> None:
    _make_script(tmp_path, _INSERT, "insert.sh")
    (tmp_path / "config.yaml").write_text(
        "sources:\n  output: sources\n  database: data.db\n  tables:\n"
        "    places: {id: x, gid: 0, main: true, transform: insert.sh}\n"
        "site: {title: Web}\n"
    )
    monkeypatch.chdir(tmp_path)
    sources = tmp_path / "sources"
    sources.mkdir()
    sources.chmod(0o555)
    try:
        result = CliRunner().invoke(cli, ["fetch", "sources", *args])
    finally:
        sources.chmod(0o755)
    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit)
    assert f"ERROR: Cannot access {sources.resolve()}" in result.output
    assert "Permission denied" in result.output


def test_table_name_case_is_ignored(tmp_path: Path) -> None:
    _make_script(tmp_path, _INSERT, "insert.sh")
    _fetch(tmp_path, {"Places": _TABLE})
    _fetch(tmp_path, {"places": _TABLE}, b"name\nc\n")
    assert _rows(tmp_path, "places") == ["c"]


def test_missing_table_hints_at_empty_source(tmp_path: Path) -> None:
    _make_script(tmp_path, "#!/usr/bin/env bash\n", "insert.sh")
    with pytest.raises(TransformError, match=r"places\.csv contain any rows"):
        _fetch(tmp_path, {"places": _TABLE})
    assert not (tmp_path / "sources" / "data.db").exists()
