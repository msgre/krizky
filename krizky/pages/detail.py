"""Detail page processor — one HTML page per record."""

import jinja2

from krizky.db import fetch_records
from krizky.pages.base import RenderContext, fire_after_page_written, resolve_page_site
from krizky.render import render_page_path


def _describe(record: dict) -> str:
    """Return the first three filled columns, enough to find the record in the data."""
    filled = [(k, str(v)) for k, v in record.items() if v is not None and str(v).strip()]
    return "record " + ", ".join(f"{k}={v[:40]!r}" for k, v in filled[:3])


def render(page_cfg: dict, template: jinja2.Template, ctx: RenderContext) -> None:
    """Render one page for every record in the main table."""
    query = page_cfg.get("query") or {}
    order_by = query.get("order_by", ctx.order_by)
    ordering = query.get("ordering", ctx.ordering)
    records = fetch_records(
        ctx.conn,
        ctx.main_table,
        order_by,
        ordering,
        condition=query.get("condition"),
        limit=query.get("limit"),
    )
    tables = ctx.base_ctx["tables"]
    for record in records:
        owner = ctx.owner(_describe(record))
        path = render_page_path(page_cfg["path"], owner, record=record, tables=tables)
        ctx.writer.write(
            path,
            template.render(
                **{
                    **ctx.base_ctx,
                    "site": resolve_page_site(
                        ctx.base_ctx["site"], page_cfg, record=record, tables=tables
                    ),
                },
                filtered=[record],
                record=record,
                head_injections=ctx.head_injections,
                body_end_injections=ctx.body_end_injections,
            ),
            owner,
        )
        fire_after_page_written(ctx, page_cfg, path, [dict(record)])
