"""Tests for krizky.site module."""

import json
import sqlite3
from datetime import datetime
from pathlib import Path

import pytest

from krizky.hooks import hookimpl
from krizky.plugin_manager import get_plugin_manager
from krizky.render import page_path, render_config_str
from krizky.site import SiteError, _make_absolute_url, build_site

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_db(db_path: Path, records: list[dict], table: str = "data") -> None:
    """Create a SQLite DB with a single table populated from records."""
    if not records:
        return
    cols = list(records[0].keys())
    conn = sqlite3.connect(str(db_path))
    col_defs = ", ".join(f'"{c}" TEXT' for c in cols)
    conn.execute(f'CREATE TABLE IF NOT EXISTS "{table}" ({col_defs})')
    placeholders = ", ".join("?" for _ in cols)
    for rec in records:
        conn.execute(
            f'INSERT INTO "{table}" VALUES ({placeholders})',
            [rec.get(c) for c in cols],
        )
    conn.commit()
    conn.close()


def _make_template(tmp_path: Path, name: str, content: str) -> None:
    templates_dir = tmp_path / "templates"
    templates_dir.mkdir(exist_ok=True)
    (templates_dir / name).write_text(content, encoding="utf-8")


def _base_config(tmp_path: Path, pages: dict, extra_site: dict | None = None) -> dict:
    """Return a minimal config dict pointing at tmp_path."""
    site_cfg = {
        "title": "Test Site",
        "output": str(tmp_path / "output"),
        "templates": str(tmp_path / "templates"),
        "order_by": "rowid",
        "ordering": "asc",
        "pages": pages,
    }
    if extra_site:
        site_cfg.update(extra_site)
    return {
        "sources": {
            "output": str(tmp_path / "sources"),
            "database": "data.db",
            "tables": {"data": {"main": True}},
        },
        "site": site_cfg,
    }


def _setup(
    tmp_path: Path, records: list[dict], pages: dict, extra_site: dict | None = None
) -> dict:
    """Create DB + templates directories and return a config."""
    sources_dir = tmp_path / "sources"
    sources_dir.mkdir()
    _make_db(sources_dir / "data.db", records)
    (tmp_path / "templates").mkdir(exist_ok=True)
    (tmp_path / "output").mkdir(exist_ok=True)
    return _base_config(tmp_path, pages, extra_site)


# ---------------------------------------------------------------------------
# Unit tests for helpers
# ---------------------------------------------------------------------------


def test_page_path_first_page() -> None:
    assert page_path("/mista.html", 1) == "/mista.html"


def test_page_path_second_page() -> None:
    assert page_path("/mista.html", 2) == "/mista-2.html"


def test_page_path_deep_path() -> None:
    assert page_path("/items/mista.html", 3) == "/items/mista-3.html"


def test_render_config_str_simple() -> None:
    assert (
        render_config_str("/{{ record.slug }}.html", record={"slug": "my-slug"}) == "/my-slug.html"
    )


def test_render_config_str_multiple() -> None:
    result = render_config_str(
        "/{{ record.a }}/{{ record.b }}.html", record={"a": "foo", "b": "bar"}
    )
    assert result == "/foo/bar.html"


def test_render_config_str_missing_key() -> None:
    assert render_config_str("/{{ record.missing }}.html", record={}) == "/.html"


def test_render_config_str_cross_table() -> None:
    """Cross-table lookup via tables variable works in config strings."""
    tables = {"typy": {"kriz": {"nazev": "Kříž"}}}
    result = render_config_str(
        "{{ tables.typy[record.typ_slug].nazev }}",
        record={"typ_slug": "kriz"},
        tables=tables,
    )
    assert result == "Kříž"


# ---------------------------------------------------------------------------
# absolute_url helper
# ---------------------------------------------------------------------------


def test_absolute_url_joins_base_and_path() -> None:
    fn = _make_absolute_url("https://example.com")
    assert fn("/mista.html") == "https://example.com/mista.html"


def test_absolute_url_strips_trailing_slash_from_base() -> None:
    fn = _make_absolute_url("https://example.com/")
    assert fn("/foo") == "https://example.com/foo"


def test_absolute_url_normalizes_missing_leading_slash() -> None:
    fn = _make_absolute_url("https://example.com")
    assert fn("foo.html") == "https://example.com/foo.html"


def test_absolute_url_passes_through_absolute_url() -> None:
    fn = _make_absolute_url("https://example.com")
    assert fn("https://other.com/x") == "https://other.com/x"
    assert fn("http://other.com/x") == "http://other.com/x"
    assert fn("//cdn.example.com/x") == "//cdn.example.com/x"


def test_absolute_url_empty_path_returns_base() -> None:
    fn = _make_absolute_url("https://example.com")
    assert fn("") == "https://example.com"


def test_absolute_url_no_base_returns_path_as_is() -> None:
    fn = _make_absolute_url("")
    assert fn("/foo.html") == "/foo.html"
    assert fn("foo.html") == "/foo.html"


