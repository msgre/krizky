"""Tests for `krizky init`: the new project must work without any manual change.

The site is about springs, so these tests also guard that core stays independent
of any particular website.
"""

import re
import sqlite3
import stat
import subprocess
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.parse import urlsplit

import pytest
import yaml
from click.testing import CliRunner, Result

from krizky.cli import cli
from krizky.config import load_config, missing_env_vars
from krizky.fetch import fetch_sources

TRANSFORM = "transforms/tabulka.py"


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """New project; it is also the current directory, as in the printed steps."""
    monkeypatch.chdir(tmp_path)
    assert _krizky("init", "studanky").exit_code == 0
    monkeypatch.chdir(tmp_path / "studanky")
    return tmp_path / "studanky"


def _krizky(*args: str) -> Result:
    # An empty PATH: no uv, bash, pandoc or cjpeg.
    return CliRunner().invoke(cli, args, env={"PATH": ""})


def _snapshot(directory: Path) -> dict[Path, bytes]:
    return {p: p.read_bytes() for p in directory.rglob("*") if p.is_file()}


def _convert(csv: str, *extra: str, encoding: str = "utf-8") -> subprocess.CompletedProcess:
    Path("own.csv").write_text(csv, encoding=encoding)
    return subprocess.run(
        [sys.executable, TRANSFORM, "own.csv", "sources/data.db", "studanky", *extra],
        check=False,
        capture_output=True,
        text=True,
    )


def _rows(columns: str) -> list[tuple]:
    conn = sqlite3.connect("sources/data.db")
    try:
        return conn.execute(f"SELECT {columns} FROM studanky").fetchall()
    finally:
        conn.close()


def test_new_project_validates_and_builds(project: Path) -> None:
    validated = _krizky("validate")
    assert validated.exit_code == 0
    assert "WARNING" not in validated.output

    built = _krizky("build", "site")
    assert built.exit_code == 0, built.output
    web = project / "web"
    assert {str(p.relative_to(web)) for p in web.rglob("*") if p.is_file()} == {
        "assets/css/style.css",
        "certova-studanka.html",
        "index.html",
        "pansky-pramen.html",
        "pod-skalkou.html",
        "typ-pramen.html",
        "typ-studanka.html",
        "typ-studna.html",
        "u-tri-buku.html",
        "v-olsich.html",
        "za-mlynem.html",
    }

    home = (web / "index.html").read_text(encoding="utf-8")
    assert '<html lang="cs">' in home
    assert "<title>Studánky v okolí</title>" in home
    assert home.count('class="karta"') == 6
    springs = (web / "typ-pramen.html").read_text(encoding="utf-8")
    assert "<h1>Pramen</h1>" in springs
    assert springs.count('class="karta"') == 2
    detail = (web / "certova-studanka.html").read_text(encoding="utf-8")
    assert "<title>Čertova studánka — Studánky v okolí</title>" in detail
    assert "Podle pověsti ji vykopal čert" in detail


def test_all_links_lead_to_existing_files(project: Path) -> None:
    _krizky("build", "site")
    for page in (project / "web").glob("*.html"):
        for link in re.findall(r'(?:href|src)="([^"]*)"', page.read_text(encoding="utf-8")):
            path = urlsplit(link).path
            target = project / "web" / (path.lstrip("/") or "index.html")
            assert target.is_file(), f"{page.name}: {link}"


def test_config_needs_no_env_and_no_plugin(project: Path) -> None:
    config = yaml.safe_load((project / "config.yaml").read_text(encoding="utf-8"))
    assert missing_env_vars(config) == []
    assert set(config) == {"sources", "site"}
    assert not {"map", "share"} & set(config["site"])
    assert "photos" not in config["sources"]


