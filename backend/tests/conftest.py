import asyncio

import pytest
from bs4 import BeautifulSoup

from app.core.config import get_settings
from app.services import (
    content_seo, geo_aeo_audit, mobile_audit, onpage_seo, schema_audit, security_audit, technical_seo,
)
from app.services.crawler import crawl_site
from tests.fixture_site import start_fixture_site


@pytest.fixture(autouse=True)
def _isolate_secrets(monkeypatch):
    """Tests must be hermetic regardless of what's in the developer's real
    `.env` -- without this, a live OPENAI_API_KEY/GOOGLE_PAGESPEED_API_KEY
    on the local machine would make tests fire real, non-deterministic
    (and billable) API calls instead of exercising the graceful-skip paths
    they're meant to test."""
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("GOOGLE_PAGESPEED_API_KEY", "")
    monkeypatch.setenv("WEBHOOK_URL", "")
    monkeypatch.setenv("SUPABASE_JWT_SECRET", "test-secret")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture(scope="session")
def fixture_site_url():
    server, url = start_fixture_site()
    yield url
    server.shutdown()
    server.server_close()


@pytest.fixture(scope="session")
def crawl_result(fixture_site_url):
    """Crawls the local fixture site once and reuses the result across every
    audit-module test -- crawling is the expensive part (real Playwright
    navigations), the audit functions themselves are cheap pure analysis."""
    return asyncio.run(crawl_site(fixture_site_url, max_pages=20))


@pytest.fixture(scope="session")
def audit_results(crawl_result):
    pages_html = {page.url: BeautifulSoup(page.html, "lxml") for page in crawl_result.pages if page.html}

    async def _run_all():
        return await asyncio.gather(
            technical_seo.audit_technical(crawl_result, pages_html),
            asyncio.to_thread(onpage_seo.audit_onpage, crawl_result, pages_html),
            asyncio.to_thread(content_seo.audit_content, crawl_result, pages_html),
            asyncio.to_thread(schema_audit.audit_schema, crawl_result, pages_html),
            security_audit.audit_security(crawl_result),
            mobile_audit.audit_mobile(crawl_result, pages_html),
            asyncio.to_thread(geo_aeo_audit.audit_geo_aeo, crawl_result, pages_html),
        )

    technical, onpage, content, schema, security, mobile, geo_aeo = asyncio.run(_run_all())
    return {
        "technical": technical,
        "onpage": onpage,
        "content": content,
        "schema": schema,
        "security": security,
        "mobile": mobile,
        "geo_aeo": geo_aeo,
    }
