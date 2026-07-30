"""Technical SEO audit: robots.txt, XML sitemap, canonical tags, redirects,
broken links, and URL structure quality. Consumes a `CrawlResult` from
`services.crawler` and returns a dict matching `audit_results.data` for
section="technical", with a 0-100 `score`.
"""

import asyncio
import re
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from app.services.crawler import BROWSER_REQUEST_HEADERS, CrawlResult

_MAX_URL_LENGTH = 115
_LINK_CHECK_CONCURRENCY = 25
_LINK_CHECK_TIMEOUT = httpx.Timeout(4.0)
# A link-heavy site (nav/footer links repeated across many templates, docs
# cross-links, ...) can surface hundreds of unique off-crawl links. Checking
# all of them was the dominant cost of a whole audit -- observed taking
# 200s+ by itself for a real link-heavy site, dwarfing every other analysis
# module combined. Capping bounds worst case (80 links / 25 concurrency ~=
# 4 batches * 4s timeout = 16s even if every single one hangs) regardless of
# site size. Previously capped at 30, which silently missed real broken
# links on an ordinary small-business site (34 unique internal links --
# nothing exotic); the first N discovered (in crawl order) is still an
# arbitrary sample past this cap, so `_audit_broken_links` reports when
# truncation happened instead of only fixing the number.
_MAX_LINKS_TO_CHECK = 80


def _audit_robots_txt(crawl: CrawlResult) -> dict[str, Any]:
    if crawl.robots_txt_error:
        return {"status": "error", "error": crawl.robots_txt_error, "disallow_count": 0, "sitemap_declared": False}
    if crawl.robots_txt is None:
        return {"status": "missing", "error": None, "disallow_count": 0, "sitemap_declared": False}

    disallow_count = sum(
        1 for line in crawl.robots_txt.splitlines() if line.strip().lower().startswith("disallow:")
    )
    sitemap_declared = any(
        line.strip().lower().startswith("sitemap:") for line in crawl.robots_txt.splitlines()
    )
    return {"status": "exists", "error": None, "disallow_count": disallow_count, "sitemap_declared": sitemap_declared}


def _audit_sitemap(crawl: CrawlResult) -> dict[str, Any]:
    if crawl.sitemap_error and not crawl.sitemap_urls:
        return {"status": "invalid", "url_count": 0, "error": crawl.sitemap_error}
    if not crawl.sitemap_urls:
        return {"status": "missing", "url_count": 0, "error": None}
    return {"status": "exists", "url_count": len(crawl.sitemap_urls), "error": crawl.sitemap_error}


def _audit_canonical(crawl: CrawlResult, pages_html: dict[str, BeautifulSoup]) -> dict[str, Any]:
    missing: list[str] = []
    by_canonical: dict[str, list[str]] = {}

    for page in crawl.pages:
        if page.url not in pages_html:
            continue
        soup = pages_html[page.url]
        link = soup.find("link", rel=lambda v: v and "canonical" in v.lower())
        if link is None or not link.get("href"):
            missing.append(page.url)
            continue
        canonical_url = urljoin(page.url, link["href"].strip())
        by_canonical.setdefault(canonical_url, []).append(page.url)

    duplicates = {url: pages for url, pages in by_canonical.items() if len(pages) > 1}
    return {"missing": missing, "duplicates": duplicates}


def _audit_redirects(crawl: CrawlResult) -> dict[str, Any]:
    chains = [
        {"url": page.url, "chain": page.redirect_chain}
        for page in crawl.pages
        if page.redirect_chain
    ]
    loops = [c["url"] for c in chains if len(set(c["chain"])) != len(c["chain"])]
    long_chains = [c["url"] for c in chains if len(c["chain"]) > 3]
    return {"chains": chains, "loops": loops, "long_chains": long_chains}


async def _check_link(client: httpx.AsyncClient, url: str, sem: asyncio.Semaphore) -> tuple[str, int | None, str | None]:
    async with sem:
        try:
            resp = await client.head(url, follow_redirects=True)
            if resp.status_code == 405:
                resp = await client.get(url, follow_redirects=True)
            return url, resp.status_code, None
        except httpx.TooManyRedirects:
            return url, None, "redirect loop"
        except httpx.HTTPError as exc:
            return url, None, str(exc)


async def _audit_broken_links(crawl: CrawlResult) -> dict[str, Any]:
    crawled_urls = {page.url: page.status_code for page in crawl.pages}
    # Per broken URL, every occurrence it was linked from -- page + the
    # anchor's visible text -- so a broken link can be reported as "the
    # 'Read More' button on https://example.com/" instead of an anonymous
    # count. Occurrences are appended in page order, so found_on[0] is
    # deterministic (first page/instance encountered during the crawl).
    # Recorded for every internal link (not just ones outside the crawled
    # set) so pages that were crawled directly -- and turned out broken --
    # still get their source page(s) attached below instead of an empty
    # found_on.
    link_sources: dict[str, list[dict[str, str]]] = {}
    for page in crawl.pages:
        for occurrence in page.internal_link_occurrences:
            link_sources.setdefault(occurrence.url, []).append(
                {"page": page.url, "anchor_text": occurrence.text}
            )

    off_crawl_urls = [url for url in link_sources if url not in crawled_urls]
    urls_to_check = off_crawl_urls[:_MAX_LINKS_TO_CHECK]
    broken: list[dict[str, Any]] = []
    if urls_to_check:
        sem = asyncio.Semaphore(_LINK_CHECK_CONCURRENCY)
        async with httpx.AsyncClient(
            timeout=_LINK_CHECK_TIMEOUT, headers=BROWSER_REQUEST_HEADERS
        ) as client:
            results = await asyncio.gather(*(_check_link(client, url, sem) for url in urls_to_check))
        broken.extend(
            {"url": url, "status": status, "error": error, "found_on": link_sources[url]}
            for url, status, error in results
            if error is not None or (status is not None and status >= 400)
        )

    broken.extend(
        {
            "url": page.url,
            "status": page.status_code,
            "error": page.fetch_error,
            "found_on": link_sources.get(page.url, []),
        }
        for page in crawl.pages
        if page.status_code >= 400 or page.status_code == 0
    )
    return {
        "items": broken,
        "links_found": len(off_crawl_urls),
        "links_checked": len(urls_to_check),
    }