def test_absolute_url_and_site_base_url_in_template(tmp_path: Path) -> None:
    """Both site.base_url and absolute_url() are available in templates."""
    config = _setup(
        tmp_path,
        [{"slug": "a", "nazev": "First"}],
        {"home": {"path": "/index.html", "template": "index.html"}},
        extra_site={"base_url": "https://valasskenebe.cz"},
    )
    _make_template(
        tmp_path,
        "index.html",
        "{{ site.base_url }}|{{ absolute_url('/foo.html') }}",
    )

    build_site(config, config_dir=tmp_path)

    out = (tmp_path / "output" / "index.html").read_text(encoding="utf-8")
    assert out == "https://valasskenebe.cz|https://valasskenebe.cz/foo.html"


# ---------------------------------------------------------------------------
# test_simple_page
# ---------------------------------------------------------------------------


def test_simple_page(tmp_path: Path) -> None:
    """A simple page renders filtered records into the template."""
    records = [{"slug": "a", "nazev": "First"}, {"slug": "b", "nazev": "Second"}]
    config = _setup(
        tmp_path,
        records,
        {
            "all": {"path": "/all.html", "template": "all.html"},
        },
    )
    _make_template(tmp_path, "all.html", "{% for r in filtered %}{{ r.nazev }},{% endfor %}")

    build_site(config, config_dir=tmp_path)

    out = (tmp_path / "output" / "all.html").read_text(encoding="utf-8")
    assert "First," in out
    assert "Second," in out


# ---------------------------------------------------------------------------
# test_query_limit
# ---------------------------------------------------------------------------


def test_query_limit(tmp_path: Path) -> None:
    """A page with query.limit only includes the first N records."""
    records = [{"slug": str(i), "nazev": f"Item{i}"} for i in range(5)]
    config = _setup(
        tmp_path,
        records,
        {
            "homepage": {"path": "/index.html", "template": "index.html", "query": {"limit": 2}},
        },
    )
    _make_template(tmp_path, "index.html", "{{ filtered|length }}")

    build_site(config, config_dir=tmp_path)

    out = (tmp_path / "output" / "index.html").read_text(encoding="utf-8")
    assert out.strip() == "2"


# ---------------------------------------------------------------------------
# test_query_condition
# ---------------------------------------------------------------------------


def test_query_order_by(tmp_path: Path) -> None:
    """query.order_by a query.ordering přebijí globální nastavení."""
    records = [
        {"slug": "a", "val": "10"},
        {"slug": "b", "val": "30"},
        {"slug": "c", "val": "20"},
    ]
    config = _setup(
        tmp_path,
        records,
        {
            "page": {
                "path": "/page.html",
                "template": "page.html",
                "query": {"order_by": "val", "ordering": "desc", "limit": 2},
            },
        },
    )
    _make_template(tmp_path, "page.html", "{% for r in filtered %}{{ r.slug }}{% endfor %}")

    build_site(config, config_dir=tmp_path)

    out = (tmp_path / "output" / "page.html").read_text(encoding="utf-8")
    assert out == "bc"  # seřazeno desc dle val: 30→b, 20→c, limit 2


def test_query_condition(tmp_path: Path) -> None:
    """A page with query.condition filters to matching records."""
    records = [{"slug": "a", "typ": "kriz"}, {"slug": "b", "typ": "socha"}]
    config = _setup(
        tmp_path,
        records,
        {
            "krize": {
                "path": "/krize.html",
                "template": "krize.html",
                "query": {"condition": "typ = 'kriz'"},
            },
        },
    )
    _make_template(tmp_path, "krize.html", "{% for r in filtered %}{{ r.slug }},{% endfor %}")

    build_site(config, config_dir=tmp_path)

    out = (tmp_path / "output" / "krize.html").read_text(encoding="utf-8")
    assert "a," in out
    assert "b" not in out


# ---------------------------------------------------------------------------
# test_detail_page
# ---------------------------------------------------------------------------


def test_detail_page(tmp_path: Path) -> None:
    """detail: true generates one page per record, with {{ record }} in context."""
    records = [{"slug": "prvni", "nazev": "První"}, {"slug": "druhy", "nazev": "Druhý"}]
    config = _setup(
        tmp_path,
        records,
        {
            "detail": {
                "detail": True,
                "path": "/{{ record.slug }}.html",
                "template": "detail.html",
            },
        },
    )
    _make_template(tmp_path, "detail.html", "{{ record.nazev }}")

    build_site(config, config_dir=tmp_path)

    assert (tmp_path / "output" / "prvni.html").read_text(encoding="utf-8").strip() == "První"
    assert (tmp_path / "output" / "druhy.html").read_text(encoding="utf-8").strip() == "Druhý"


# ---------------------------------------------------------------------------
# test_category_page
# ---------------------------------------------------------------------------


def test_category_page(tmp_path: Path) -> None:
    """category: generates one page per unique category value."""
    records = [
        {"slug": "a", "typ": "kriz", "typ_slug": "kriz"},
        {"slug": "b", "typ": "kriz", "typ_slug": "kriz"},
        {"slug": "c", "typ": "socha", "typ_slug": "socha"},
    ]
    config = _setup(
        tmp_path,
        records,
        {
            "kategorie": {
                "category": "typ",
                "path": "/{{ category.slug }}.html",
                "template": "kat.html",
            },
        },
    )
    _make_template(
        tmp_path,
        "kat.html",
        "{{ category.value }}:{% for r in filtered %}{{ r.slug }},{% endfor %}",
    )

    build_site(config, config_dir=tmp_path)

    kriz = (tmp_path / "output" / "kriz.html").read_text(encoding="utf-8")
    socha = (tmp_path / "output" / "socha.html").read_text(encoding="utf-8")
    assert kriz.startswith("kriz:")  # category.value
    assert "a," in kriz
    assert "b," in kriz
    assert "c" not in kriz
    assert socha.startswith("socha:")
    assert "c," in socha
    assert "a," not in socha
    assert "b," not in socha


