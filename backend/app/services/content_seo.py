"""Content SEO audit: word count, readability, keyword density, duplicate
content indicators, content depth, and EEAT signals (About/Contact/Privacy/
author info). Consumes a `CrawlResult` from `services.crawler` and returns a
dict matching `audit_results.data` for section="content", with a 0-100
`score`.
"""

import re
from collections import Counter
from itertools import combinations
from typing import Any

from bs4 import BeautifulSoup, NavigableString

from app.services.crawler import CrawlResult

_STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if", "of", "to", "in", "on", "for",
    "is", "are", "was", "were", "be", "been", "being", "with", "as", "by",
    "at", "from", "that", "this", "it", "its", "into", "your", "you", "we",
    "our", "their", "they", "he", "she", "his", "her", "will", "can", "not",
    "have", "has", "had", "so", "up", "out", "about", "than", "then",
}
_THIN_CONTENT_WORDS = 300
_IN_DEPTH_WORDS = 1000
_SHINGLE_SIZE = 5
_DUPLICATE_THRESHOLD = 0.7
_MAX_LOCATED_ISSUES = 5  # named examples per issue type before collapsing to a "+N more" summary

_EEAT_PATTERNS = {
    "about": re.compile(r"about", re.I),
    "contact": re.compile(r"contact", re.I),
    "privacy": re.compile(r"privacy", re.I),
    "author": re.compile(r"author|written by|by\s+[A-Z][a-z]+\s+[A-Z][a-z]+", re.I),
}


_EXCLUDED_TEXT_TAGS = {"script", "style", "nav", "footer", "header"}


def _visible_text(soup: BeautifulSoup) -> str:
    # `soup` is a tree shared with every other analysis module (parsed once
    # per page in the worker, not re-parsed per module), so this must be
    # read-only. An earlier version used copy.copy(soup) + decompose() to
    # avoid mutating the shared tree, but measured copy.copy() on a bs4 Tag
    # as a full recursive deep-copy (bs4's Tag.__copy__/_clone), which cost
    # *more* than the redundant parsing this whole change was meant to
    # remove. This walks the tree once, read-only, and skips text under an
    # excluded tag by checking ancestors instead of removing nodes.
    #
    # `type(el) is not NavigableString` matters: find_all(string=True) also
    # matches Comment/CData/Doctype/ProcessingInstruction (all
    # NavigableString subclasses), which soup.get_text() excludes by
    # default -- without this check, HTML comments leak into the "visible"
    # text. Verified byte-identical output against the old decompose+
    # get_text() approach on 51 real crawled pages before switching.
    texts: list[str] = []
    for el in soup.find_all(string=True):
        if type(el) is not NavigableString:
            continue
        if any(parent.name in _EXCLUDED_TEXT_TAGS for parent in el.parents):
            continue
        texts.append(str(el))
    return re.sub(r"\s+", " ", " ".join(texts)).strip()


def _count_syllables(word: str) -> int:
    word = word.lower()
    groups = re.findall(r"[aeiouy]+", word)
    count = len(groups)
    if word.endswith("e") and count > 1:
        count -= 1
    return max(count, 1)


def _flesch_reading_ease(text: str) -> float:
    words = re.findall(r"[A-Za-z']+", text)
    sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    if not words or not sentences:
        return 0.0
    syllables = sum(_count_syllables(w) for w in words)
    score = 206.835 - 1.015 * (len(words) / len(sentences)) - 84.6 * (syllables / len(words))
    return round(max(min(score, 100.0), 0.0), 1)


def _keyword_density(text: str, *, top_n: int = 5) -> list[dict[str, Any]]:
    words = [w.lower() for w in re.findall(r"[A-Za-z']{3,}", text) if w.lower() not in _STOPWORDS]
    if not words:
        return []
    counts = Counter(words)
    total = len(words)
    return [
        {"keyword": word, "count": count, "density_pct": round(count / total * 100, 2)}
        for word, count in counts.most_common(top_n)
    ]


def _shingles(text: str, size: int = _SHINGLE_SIZE) -> set[str]:
    words = text.lower().split()
    return {" ".join(words[i : i + size]) for i in range(max(len(words) - size + 1, 0))}


