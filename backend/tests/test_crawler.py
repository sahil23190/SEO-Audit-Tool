def test_crawl_discovers_all_fixture_pages(crawl_result):
    base = crawl_result.base_url
    urls = {p.url for p in crawl_result.pages}
    # base_url itself is the normalized root (no trailing slash -- see
    # crawler._normalize_url); a bare "/" suffix would double up the slash
    # a normalized root never has.
    expected = {base} | {
        base + suffix
        for suffix in ["/about.html", "/contact.html", "/privacy.html", "/blog/post1.html", "/orphan.html"]
    }
    assert expected.issubset(urls)


def test_crawl_deduplicates_homepage_despite_root_relative_links(crawl_result):
    # The fixture site's seed URL (fixture_site_url, see conftest.py) has
    # no trailing slash, but about.html/contact.html/blog/post1.html all
    # link back to the homepage via a root-relative href="/" -- which
    # resolves (via urljoin) to the *with*-trailing-slash form. Before
    # URL normalization, that meant the crawler queued and crawled the
    # homepage twice, under two different URL strings, which in turn
    # broke onpage_seo's orphan-page BFS whenever the "wrong" variant
    # ended up as its root (see the same-day bug report and fix). Exactly
    # one homepage entry, regardless of how it was reached, is the
    # invariant that fix depends on.
    base = crawl_result.base_url
    homepage_entries = [p for p in crawl_result.pages if p.url.rstrip("/") == base.rstrip("/")]
    assert len(homepage_entries) == 1, (
        f"expected exactly one homepage entry, found {[p.url for p in homepage_entries]}"
    )


def test_normalize_url_collapses_equivalent_variants():
    from app.services.crawler import _normalize_url

    # Trailing slash on the bare root collapses to no slash.
    assert _normalize_url("https://example.com/", scheme="https") == "https://example.com"
    assert _normalize_url("https://example.com", scheme="https") == "https://example.com"
    # Trailing slash on a deeper path also collapses.
    assert _normalize_url("https://example.com/foo/", scheme="https") == "https://example.com/foo"
    assert _normalize_url("https://example.com/foo", scheme="https") == "https://example.com/foo"
    # www. is stripped, matching _normalize_netloc's same-domain semantics.
    assert _normalize_url("https://www.example.com/foo", scheme="https") == "https://example.com/foo"
    # An explicit http:// link on an https:// site normalizes to the
    # site's own (seed) scheme, not a hardcoded preference -- an http-only
    # site must not have its URLs "upgraded" to a scheme it doesn't serve.
    assert _normalize_url("http://example.com/foo", scheme="https") == "https://example.com/foo"
    assert _normalize_url("https://example.com/foo", scheme="http") == "http://example.com/foo"
    # Query strings are preserved (not part of the duplication problem
    # being solved here).
    assert _normalize_url("https://example.com/foo?x=1", scheme="https") == "https://example.com/foo?x=1"


def test_crawl_captures_robots_txt(crawl_result):
    assert crawl_result.robots_txt is not None
    assert "Disallow" in crawl_result.robots_txt


def test_crawl_captures_sitemap(crawl_result):
    assert crawl_result.sitemap_error is None
    assert len(crawl_result.sitemap_urls) == 6


def test_crawl_records_broken_link_status(crawl_result):
    missing = next(p for p in crawl_result.pages if p.url.endswith("/missing.html"))
    assert missing.status_code == 404


def test_crawl_records_redirect_chain(crawl_result):
    redirected = next(p for p in crawl_result.pages if p.url.endswith("/redirect-me"))
    assert redirected.redirect_chain