# ---------------------------------------------------------------------------
# test_category_page_many
# ---------------------------------------------------------------------------


def test_category_page_many(tmp_path: Path) -> None:
    """many: true handles JSON-list category columns."""
    records = [
        {
            "slug": "a",
            "stitky": json.dumps(["priroda", "kamen"]),
            "stitky_slug": json.dumps({"priroda": "priroda", "kamen": "kamen"}),
        },
        {
            "slug": "b",
            "stitky": json.dumps(["priroda"]),
            "stitky_slug": json.dumps({"priroda": "priroda"}),
        },
        {
            "slug": "c",
            "stitky": json.dumps(["kamen"]),
            "stitky_slug": json.dumps({"kamen": "kamen"}),
        },
    ]
    config = _setup(
        tmp_path,
        records,
        {
            "stitky": {
                "category": "stitky",
                "many": True,
                "path": "/{{ category.slug }}.html",
                "template": "stitky.html",
            },
        },
    )
    _make_template(
        tmp_path,
        "stitky.html",
        "{{ category.value }}:{% for r in filtered %}{{ r.slug }},{% endfor %}",
    )

    build_site(config, config_dir=tmp_path)

    priroda = (tmp_path / "output" / "priroda.html").read_text(encoding="utf-8")
    kamen = (tmp_path / "output" / "kamen.html").read_text(encoding="utf-8")
    assert "priroda:" in priroda  # category.value
    assert "a," in priroda
    assert "b," in priroda
    assert "c" not in priroda
    assert "kamen:" in kamen
    assert "a," in kamen
    assert "c," in kamen
    assert "b" not in kamen


# ---------------------------------------------------------------------------
# test_pagination
# ---------------------------------------------------------------------------


def test_pagination(tmp_path: Path) -> None:
    """paginate_by splits records across multiple numbered pages."""
    records = [{"slug": str(i), "nazev": f"Item{i}"} for i in range(5)]
    config = _setup(
        tmp_path,
        records,
        {
            "all": {"path": "/all.html", "template": "all.html"},
        },
        extra_site={"paginate_by": 2},
    )
    _make_template(
        tmp_path,
        "all.html",
        "{{ pagination.page }}/{{ pagination.total_pages }}:{% for r in filtered %}{{ r.slug }},{% endfor %}",
    )

    build_site(config, config_dir=tmp_path)

    p1 = (tmp_path / "output" / "all.html").read_text(encoding="utf-8")
    p2 = (tmp_path / "output" / "all-2.html").read_text(encoding="utf-8")
    p3 = (tmp_path / "output" / "all-3.html").read_text(encoding="utf-8")
    assert p1.startswith("1/3:")
    assert p2.startswith("2/3:")
    assert p3.startswith("3/3:")


def test_pagination_nav_urls(tmp_path: Path) -> None:
    """Paginated pages expose correct pagination.prev_url/next_url context variables."""
    records = [{"slug": str(i)} for i in range(4)]
    config = _setup(
        tmp_path,
        records,
        {
            "all": {"path": "/all.html", "template": "all.html"},
        },
        extra_site={"paginate_by": 2},
    )
    _make_template(
        tmp_path, "all.html", "prev={{ pagination.prev_url }},next={{ pagination.next_url }}"
    )

    build_site(config, config_dir=tmp_path)

    p1 = (tmp_path / "output" / "all.html").read_text(encoding="utf-8")
    p2 = (tmp_path / "output" / "all-2.html").read_text(encoding="utf-8")
    assert p1 == "prev=None,next=/all-2.html"
    assert p2 == "prev=/all.html,next=None"


def test_pagination_disabled_per_page(tmp_path: Path) -> None:
    """paginate: false on a page disables global pagination for that page."""
    records = [{"slug": str(i)} for i in range(4)]
    config = _setup(
        tmp_path,
        records,
        {
            "all": {"path": "/all.html", "template": "all.html", "paginate": False},
        },
        extra_site={"paginate_by": 2},
    )
    _make_template(tmp_path, "all.html", "{{ filtered|length }}")

    build_site(config, config_dir=tmp_path)

    out = (tmp_path / "output" / "all.html").read_text(encoding="utf-8")
    assert out.strip() == "4"
    assert not (tmp_path / "output" / "all-2.html").exists()


# ---------------------------------------------------------------------------
# test_tables_context
# ---------------------------------------------------------------------------


