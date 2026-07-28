import asyncio

from app.services import scoring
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
    assert any(u.endswith("/orphan.html") for u in onpage["internal_links"]["orphan_pages"])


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


def test_scoring_engine_combines_section_scores(audit_results):
    result = scoring.compute_seo_score(
        scoring.SectionScores(
            technical=audit_results["technical"]["score"],
            onpage=audit_results["onpage"]["score"],
            performance=50.0,
            content=audit_results["content"]["score"],
            security=audit_results["security"]["score"],
            schema=audit_results["schema"]["score"],
        )
    )
    assert 0 <= result["overall_score"] <= 100
    assert result["grade"] in {"A+", "A", "B", "C", "D"}


def test_pagespeed_skips_gracefully_without_api_key():
    result = asyncio.run(fetch_pagespeed("https://example.com", api_key=""))
    assert result["skipped"] is True
    assert result["score"] == 50.0
