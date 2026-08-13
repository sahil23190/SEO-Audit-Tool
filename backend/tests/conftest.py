import asyncio
import time

import pytest
from bs4 import BeautifulSoup
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from jose import jwk as jose_jwk, jwt as jose_jwt
from jose.constants import ALGORITHMS

from app.core.config import get_settings
from app.services import (
    content_seo, geo_aeo_audit, mobile_audit, onpage_seo, schema_audit, security_audit, technical_seo,
)
from app.services.crawler import crawl_site
from tests.fixture_site import start_fixture_site

_TEST_KID = "test-kid"
_TEST_USER_ID = "11111111-1111-1111-1111-111111111111"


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
    monkeypatch.setenv("BING_WEBMASTER_API_KEY", "")
    monkeypatch.setenv("TRENDS_API_BASE_URL", "")
    # A real (throwaway) Fernet key, not a placeholder string -- crypto.py
    # would fail to construct a Fernet instance otherwise.
    monkeypatch.setenv("TOKEN_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setenv("OAUTH_STATE_SECRET", "test-oauth-state-secret")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def make_token(monkeypatch):
    """Mints Supabase-shaped access tokens signed with a throwaway RSA
    keypair, and points app.core.security's JWKS fetch at that keypair's
    public half instead of the network -- mirrors how the real project's
    asymmetric (JWKS-based) token verification works without any HTTP call.
    """
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode()
    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()
    public_jwk = jose_jwk.construct(public_pem, ALGORITHMS.RS256).to_dict()
    public_jwk["kid"] = _TEST_KID

    import app.core.security as security_module

    monkeypatch.setattr(security_module, "_fetch_jwks", lambda **_kwargs: {_TEST_KID: public_jwk})

    def _make(
        *,
        sub: str = _TEST_USER_ID,
        aud: str = "authenticated",
        exp_delta: int = 3600,
        kid: str = _TEST_KID,
        key: str = private_pem,
    ) -> str:
        claims = {"sub": sub, "aud": aud, "exp": int(time.time()) + exp_delta}
        return jose_jwt.encode(claims, key, algorithm="RS256", headers={"kid": kid})

    return _make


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
