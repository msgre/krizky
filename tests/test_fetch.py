"""Tests for krizky.fetch module."""

import inspect
import sqlite3
import stat
import sys
import textwrap
import threading
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

import krizky.fetch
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


def test_runs_at_the_same_time_do_not_mix(tmp_path: Path) -> None:
    """Both scripts wait for each other, so their copies exist at the same time."""
    meet = """\
        #!/usr/bin/env bash
        touch "$0.$$"
        for _ in $(seq 100); do [ "$(ls "$0".* | wc -l)" -ge 2 ] && break; sleep 0.05; done
        """
    _make_script(tmp_path, textwrap.dedent(meet) + textwrap.dedent(_INSERT), "insert.sh")
    errors = []
    csv_path = tmp_path / "sources" / "tables" / "places" / "source" / "places.csv"
    csv_path.parent.mkdir(parents=True)
    csv_path.write_text("name\na\nb\n")
    config = {"sources": {"output": "sources", "database": "data.db", "tables": {"places": _TABLE}}}

    def run() -> None:
        try:
            fetch_sources(config, tmp_path, transform=True)
        except Exception as exc:
            errors.append(exc)

    with patch("krizky.fetch.fetch_sheet"):
        threads = [threading.Thread(target=run) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

    assert errors == []
    assert _rows(tmp_path, "places") == ["a", "b"]
    assert [p.name for p in (tmp_path / "sources").glob("data.db*")] == ["data.db"]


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
