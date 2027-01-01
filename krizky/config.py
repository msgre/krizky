"""Configuration loading and validation for krizky."""

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv


class ConfigError(Exception):
    """Raised when configuration is invalid or cannot be loaded."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class _MissingEnv:
    """Placeholder for a config value whose environment variable is not set."""

    def __init__(self, var_name: str) -> None:
        self.var_name = var_name

    def error(self) -> ConfigError:
        """Return the error to raise when the value is needed."""
        return ConfigError(
            f"Environment variable '{self.var_name}' is not set "
            f"(referenced as '${self.var_name}' in config). "
            "For a literal dollar sign at the start of a value write '$$'."
        )


class _EnvDict(dict):
    """Dict that raises ConfigError when a value with a missing variable is read.

    Used only for mappings that directly contain such a value. Testing for a key
    or iterating over keys is fine, so a command that does not need the value works.
    """

    def __getitem__(self, key):
        value = super().__getitem__(key)
        if isinstance(value, _MissingEnv):
            raise value.error()
        return value

    def get(self, key, default=None):
        if key not in self:
            return default
        return self[key]

    def values(self):
        return [self[key] for key in self]

    def items(self):
        return [(key, self[key]) for key in self]

    # Without an own __iter__ CPython copies the raw values in dict(d) and {**d}.
    def __iter__(self):
        return super().__iter__()


def _substitute_env(value: Any) -> Any:
    """Recursively substitute ENV variable references in config values.

    A string starting with '$' is replaced by the environment variable of that name,
    '$$' at the start stands for a literal '$'
    and so does a '$' alone. An unset variable in a mapping is
    reported when the value is read, see _EnvDict.

    Raises:
        ConfigError: If an unset variable is referenced directly from a list.
    """
    if isinstance(value, str):
        if value.startswith("$$"):
            return value[1:]
        if value.startswith("$") and len(value) > 1:
            env_value = os.environ.get(value[1:])
            return _MissingEnv(value[1:]) if env_value is None else env_value
        return value
    if isinstance(value, dict):
        result = {k: _substitute_env(v) for k, v in value.items()}
        missing = any(isinstance(v, _MissingEnv) for v in result.values())
        return _EnvDict(result) if missing else result
    if isinstance(value, list):
        items = [_substitute_env(item) for item in value]
        for item in items:
            if isinstance(item, _MissingEnv):
                raise item.error()
        return items
    return value


def missing_env_vars(config: Any) -> list[str]:
    """Return sorted names of unset environment variables referenced in the config.

    Args:
        config: Configuration dict as returned by load_config().
    """
    names: set[str] = set()
    if isinstance(config, dict):
        for value in dict.values(config):
            if isinstance(value, _MissingEnv):
                names.add(value.var_name)
            else:
                names.update(missing_env_vars(value))
    elif isinstance(config, list):
        for item in config:
            names.update(missing_env_vars(item))
    return sorted(names)


def load_config(path: str) -> dict:
    """Load YAML configuration from *path*, substituting ENV variables.

    Also loads a .env file from the current working directory if one exists.
    A variable that is not set does not fail here: ConfigError is raised when
    something reads the value, so commands work without variables they don't need.

    Args:
        path: Path to the YAML configuration file.

    Returns:
        Parsed and ENV-substituted configuration as a dict.

    Raises:
        ConfigError: If the file cannot be read or is not valid YAML.
    """
    config_path = Path(path)

    # Load .env from the config file's directory first, then fall back to CWD.
    load_dotenv(config_path.parent / ".env", override=False)
    load_dotenv(override=False)
    if not config_path.exists():
        raise ConfigError(f"Configuration file not found: {path}")

    try:
        with config_path.open("r", encoding="utf-8") as fh:
            raw = yaml.safe_load(fh)
    except yaml.YAMLError as exc:
        raise ConfigError(f"Failed to parse YAML configuration: {exc}") from exc

    if not isinstance(raw, dict):
        raise ConfigError(
            f"Configuration file must contain a YAML mapping, got: {type(raw).__name__}"
        )

    return _substitute_env(raw)


def validate_config(config: dict, config_dir: Path | None = None) -> None:
    """Validate the loaded configuration.

    Checks:
    - Sections 'sources' and 'site' exist.
    - In 'sources.tables' exactly one table has 'main: true'.
    - Every table with an 'id' has a 'gid' too; a 'transform' script exists on disk.
    - For each 'docs' entry: required attributes 'transform' and 'output' are present.

    Args:
        config: Configuration dict as returned by load_config().
        config_dir: Directory of the config file; relative paths in the config
            are resolved against it. Defaults to CWD.

    Raises:
        ConfigError: If any validation check fails.
    """
    base = (config_dir or Path(".")).resolve()

    def resolve(p: str) -> Path:
        return (base / p).resolve()

    # Check required top-level sections
    if "sources" not in config:
        raise ConfigError("Missing required section 'sources' in configuration")
    if "site" not in config:
        raise ConfigError("Missing required section 'site' in configuration")

    if not config["site"].get("title"):
        raise ConfigError("Missing required attribute 'title' in 'site'")

    sources = config["sources"]

    # Validate sources.tables
    tables = sources.get("tables") or {}
    main_tables = [name for name, tbl in tables.items() if tbl.get("main") is True]

    if len(main_tables) == 0:
        raise ConfigError(
            "Configuration must have exactly one table with 'main: true' in 'sources.tables', "
            "but none was found"
        )
    if len(main_tables) > 1:
        raise ConfigError(
            f"Configuration must have exactly one table with 'main: true' in 'sources.tables', "
            f"but found {len(main_tables)}: {', '.join(main_tables)}"
        )

    # 'id' and 'transform' are optional: a table may already be in the database.
    for name, tbl in tables.items():
        if tbl.get("id") and "gid" not in tbl:
            raise ConfigError(f"Table '{name}' has 'id' but is missing attribute 'gid'")
        transform = tbl.get("transform")
        if not transform:
            continue
        script_path = resolve(transform)
        if not script_path.exists():
            raise ConfigError(f"Transform script for table '{name}' does not exist: {script_path}")

    # Validate docs entries
    docs = sources.get("docs") or {}
    for name, doc in docs.items():
        if not isinstance(doc, dict):
            raise ConfigError(f"docs entry '{name}' must be a mapping")
        if "transform" not in doc:
            raise ConfigError(f"docs entry '{name}' is missing required attribute 'transform'")
        if "output" not in doc:
            raise ConfigError(f"docs entry '{name}' is missing required attribute 'output'")
        transform = doc.get("transform")
        if transform:
            script_path = resolve(transform)
            if not script_path.exists():
                raise ConfigError(
                    f"Transform script for doc '{name}' does not exist: {script_path}"
                )
