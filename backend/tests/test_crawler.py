def test_crawl_discovers_all_fixture_pages(crawl_result):
    base = crawl_result.base_url
    urls = {p.url for p in crawl_result.pages}
    expected = {
        base + suffix
        for suffix in ["/", "/about.html", "/contact.html", "/privacy.html", "/blog/post1.html", "/orphan.html"]
    }
    assert expected.issubset(urls)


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