def test_own_google_sheet(project: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Follow the instructions in config.yaml."""
    config = project / "config.yaml"
    text = config.read_text(encoding="utf-8")
    for key in ("id", "gid"):
        assert f"      # {key}: " in text
        text = text.replace(f"      # {key}: ", f"      {key}: ")
    config.write_text(text, encoding="utf-8")

    # `uv run` would download packages for the new project.
    fake_uv = tmp_path / "bin" / "uv"
    fake_uv.parent.mkdir()
    fake_uv.write_text(f'#!/bin/sh\nshift 2\nexec "{sys.executable}" "$@"\n', encoding="utf-8")
    fake_uv.chmod(0o755)
    monkeypatch.setenv("PATH", f"{fake_uv.parent}:/usr/bin:/bin")

    response = MagicMock()
    response.__enter__.return_value.read.return_value = (
        'nazev,typ,obec,latitude,longitude\nU Lípy,pramen,Lhota,"49,5",15.9\n'.encode()
    )
    with patch("urllib.request.urlopen", return_value=response) as urlopen:
        fetch_sources(load_config(config), project, transform=True)
    assert "/d/1AbCdEfGh/export" in urlopen.call_args.args[0]
    assert _rows("nazev, slug, typ_slug, latitude") == [("U Lípy", "u-lipy", "pramen", 49.5)]

    assert _krizky("build", "site").exit_code == 0
    detail = (project / "web" / "u-lipy.html").read_text(encoding="utf-8")
    assert "vydatnost" not in detail


def test_transform_reports_row_numbers(project: Path) -> None:
    before = _rows("nazev")
    result = _convert("nazev,typ,vydatnost\nA,pramen,1\nB,,2\nC,pramen,hodně\n", "", "3")
    assert result.returncode == 1
    assert "řádek 6: chybí typ" in result.stderr
    assert "řádek 7: vydatnost má být číslo, je tam 'hodně'" in result.stderr
    assert _rows("nazev") == before


def test_transform_of_a_table_that_is_not_shared(project: Path) -> None:
    result = _convert("<!doctype html><html>\n")
    assert result.returncode == 1
    assert "chybí sloupec nazev nebo typ" in result.stderr


def test_transform_skips_rows_without_name(project: Path) -> None:
    result = _convert("nazev,typ,vydatnost\nA,pramen,1 200\n,,\n,studna,5\n")
    assert result.returncode == 0
    assert result.stderr.splitlines() == ["POZOR: řádek 4 nemá název, na webu nebude"]
    assert _rows("nazev, vydatnost") == [("A", 1200)]


@pytest.mark.parametrize("delimiter", [",", ";", "\t"])
@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "cp1250"])
def test_transform_reads_csv_from_excel(project: Path, delimiter: str, encoding: str) -> None:
    rows = [
        ["nazev", "typ", "latitude", "popis"],
        ["Žlutý kůň", "pramen", '"49,5"', "„Pěkný“ \u2013 5 °C"],
    ]
    csv = "\r\n".join(delimiter.join(row) for row in rows)
    result = _convert(csv, encoding=encoding)
    assert result.returncode == 0, result.stderr
    assert _rows("nazev, slug, latitude, popis") == [
        ("Žlutý kůň", "zluty-kun", 49.5, "„Pěkný“ \u2013 5 °C")
    ]


@pytest.mark.parametrize("encoding", ["iso8859_2", "mac_latin2", "utf-16"])
def test_transform_refuses_other_encodings(project: Path, encoding: str) -> None:
    before = _rows("nazev")
    result = _convert("nazev,typ\nPříliš žlutý kůň,studánka\n", encoding=encoding)
    assert result.returncode == 1
    assert "uložte ho jako CSV UTF-8 oddělené čárkami" in result.stderr
    assert "Traceback" not in result.stderr
    assert _rows("nazev") == before


@pytest.mark.parametrize("rows", ["", ",,\n", ",studna,5\n"])
def test_transform_without_any_named_row_keeps_data(project: Path, rows: str) -> None:
    before = _rows("nazev")
    result = _convert(f"nazev,typ,vydatnost\n{rows}")
    assert result.returncode == 1
    assert "není žádný řádek s názvem" in result.stderr
    assert _rows("nazev") == before


def test_transform_is_executable(project: Path) -> None:
    assert (project / TRANSFORM).stat().st_mode & stat.S_IXUSR


def test_init_does_not_overwrite_a_project(project: Path) -> None:
    (project / "config.yaml").write_text("moje: nastavení\n", encoding="utf-8")
    before = _snapshot(project)
    result = _krizky("init")
    assert result.exit_code == 1
    assert "config.yaml" in result.output
    assert _snapshot(project) == before


@pytest.mark.parametrize("name", ["templates/detail.html", "sources/data.db"])
def test_one_conflicting_file_stops_init(tmp_path: Path, name: str) -> None:
    path = tmp_path / name
    path.parent.mkdir()
    path.write_text("moje", encoding="utf-8")
    result = _krizky("init", str(tmp_path))
    assert result.exit_code == 1
    assert name in result.output
    assert _snapshot(tmp_path) == {path: b"moje"}


def test_init_keeps_common_files(tmp_path: Path) -> None:
    (tmp_path / ".gitignore").write_text("moje\n", encoding="utf-8")
    result = _krizky("init", str(tmp_path))
    assert result.exit_code == 0
    assert "Soubor .gitignore už existoval" in result.output
    assert (tmp_path / ".gitignore").read_text(encoding="utf-8") == "moje\n"
    assert (tmp_path / "config.yaml").is_file()


@pytest.mark.parametrize(
    ("dependencies", "needed"),
    [
        ("[]", True),
        ('["krizky-map"]', True),
        ('["krizky"]', False),
        ('["krizky>=0.3"]', False),
        ('["krizky @ git+https://github.com/msgre/krizky"]', False),
    ],
)
def test_init_tells_how_to_add_krizky(tmp_path: Path, dependencies: str, needed: bool) -> None:
    (tmp_path / "pyproject.toml").write_text(
        f'[project]\nname = "muj"\nversion = "1"\ndependencies = {dependencies}\n'
    )
    output = _krizky("init", str(tmp_path)).output
    assert ("uv add git+https://github.com/msgre/krizky" in output) is needed
    assert "Soubor pyproject.toml už existoval" in output


def test_init_does_not_offer_to_add_krizky_to_a_new_project(tmp_path: Path) -> None:
    assert "uv add" not in _krizky("init", str(tmp_path / "novy")).output


def test_init_prints_steps_for_the_given_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    assert "cd 'muj web'" in _krizky("init", "muj web").output
    (tmp_path / "tady").mkdir()
    monkeypatch.chdir(tmp_path / "tady")
    result = _krizky("init")
    assert "cd " not in result.output
    assert "1. Zkontrolujte nastavení:" in result.output


def test_init_into_a_file_is_an_error(tmp_path: Path) -> None:
    (tmp_path / "soubor").write_text("", encoding="utf-8")
    result = _krizky("init", str(tmp_path / "soubor"))
    assert result.exit_code != 0
    assert "Traceback" not in result.output
