"""Fetching Google Sheets, Google Docs, and Google Drive photo metadata for krizky."""

import http.client
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from pathlib import Path

import click


class FetchError(Exception):
    """Raised when an HTTP fetch operation fails."""


class TransformError(Exception):
    """Raised when a transform script exits with a non-zero return code."""


# Seconds to wait for a database locked by another program.
_LOCK_TIMEOUT = 30


def _reason(exc: Exception) -> str:
    """Return the text of a download error; some exceptions have an empty one."""
    return str(getattr(exc, "reason", None) or exc) or type(exc).__name__


def fetch_sheet(sheet_id: str, gid: str, output_path: Path, skip_rows: int = 0) -> None:
    """Download a Google Sheet tab as CSV and write it to *output_path*.

    Args:
        sheet_id: The Google Sheets document ID (from the URL).
        gid: The tab/sheet ID (gid= parameter in the URL).
        output_path: Destination file path for the downloaded CSV.
        skip_rows: Number of leading rows to skip from the CSV content.

    Raises:
        FetchError: If the HTTP request fails.
    """
    url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"
    try:
        with urllib.request.urlopen(url) as response:
            raw_bytes: bytes = response.read()
    except urllib.error.HTTPError as exc:
        raise FetchError(
            f"HTTP error {exc.code} while fetching sheet id={sheet_id!r} gid={gid!r}: {exc.reason}"
        ) from exc
    except (OSError, http.client.HTTPException) as exc:  # also a connection lost while reading
        raise FetchError(
            f"Download error while fetching sheet id={sheet_id!r} gid={gid!r}: {_reason(exc)}"
        ) from exc

    content = raw_bytes.decode("utf-8")
    if skip_rows > 0:
        lines = content.splitlines(keepends=True)
        content = "".join(lines[skip_rows:])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")


def fetch_doc(doc_id: str, output_path: Path) -> None:
    """Download a Google Doc as DOCX and write it to *output_path*.

    Args:
        doc_id: The Google Docs document ID (from the URL).
        output_path: Destination file path for the downloaded DOCX.

    Raises:
        FetchError: If the HTTP request fails.
    """
    url = f"https://docs.google.com/document/d/{doc_id}/export?format=docx"
    try:
        with urllib.request.urlopen(url) as response:
            raw_bytes: bytes = response.read()
    except urllib.error.HTTPError as exc:
        raise FetchError(
            f"HTTP error {exc.code} while fetching doc id={doc_id!r}: {exc.reason}"
        ) from exc
    except (OSError, http.client.HTTPException) as exc:  # also a connection lost while reading
        raise FetchError(
            f"Download error while fetching doc id={doc_id!r}: {_reason(exc)}"
        ) from exc

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(raw_bytes)


def run_transform(
    script: Path,
    source_file: Path,
    db_path: Path,
    table_name: str,
    output_path: Path | None = None,
    skip_rows: int = 0,
) -> None:
    """Execute a bash transform script with the standard krizky arguments.

    Args:
        script: Path to the bash script to run.
        source_file: Passed as $1 to the script.
        db_path: Passed as $2 to the script.
        table_name: Passed as $3 to the script.
        output_path: Passed as $4 to the script; empty string if None.
        skip_rows: Passed as $5 to the script; 0 if not applicable.

    Raises:
        TransformError: If the script exits with a non-zero return code.
    """
    result = subprocess.run(
        [
            str(script),
            str(source_file),
            str(db_path),
            table_name,
            str(output_path) if output_path is not None else "",
            str(skip_rows),
        ],
        check=False,
        stdout=sys.stdout,
        stderr=sys.stderr,
    )
    if result.returncode != 0:
        raise TransformError(f"Transform script '{script}' exited with code {result.returncode}")


@contextmanager
def _fetch_lock(directory: Path) -> Iterator[None]:
    """Let only one fetch work in *directory* at a time.

    SQLite locks the file through the operating system, which releases the lock even
    when the process is killed. The file itself stays; only the lock on it matters.

    Raises:
        FetchError: If another fetch is running or the lock cannot be created.
    """
    path = directory / ".fetch.lock"
    path.touch()
    with closing(sqlite3.connect(path, timeout=0, isolation_level=None)) as conn:
        try:
            # Not EXCLUSIVE: that one fails while another process only tries to get
            # the lock, so two runs started together could reject each other.
            conn.execute("BEGIN IMMEDIATE")
        except sqlite3.Error as exc:
            if exc.sqlite_errorcode == sqlite3.SQLITE_BUSY:
                raise FetchError(
                    f"Another 'krizky fetch sources' is already running in {directory}. "
                    "Wait until it finishes and try again."
                ) from None
            raise FetchError(f"Cannot lock {path}: {exc}") from exc
        yield


