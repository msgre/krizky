"""Fetching Google Sheets, Google Docs, and Google Drive photo metadata for krizky."""

import os
import sqlite3
import subprocess
import sys
import urllib.error
import urllib.request
from contextlib import closing
from pathlib import Path

import click


class FetchError(Exception):
    """Raised when an HTTP fetch operation fails."""


class TransformError(Exception):
    """Raised when a transform script exits with a non-zero return code."""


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
    except urllib.error.URLError as exc:
        raise FetchError(
            f"URL error while fetching sheet id={sheet_id!r} gid={gid!r}: {exc.reason}"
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
    except urllib.error.URLError as exc:
        raise FetchError(f"URL error while fetching doc id={doc_id!r}: {exc.reason}") from exc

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


def _prepare_working_db(db_path: Path, tables: list[str]) -> Path:
    """Copy the database to a working file next to it, without *tables*.

    Transform scripts then start as on the first run, so repeated runs replace
    the data instead of adding to them. Other tables are kept.

    Args:
        db_path: The current database; may not exist yet.
        tables: Names of tables that will be created again.

    Returns:
        Path of the working file; it exists only when *db_path* does.

    Raises:
        TransformError: If the current database cannot be read.
    """
    work_path = db_path.with_name(f"{db_path.name}.new")
    work_path.unlink(missing_ok=True)
    if not db_path.exists():
        return work_path
    try:
        with closing(sqlite3.connect(db_path)) as src, closing(sqlite3.connect(work_path)) as dst:
            src.backup(dst)
            for name in tables:
                row = dst.execute(
                    "SELECT type FROM sqlite_master WHERE name = ? AND type IN ('table', 'view')",
                    (name,),
                ).fetchone()
                if row:
                    quoted = name.replace('"', '""')
                    dst.execute(f'DROP {row[0]} "{quoted}"')
            dst.commit()
    except sqlite3.DatabaseError as exc:
        work_path.unlink(missing_ok=True)
        raise TransformError(f"Cannot read existing database {db_path}: {exc}") from exc
    return work_path


def _table_exists(db_path: Path, name: str) -> bool:
    if not db_path.exists():
        return False
    with closing(sqlite3.connect(db_path)) as conn:
        query = "SELECT 1 FROM sqlite_master WHERE name = ? AND type IN ('table', 'view')"
        return conn.execute(query, (name,)).fetchone() is not None


def fetch_sources(config: dict, config_dir: Path, transform: bool = False) -> None:
    """Orchestrate fetching all tables and docs defined in *config*.

    Tables without an ``id`` are skipped. Transform scripts work on a copy of the
    database, which replaces the original only after all of them succeed.

    Args:
        config: Parsed krizky configuration dict.
        config_dir: Directory of the config file; relative paths are resolved
            against it.
        transform: When True, run transform scripts after each fetch.

    Raises:
        FetchError: If any HTTP fetch fails.
        TransformError: If any transform script fails or its output is missing.
            The original database is left untouched.
    """
    if not transform:
        _fetch_all(config, config_dir, None)
        return

    sources = config["sources"]
    db_path = (config_dir / sources["output"]).resolve() / sources["database"]
    db_path.parent.mkdir(parents=True, exist_ok=True)
    recreated = [
        name
        for name, table in (sources.get("tables") or {}).items()
        if table.get("id") and table.get("transform")
    ]
    work_path = _prepare_working_db(db_path, recreated)
    try:
        _fetch_all(config, config_dir, work_path)
        if work_path.exists():
            os.replace(work_path, db_path)
    finally:
        work_path.unlink(missing_ok=True)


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
                raise TransformError(f"Transform script '{script}' did not create table '{name}'")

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
