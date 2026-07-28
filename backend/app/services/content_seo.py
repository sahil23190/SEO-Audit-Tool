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

from bs4 import BeautifulSoup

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

_EEAT_PATTERNS = {
    "about": re.compile(r"about", re.I),
    "contact": re.compile(r"contact", re.I),
    "privacy": re.compile(r"privacy", re.I),
    "author": re.compile(r"author|written by|by\s+[A-Z][a-z]+\s+[A-Z][a-z]+", re.I),
}


def _visible_text(soup: BeautifulSoup) -> str:
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    return re.sub(r"\s+", " ", soup.get_text(separator=" ")).strip()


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
    shingle_sets = {url: _shingles(text) for url, text in page_texts.items()}
    duplicates = []
    for (url_a, shingles_a), (url_b, shingles_b) in combinations(shingle_sets.items(), 2):
        if not shingles_a or not shingles_b:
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


def audit_content(crawl: CrawlResult) -> dict[str, Any]:
    page_texts: dict[str, str] = {}
    pages_summary: list[dict[str, Any]] = []

    for page in crawl.pages:
        if not page.html:
            continue
        text = _visible_text(BeautifulSoup(page.html, "lxml"))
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
    thin = [p["url"] for p in pages_summary if p["content_depth"] == "thin"]
    if thin:
        issues.append(f"{len(thin)} page(s) with thin content (<{_THIN_CONTENT_WORDS} words)")
    if duplicates:
        issues.append(f"{len(duplicates)} pair(s) of pages with near-duplicate content")
    for key, present in eeat.items():
        if not present:
            issues.append(f"No {key} signal detected")

    score = _compute_score(pages_summary, duplicates, eeat)

    return {
        "score": score,
        "pages": pages_summary,
        "duplicate_content": duplicates,
        "eeat": eeat,
        "issues": issues,
        "passed": [] if issues else ["No content SEO issues detected"],
    }
