"""On-page SEO audit: titles, meta descriptions, headings, images, and
internal link structure. Consumes a `CrawlResult` from `services.crawler`
and returns a dict matching `audit_results.data` for section="onpage", with
a 0-100 `score`.
"""

from collections import defaultdict
from typing import Any

from urllib.parse import urlparse

from bs4 import BeautifulSoup

from app.services.crawler import CrawlResult, _normalize_url

_TITLE_MIN = 30
_TITLE_MAX = 60
_DESCRIPTION_MIN = 70
_DESCRIPTION_MAX = 160


def _audit_titles(pages_html: dict[str, BeautifulSoup]) -> dict[str, Any]:
    missing: list[str] = []
    too_short: list[str] = []
    too_long: list[str] = []
    by_title: dict[str, list[str]] = defaultdict(list)

    for url, soup in pages_html.items():
        tag = soup.find("title")
        text = tag.get_text(strip=True) if tag else ""
        if not text:
            missing.append(url)
            continue
        if len(text) < _TITLE_MIN:
            too_short.append(url)
        elif len(text) > _TITLE_MAX:
            too_long.append(url)
        by_title[text].append(url)

    duplicates = {title: urls for title, urls in by_title.items() if len(urls) > 1}
    return {"missing": missing, "too_short": too_short, "too_long": too_long, "duplicates": duplicates}


def _audit_meta_descriptions(pages_html: dict[str, BeautifulSoup]) -> dict[str, Any]:
    missing: list[str] = []
    bad_length: list[str] = []
    by_description: dict[str, list[str]] = defaultdict(list)

    for url, soup in pages_html.items():
        tag = soup.find("meta", attrs={"name": "description"})
        text = (tag.get("content") or "").strip() if tag else ""
        if not text:
            missing.append(url)
            continue
        if not (_DESCRIPTION_MIN <= len(text) <= _DESCRIPTION_MAX):
            bad_length.append(url)
        by_description[text].append(url)

    duplicates = {desc: urls for desc, urls in by_description.items() if len(urls) > 1}
    return {"missing": missing, "bad_length": bad_length, "duplicates": duplicates}


