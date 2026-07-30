"""GEO/AEO audit: how well content is structured to be cited by AI answer
engines (ChatGPT, Perplexity, Google AI Overviews) rather than classic
"ranks in blue links" SEO. Three independent, programmatic signals -- no AI
call involved, so this doesn't add latency/cost to an audit:

1. Author + publish/modified date signals on substantial content pages
   (blog posts/articles) -- AI engines weight authorship and freshness
   when deciding what to cite.
2. FAQ-style headings (H2/H3 phrased as a question) -- content structured
   as a direct question -> answer pair is what most often gets lifted
   verbatim into an AI-generated answer.
3. Structured content (comparison tables, substantial lists) -- easier
   for an LLM to parse and extract than a wall of prose.

Deliberately does not re-check schema.org structured data (Organization,
Article, FAQPage, ...) -- that's `services.schema_audit`'s job; duplicating
it here would just be the same check under a different name.

Consumes a `CrawlResult` from `services.crawler` and returns a dict
matching `audit_results.data` for section="geo_aeo", with a 0-100 `score`.
"""

import re
from typing import Any

from bs4 import BeautifulSoup, NavigableString

from app.services.crawler import CrawlResult

_SUBSTANTIAL_CONTENT_WORDS = 300  # matches content_seo.py's thin-content threshold
_MIN_LIST_ITEMS = 3  # shorter lists are usually nav/footer chrome, not content
_BYLINE_PATTERN = re.compile(r"\bby\s+[A-Z][a-zA-Z.'-]+(?:\s+[A-Z][a-zA-Z.'-]+){0,3}\b")
_EXCLUDED_TEXT_TAGS = {"script", "style", "nav", "footer", "header"}


def _visible_text(soup: BeautifulSoup) -> str:
    # `soup` is shared with every other analysis module (parsed once per
    # page in the worker), so this must be read-only rather than mutating
    # via decompose(). See the identical, more detailed note in
    # content_seo._visible_text -- including why copy.copy() was tried and
    # rejected (it's a full recursive deep-copy, measured *slower* than the
    # redundant parsing this was meant to avoid) and why the NavigableString
    # type check matters (excludes Comment/CData nodes, matching
    # get_text()'s default behavior). Verified byte-identical against the
    # old decompose+get_text() output on 51 real crawled pages.
    texts: list[str] = []
    for el in soup.find_all(string=True):
        if type(el) is not NavigableString:
            continue
        if any(parent.name in _EXCLUDED_TEXT_TAGS for parent in el.parents):
            continue
        texts.append(str(el))
    return re.sub(r"\s+", " ", " ".join(texts)).strip()


def _has_byline(soup: BeautifulSoup, visible_text: str) -> bool:
    if soup.find(attrs={"rel": "author"}):
        return True
    if soup.find(class_=re.compile(r"(author|byline)", re.I)):
        return True
    if soup.find("address"):
        return True
    return bool(_BYLINE_PATTERN.search(visible_text[:3000]))


def _has_date_signal(soup: BeautifulSoup) -> bool:
    if soup.find("time"):
        return True
    date_meta_names = {"article:published_time", "article:modified_time", "date", "publish-date"}
    for meta in soup.find_all("meta"):
        key = (meta.get("property") or meta.get("name") or "").lower()
        if key in date_meta_names and meta.get("content"):
            return True
    return False


def _has_faq_headings(soup: BeautifulSoup) -> int:
    count = 0
    for heading in soup.find_all(["h2", "h3", "h4"]):
        text = heading.get_text(strip=True)
        if text.endswith("?"):
            count += 1
    return count


def _has_structured_content(soup: BeautifulSoup) -> bool:
    if soup.find("table"):
        return True
    for list_tag in soup.find_all(["ol", "ul"]):
        if len(list_tag.find_all("li", recursive=False)) >= _MIN_LIST_ITEMS:
            return True
    return False


def audit_geo_aeo(crawl: CrawlResult, pages_html: dict[str, BeautifulSoup]) -> dict[str, Any]:
    substantial_pages: list[str] = []
    pages_missing_authorship: list[str] = []
    total_faq_headings = 0
    faq_heading_pages: list[str] = []
    structured_content_pages: list[str] = []

    for page in crawl.pages:
        if page.url not in pages_html:
            continue
        soup = pages_html[page.url]
        visible_text = _visible_text(soup)
        word_count = len(visible_text.split())

        if word_count >= _SUBSTANTIAL_CONTENT_WORDS:
            substantial_pages.append(page.url)
            if not (_has_byline(soup, visible_text) and _has_date_signal(soup)):
                pages_missing_authorship.append(page.url)

        page_faq_count = _has_faq_headings(soup)
        if page_faq_count:
            total_faq_headings += page_faq_count
            faq_heading_pages.append(page.url)

        if _has_structured_content(soup):
            structured_content_pages.append(page.url)

    issues: list[str] = []
    passed: list[str] = []
    score = 100.0

    if substantial_pages:
        authorship_ratio = 1 - len(pages_missing_authorship) / len(substantial_pages)
        if authorship_ratio == 0:
            score -= 35
            shown = ", ".join(pages_missing_authorship[:5])
            tail = f" (+{len(pages_missing_authorship) - 5} more)" if len(pages_missing_authorship) > 5 else ""
            issues.append(
                f"No author byline or publish/modified date found on {len(pages_missing_authorship)} "
                f"content page(s): {shown}{tail} -- AI answer engines weight authorship and freshness "
                f"signals when choosing what to cite"
            )
        elif authorship_ratio < 1:
            score -= 15
            shown = ", ".join(pages_missing_authorship[:5])
            tail = f" (+{len(pages_missing_authorship) - 5} more)" if len(pages_missing_authorship) > 5 else ""
            issues.append(
                f"{len(pages_missing_authorship)} of {len(substantial_pages)} content page(s) missing "
                f"author/date signals: {shown}{tail}"
            )
        else:
            passed.append(f"All {len(substantial_pages)} content page(s) have visible author and date signals")

    if total_faq_headings == 0:
        score -= 25
        issues.append(
            "No FAQ-style headings found (H2/H3 phrased as a question) -- Q&A-formatted content is "
            "far more likely to be lifted directly into an AI-generated answer"
        )
    else:
        passed.append(f"{total_faq_headings} FAQ-style heading(s) found across {len(faq_heading_pages)} page(s)")

    if not structured_content_pages:
        score -= 20
        issues.append(
            "No comparison tables or structured lists found -- tabular/list content is easier for AI "
            "systems to parse and cite than prose paragraphs"
        )
    else:
        passed.append(f"Structured content (tables/lists) found on {len(structured_content_pages)} page(s)")

    score = max(round(score, 2), 0.0)

    return {
        "score": score,
        "substantial_content_pages": substantial_pages,
        "pages_missing_authorship": pages_missing_authorship,
        "faq_heading_count": total_faq_headings,
        "faq_heading_pages": faq_heading_pages,
        "structured_content_pages": structured_content_pages,
        "issues": issues,
        "passed": passed,
    }