def test_tables_context(tmp_path: Path) -> None:
    """tables.X is available in template context."""
    sources_dir = tmp_path / "sources"
    sources_dir.mkdir()
    _make_db(sources_dir / "data.db", [{"slug": "a", "nazev": "A"}], table="data")
    _make_db(sources_dir / "data.db", [{"key": "claim", "value": "Motto"}], table="snippets")
    # Re-open to add second table to same DB
    conn = sqlite3.connect(str(sources_dir / "data.db"))
    conn.execute('CREATE TABLE IF NOT EXISTS "snippets" ("key" TEXT, "value" TEXT)')
    conn.execute('INSERT INTO "snippets" VALUES (?, ?)', ("claim", "Motto"))
    conn.commit()
    conn.close()

    (tmp_path / "templates").mkdir(exist_ok=True)
    (tmp_path / "output").mkdir(exist_ok=True)

    config = {
        "sources": {
            "output": str(sources_dir),
            "database": "data.db",
            "tables": {
                "data": {"main": True},
                "snippets": {"key": "key"},
            },
        },
        "site": {
            "output": str(tmp_path / "output"),
            "templates": str(tmp_path / "templates"),
            "order_by": "rowid",
            "ordering": "asc",
            "pages": {
                "all": {"path": "/all.html", "template": "all.html"},
            },
        },
    }
    _make_template(tmp_path, "all.html", "{{ tables.snippets.claim.value }}")

    build_site(config, config_dir=tmp_path)

    out = (tmp_path / "output" / "all.html").read_text(encoding="utf-8")
    assert "Motto" in out


# ---------------------------------------------------------------------------
# test_docs_context
# ---------------------------------------------------------------------------


def test_docs_context(tmp_path: Path) -> None:
    """docs.X is available in template context as string content."""
    sources_dir = tmp_path / "sources"
    sources_dir.mkdir()
    _make_db(sources_dir / "data.db", [{"slug": "a"}])
    doc_out = sources_dir / "docs" / "uvod" / "transformed"
    doc_out.mkdir(parents=True)
    (doc_out / "uvod.md").write_text("Hello world", encoding="utf-8")

    (tmp_path / "templates").mkdir()
    (tmp_path / "output").mkdir()

    config = {
        "sources": {
            "output": str(sources_dir),
            "database": "data.db",
            "tables": {"data": {"main": True}},
            "docs": {
                "uvod": {"id": "x", "transform": "x.sh", "output": "uvod.md"},
            },
        },
        "site": {
            "output": str(tmp_path / "output"),
            "templates": str(tmp_path / "templates"),
            "order_by": "rowid",
            "ordering": "asc",
            "pages": {
                "all": {"path": "/all.html", "template": "all.html"},
            },
        },
    }
    _make_template(tmp_path, "all.html", "{{ docs.uvod }}")

    build_site(config, config_dir=tmp_path)

    out = (tmp_path / "output" / "all.html").read_text(encoding="utf-8")
    assert "Hello world" in out


# ---------------------------------------------------------------------------
# test_assets_copied
# ---------------------------------------------------------------------------


def test_assets_copied(tmp_path: Path) -> None:
    """Assets directory is copied into the output directory."""
    records = [{"slug": "a"}]
    config = _setup(
        tmp_path,
        records,
        {
            "all": {"path": "/all.html", "template": "all.html"},
        },
        extra_site={"assets": str(tmp_path / "assets")},
    )
    _make_template(tmp_path, "all.html", "ok")

    assets = tmp_path / "assets"
    assets.mkdir()
    (assets / "style.css").write_text("body{}", encoding="utf-8")

    build_site(config, config_dir=tmp_path)

    assert (tmp_path / "output" / "assets" / "style.css").exists()


# ---------------------------------------------------------------------------
# test_build_context
# ---------------------------------------------------------------------------


def test_build_assets_url_in_template(tmp_path: Path) -> None:
    """build.assets_url from site config is available in templates."""
    records = [{"slug": "a"}]
    config = _setup(
        tmp_path,
        records,
        {
            "all": {"path": "/all.html", "template": "all.html"},
        },
        extra_site={"assets_url": "/static/assets"},
    )
    _make_template(tmp_path, "all.html", "{{ build.assets_url }}")

    build_site(config, config_dir=tmp_path)

    out = (tmp_path / "output" / "all.html").read_text(encoding="utf-8")
    assert out == "/static/assets"


def test_build_assets_url_defaults_to_empty(tmp_path: Path) -> None:
    """build.assets_url defaults to empty string when not set in config."""
    records = [{"slug": "a"}]
    config = _setup(
        tmp_path,
        records,
        {
            "all": {"path": "/all.html", "template": "all.html"},
        },
    )
    _make_template(tmp_path, "all.html", "{{ build.assets_url }}")

    build_site(config, config_dir=tmp_path)

    out = (tmp_path / "output" / "all.html").read_text(encoding="utf-8")
    assert out == ""


def test_build_inline_css_in_template(tmp_path: Path) -> None:
    """build.inline_css contains the contents of assets/css/style.css."""
    records = [{"slug": "a"}]
    assets = tmp_path / "assets"
    (assets / "css").mkdir(parents=True)
    (assets / "css" / "style.css").write_text("body{color:red}", encoding="utf-8")
    config = _setup(
        tmp_path,
        records,
        {
            "all": {"path": "/all.html", "template": "all.html"},
        },
        extra_site={"assets": str(assets)},
    )
    _make_template(tmp_path, "all.html", "{{ build.inline_css }}")

    build_site(config, config_dir=tmp_path)

    out = (tmp_path / "output" / "all.html").read_text(encoding="utf-8")
    assert out == "body{color:red}"