class _ChangeWatch:
    """Recognises that another program has written to the database."""

    def __init__(self, db_path: Path) -> None:
        self._path = db_path
        self._conn = sqlite3.connect(db_path, timeout=_LOCK_TIMEOUT)
        self._conn.execute("SELECT count(*) FROM sqlite_master")  # recovers after a crash
        # Closing any handle of the file drops the locks this process has on it,
        # so this one stays open until close().
        self._file = db_path.open("rb", buffering=0)
        self._start = self._state()

    def _state(self) -> tuple:
        inode = os.stat(self._path).st_ino
        self._file.seek(0)
        header = self._file.read(28)
        if header[18:19] == b"\x02":  # WAL: commits do not touch the header
            return inode, self._conn.execute("PRAGMA data_version").fetchone()
        # The header ends with a counter of commits. Reading it needs no lock.
        return inode, header

    def check(self) -> None:
        """Raise TransformError if the database has changed since the start."""
        if self._state() != self._start:
            raise TransformError(
                f"Another program has changed {self._path} in the meantime. "
                "Its changes were kept and the new data were not saved, run the command again."
            )

    def close(self) -> None:
        self._conn.close()
        self._file.close()


def _copy_db(source: Path, target: Path, check: Callable[[], None] | None = None) -> None:
    """Replace the content of the *target* database with the content of *source*.

    The backup API runs in one transaction, so a crash leaves *target* as it was and
    programs that have it open keep working, which replacing the file would break.

    Args:
        source: Database to copy.
        target: Database to overwrite.
        check: Called once *target* is locked and before anything is saved to it;
            an exception from it cancels the copy.

    Raises:
        TransformError: If one of the databases stays locked for _LOCK_TIMEOUT seconds.
        sqlite3.DatabaseError: If one of the files is not a database.
    """
    deadline = time.monotonic() + _LOCK_TIMEOUT

    checked = check is None

    def on_step(status: int, _remaining: int, _total: int) -> None:
        nonlocal checked
        if status in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
            # Without this check Connection.backup() waits for a lock forever.
            if time.monotonic() > deadline:
                raise TransformError(f"Cannot copy {source} to {target}: the database is locked")
        elif not checked:
            check()
            checked = True

    with (
        closing(sqlite3.connect(source, timeout=1)) as src,
        closing(sqlite3.connect(target, timeout=1)) as dst,
    ):
        # One page per step: the check must come before the last step, which commits.
        src.backup(dst, pages=1 if check else -1, progress=on_step)


def _find_table(conn: sqlite3.Connection, name: str) -> tuple[str, str] | None:
    """Return (type, name) of a table or view; SQLite ignores case in names."""
    return conn.execute(
        "SELECT type, name FROM sqlite_master"
        " WHERE name = ? COLLATE NOCASE AND type IN ('table', 'view')",
        (name,),
    ).fetchone()


def _prepare_working_db(db_path: Path, work_path: Path, tables: list[str]) -> None:
    """Copy the database to *work_path*, without *tables*.

    Transform scripts then start as on the first run, so repeated runs replace
    the data instead of adding to them. Other tables are kept.

    Args:
        db_path: The current database.
        work_path: Empty file for the copy.
        tables: Names of tables that will be created again.

    Raises:
        TransformError: If the current database cannot be read.
    """
    try:
        _copy_db(db_path, work_path)
        with closing(sqlite3.connect(work_path)) as conn:
            # Scripts may copy or move the file, so keep everything in one.
            conn.execute("PRAGMA journal_mode = DELETE")
            for name in tables:
                if found := _find_table(conn, name):
                    kind, real_name = found
                    quoted = real_name.replace('"', '""')
                    conn.execute(f'DROP {kind} "{quoted}"')
            conn.commit()
    except sqlite3.DatabaseError as exc:
        raise TransformError(f"Cannot read existing database {db_path}: {exc}") from exc


def _table_exists(db_path: Path, name: str) -> bool:
    with closing(sqlite3.connect(db_path)) as conn:
        return _find_table(conn, name) is not None


def _save_working_db(work_path: Path, db_path: Path, watch: _ChangeWatch | None) -> None:
    """Write the finished copy back to the database.

    Args:
        work_path: The finished copy.
        db_path: The database to overwrite.
        watch: Watch of the database; None if the database did not exist at the start.

    Raises:
        TransformError: If the database cannot be written or another program has
            changed it; it is left as it was.
    """
    if watch is None:
        try:
            db_path.touch(exist_ok=False)
        except FileExistsError:
            raise TransformError(
                f"Another program has created {db_path} in the meantime. "
                "It was kept and the new data were not saved, run the command again."
            ) from None
    try:
        if watch:
            watch.check()
        _copy_db(work_path, db_path, watch.check if watch else None)
    except (sqlite3.Error, TransformError) as exc:
        if watch is None:
            db_path.unlink(missing_ok=True)
        if isinstance(exc, TransformError):
            raise
        raise TransformError(f"Cannot write database {db_path}: {exc}") from exc


