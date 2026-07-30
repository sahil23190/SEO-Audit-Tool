"""Structured data (schema.org) audit: detects Organization, LocalBusiness,
Article, FAQ, Product, and Breadcrumb schema via JSON-LD (and a light
microdata `itemtype` fallback), and reports existing vs. missing schema plus
markup errors. Consumes a `CrawlResult` from `services.crawler` and returns
a dict matching `audit_results.data` for section="schema", with a 0-100
`score`.
"""

import json
from typing import Any

from bs4 import BeautifulSoup

from app.services.crawler import CrawlResult

_TRACKED_TYPES = {
    "Organization": ["Organization"],
    "LocalBusiness": ["LocalBusiness"],  # also matches subtypes like "Restaurant" via substring check
    "Article": ["Article", "NewsArticle", "BlogPosting"],
    "FAQ": ["FAQPage"],
    "Product": ["Product"],
    "Breadcrumb": ["BreadcrumbList"],
}


def _flatten_types(node: Any) -> list[str]:
    if isinstance(node, dict):
        raw_type = node.get("@type")
        types = raw_type if isinstance(raw_type, list) else [raw_type] if raw_type else []
        nested: list[str] = []
        for value in node.values():
            nested.extend(_flatten_types(value))
        return [t for t in types if isinstance(t, str)] + nested
    if isinstance(node, list):
        result: list[str] = []
        for item in node:
            result.extend(_flatten_types(item))
        return result
    return []


def _extract_jsonld(soup: BeautifulSoup, url: str) -> tuple[list[str], list[dict[str, str]]]:
    found: list[str] = []
    errors: list[dict[str, str]] = []
    for tag in soup.find_all("script", type="application/ld+json"):
        raw = tag.string or tag.get_text()
        if not raw or not raw.strip():
            continue
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            errors.append({"page": url, "error": str(exc)})
            continue
        found.extend(_flatten_types(data))
    return found, errors


def _extract_microdata(soup: BeautifulSoup) -> list[str]:
    found = []
    for tag in soup.find_all(attrs={"itemtype": True}):
        itemtype = tag.get("itemtype", "")
        found.append(itemtype.rstrip("/").rsplit("/", 1)[-1])
    return found


def audit_schema(crawl: CrawlResult, pages_html: dict[str, BeautifulSoup]) -> dict[str, Any]:
    all_types: set[str] = set()
    errors: list[dict[str, str]] = []
    per_page: dict[str, list[str]] = {}

    for page in crawl.pages:
        if page.url not in pages_html:
            continue
        soup = pages_html[page.url]
        jsonld_types, jsonld_errors = _extract_jsonld(soup, page.url)
        microdata_types = _extract_microdata(soup)
        page_types = sorted(set(jsonld_types) | set(microdata_types))
        if page_types:
            per_page[page.url] = page_types
        all_types.update(page_types)
        errors.extend(jsonld_errors)

    existing: dict[str, bool] = {}
    for category, matches in _TRACKED_TYPES.items():
        existing[category] = any(
            any(m.lower() in t.lower() for m in matches) for t in all_types
        )
    missing = [category for category, present in existing.items() if not present]

    issues: list[str] = []
    if missing:
        issues.append(f"Missing schema types: {', '.join(missing)}")
    if errors:
        issues.append(f"{len(errors)} page(s) with invalid JSON-LD")

    score = 100.0
    score -= len(missing) * (100 / len(_TRACKED_TYPES)) * 0.5
    score -= min(len(errors) * 10, 30)
    score = max(round(score, 2), 0.0)

    return {
        "score": score,
        "detected_types": sorted(all_types),
        "existing": existing,
        "missing": missing,
        "errors": errors,
        "per_page": per_page,
        "issues": issues,
        "passed": [] if issues else ["No schema issues detected"],
    }
