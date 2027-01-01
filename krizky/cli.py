"""Click CLI entry point for krizky."""

import importlib.metadata
import logging
import shlex
import tempfile
import traceback
from pathlib import Path
from types import TracebackType

import click

from krizky.config import ConfigError, load_config, missing_env_vars, validate_config
from krizky.scaffold import ExistingFilesError, ScaffoldError, create_project, needs_krizky

logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")


# ---------------------------------------------------------------------------
# CLI definition
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Error reporting for `krizky build site`
# ---------------------------------------------------------------------------


def _plugin_module_names(config_dir: Path) -> set[str]:
    """Return top-level module names of registered plugins (without loading them)."""
    names = {p.stem for p in (config_dir / "plugins").glob("*.py")}
    for ep in importlib.metadata.entry_points(group="krizky"):
        names.add(ep.module.split(".")[0])
    return names


def _find_plugin_in_traceback(tb: TracebackType | None, plugin_modules: set[str]) -> str | None:
    """Return the plugin of the innermost traceback frame, or None if there is none."""
    found = None
    while tb is not None:
        module = str(tb.tb_frame.f_globals.get("__name__", ""))
        top = module.split(".")[0]
        if top in plugin_modules:
            found = top
        tb = tb.tb_next
    return found


def _format_error_line(exc: BaseException, plugin: str | None) -> str:
    """Format a one-line error message, prefixed by the plugin name if known."""
    prefix = f"{plugin}: " if plugin else ""
    return f"ERROR: {prefix}{type(exc).__name__}: {exc}"


class _KrizkyGroup(click.Group):
    """Root group that reports ConfigError from any command, plugin ones included.

    A missing environment variable is found only when a command reads the value.
    """

    def invoke(self, ctx: click.Context):
        try:
            return super().invoke(ctx)
        except ConfigError as exc:
            click.echo(click.style(f"ERROR: {exc.message}", fg="red"))
            raise SystemExit(1) from None


@click.group(cls=_KrizkyGroup)
@click.option(
    "--config",
    default="config.yaml",
    show_default=True,
    help="Path to the YAML configuration file.",
)
@click.pass_context
def cli(ctx: click.Context, config: str) -> None:
    """krizky — static site generator from Google Sheets, Docs and Drive."""
    ctx.ensure_object(dict)
    ctx.obj["config"] = config


# ---------------------------------------------------------------------------
# validate
# ---------------------------------------------------------------------------


@cli.command()
@click.pass_context
def validate(ctx: click.Context) -> None:
    """Validate the configuration file."""
    config_path: str = ctx.obj["config"]
    try:
        config = load_config(config_path)
        validate_config(config, config_dir=Path(config_path).parent)
    except ConfigError as exc:
        click.echo(click.style(f"ERROR: {exc.message}", fg="red"))
        raise SystemExit(1) from None
    except Exception as exc:
        click.echo(click.style(f"ERROR: {exc}", fg="red"))
        raise SystemExit(1) from None

    if missing := missing_env_vars(config):
        click.echo(
            click.style(
                f"WARNING: Environment variables not set: {', '.join(missing)}. "
                "Commands that need them will fail.",
                fg="yellow",
            )
        )
    click.echo(click.style("OK: Configuration is valid.", fg="green"))


# ---------------------------------------------------------------------------
# init
# ---------------------------------------------------------------------------


@cli.command()
@click.argument("directory", default=".", type=click.Path(file_okay=False))
def init(directory: str) -> None:
    """Create a small working site in DIRECTORY (default: current dir).

    Existing files are never overwritten. The output is in Czech, like the sample site.
    """
    try:
        kept = create_project(Path(directory))
    except ExistingFilesError as exc:
        click.echo(
            click.style(
                "CHYBA: Tyhle soubory už ve složce jsou a příkaz by je přepsal:\n"
                + "".join(f"  {name}\n" for name in exc.files)
                + "Nic se nezměnilo. Zvolte jinou složku, třeba: krizky init novy-web",
                fg="red",
            )
        )
        raise SystemExit(1) from None
    except (ScaffoldError, OSError) as exc:
        click.echo(click.style(f"CHYBA: Projekt se nepodařilo vytvořit. {exc}", fg="red"))
        raise SystemExit(1) from None

    click.echo(click.style("Hotovo. Vznikl ukázkový web o studánkách.", fg="green"))
    for name in kept:
        click.echo(f"Soubor {name} už existoval, zůstal beze změny.")

    steps = [
        ("Zkontrolujte nastavení:", "uv run krizky validate"),
        ("Sestavte web:", "uv run krizky build site"),
        ("Spusťte prohlížení:", "uv run python -m http.server 8000 --directory web"),
    ]
    if needs_krizky(Path(directory)):
        steps.insert(0, ("Přidejte krizky:", "uv add git+https://github.com/msgre/krizky"))
    if Path(directory).resolve() != Path.cwd():
        steps.insert(0, ("Vstupte do složky:", f"cd {shlex.quote(directory)}"))
    click.echo("\nCo dál? Příkazy vložte jeden po druhém:\n")
    for number, (label, command) in enumerate(steps, start=1):
        click.echo(f"  {number}. {label:<25}{command}")
    click.echo(
        "\nWeb pak najdete v prohlížeči na adrese http://localhost:8000\n"
        "Prohlížení ukončíte v terminálu klávesami Ctrl+C.\n\n"
        "Název webu změníte v souboru config.yaml. Je v něm i návod,\n"
        "jak připojit vlastní tabulku z Googlu."
    )