def test_build_inline_css_empty_when_file_missing(tmp_path: Path) -> None:
    """build.inline_css is empty string when assets/css/style.css does not exist."""
    records = [{"slug": "a"}]
    config = _setup(
        tmp_path,
        records,
        {
            "all": {"path": "/all.html", "template": "all.html"},
        },
    )
    _make_template(tmp_path, "all.html", "{{ build.inline_css }}")

    build_site(config, config_dir=tmp_path)

    out = (tmp_path / "output" / "all.html").read_text(encoding="utf-8")
    assert out == ""


def test_build_last_update_in_template(tmp_path: Path) -> None:
    """build.last_update is a datetime object representing the build time."""
    before = datetime.now()
    records = [{"slug": "a"}]
    config = _setup(
        tmp_path,
        records,
        {
            "all": {"path": "/all.html", "template": "all.html"},
        },
    )
    _make_template(tmp_path, "all.html", "{{ build.last_update.year }}")

    build_site(config, config_dir=tmp_path)

    after = datetime.now()
    out = (tmp_path / "output" / "all.html").read_text(encoding="utf-8")
    assert out == str(before.year)
    assert before.year == after.year


# ---------------------------------------------------------------------------
# test_site_context
# ---------------------------------------------------------------------------


def test_site_title_jinja2_from_table(tmp_path: Path) -> None:
    """site.title a site.description mohou být Jinja2 šablony odkazující na tables."""
    records = [{"slug": "a", "nazev": "Valašské nebe", "popis": "Popis webu"}]
    sources_dir = tmp_path / "sources"
    sources_dir.mkdir(exist_ok=True)
    _make_db(sources_dir / "data.db", records)
    (tmp_path / "templates").mkdir(exist_ok=True)
    (tmp_path / "output").mkdir(exist_ok=True)
    config = {
        "sources": {
            "output": str(sources_dir),
            "database": "data.db",
            "tables": {"data": {"main": True, "key": "slug"}},
        },
        "site": {
            "title": "{{ tables.data.a.nazev }}",
            "description": "{{ tables.data.a.popis }}",
            "output": str(tmp_path / "output"),
            "templates": str(tmp_path / "templates"),
            "pages": {"all": {"path": "/all.html", "template": "all.html"}},
        },
    }
    _make_template(tmp_path, "all.html", "{{ site.title }}|{{ site.description }}")

    build_site(config, config_dir=tmp_path)

    out = (tmp_path / "output" / "all.html").read_text(encoding="utf-8")
    assert out == "Valašské nebe|Popis webu"


def test_site_object_in_template(tmp_path: Path) -> None:
    """site.title, site.description and site.language are available in templates."""
    records = [{"slug": "a"}]
    config = _setup(
        tmp_path,
        records,
        {
            "all": {"path": "/all.html", "template": "all.html"},
        },
        extra_site={"description": "About us", "language": "cs"},
    )
    _make_template(
        tmp_path, "all.html", "{{ site.title }}|{{ site.description }}|{{ site.language }}"
    )

    build_site(config, config_dir=tmp_path)

    out = (tmp_path / "output" / "all.html").read_text(encoding="utf-8")
    assert out == "Test Site|About us|cs"


def test_page_name_in_context(tmp_path: Path) -> None:
    """page_name obsahuje klíč aktuální stránky z config pages."""
    records = [{"slug": "a"}]
    config = _setup(
        tmp_path,
        records,
        {
            "vsechna_mista": {"path": "/mista.html", "template": "page.html"},
        },
    )
    _make_template(tmp_path, "page.html", "{{ page_name }}")

    build_site(config, config_dir=tmp_path)

    out = (tmp_path / "output" / "mista.html").read_text(encoding="utf-8")
    assert out == "vsechna_mista"


def test_pages_context(tmp_path: Path) -> None:
    """pages namespace maps page name to its configured path."""
    records = [{"slug": "a"}]
    config = _setup(
        tmp_path,
        records,
        {
            "home": {"path": "/index.html", "template": "page.html"},
            "mista": {"path": "/vsechna-mista.html", "template": "page.html"},
        },
    )
    _make_template(tmp_path, "page.html", "{{ page_urls.home }}|{{ page_urls.mista }}")

    build_site(config, config_dir=tmp_path)

    out = (tmp_path / "output" / "index.html").read_text(encoding="utf-8")
    assert out == "/index.html|/vsechna-mista.html"


def test_site_title_page_override(tmp_path: Path) -> None:
    """Page-level title is available as site.page_title; site.title stays global."""
    records = [{"slug": "a"}]
    config = _setup(
        tmp_path,
        records,
        {
            "all": {"path": "/all.html", "template": "all.html", "title": "Page Title"},
        },
    )
    _make_template(tmp_path, "all.html", "{{ site.page_title }}|{{ site.title }}")

    build_site(config, config_dir=tmp_path)

    out = (tmp_path / "output" / "all.html").read_text(encoding="utf-8")
    assert out == "Page Title|Test Site"