def fetch_sources(config: dict, config_dir: Path, transform: bool = False) -> None:
    """Orchestrate fetching all tables and docs defined in *config*.

    Tables without an ``id`` are skipped. Transform scripts work on a copy of the
    database, which is written back only after all of them succeed. Only one fetch
    can run in the same ``sources.output`` at a time.

    Args:
        config: Parsed krizky configuration dict.
        config_dir: Directory of the config file; relative paths are resolved
            against it.
        transform: When True, run transform scripts after each fetch.

    Raises:
        FetchError: If any HTTP fetch fails, a file cannot be read or written, or
            another fetch is running.
        TransformError: If any transform script fails or its output is missing.
            The original database is left untouched.
    """
    output_dir = (config_dir / config["sources"]["output"]).resolve()
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        with _fetch_lock(output_dir):
            if transform:
                _fetch_and_transform(config, config_dir)
            else:
                _fetch_all(config, config_dir, None)
    except OSError as exc:
        problem = f"Cannot access {exc.filename}: {exc.strerror}" if exc.filename else str(exc)
        raise FetchError(problem) from exc


def _fetch_and_transform(config: dict, config_dir: Path) -> None:
    """Run the fetch and transform scripts on a copy of the database, then save it."""
    sources = config["sources"]
    db_path = (config_dir / sources["output"]).resolve() / sources["database"]
    db_path.parent.mkdir(parents=True, exist_ok=True)
    recreated = [
        name
        for name, table in (sources.get("tables") or {}).items()
        if table.get("id") and table.get("transform")
    ]
    _remove_working_dbs(db_path)
    # Unique name: a script left over from a killed run may still write to its copy.
    handle, work_name = tempfile.mkstemp(
        dir=db_path.parent, prefix=f"{db_path.name}.krizky-", suffix=".new"
    )
    os.close(handle)
    work_path = Path(work_name)
    watch = None
    try:
        if db_path.exists():
            watch = _open_watch(db_path)
            _prepare_working_db(db_path, work_path, recreated)
        _fetch_all(config, config_dir, work_path)
        if work_path.stat().st_size:
            _save_working_db(work_path, db_path, watch)
    finally:
        if watch:
            watch.close()
        _remove_working_dbs(db_path)


def _open_watch(db_path: Path) -> _ChangeWatch:
    try:
        return _ChangeWatch(db_path)
    except sqlite3.DatabaseError as exc:
        raise TransformError(f"Cannot read existing database {db_path}: {exc}") from exc


def _remove_working_dbs(db_path: Path) -> None:
    """Remove copies of the database, a killed run leaves one behind. Needs the lock."""
    # The part after "krizky-" is the random name from mkstemp().
    pattern = re.compile(
        rf"{re.escape(db_path.name)}\.krizky-[a-z0-9_]{{8}}\.new(-journal|-wal|-shm)?", re.ASCII
    )
    for path in db_path.parent.iterdir():
        if pattern.fullmatch(path.name):
            path.unlink(missing_ok=True)


def _fetch_all(config: dict, config_dir: Path, db_path: Path | None) -> None:
    """Fetch tables and docs; run transform scripts on *db_path* unless it is None."""
    sources = config["sources"]
    sources_output: Path = (config_dir / sources["output"]).resolve()

    # --- Tables ---
    for name, table in (sources.get("tables") or {}).items():
        if not table.get("id"):
            click.echo(f"  Skipped table '{name}' (no id)")
            continue
        out_dir = sources_output / "tables" / name / "source"
        out_dir.mkdir(parents=True, exist_ok=True)
        csv_path = out_dir / f"{name}.csv"

        fetch_sheet(table["id"], table["gid"], csv_path, table.get("skip_rows", 0))
        click.echo(f"  Fetched table '{name}' → {csv_path}")

        if db_path and table.get("transform"):
            script = (config_dir / table["transform"]).resolve()
            transformed_dir = sources_output / "tables" / name / "transformed"
            transformed_dir.mkdir(parents=True, exist_ok=True)
            run_transform(script, csv_path, db_path, name, skip_rows=table.get("skip_rows", 0))
            if not _table_exists(db_path, name):
                raise TransformError(
                    f"Transform script '{script}' did not create table '{name}'. "
                    f"Does {csv_path} contain any rows?"
                )

    # --- Docs ---
    for name, doc in (sources.get("docs") or {}).items():
        out_dir = sources_output / "docs" / name / "source"
        out_dir.mkdir(parents=True, exist_ok=True)
        docx_path = out_dir / f"{name}.docx"

        fetch_doc(doc["id"], docx_path)
        click.echo(f"  Fetched doc '{name}' → {docx_path}")

        if db_path and doc.get("transform"):
            script = (config_dir / doc["transform"]).resolve()
            output_path = sources_output / "docs" / name / "transformed" / doc["output"]
            output_path.parent.mkdir(parents=True, exist_ok=True)
            run_transform(script, docx_path, db_path, name, output_path, skip_rows=0)
            if not output_path.exists():
                raise TransformError(
                    f"Transform script for doc '{name}' did not produce expected output: {output_path}"
                )