# ---------------------------------------------------------------------------
# fetch group
# ---------------------------------------------------------------------------


@cli.group()
def fetch() -> None:
    """Fetch data from remote sources."""


@fetch.command("sources")
@click.option(
    "--transform", is_flag=True, default=False, help="Run transform scripts after fetching."
)
@click.pass_context
def fetch_sources(ctx: click.Context, transform: bool) -> None:
    """Download tables and documents from Google."""
    config_path = ctx.obj["config"]
    try:
        config = load_config(config_path)
        validate_config(config, config_dir=Path(config_path).parent)
    except ConfigError as exc:
        click.echo(click.style(f"ERROR: {exc.message}", fg="red"))
        raise SystemExit(1) from None

    from krizky.fetch import FetchError, TransformError
    from krizky.fetch import fetch_sources as _fetch_sources

    try:
        click.echo("Fetching sources...")
        config_dir = Path(config_path).parent
        _fetch_sources(config, config_dir=config_dir, transform=transform)
        click.echo(click.style("OK: Sources fetched successfully.", fg="green"))
    except (FetchError, TransformError) as exc:
        click.echo(click.style(f"ERROR: {exc}", fg="red"))
        raise SystemExit(1) from None


# ---------------------------------------------------------------------------
# build group
# ---------------------------------------------------------------------------


@cli.group(invoke_without_command=True)
@click.pass_context
def build(ctx: click.Context) -> None:
    """Build the site or photos, see the subcommands."""
    if ctx.invoked_subcommand is None:
        click.echo(
            click.style(
                "ERROR: 'krizky build' without a subcommand is not available. "
                "Run 'krizky build photos' (if you use krizky-photos) and 'krizky build site'.",
                fg="red",
            )
        )
        raise SystemExit(1)


def _dry_run_site(config: dict, config_dir: Path) -> None:
    """Build the site into a temporary directory and report how many files it has."""
    from krizky.site import build_site as _build_site

    output_dir = (config_dir / config["site"]["output"]).resolve()
    with tempfile.TemporaryDirectory(prefix="krizky-") as tmp:
        _build_site(config, config_dir=config_dir, output_dir=Path(tmp))
        files = [p.relative_to(tmp) for p in Path(tmp).rglob("*") if p.is_file()]
    new = sum(not (output_dir / f).exists() for f in files)
    click.echo(
        click.style(
            f"OK: Dry run, nothing written. The build would write {len(files)} files "
            f"to {output_dir}, {new} of them new.",
            fg="green",
        )
    )


@build.command("site")
@click.option(
    "--force",
    is_flag=True,
    default=False,
    help="Has no effect, the site is always rebuilt in full.",
)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Build into a temporary directory and report the result, keep the output as it is.",
)
@click.option(
    "--verbose",
    "-v",
    is_flag=True,
    default=False,
    help="Show debug info (resolved paths, loaded files, …) and full traceback on errors.",
)
@click.pass_context
def build_site(ctx: click.Context, force: bool, dry_run: bool, verbose: bool) -> None:
    """Generate HTML pages from existing database."""
    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    config_path = ctx.obj["config"]
    try:
        config = load_config(config_path)
        validate_config(config, config_dir=Path(config_path).parent)
    except ConfigError as exc:
        click.echo(click.style(f"ERROR: {exc.message}", fg="red"))
        raise SystemExit(1) from None

    if verbose:
        config_dir = Path(config_path).parent
        sources_output = (config_dir / config["sources"]["output"]).resolve()
        photos_dir = sources_output / "photos"
        click.echo(f"  config dir:      {config_dir}")
        click.echo(f"  sources output:  {sources_output}")
        click.echo(f"  photos dir:      {photos_dir}")
        click.echo(
            f"  cf_metadata:     {photos_dir / 'cf_metadata.json'} {'✓' if (photos_dir / 'cf_metadata.json').exists() else '✗ MISSING'}"
        )
        click.echo(
            f"  focal_points:    {photos_dir / 'focal_points.json'} {'✓' if (photos_dir / 'focal_points.json').exists() else '✗ MISSING'}"
        )

    from krizky.site import SiteError
    from krizky.site import build_site as _build_site

    try:
        click.echo("Building site...")
        if dry_run:
            _dry_run_site(config, Path(config_path).parent)
        else:
            _build_site(config, config_dir=Path(config_path).parent)
            click.echo(click.style("OK: Site built successfully.", fg="green"))
    except ConfigError:
        raise
    except SiteError as exc:
        click.echo(click.style(f"ERROR: {exc}", fg="red"))
        raise SystemExit(1) from None
    except Exception as exc:
        try:
            plugin = _find_plugin_in_traceback(
                exc.__traceback__, _plugin_module_names(Path(config_path).parent)
            )
        except Exception:
            plugin = None
        click.echo(click.style(_format_error_line(exc, plugin), fg="red"))
        if verbose:
            click.echo("".join(traceback.format_exception(exc)))
        else:
            click.echo("Run with -v / --verbose to see the full traceback.")
        raise SystemExit(1) from None


# ---------------------------------------------------------------------------
# Plugin hook: register_commands
# Allow installed (entry-point) plugins to add CLI commands.
# Local plugins/ dir is not loaded here — config_dir is not yet known.
# ---------------------------------------------------------------------------

from krizky.plugin_manager import get_plugin_manager as _get_pm  # noqa: E402

_get_pm().hook.register_commands(cli=cli)