def test_site_page_title_fallback(tmp_path: Path) -> None:
    """site.page_title falls back to site.title when no page-level title is defined."""
    records = [{"slug": "a"}]
    config = _setup(
        tmp_path,
        records,
        {
            "all": {"path": "/all.html", "template": "all.html"},
        },
    )
    _make_template(tmp_path, "all.html", "{{ site.page_title }}")

    build_site(config, config_dir=tmp_path)

    out = (tmp_path / "output" / "all.html").read_text(encoding="utf-8")
    assert out == "Test Site"


def test_site_title_detail_substitution(tmp_path: Path) -> None:
    """site.page_title is substituted per record on detail pages; site.title stays global."""
    records = [{"slug": "prvni", "name": "První záznam"}, {"slug": "druhy", "name": "Druhý záznam"}]
    config = _setup(
        tmp_path,
        records,
        {
            "detail": {
                "detail": True,
                "path": "/{{ record.slug }}.html",
                "template": "detail.html",
                "title": "Detail: {{ record.name }}",
            },
        },
    )
    _make_template(tmp_path, "detail.html", "{{ site.page_title }}|{{ site.title }}")

    build_site(config, config_dir=tmp_path)

    assert (tmp_path / "output" / "prvni.html").read_text(
        encoding="utf-8"
    ) == "Detail: První záznam|Test Site"
    assert (tmp_path / "output" / "druhy.html").read_text(
        encoding="utf-8"
    ) == "Detail: Druhý záznam|Test Site"


def test_site_language_page_override(tmp_path: Path) -> None:
    """Page-level language overrides site.language in the template context."""
    records = [{"slug": "a"}]
    config = _setup(
        tmp_path,
        records,
        {
            "all": {"path": "/all.html", "template": "all.html", "language": "en"},
        },
        extra_site={"language": "cs"},
    )
    _make_template(tmp_path, "all.html", "{{ site.language }}")

    build_site(config, config_dir=tmp_path)

    out = (tmp_path / "output" / "all.html").read_text(encoding="utf-8")
    assert out == "en"


def test_site_description_page_override(tmp_path: Path) -> None:
    """Page-level description is in site.page_description; empty value falls back to site.description."""
    records = [
        {"slug": "a", "popis": "Popis záznamu"},
        {"slug": "b", "popis": ""},  # prázdný → fallback na site
    ]
    config = _setup(
        tmp_path,
        records,
        {
            "detail": {
                "detail": True,
                "path": "/{{ record.slug }}.html",
                "template": "detail.html",
                "description": "{{ record.popis }}",
            },
        },
        extra_site={"description": "Výchozí popis"},
    )
    _make_template(tmp_path, "detail.html", "{{ site.page_description }}|{{ site.description }}")

    build_site(config, config_dir=tmp_path)

    assert (tmp_path / "output" / "a.html").read_text(
        encoding="utf-8"
    ) == "Popis záznamu|Výchozí popis"
    assert (tmp_path / "output" / "b.html").read_text(
        encoding="utf-8"
    ) == "Výchozí popis|Výchozí popis"


def test_site_description_optional(tmp_path: Path) -> None:
    """site.description defaults to empty string when not set."""
    records = [{"slug": "a"}]
    config = _setup(
        tmp_path,
        records,
        {
            "all": {"path": "/all.html", "template": "all.html"},
        },
    )
    _make_template(tmp_path, "all.html", "{{ site.description }}")

    build_site(config, config_dir=tmp_path)

    out = (tmp_path / "output" / "all.html").read_text(encoding="utf-8")
    assert out == ""


# ---------------------------------------------------------------------------
# test_missing_database_raises
# ---------------------------------------------------------------------------


def test_missing_database_raises(tmp_path: Path) -> None:
    """build_site raises SiteError when the database file does not exist."""
    (tmp_path / "sources").mkdir()
    (tmp_path / "templates").mkdir()
    (tmp_path / "output").mkdir()
    config = _base_config(tmp_path, {})

    with pytest.raises(SiteError, match="Database not found"):
        build_site(config, config_dir=tmp_path)


# ---------------------------------------------------------------------------
# test_missing_template_raises
# ---------------------------------------------------------------------------


def test_missing_template_raises(tmp_path: Path) -> None:
    """build_site raises SiteError when a required template does not exist."""
    records = [{"slug": "a"}]
    config = _setup(
        tmp_path,
        records,
        {
            "all": {"path": "/all.html", "template": "nonexistent.html"},
        },
    )

    with pytest.raises(SiteError, match="Template not found"):
        build_site(config, config_dir=tmp_path)


# ---------------------------------------------------------------------------
# test_json_column_parsed
# ---------------------------------------------------------------------------


def test_json_column_parsed(tmp_path: Path) -> None:
    """JSON string columns are automatically parsed to Python objects in context."""
    records = [{"slug": "a", "tags": json.dumps(["x", "y"])}]
    config = _setup(
        tmp_path,
        records,
        {
            "all": {"path": "/all.html", "template": "all.html"},
        },
    )
    _make_template(
        tmp_path, "all.html", "{% for r in filtered %}{{ r.tags|join(',') }}{% endfor %}"
    )

    build_site(config, config_dir=tmp_path)

    out = (tmp_path / "output" / "all.html").read_text(encoding="utf-8")
    assert out.strip() == "x,y"


