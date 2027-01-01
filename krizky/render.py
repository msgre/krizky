"""Rendering utilities: config string rendering, path helpers, paginated HTML output."""

from pathlib import Path, PurePosixPath

import jinja2

from krizky.markdown import md_filter, mdtext_filter

DEFAULT_PAGINATE_BY = 0


class SiteError(Exception):
    """Raised when site generation fails."""


class _EmptyPathValueError(Exception):
    """An expression in a page path rendered to an empty value."""


def _reject_empty(value: object) -> object:
    if value is None or not str(value).strip():
        raise _EmptyPathValueError
    return value


_config_env = jinja2.Environment(autoescape=False)
_path_env = jinja2.Environment(autoescape=False, finalize=_reject_empty)
for _env in (_config_env, _path_env):
    _env.filters["md"] = md_filter
    _env.filters["mdtext"] = mdtext_filter


def render_config_str(template_str: object, **ctx) -> str:
    """Render a config string value (path, title, language) as a Jinja2 template.

    Unknown variables resolve to empty string (same behaviour as the old <col> syntax).
    Values that YAML reads as other types (``title: 2027``) are converted to text.
    """
    text = "" if template_str is None else str(template_str)
    return _config_env.from_string(text).render(**ctx)


def render_page_path(template_str: str, owner: str, **ctx) -> str:
    """Render the ``path`` of a page.

    Args:
        template_str: Jinja2 template from the config, e.g. ``/{{ record.slug }}.html``.
        owner: Page and record or category the path belongs to, used in the error.

    Raises:
        SiteError: If any expression in the path is empty or undefined.
    """
    try:
        return _path_env.from_string(template_str).render(**ctx)
    except _EmptyPathValueError:
        raise SiteError(
            f"{owner}: a value used in path '{template_str}' is empty or does not exist. "
            "Wrap an optional part of the path in {% if %}."
        ) from None


def file_path(path: str) -> str:
    """Return the path of the file served at *path*: /katalog/ → /katalog/index.html."""
    return f"{path}index.html" if path.endswith("/") or not path else path


class PageWriter:
    """Writes pages to the output directory and refuses to write a path twice."""

    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir
        self._owners: dict[str, str] = {}

    def write(self, path: str, html: str, owner: str) -> None:
        """Write *html* to the file served at *path*.

        Args:
            path: URL path of the page; a trailing slash means index.html in a directory.
            html: Content of the page.
            owner: Page and record or category the path belongs to, used in errors.

        Raises:
            SiteError: If the path was already written in this build or can't be created.
        """
        name = file_path(path).lstrip("/")
        if name in self._owners:
            raise SiteError(f"Path '/{name}' is used twice: by {self._owners[name]} and by {owner}")
        self._owners[name] = owner
        out = self.output_dir / name
        try:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(html, encoding="utf-8")
        except (FileExistsError, NotADirectoryError, IsADirectoryError) as exc:
            raise SiteError(
                f"{owner}: cannot write '/{name}', '{exc.filename}' is in the way. "
                "If it is left from an earlier build, delete it."
            ) from None


def page_path(base: str, page_num: int) -> str:
    """Return the file path for a given pagination page number (1-indexed).

    The first page keeps the original name; subsequent pages get a numeric
    suffix before the extension: /mista.html → /mista-2.html, /mista-3.html.
    A path with a trailing slash gets a subdirectory: /mista/ → /mista/2/.
    """
    if page_num == 1:
        return base
    if base.endswith("/"):
        return f"{base}{page_num}/"
    p = PurePosixPath(base)
    return str(p.with_name(f"{p.stem}-{page_num}{p.suffix}"))


DEFAULT_PAGINATION_WINDOW = 2
DEFAULT_PAGINATION_BOUNDARY = 1


def _pagination_pages(current: int, total: int, window: int, boundary: int) -> list:
    """Return list of page items for pagination display.

    Each item is either None (ellipsis) or a dict {"num": int, "url": str}.
    """
    visible: set[int] = set()
    visible.update(range(1, min(boundary, total) + 1))
    visible.update(range(max(total - boundary + 1, 1), total + 1))
    visible.update(range(max(1, current - window), min(total, current + window) + 1))

    result = []
    prev = None
    for p in sorted(visible):
        if prev is not None and p - prev > 1:
            result.append(None)
        result.append(p)
        prev = p
    return result


def render_paginated(
    template: jinja2.Template,
    records: list[dict],
    base_path: str,
    writer: PageWriter,
    owner: str,
    paginate_by: int,
    extra_ctx: dict,
    window: int = DEFAULT_PAGINATION_WINDOW,
    boundary: int = DEFAULT_PAGINATION_BOUNDARY,
) -> None:
    """Render *template* with optional pagination and write the resulting HTML files.

    Args:
        template: Jinja2 template to render.
        records: Full list of records for this page group.
        base_path: Output path (e.g. /mista.html); see page_path() for next pages.
        writer: Writes the files to the output directory.
        owner: Description of the page used in errors.
        paginate_by: Records per page; 0 disables pagination.
        extra_ctx: Additional template context (tables, docs, site, …).
        window: Pages to show around the current page.
        boundary: Pages to always show at the start and end.
    """
    if paginate_by <= 0:
        html = template.render(
            **extra_ctx, filtered=records, pagination={"paginated": False, "pages": []}
        )
        writer.write(base_path, html, owner)
        return

    total_pages = max(1, (len(records) + paginate_by - 1) // paginate_by)
    for page_num in range(1, total_pages + 1):
        start = (page_num - 1) * paginate_by
        path = page_path(base_path, page_num)
        pages = [
            None if p is None else {"num": p, "url": page_path(base_path, p)}
            for p in _pagination_pages(page_num, total_pages, window, boundary)
        ]
        ctx = {
            **extra_ctx,
            "filtered": records[start : start + paginate_by],
            "pagination": {
                "paginated": total_pages > 1,
                "page": page_num,
                "total_pages": total_pages,
                "has_prev": page_num > 1,
                "has_next": page_num < total_pages,
                "prev_url": None if page_num == 1 else page_path(base_path, page_num - 1),
                "next_url": None if page_num == total_pages else page_path(base_path, page_num + 1),
                "pages": pages,
            },
        }
        writer.write(path, template.render(**ctx), owner)
