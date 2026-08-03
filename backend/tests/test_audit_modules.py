import asyncio

from app.services import onpage_seo, scoring
from app.services.crawler import CrawledPage, CrawlResult
from app.services.performance import fetch_pagespeed


def test_technical_seo_detects_expected_issues(audit_results):
    technical = audit_results["technical"]
    assert technical["robots_txt"]["status"] == "exists"
    assert technical["robots_txt"]["disallow_count"] == 1
    assert technical["sitemap"]["status"] == "exists"
    assert technical["sitemap"]["url_count"] == 6
    assert len(technical["broken_links"]) >= 1
    assert 0 <= technical["score"] <= 100


def test_onpage_seo_detects_expected_issues(audit_results):
    onpage = audit_results["onpage"]
    assert onpage["titles"]["duplicates"]
    assert onpage["meta_descriptions"]["missing"]
    assert onpage["headings"]["multiple_h1"]
    assert onpage["images"]["missing_alt"]
    orphans = onpage["internal_links"]["orphan_pages"]
    assert any(u.endswith("/orphan.html") for u in orphans)
    # These are all linked directly from the fixture homepage via a
    # root-relative href="/" -- exactly the pattern that used to produce a
    # duplicate homepage entry and non-deterministically strand them as
    # false-positive orphans (see test_crawler.py's dedup test and
    # test_orphan_detection_is_independent_of_base_url_spelling below).
    for suffix in ("/about.html", "/contact.html", "/blog/post1.html"):
        assert not any(u.endswith(suffix) for u in orphans), f"{suffix} incorrectly flagged as orphan"


def test_orphan_detection_is_independent_of_base_url_spelling():
    # Regression test for the trailing-slash homepage-duplication bug:
    # under concurrent, non-deterministic crawl order, either URL spelling
    # of the homepage could end up as crawl.base_url depending on which
    # variant a worker happened to queue/crawl first. Directly simulates
    # both outcomes of that race (same pages, same links, only base_url's
    # exact string differs) and asserts the orphan result is identical
    # either way -- it must not depend on which spelling "won".
    pages = [
        CrawledPage(
            url="https://example.com", status_code=200, html="", headers={}, load_time_ms=1,
            internal_links=["https://example.com/a", "https://example.com/b"],
        ),
        CrawledPage(
            url="https://example.com/a", status_code=200, html="", headers={}, load_time_ms=1,
            internal_links=["https://example.com/c"],
        ),
        CrawledPage(
            url="https://example.com/b", status_code=200, html="", headers={}, load_time_ms=1,
            internal_links=[],
        ),
        CrawledPage(
            url="https://example.com/c", status_code=200, html="", headers={}, load_time_ms=1,
            internal_links=[],
        ),
    ]

    def _orphans_for(base_url: str) -> set[str]:
        crawl = CrawlResult(
            base_url=base_url, pages=pages, sitemap_urls=[], robots_txt=None,
            robots_txt_error=None, sitemap_error=None,
        )
        return set(onpage_seo._audit_internal_links(crawl)["orphan_pages"])

    # Neither spelling of the homepage should produce a different result --
    # _audit_internal_links normalizes crawl.base_url itself before using
    # it as the BFS root (defense in depth on top of the crawler already
    # normalizing its seed), specifically so this doesn't depend on which
    # variant a non-deterministic crawl happened to settle on.
    no_slash = _orphans_for("https://example.com")
    with_slash = _orphans_for("https://example.com/")
    assert no_slash == with_slash == set(), (
        f"orphan result depends on base_url spelling: no_slash={no_slash!r} with_slash={with_slash!r}"
    )


def test_content_seo_detects_expected_signals(audit_results):
    content = audit_results["content"]
    assert content["eeat"]["about"] is True
    assert content["eeat"]["contact"] is True
    assert content["eeat"]["privacy"] is True
    assert content["eeat"]["author"] is True
    post = next(p for p in content["pages"] if p["url"].endswith("/blog/post1.html"))
    assert post["word_count"] > 300
    assert post["content_depth"] in {"moderate", "in_depth"}


def test_schema_audit_detects_expected_types(audit_results):
    schema = audit_results["schema"]
    assert schema["existing"]["Organization"] is True
    assert schema["existing"]["FAQ"] is True
    assert schema["existing"]["Product"] is False
    assert "Product" in schema["missing"]


def test_security_audit_flags_missing_https_and_headers(audit_results):
    security = audit_results["security"]
    assert security["https"] is False
    assert {"HSTS", "CSP", "X-Frame-Options"}.issubset(set(security["headers"]["missing"]))
    assert security["score"] < 50


def test_mobile_audit_finds_viewport_tag(audit_results):
    mobile = audit_results["mobile"]
    assert mobile["viewport"]["present"] is True
    assert mobile["viewport"]["valid"] is True
    assert mobile["layout"]["error"] is None


def test_geo_aeo_audit_detects_expected_gaps(audit_results):
    geo_aeo = audit_results["geo_aeo"]
    # The fixture site has no byline/date on its one substantial page, no
    # question-phrased headings, and no tables/lists anywhere -- every
    # geo_aeo signal should come back negative, deterministically.
    assert any(url.endswith("/blog/post1.html") for url in geo_aeo["pages_missing_authorship"])
    assert geo_aeo["faq_heading_count"] == 0
    assert geo_aeo["structured_content_pages"] == []
    assert geo_aeo["score"] == 20.0


def test_scoring_engine_combines_section_scores(audit_results):
    result = scoring.compute_seo_score(
        scoring.SectionScores(
            technical=audit_results["technical"]["score"],
            onpage=audit_results["onpage"]["score"],
            performance=50.0,
            content=audit_results["content"]["score"],
            security=audit_results["security"]["score"],
            schema=audit_results["schema"]["score"],
            geo_aeo=audit_results["geo_aeo"]["score"],
        )
    )
    assert 0 <= result["overall_score"] <= 100
    assert result["grade"] in {"A+", "A", "B", "C", "D"}


def test_pagespeed_skips_gracefully_without_api_key():
    result = asyncio.run(fetch_pagespeed("https://example.com", api_key=""))
    assert result["skipped"] is True
    assert result["score"] == 50.0