# ---------------------------------------------------------------------------
# test_ordering
# ---------------------------------------------------------------------------


def test_ordering_desc(tmp_path: Path) -> None:
    """ordering: desc returns records in reverse rowid order."""
    records = [{"slug": "a"}, {"slug": "b"}, {"slug": "c"}]
    config = _setup(
        tmp_path,
        records,
        {
            "all": {"path": "/all.html", "template": "all.html"},
        },
        extra_site={"order_by": "rowid", "ordering": "desc"},
    )
    _make_template(tmp_path, "all.html", "{% for r in filtered %}{{ r.slug }}{% endfor %}")

    build_site(config, config_dir=tmp_path)

    out = (tmp_path / "output" / "all.html").read_text(encoding="utf-8")
    assert out == "cba"


# ---------------------------------------------------------------------------
# test_copy_plugin_assets_hook
# ---------------------------------------------------------------------------


class _AssetsPlugin:
    def __init__(self, project_asset: Path | None = None) -> None:
        self.events: list[str] = []
        self.calls: list[dict] = []
        self.asset_seen: bool | None = None
        self._project_asset = project_asset

    @hookimpl
    def copy_plugin_assets(self, output_dir, config, config_dir):
        self.events.append("copy_plugin_assets")
        self.calls.append({"output_dir": output_dir, "config": config, "config_dir": config_dir})
        if self._project_asset is not None:
            self.asset_seen = (output_dir / self._project_asset).is_file()

    @hookimpl
    def after_page_written(self, page_cfg, html_path, output_dir, records, config):
        self.events.append("after_page_written")


def _multi_page_config(tmp_path: Path, extra_site: dict | None = None) -> dict:
    config = _setup(
        tmp_path,
        [{"slug": "a"}, {"slug": "b"}, {"slug": "c"}],
        {
            "all": {"path": "/all.html", "template": "all.html"},
            "det": {"path": "/{{ record.slug }}.html", "template": "det.html", "type": "detail"},
        },
        extra_site=extra_site,
    )
    _make_template(tmp_path, "all.html", "x")
    _make_template(tmp_path, "det.html", "y")
    return config


def test_copy_plugin_assets_called_once_with_args(tmp_path: Path) -> None:
    config = _multi_page_config(tmp_path)
    plugin = _AssetsPlugin()
    pm = get_plugin_manager(tmp_path)
    pm.register(plugin)

    build_site(config, config_dir=tmp_path, pm=pm)

    assert plugin.events.count("after_page_written") > 1
    assert len(plugin.calls) == 1
    call = plugin.calls[0]
    assert call["output_dir"] == (tmp_path / config["site"]["output"]).resolve()
    assert call["config"] is config
    assert call["config_dir"] == tmp_path


def test_copy_plugin_assets_runs_before_first_page(tmp_path: Path) -> None:
    config = _multi_page_config(tmp_path)
    plugin = _AssetsPlugin()
    pm = get_plugin_manager(tmp_path)
    pm.register(plugin)

    build_site(config, config_dir=tmp_path, pm=pm)

    assert plugin.events[0] == "copy_plugin_assets"
    assert plugin.events.count("copy_plugin_assets") == 1


def test_copy_plugin_assets_runs_after_project_assets(tmp_path: Path) -> None:
    assets = tmp_path / "assets" / "css"
    assets.mkdir(parents=True)
    (assets / "style.css").write_text("body{}", encoding="utf-8")
    config = _multi_page_config(tmp_path, extra_site={"assets": str(tmp_path / "assets")})
    plugin = _AssetsPlugin(project_asset=Path("assets/css/style.css"))
    pm = get_plugin_manager(tmp_path)
    pm.register(plugin)

    build_site(config, config_dir=tmp_path, pm=pm)

    assert plugin.asset_seen is True


# ---------------------------------------------------------------------------
# Paths: empty values, collisions, directories
# ---------------------------------------------------------------------------

_BOOKS = [
    {"nazev": "Kytice", "isbn": "80-01", "zanr": "poezie", "zanr_slug": "poezie"},
    {"nazev": "Babička", "isbn": "80-02", "zanr": "próza", "zanr_slug": "proza"},
    {"nazev": "Máj", "isbn": "80-03", "zanr": "poezie", "zanr_slug": "poezie"},
]


def _build(tmp_path: Path, records: list[dict], pages: dict, body: str = "{{ filtered|length }}"):
    config = _setup(tmp_path, records, pages)
    _make_template(tmp_path, "t.html", body)
    build_site(config, tmp_path)
    return tmp_path / "output"


@pytest.mark.parametrize("path", ["/{{ record.slug }}.html", "/kniha-{{ record.nazev_x }}.html"])
def test_missing_value_in_detail_path(tmp_path: Path, path: str) -> None:
    with pytest.raises(SiteError, match=r"page 'kniha', record nazev='Kytice'.*is empty"):
        _build(tmp_path, _BOOKS, {"kniha": {"detail": True, "path": path, "template": "t.html"}})


def test_empty_category_slug_in_path(tmp_path: Path) -> None:
    books = [{**_BOOKS[0], "zanr_slug": ""}]
    pages = {
        "zanr": {"category": "zanr", "path": "/{{ category.slug }}.html", "template": "t.html"}
    }
    with pytest.raises(SiteError, match=r"page 'zanr', category 'poezie'"):
        _build(tmp_path, books, pages)


