import asyncio

from app.services.ai_engine import generate_recommendations
from app.services.pdf_generator import build_report_html, render_pdf_bytes

_SAMPLE_AUDIT_DATA = {
    "url": "https://example.com",
    "generated_at": "2026-07-24T00:00:00+00:00",
    "score": {
        "overall_score": 74.5,
        "grade": "B",
        "technical_score": 80.0,
        "onpage_score": 70.0,
        "performance_score": 65.0,
        "content_score": 85.0,
        "geo_aeo_score": 55.0,
        "security_score": 60.0,
        "schema_score": 50.0,
    },
    "sections": {
        "technical": {"score": 80.0, "issues": ["1 broken link detected"], "passed": ["Sitemap present"]},
        "onpage": {"score": 70.0, "issues": ["2 pages missing meta description"], "passed": []},
        "content": {"score": 85.0, "issues": [], "passed": ["No thin content detected"]},
        "schema": {"score": 50.0, "issues": ["Missing schema types: Product, Breadcrumb"], "passed": []},
        "security": {"score": 60.0, "issues": ["Missing security headers: HSTS, CSP"], "passed": []},
        "mobile": {"score": 90.0, "issues": [], "passed": ["Viewport tag present"]},
        "performance": {"score": 65.0, "issues": ["Mobile performance score is poor"], "passed": []},
        "geo_aeo": {"score": 55.0, "issues": ["No FAQ-style headings found"], "passed": []},
    },
    "ai": {
        "summary": "Overall a solid site with a few technical and security gaps to close.",
        "high_priority": [
            {
                "issue": "Missing HSTS and CSP headers",
                "explanation": "Leaves the site more exposed to downgrade and injection attacks.",
                "fix": "Add Strict-Transport-Security and Content-Security-Policy response headers.",
                "estimated_impact": "high",
            }
        ],
        "medium_priority": [],
        "low_priority": [],
        "roadmap_30_day": [
            {"task": "Add missing meta descriptions", "impact": "medium", "difficulty": "low", "expected_result": "Improved CTR from search results"}
        ],
        "roadmap_60_day": [],
        "roadmap_90_day": [],
        "skipped": False,
        "reason": None,
    },
}


def test_generate_recommendations_skips_gracefully_without_api_key():
    result = asyncio.run(
        generate_recommendations({"url": "https://example.com", "sections": {}}, api_key="", model="gpt-4o-mini")
    )
    assert result["skipped"] is True
    assert result["high_priority"] == []
    assert result["roadmap_30_day"] == []


def test_build_report_html_includes_key_content():
    html = build_report_html(_SAMPLE_AUDIT_DATA)
    assert "Sanddex" in html
    assert "example.com" in html
    assert "Missing HSTS and CSP headers" in html
    assert "window.Chart" in html or "Chart" in html  # vendored chart.js inlined


def test_render_pdf_bytes_produces_a_real_pdf():
    html = build_report_html(_SAMPLE_AUDIT_DATA)
    pdf_bytes = asyncio.run(render_pdf_bytes(html))
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 1000