def _score_url(url: str) -> tuple[float, list[str]]:
    issues: list[str] = []
    score = 100.0
    parsed = urlparse(url)

    if len(url) > _MAX_URL_LENGTH:
        score -= 20
        issues.append("URL too long")
    if parsed.path != parsed.path.lower():
        score -= 15
        issues.append("URL contains uppercase characters")
    if "_" in parsed.path:
        score -= 15
        issues.append("URL uses underscores instead of hyphens")
    if parsed.query:
        score -= 15
        issues.append("URL contains query parameters")
    if re.search(r"[^a-zA-Z0-9\-/.]", parsed.path):
        score -= 15
        issues.append("URL contains special characters")
    depth = len([p for p in parsed.path.split("/") if p])
    if depth > 4:
        score -= 10
        issues.append("URL is deeply nested")

    return max(score, 0.0), issues


def _audit_url_structure(crawl: CrawlResult) -> dict[str, Any]:
    per_url = []
    for page in crawl.pages:
        score, issues = _score_url(page.url)
        per_url.append({"url": page.url, "score": score, "issues": issues})
    average = sum(p["score"] for p in per_url) / len(per_url) if per_url else 100.0
    return {"average_score": average, "pages": per_url}


def _compute_score(robots: dict, sitemap: dict, canonical: dict, redirects: dict, broken: list, url_structure: dict) -> float:
    score = 100.0
    if robots["status"] != "exists":
        score -= 15
    if sitemap["status"] != "exists":
        score -= 15
    score -= min(len(canonical["missing"]) * 3, 15)
    score -= min(len(canonical["duplicates"]) * 5, 15)
    score -= min(len(redirects["loops"]) * 10, 20)
    score -= min(len(redirects["long_chains"]) * 5, 10)
    score -= min(len(broken) * 5, 25)
    score = score * 0.7 + url_structure["average_score"] * 0.3
    return max(min(round(score, 2), 100.0), 0.0)


_MAX_LOCATED_ISSUES = 5  # named examples per issue type before collapsing to a "+N more" summary


def _describe_broken_link(link: dict[str, Any]) -> str:
    reason = link.get("status") or link.get("error") or "unreachable"
    occurrences = link.get("found_on") or []
    if not occurrences:
        return f"{link['url']} ({reason})"
    first = occurrences[0]
    label = f"'{first['anchor_text']}' link" if first.get("anchor_text") else "A link"
    extra = f" (+{len(occurrences) - 1} more page(s))" if len(occurrences) > 1 else ""
    return f"{label} on {first['page']} points to {link['url']} ({reason}){extra}"


async def audit_technical(crawl: CrawlResult, pages_html: dict[str, BeautifulSoup]) -> dict[str, Any]:
    robots = _audit_robots_txt(crawl)
    sitemap = _audit_sitemap(crawl)
    canonical = _audit_canonical(crawl, pages_html)
    redirects = _audit_redirects(crawl)
    broken_result = await _audit_broken_links(crawl)
    broken_links = broken_result["items"]
    url_structure = _audit_url_structure(crawl)

    issues: list[str] = []
    if robots["status"] != "exists":
        issues.append(f"robots.txt {robots['status']}")
    if sitemap["status"] != "exists":
        issues.append(f"XML sitemap {sitemap['status']}")
    if canonical["missing"]:
        shown = ", ".join(canonical["missing"][:_MAX_LOCATED_ISSUES])
        remainder = len(canonical["missing"]) - _MAX_LOCATED_ISSUES
        tail = f" (+{remainder} more)" if remainder > 0 else ""
        issues.append(f"{len(canonical['missing'])} page(s) missing a canonical tag: {shown}{tail}")
    if canonical["duplicates"]:
        issues.append(f"{len(canonical['duplicates'])} canonical target(s) shared by multiple pages")
    if redirects["loops"]:
        issues.append(f"{len(redirects['loops'])} redirect loop(s) detected")
    if broken_links:
        for link in broken_links[:_MAX_LOCATED_ISSUES]:
            issues.append(_describe_broken_link(link))
        remainder = len(broken_links) - _MAX_LOCATED_ISSUES
        if remainder > 0:
            issues.append(f"+{remainder} more broken link(s) (see full results)")
    skipped_links = broken_result["links_found"] - broken_result["links_checked"]
    if skipped_links > 0:
        issues.append(
            f"{skipped_links} internal link(s) were not checked for this audit (checked the first "
            f"{broken_result['links_checked']} of {broken_result['links_found']} found) -- there may be "
            "more broken links than shown above"
        )

    score = _compute_score(robots, sitemap, canonical, redirects, broken_links, url_structure)

    return {
        "score": score,
        "robots_txt": robots,
        "sitemap": sitemap,
        "canonical": canonical,
        "redirects": redirects,
        "broken_links": broken_links,
        "broken_links_checked": broken_result["links_checked"],
        "broken_links_found_total": broken_result["links_found"],
        "url_structure": url_structure,
        "issues": issues,
        "passed": [] if issues else ["No technical SEO issues detected"],
    }
