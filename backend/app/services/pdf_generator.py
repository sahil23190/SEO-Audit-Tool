"""Branded PDF report generation. Renders the "Sanddex" report to HTML via
Jinja2 (cover page, executive summary, one section per audit category, AI
recommendations, 30/60/90 roadmap, final score) with real Chart.js charts
(vendored locally in `report_assets/`, no CDN dependency), then prints that
page to PDF with headless Chromium (Playwright) -- chosen over WeasyPrint
because WeasyPrint's GTK/Pango/Cairo system dependency isn't available in
every deployment target, while Chromium print-to-PDF needs nothing beyond
what the crawler already requires.
"""

import json
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape
from playwright.async_api import async_playwright
from supabase import Client

from app.db.queries import upsert_report

_TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
_ASSETS_DIR = Path(__file__).resolve().parent / "report_assets"
_LOGO_PATH = _ASSETS_DIR / "logo.svg"
_BUCKET = "reports"

_SECTION_LABELS = {
    "technical": "Technical SEO",
    "onpage": "On-Page SEO",
    "content": "Content SEO",
    "schema": "Schema Markup",
    "security": "Security",
    "mobile": "Mobile SEO",
    "performance": "Performance (Core Web Vitals)",
    "geo_aeo": "AI Search Readiness (GEO/AEO)",
}
_WEIGHTED_SECTIONS = ["technical", "onpage", "performance", "content", "geo_aeo", "security", "schema"]


def _describe_crawl_failure(entry: dict[str, Any]) -> str:
    if entry.get("status") == 0 or not entry.get("status"):
        return f"Fetch failed: {entry.get('error') or 'unknown error'}"
    return f"HTTP {entry['status']}"


def _not_crawled_pages(sections: dict[str, Any]) -> list[dict[str, Any]]:
    # Sourced from technical_seo's broken_links, which already covers
    # every page that either failed to fetch outright (status 0,
    # fetch_error set) or came back with an HTTP error status (404, 5xx,
    # ...), each with the real error and the page/anchor it was found on.
    # Surfaced here as its own prominent block so a failed fetch never
    # reads as a "missing canonical tag" or "thin content" finding --
    # those checks already skip pages that didn't fetch successfully, this
    # just makes the distinction visible in the report itself, not just
    # implicit in what's absent from the other sections.
    broken_links = sections.get("technical", {}).get("broken_links", [])
    pages = []
    for entry in broken_links:
        found_on = entry.get("found_on") or []
        pages.append({
            "url": entry["url"],
            "reason": _describe_crawl_failure(entry),
            "source": found_on[0]["page"] if found_on else None,
        })
    return pages


def _orphan_pages(sections: dict[str, Any]) -> list[str]:
    # Sourced from onpage_seo's internal_links.orphan_pages -- pages that
    # fetched successfully but aren't reachable via any link from another
    # crawled page. Previously only ever appeared as one bullet buried in
    # the On-Page SEO issue list ("4 orphan page(s) detected: url1, ...");
    # broken out into its own block for the same reason "Pages Not
    # Successfully Crawled" was -- this is a distinct, structural finding
    # (nothing on the site points here) worth seeing on its own, not
    # folded in alongside missing titles and thin content.
    return sections.get("onpage", {}).get("internal_links", {}).get("orphan_pages", [])


def _prepare_context(audit_data: dict[str, Any]) -> dict[str, Any]:
    sections = audit_data.get("sections", {})
    section_list = [
        {"key": key, "label": label, **sections[key]}
        for key, label in _SECTION_LABELS.items()
        if key in sections
    ]

    chart_labels = [_SECTION_LABELS[k] for k in _WEIGHTED_SECTIONS if k in sections]
    chart_scores = [round(sections[k].get("score", 0) or 0, 1) for k in _WEIGHTED_SECTIONS if k in sections]

    return {
        "url": audit_data.get("url"),
        "generated_at": audit_data.get("generated_at"),
        "score": audit_data.get("score") or {},
        "sections": section_list,
        "not_crawled_pages": _not_crawled_pages(sections),
        "orphan_pages": _orphan_pages(sections),
        "ai": audit_data.get("ai") or {},
        "chart_labels_json": json.dumps(chart_labels),
        "chart_scores_json": json.dumps(chart_scores),
    }


def build_report_html(audit_data: dict[str, Any]) -> str:
    env = Environment(loader=FileSystemLoader(str(_TEMPLATES_DIR)), autoescape=select_autoescape())
    template = env.get_template("report.html.jinja")
    chart_js_source = (_ASSETS_DIR / "chart.umd.min.js").read_text(encoding="utf-8")
    logo_svg = _LOGO_PATH.read_text(encoding="utf-8") if _LOGO_PATH.exists() else None
    context = _prepare_context(audit_data)
    return template.render(chart_js_source=chart_js_source, logo_svg=logo_svg, **context)


async def render_pdf_bytes(html: str) -> bytes:
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        try:
            page = await browser.new_page()
            await page.set_content(html, wait_until="networkidle")
            # Zero print margins: the template handles its own spacing via
            # CSS (`.page-content` padding on regular pages), so the navy
            # cover/closing pages can bleed all the way to the physical
            # page edge -- Chromium reserves real margin space beyond
            # anything `@page { margin }` in the CSS can override.
            return await page.pdf(
                format="A4", print_background=True,
                margin={"top": "0", "right": "0", "bottom": "0", "left": "0"},
            )
        finally:
            await browser.close()


async def render_report(db: Client, *, audit_id: str, audit_data: dict[str, Any]) -> str:
    """Builds the report, prints it to PDF, uploads it to Supabase Storage,
    and upserts the `reports` row. Returns the storage path."""
    html = build_report_html(audit_data)
    pdf_bytes = await render_pdf_bytes(html)

    storage_path = f"{audit_id}/report.pdf"
    db.storage.from_(_BUCKET).upload(
        storage_path, pdf_bytes, {"content-type": "application/pdf", "upsert": "true"}
    )
    upsert_report(db, audit_id=audit_id, storage_path=storage_path, file_size_bytes=len(pdf_bytes))
    return storage_path
