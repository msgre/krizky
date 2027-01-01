"""New project for `krizky init`: a small working site with sample data."""

import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

_STARTER = Path(__file__).parent / "starter"

# Stored under different names, so that they do not apply to this repository.
_RENAMED = {"gitignore": ".gitignore", "env.example": ".env.example"}

# Files a directory often has before `krizky init`; the site can be built without ours.
_KEEP_EXISTING = {"pyproject.toml", ".gitignore", ".env.example"}

_TRANSFORM = "transforms/tabulka.py"
_CSV = "data/studanky.csv"
_DATABASE = "sources/data.db"
_TABLE = "studanky"


class ScaffoldError(Exception):
    """The project cannot be created."""


class ExistingFilesError(ScaffoldError):
    """Files of the new project already exist; nothing was written."""

    def __init__(self, files: list[str]) -> None:
        super().__init__(f"Files already exist: {', '.join(files)}")
        self.files = files


def needs_krizky(target: Path) -> bool:
    """Return True if pyproject.toml in *target* does not install krizky."""
    try:
        text = (target / "pyproject.toml").read_text(encoding="utf-8")
        project = tomllib.loads(text).get("project", {})
    except (OSError, ValueError):
        return True
    return not any(re.match(r"krizky(?![\w.-])", dep) for dep in project.get("dependencies", []))


def create_project(target: Path) -> list[str]:
    """Copy the sample project to *target* and create its database.

    Existing files are never overwritten.

    Args:
        target: Project directory; created if missing.

    Returns:
        Existing files that were kept instead of the sample ones.

    Raises:
        ExistingFilesError: If a file that the site needs already exists.
        ScaffoldError: If the database cannot be created.
        OSError: If the files cannot be written.
    """
    files = {}
    for source in sorted(_STARTER.rglob("*")):
        relative = source.relative_to(_STARTER)
        if source.is_file() and "__pycache__" not in relative.parts:
            files[_RENAMED.get(str(relative), relative.as_posix())] = source

    existing = [name for name in [*files, _DATABASE] if (target / name).exists()]
    if conflicts := [name for name in existing if name not in _KEEP_EXISTING]:
        raise ExistingFilesError(conflicts)

    for name, source in files.items():
        if name in existing:
            continue
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with source.open("rb") as src, path.open("xb") as dst:
            shutil.copyfileobj(src, dst)
    # An installed package may lose the executable bit.
    (target / _TRANSFORM).chmod(0o755)

    # The same script later converts the user's own table.
    result = subprocess.run(
        [sys.executable, _TRANSFORM, _CSV, _DATABASE, _TABLE],
        cwd=target,
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise ScaffoldError(f"Cannot create the sample database: {result.stderr.strip()}")
    return existing