def _find_duplicate_pairs(page_texts: dict[str, str]) -> list[dict[str, Any]]:
    # Comparing every C(n,2) page pair scales quadratically with page count
    # (measured ~290ms at 51 pages on a real site). An inverted-index
    # candidate-pruning approach was tried first (skip pairs sharing zero
    # shingles, since their similarity is provably 0) but measured
    # *slower* in practice on real content: this site's service pages
    # share enough boilerplate phrasing that only ~15% of pairs got
    # pruned, not enough to offset the cost of building the index. This
    # cheaper exact check instead: Jaccard(A,B) = |A n B| / |A u B| can
    # never exceed min(|A|,|B|) / max(|A|,|B|) (the intersection is at
    # most the smaller set, the union at least the larger one) -- so if
    # that size-ratio upper bound already falls under the threshold, the
    # real similarity is guaranteed to as well, and the expensive set
    # intersection/union can be skipped using only two cached integers, no
    # index. Still exact (same pairs, same threshold), just a smaller,
    # verified-real win (~13-19% faster, not a change in complexity class
    # -- see the Fix 3 discussion for why true sub-quadratic scaling on
    # this kind of templated-content site would require an approximate
    # method like MinHash+LSH instead).
    shingle_sets = {url: _shingles(text) for url, text in page_texts.items()}
    sizes = {url: len(shingles) for url, shingles in shingle_sets.items()}

    duplicates = []
    for (url_a, shingles_a), (url_b, shingles_b) in combinations(shingle_sets.items(), 2):
        size_a, size_b = sizes[url_a], sizes[url_b]
        if not size_a or not size_b:
            continue
        if min(size_a, size_b) / max(size_a, size_b) < _DUPLICATE_THRESHOLD:
            continue
        similarity = len(shingles_a & shingles_b) / len(shingles_a | shingles_b)
        if similarity >= _DUPLICATE_THRESHOLD:
            duplicates.append({"page_a": url_a, "page_b": url_b, "similarity": round(similarity, 2)})
    return duplicates


def _content_depth(word_count: int) -> str:
    if word_count < _THIN_CONTENT_WORDS:
        return "thin"
    if word_count < _IN_DEPTH_WORDS:
        return "moderate"
    return "in_depth"


def _audit_eeat(crawl: CrawlResult) -> dict[str, Any]:
    found = {key: False for key in _EEAT_PATTERNS}
    for page in crawl.pages:
        for key, pattern in _EEAT_PATTERNS.items():
            if found[key]:
                continue
            if pattern.search(page.url):
                found[key] = True
                continue
            if page.html and pattern.search(page.html):
                found[key] = True
    return found


def _compute_score(pages_summary: list[dict], duplicates: list, eeat: dict[str, bool]) -> float:
    if not pages_summary:
        return 0.0
    thin_pages = sum(1 for p in pages_summary if p["content_depth"] == "thin")
    avg_readability = sum(p["readability_score"] for p in pages_summary) / len(pages_summary)

    score = 100.0
    score -= min(thin_pages / len(pages_summary) * 100 * 0.3, 30)
    score -= min(len(duplicates) * 10, 20)
    if avg_readability < 30:
        score -= 15
    score -= sum(10 for present in eeat.values() if not present)
    return max(round(score, 2), 0.0)


def audit_content(crawl: CrawlResult, pages_html: dict[str, BeautifulSoup]) -> dict[str, Any]:
    page_texts: dict[str, str] = {}
    pages_summary: list[dict[str, Any]] = []

    for page in crawl.pages:
        if page.url not in pages_html:
            continue
        text = _visible_text(pages_html[page.url])
        page_texts[page.url] = text
        word_count = len(text.split())
        pages_summary.append(
            {
                "url": page.url,
                "word_count": word_count,
                "readability_score": _flesch_reading_ease(text),
                "content_depth": _content_depth(word_count),
                "top_keywords": _keyword_density(text),
            }
        )

    duplicates = _find_duplicate_pairs(page_texts)
    eeat = _audit_eeat(crawl)

    issues: list[str] = []
    thin_pages = [p for p in pages_summary if p["content_depth"] == "thin"]
    if thin_pages:
        shown = ", ".join(f"{p['url']} ({p['word_count']} words)" for p in thin_pages[:_MAX_LOCATED_ISSUES])
        remainder = len(thin_pages) - _MAX_LOCATED_ISSUES
        tail = f" (+{remainder} more)" if remainder > 0 else ""
        issues.append(f"{len(thin_pages)} page(s) with thin content (<{_THIN_CONTENT_WORDS} words): {shown}{tail}")
    if duplicates:
        shown = "; ".join(
            f"{d['page_a']} ~ {d['page_b']} ({round(d['similarity'] * 100)}% similar)"
            for d in duplicates[:_MAX_LOCATED_ISSUES]
        )
        remainder = len(duplicates) - _MAX_LOCATED_ISSUES
        tail = f" (+{remainder} more)" if remainder > 0 else ""
        issues.append(f"{len(duplicates)} pair(s) of pages with near-duplicate content: {shown}{tail}")
    for key, present in eeat.items():
        if not present:
            issues.append(f"No {key} signal detected anywhere on the {len(crawl.pages)} page(s) crawled")

    score = _compute_score(pages_summary, duplicates, eeat)

    return {
        "score": score,
        "pages": pages_summary,
        "duplicate_content": duplicates,
        "eeat": eeat,
        "issues": issues,
        "passed": [] if issues else ["No content SEO issues detected"],
    }
