

"""Security audit: SSL certificate validity, HSTS, CSP, X-Frame-Options,
and other security response headers. Consumes a `CrawlResult` from
`services.crawler` and returns a dict matching `audit_results.data` for
section="security", with a 0-100 `score`.
"""

import asyncio
import ssl
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

from app.services.crawler import CrawlResult

_SECURITY_HEADERS = {
    "strict-transport-security": "HSTS",
    "content-security-policy": "CSP",
    "x-frame-options": "X-Frame-Options",
    "x-content-type-options": "X-Content-Type-Options",
    "referrer-policy": "Referrer-Policy",
}


async def _check_ssl(hostname: str) -> dict[str, Any]:
    context = ssl.create_default_context()
    writer = None
    try:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(hostname, 443, ssl=context, server_hostname=hostname),
            timeout=6,
        )
        cert = writer.get_extra_info("ssl_object").getpeercert()

        not_after = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
        days_remaining = (not_after - datetime.now(timezone.utc)).days
        return {"valid": True, "expires_at": not_after.isoformat(), "days_remaining": days_remaining, "error": None}
    except (ssl.SSLError, OSError, asyncio.TimeoutError) as exc:
        return {"valid": False, "expires_at": None, "days_remaining": None, "error": str(exc)}
    finally:
        # wait_closed() on an SSL transport can hang well past any
        # reasonable bound on some platforms (a known asyncio/Proactor quirk
        # on Windows) -- measured taking 30s here despite the connection and
        # handshake above completing in well under a second. We already
        # have the cert data by this point, so a slow teardown must not be
        # allowed to eat into the audit's time budget.
        if writer is not None:
            writer.close()
            try:
                await asyncio.wait_for(writer.wait_closed(), timeout=2)
            except (asyncio.TimeoutError, OSError, ssl.SSLError):
                pass


def _audit_headers(headers: dict[str, str]) -> dict[str, Any]:
    lower_headers = {k.lower(): v for k, v in headers.items()}
    present = {}
    missing = []
    for header, label in _SECURITY_HEADERS.items():
        if header in lower_headers:
            present[label] = lower_headers[header]
        else:
            missing.append(label)
    return {"present": present, "missing": missing}


def _compute_score(ssl_result: dict, headers_result: dict, is_https: bool) -> float:
    score = 100.0
    if not is_https:
        score -= 40
    elif not ssl_result["valid"]:
        score -= 40
    elif ssl_result["days_remaining"] is not None and ssl_result["days_remaining"] < 14:
        score -= 10

    score -= min(len(headers_result["missing"]) * 8, 40)
    return max(round(score, 2), 0.0)


async def audit_security(crawl: CrawlResult) -> dict[str, Any]:
    parsed = urlparse(crawl.base_url)
    is_https = parsed.scheme == "https"

    ssl_result = await _check_ssl(parsed.hostname) if is_https and parsed.hostname else {
        "valid": False, "expires_at": None, "days_remaining": None, "error": "site is not served over https"
    }

    # pages[0] is NOT reliably the homepage: pages are appended in whatever
    # order concurrent crawl workers finish, not the order they were queued
    # in -- a faster-responding page can easily land first. Match on
    # base_url explicitly so the "on the homepage" text below is actually
    # true, not just usually true.
    homepage = next((p for p in crawl.pages if p.url == crawl.base_url), crawl.pages[0] if crawl.pages else None)
    homepage_headers = homepage.headers if homepage else {}
    headers_result = _audit_headers(homepage_headers)

    page_ref = f"(checked on the homepage: {homepage.url})" if homepage else ""
    issues: list[str] = []
    if not is_https:
        issues.append(f"Site is not served over HTTPS: {crawl.base_url}")
    elif not ssl_result["valid"]:
        issues.append(f"SSL certificate invalid for {parsed.hostname}: {ssl_result['error']}")
    if headers_result["missing"]:
        issues.append(f"Missing security headers: {', '.join(headers_result['missing'])} {page_ref}")

    score = _compute_score(ssl_result, headers_result, is_https)

    return {
        "score": score,
        "https": is_https,
        "ssl": ssl_result,
        "headers": headers_result,
        "issues": issues,
        "passed": [] if issues else ["No security issues detected"],
    }