def test_optional_part_of_path(tmp_path: Path) -> None:
    path = "/{% if record.dil %}{{ record.dil }}-{% endif %}{{ record.isbn }}.html"
    out = _build(tmp_path, _BOOKS, {"k": {"detail": True, "path": path, "template": "t.html"}})
    assert (out / "80-01.html").exists()


def test_two_records_with_the_same_path(tmp_path: Path) -> None:
    pages = {
        "k": {"detail": True, "path": "/{{ record.zanr_slug }}.html", "template": "t.html"},
    }
    with pytest.raises(SiteError, match=r"'/poezie.html' is used twice.*Kytice.*Máj"):
        _build(tmp_path, _BOOKS, pages)


def test_two_pages_with_the_same_path(tmp_path: Path) -> None:
    pages = {
        "a": {"path": "/a/", "template": "t.html"},
        "b": {"path": "/a/index.html", "template": "t.html"},
    }
    with pytest.raises(SiteError, match=r"'/a/index.html' is used twice.*page 'a'.*page 'b'"):
        _build(tmp_path, _BOOKS, pages)


def test_directory_paths(tmp_path: Path) -> None:
    """A trailing slash means index.html in a directory, next pages get a subdirectory."""
    pages = {
        "katalog": {"path": "/katalog/", "template": "t.html", "paginate_by": 2},
        "kniha": {"detail": True, "path": "/kniha/{{ record.isbn }}/", "template": "t.html"},
        "zanr": {"category": "zanr", "path": "/z/{{ category.slug }}/", "template": "t.html"},
    }
    seen = []

    class _Recorder:
        @hookimpl
        def after_page_written(self, page_cfg, html_path, output_dir, records, config):
            seen.append(html_path)

    pm = get_plugin_manager(tmp_path)
    pm.register(_Recorder())
    config = _setup(tmp_path, _BOOKS, pages)
    body = "{% if pagination %}{{ pagination.next_url }}|{{ pagination.prev_url }}{% endif %}"
    _make_template(tmp_path, "t.html", body)
    build_site(config, tmp_path, pm=pm)

    out = tmp_path / "output"
    assert (out / "katalog" / "index.html").read_text() == "/katalog/2/|None"
    assert (out / "katalog" / "2" / "index.html").read_text() == "None|/katalog/"
    assert (out / "kniha" / "80-01" / "index.html").exists()
    assert (out / "z" / "proza" / "index.html").exists()
    assert "/katalog/index.html" in seen
    assert "/kniha/80-01/index.html" in seen


def test_file_from_earlier_build_in_the_way(tmp_path: Path) -> None:
    (tmp_path / "output").mkdir()
    (tmp_path / "output" / "katalog").write_text("old")
    with pytest.raises(SiteError, match=r"page 'katalog'.*in the way"):
        _build(tmp_path, _BOOKS, {"katalog": {"path": "/katalog/", "template": "t.html"}})


# ---------------------------------------------------------------------------
# XML escaping, titles that are not text, views
# ---------------------------------------------------------------------------


def test_xml_template_is_escaped(tmp_path: Path) -> None:
    config = _setup(
        tmp_path,
        [{"nazev": "Simon & Garfunkel <živě>"}],
        {"sitemap": {"path": "/sitemap.xml", "template": "sitemap.xml"}},
    )
    _make_template(tmp_path, "sitemap.xml", "<u>{{ filtered[0].nazev }}</u>")
    build_site(config, tmp_path)
    xml = (tmp_path / "output" / "sitemap.xml").read_text(encoding="utf-8")
    assert xml == "<u>Simon &amp; Garfunkel &lt;živě&gt;</u>"


@pytest.mark.parametrize(("value", "expected"), [(2027, "2027"), (None, ""), ("a{{ x }}", "a1")])
def test_render_config_str_other_types(value: object, expected: str) -> None:
    assert render_config_str(value, x=1) == expected


def test_view_and_table_without_rowid(tmp_path: Path) -> None:
    pages = {
        "vse": {"path": "/vse.html", "template": "t.html"},
        "zanr": {"category": "zanr", "path": "/{{ category.slug }}.html", "template": "t.html"},
    }
    config = _setup(tmp_path, _BOOKS, pages)
    with sqlite3.connect(tmp_path / "sources" / "data.db") as conn:
        conn.execute("CREATE VIEW knihy AS SELECT * FROM data")
        conn.execute("CREATE TABLE staty (kod TEXT PRIMARY KEY, poradi INT) WITHOUT ROWID")
        conn.executemany("INSERT INTO staty VALUES (?, ?)", [("cz", 3), ("pl", 1), ("sk", 2)])
    conn.close()
    config["sources"]["tables"] = {
        "knihy": {"main": True},
        "staty": {"order_by": "poradi desc"},
    }
    _make_template(
        tmp_path, "t.html", "{{ filtered|length }} {{ tables.staty|map(attribute='kod')|join }}"
    )
    build_site(config, tmp_path)
    assert (tmp_path / "output" / "vse.html").read_text() == "3 czskpl"
    assert (tmp_path / "output" / "poezie.html").read_text() == "2 czskpl"
