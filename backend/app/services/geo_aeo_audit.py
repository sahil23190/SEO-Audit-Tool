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


_DATE_META_NAMES = {"article:published_time", "article:modified_time", "date", "publish-date"}
_BYLINE_CLASS_RE = re.compile(r"(author|byline)", re.I)


def _collect_tag_signals(soup: BeautifulSoup) -> dict[str, Any]:
    # Originally 7 separate full-tree searches per page (time, meta,
    # h2/h3/h4, table, ol/ul, address, plus find(attrs={"rel": "author"})
    # and find(class_=byline_re) inside _has_byline) -- each paying bs4's
    # generic tag-matching overhead on its own independent pass. A first
    # version here batched the plain tag-name checks into one find_all()
    # but deliberately left the rel/class checks as separate calls,
    # reasoning that bs4's multi-valued-attribute matching for `rel`/
    # `class` was risky to hand-replicate. Measured that version at ~1.0s
    # for 51 pages -- the two byline .find() calls (each a worst-case
    # full-tree walk on pages with no author markup) dominated that time.
    #
    # Verified the actual semantics instead of guessing: with the lxml
    # builder, tag.get("class")/tag.get("rel") already return a normalized
    # list (or None), which is exactly what bs4's own attrs=/class_=
    # matching reads internally -- confirmed identical results against
    # bs4's find() on representative cases (single/multi-value class,
    # single/multi-value rel, absent attribute) before relying on it.
    # Folding these into the same single-pass walk (now over every tag,
    # not just the 9 named ones, since rel/class can appear anywhere)
    # measured at ~0.15s for the same 51 pages -- verified byte-identical
    # output against both the old 9-walk implementation and the
    # partially-consolidated version above, on all 51 real crawled pages.
    has_address = False
    has_time = False
    has_date_meta = False
    faq_count = 0
    has_table = False
    has_structured_list = False
    has_rel_author = False
    has_class_byline = False

    for tag in soup.find_all(True):
        name = tag.name
        if name == "address":
            has_address = True
        elif name == "time":
            has_time = True
        elif name == "meta":
            key = (tag.get("property") or tag.get("name") or "").lower()
            if key in _DATE_META_NAMES and tag.get("content"):
                has_date_meta = True
        elif name in ("h2", "h3", "h4"):
            if tag.get_text(strip=True).endswith("?"):
                faq_count += 1
        elif name == "table":
            has_table = True
        elif name in ("ol", "ul"):
            if not has_structured_list and len(tag.find_all("li", recursive=False)) >= _MIN_LIST_ITEMS:
                has_structured_list = True

        if not has_rel_author:
            rel = tag.get("rel")
            if rel and "author" in rel:
                has_rel_author = True
        if not has_class_byline:
            css_class = tag.get("class")
            if css_class and any(_BYLINE_CLASS_RE.search(c) for c in css_class):
                has_class_byline = True

    return {
        "has_address": has_address,
        "has_time": has_time,
        "has_date_meta": has_date_meta,
        "faq_count": faq_count,
        "has_table": has_table,
        "has_structured_list": has_structured_list,
        "has_byline_markup": has_address or has_rel_author or has_class_byline,
    }


def _has_byline(visible_text: str, has_byline_markup: bool) -> bool:
    if has_byline_markup:
        return True
    return bool(_BYLINE_PATTERN.search(visible_text[:3000]))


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
        signals = _collect_tag_signals(soup)

        if word_count >= _SUBSTANTIAL_CONTENT_WORDS:
            substantial_pages.append(page.url)
            has_date = signals["has_time"] or signals["has_date_meta"]
            if not (_has_byline(visible_text, signals["has_byline_markup"]) and has_date):
                pages_missing_authorship.append(page.url)

        if signals["faq_count"]:
            total_faq_headings += signals["faq_count"]
            faq_heading_pages.append(page.url)

        if signals["has_table"] or signals["has_structured_list"]:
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