def _audit_headings(pages_html: dict[str, BeautifulSoup]) -> dict[str, Any]:
    missing_h1: list[str] = []
    multiple_h1: list[str] = []
    skipped_levels: list[str] = []

    for url, soup in pages_html.items():
        h1s = soup.find_all("h1")
        if not h1s:
            missing_h1.append(url)
        elif len(h1s) > 1:
            multiple_h1.append(url)

        levels = [int(h.name[1]) for h in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"])]
        for prev, curr in zip(levels, levels[1:]):
            if curr - prev > 1:
                skipped_levels.append(url)
                break

    return {"missing_h1": missing_h1, "multiple_h1": multiple_h1, "skipped_levels": skipped_levels}


def _audit_images(pages_html: dict[str, BeautifulSoup]) -> dict[str, Any]:
    missing_alt: list[dict[str, str]] = []
    oversized_hint: list[dict[str, str]] = []

    for url, soup in pages_html.items():
        for img in soup.find_all("img"):
            src = img.get("src", "")
            if not img.get("alt", "").strip():
                missing_alt.append({"page": url, "src": src})
            width = img.get("width")
            if width and width.isdigit() and int(width) > 2000:
                oversized_hint.append({"page": url, "src": src, "width": width})

    return {"missing_alt": missing_alt, "oversized_hint": oversized_hint}


def _audit_internal_links(crawl: CrawlResult) -> dict[str, Any]:
    # A page whose fetch failed (network error, timeout -- see
    # CrawledPage.fetch_error) tells us nothing about whether it's linked
    # from elsewhere; labeling it "orphan" would misrepresent a fetch
    # failure as a content-structure finding. Those pages are already
    # surfaced separately via technical_seo's broken_links (which covers
    # every page with fetch_error set or an error status, with the actual
    # error and source page) -- orphan detection only considers pages we
    # actually got content back from.
    crawled_urls = {page.url for page in crawl.pages if page.fetch_error is None}
    linked_to: set[str] = set()
    # Defensive: normalize crawl.base_url the same way crawler.py already
    # normalizes every page/link URL, rather than trusting it arrives
    # pre-normalized. crawl_site() normalizes its seed before this ever
    # runs, so in practice these already match -- but if the BFS root
    # below doesn't exactly string-match a real `graph` key, it silently
    # produces a mass of false "orphan" pages instead of an error (this is
    # exactly what happened before the crawler fix, when a root-relative
    # "/" link resolved to a different string than a no-trailing-slash
    # seed). Cheap insurance against that recurring via any future caller
    # that doesn't share the crawler's own normalization.
    base_url = _normalize_url(crawl.base_url, scheme=urlparse(crawl.base_url).scheme)
    depth: dict[str, int] = {base_url: 0}
    frontier = [base_url]
    graph = {page.url: page.internal_links for page in crawl.pages}

    while frontier:
        next_frontier = []
        for url in frontier:
            for link in graph.get(url, []):
                linked_to.add(link)
                if link not in depth:
                    depth[link] = depth[url] + 1
                    next_frontier.append(link)
        frontier = next_frontier

    orphan_pages = [url for url in crawled_urls if url != base_url and url not in linked_to]
    deep_pages = [url for url, d in depth.items() if d > 3 and url in crawled_urls]

    return {"orphan_pages": orphan_pages, "deep_pages": deep_pages, "max_depth": max(depth.values(), default=0)}


def _compute_score(titles, descriptions, headings, images, links, page_count: int) -> float:
    if page_count == 0:
        return 0.0
    score = 100.0
    score -= min(len(titles["missing"]) / page_count * 100 * 0.3, 20)
    score -= min(len(titles["duplicates"]) * 3, 15)
    score -= min(len(descriptions["missing"]) / page_count * 100 * 0.2, 15)
    score -= min(len(headings["missing_h1"]) / page_count * 100 * 0.2, 15)
    score -= min(len(headings["multiple_h1"]) * 3, 10)
    score -= min(len(images["missing_alt"]) * 2, 15)
    score -= min(len(links["orphan_pages"]) * 5, 10)
    return max(round(score, 2), 0.0)


_MAX_LOCATED_ISSUES = 5  # named examples per issue type before collapsing to a "+N more" summary


def _located_issue(label: str, urls: list[str]) -> str:
    shown = ", ".join(urls[:_MAX_LOCATED_ISSUES])
    remainder = len(urls) - _MAX_LOCATED_ISSUES
    tail = f" (+{remainder} more)" if remainder > 0 else ""
    return f"{len(urls)} {label}: {shown}{tail}"


def audit_onpage(crawl: CrawlResult, pages_html: dict[str, BeautifulSoup]) -> dict[str, Any]:
    titles = _audit_titles(pages_html)
    descriptions = _audit_meta_descriptions(pages_html)
    headings = _audit_headings(pages_html)
    images = _audit_images(pages_html)
    links = _audit_internal_links(crawl)

    issues: list[str] = []
    if titles["missing"]:
        issues.append(_located_issue("page(s) missing a title tag", titles["missing"]))
    if titles["duplicates"]:
        issues.append(f"{len(titles['duplicates'])} duplicate title(s)")
    if descriptions["missing"]:
        issues.append(_located_issue("page(s) missing a meta description", descriptions["missing"]))
    if headings["missing_h1"]:
        issues.append(_located_issue("page(s) missing an H1", headings["missing_h1"]))
    if headings["multiple_h1"]:
        issues.append(f"{len(headings['multiple_h1'])} page(s) with multiple H1 tags")
    if images["missing_alt"]:
        examples = [f"{img['src']} (on {img['page']})" for img in images["missing_alt"][:_MAX_LOCATED_ISSUES]]
        remainder = len(images["missing_alt"]) - _MAX_LOCATED_ISSUES
        tail = f" (+{remainder} more)" if remainder > 0 else ""
        issues.append(f"{len(images['missing_alt'])} image(s) missing alt text: {'; '.join(examples)}{tail}")
    if links["orphan_pages"]:
        issues.append(_located_issue("orphan page(s) detected", links["orphan_pages"]))

    score = _compute_score(titles, descriptions, headings, images, links, len(pages_html))

    return {
        "score": score,
        "titles": titles,
        "meta_descriptions": descriptions,
        "headings": headings,
        "images": images,
        "internal_links": links,
        "issues": issues,
        "passed": [] if issues else ["No on-page SEO issues detected"],
    }
