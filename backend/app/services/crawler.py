
"""Site crawler: Playwright fetches each page (so JS-rendered content is
captured), BeautifulSoup4 parses the resulting HTML to discover further
internal links. Seeded from the target URL plus any XML sitemap(s)
discovered via robots.txt or the conventional /sitemap.xml location.
Output feeds every other `services.*` audit module.
"""

import asyncio
from dataclasses import dataclass, field
from typing import Awaitable, Callable
from urllib.parse import urljoin, urlparse, urlunparse
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup
from lxml import etree
from playwright.async_api import Browser, Response, async_playwright

_SKIP_EXTENSIONS = (
    ".pdf", ".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp", ".ico",
    ".zip", ".rar", ".mp4", ".mp3", ".css", ".js", ".xml", ".woff", ".woff2",
)
_SKIP_SCHEMES = ("mailto:", "tel:", "javascript:")
_HTTP_TIMEOUT = httpx.Timeout(6.0)
_NAV_TIMEOUT_MS = 18_000
# A too-tight nav timeout doesn't just mean "one page missing" -- when it's
# the seed/homepage that fails, onpage/content/mobile all cascade to a
# score of 0 (they have nothing to analyze), which reads as a data-quality
# bug, not just slowness. Measured this happening in practice at 7s.
# Two retries (three attempts total) on a transient nav failure/timeout --
# a real shared-hosting site still showed an occasional page timing out
# even at concurrency=5 with one retry (~1 in 51 pages, measured directly).
# The extra attempt only costs time on the rare page that's actually
# flaking, and there's headroom for it in the crawl's own outer timeout.
_LOAD_PAGE_RETRIES = 2
# Exponential backoff before each retry (1s, then 2s for our 2-retry cap)
# rather than retrying immediately -- a transient failure caused by a
# shared host being momentarily overloaded is more likely to have cleared
# by the time we come back if we actually wait, instead of hammering the
# same struggling host again right away.
_RETRY_BACKOFF_BASE_SECONDS = 1.0
_MAX_SUB_SITEMAPS = 5  # cap fan-out for a sitemapindex (some sites declare dozens, one per locale/section)
_MAX_SITEMAP_CANDIDATES = 3
_DISCOVERY_TIMEOUT = 6.0  # hard deadline for robots.txt + sitemap discovery, see crawl_site()
# A site explicitly asking to be crawled slower (robots.txt Crawl-delay)
# should not just be ignored because our own concurrency cap already
# behaves reasonably by default -- but an unbounded value would let one
# site's declared preference swallow the whole audit's time budget, so
# it's honored up to this ceiling rather than verbatim.
_MAX_CRAWL_DELAY = 5.0
# httpx's bare default request (UA "python-httpx/x.x.x", no Accept-Language
# at all) gets 403'd by some hosting-provider edges/WAFs even though the
# same host serves the page fine to a real browser -- confirmed by testing
# directly against a real site's edge (Hostinger's "hcdn") that the missing
# Accept-Language header, not the User-Agent, was what triggered the block.
# Playwright's page fetches already look like a browser, but the raw httpx
# calls below (robots.txt, sitemap, link-existence checks) need this set
# explicitly.
BROWSER_REQUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

ProgressCallback = Callable[[int, int], Awaitable[None]]


@dataclass
class LinkOccurrence:
    url: str
    text: str


@dataclass
class CrawledPage:
    url: str
    status_code: int
    html: str
    headers: dict[str, str]
    load_time_ms: float
    redirect_chain: list[str] = field(default_factory=list)
    internal_links: list[str] = field(default_factory=list)
    external_links: list[str] = field(default_factory=list)
    # Every internal <a> occurrence with its visible text, not deduped --
    # lets downstream checks (e.g. broken-link reporting) say exactly which
    # link, with what label, on which page, instead of just a bare count.
    internal_link_occurrences: list[LinkOccurrence] = field(default_factory=list)
    fetch_error: str | None = None


@dataclass
class CrawlResult:
    base_url: str
    pages: list[CrawledPage]
    sitemap_urls: list[str]
    robots_txt: str | None
    robots_txt_error: str | None = None
    sitemap_error: str | None = None


def _normalize_netloc(netloc: str) -> str:
    return netloc.lower().removeprefix("www.")


def _is_same_domain(url: str, base_netloc: str) -> bool:
    return _normalize_netloc(urlparse(url).netloc) == base_netloc


def _normalize_url(url: str, *, scheme: str) -> str:
    # Canonical form for crawl dedup (the `seen` set, the queue, and
    # crawl.base_url) -- without this, the same page reachable via two
    # different href spellings (a root-relative "/" link discovered
    # mid-crawl vs. the bare seed URL with no trailing slash, or an
    # explicit http:// link on an https:// site) gets queued and crawled
    # as two separate CrawledPage entries. That silently breaks anything
    # that depends on exact URL-string matching across pages -- confirmed
    # in practice: onpage_seo's orphan-page detector starts its
    # reachability BFS from crawl.base_url, and under concurrent,
    # non-deterministic crawl order, whichever URL variant *didn't* get
    # crawled as the "real" root left large parts of the link graph
    # unreachable, mislabeling heavily-linked pages as orphans.
    #
    # `scheme` is always the site's own primary scheme (the one the audit
    # was seeded with), not a hardcoded "https" -- forcing an http-only
    # site's URLs to https would make every normalized URL fail to load.
    # Host is lowercased and "www." is stripped (matching
    # _normalize_netloc, so a link's dedup identity matches the same-domain
    # check's notion of "the same site"). A trailing "/" is dropped from
    # the path so the bare domain and its root ("example.com" vs.
    # "example.com/") collapse to one form.
    parsed = urlparse(url)
    netloc = _normalize_netloc(parsed.netloc)
    path = parsed.path.rstrip("/")
    return urlunparse((scheme, netloc, path, parsed.params, parsed.query, ""))


def _is_crawlable(url: str) -> bool:
    if any(url.lower().startswith(s) for s in _SKIP_SCHEMES):
        return False
    path = urlparse(url).path.lower()
    return not path.endswith(_SKIP_EXTENSIONS)


async def _fetch_robots_txt(client: httpx.AsyncClient, base_url: str) -> tuple[str | None, str | None, list[str]]:
    robots_url = urljoin(base_url, "/robots.txt")
    try:
        resp = await client.get(robots_url)
        if resp.status_code >= 400:
            return None, f"robots.txt returned HTTP {resp.status_code}", []
        text = resp.text
        sitemap_urls = [
            line.split(":", 1)[1].strip()
            for line in text.splitlines()
            if line.lower().startswith("sitemap:")
        ]
        return text, None, sitemap_urls
    except httpx.HTTPError as exc:
        return None, str(exc), []


async def _fetch_sitemap_urls(
    client: httpx.AsyncClient, sitemap_url: str, *, depth: int = 0
) -> tuple[list[str], str | None]:
    if depth > 2:
        return [], None
    try:
        resp = await client.get(sitemap_url)
        if resp.status_code >= 400:
            return [], f"{sitemap_url} returned HTTP {resp.status_code}"
        root = etree.fromstring(resp.content)
    except (httpx.HTTPError, etree.XMLSyntaxError) as exc:
        return [], f"{sitemap_url}: {exc}"

    tag = etree.QName(root.tag).localname
    locs = [loc.text.strip() for loc in root.iter() if etree.QName(loc.tag).localname == "loc" and loc.text]

    if tag == "sitemapindex":
        # A sitemap index can fan out to dozens of sub-sitemaps (one per
        # locale/section/year, ...). Fetching them one at a time here used
        # to blow the crawl's time budget entirely on its own -- a real
        # site's index took 40s+ by itself, and this ran before the crawl's
        # own timeout safety net even started counting. Capping the fan-out
        # and fetching concurrently bounds this regardless of index size;
        # the discovery-phase deadline in crawl_site() is the hard backstop
        # either way.
        sub_sitemaps = locs[:_MAX_SUB_SITEMAPS]
        results = await asyncio.gather(
            *(_fetch_sitemap_urls(client, sub, depth=depth + 1) for sub in sub_sitemaps)
        )
        urls: list[str] = []
        error: str | None = None
        for sub_urls, err in results:
            urls.extend(sub_urls)
            if err and error is None:
                error = err
        return urls, error

    return locs, None


async def _load_page_once(browser: Browser, url: str) -> CrawledPage:
    context = await browser.new_context()
    page = await context.new_page()
    start = asyncio.get_event_loop().time()
    try:
        response: Response | None = await page.goto(
            url, wait_until="domcontentloaded", timeout=_NAV_TIMEOUT_MS
        )
        html = await page.content()
        load_time_ms = (asyncio.get_event_loop().time() - start) * 1000

        redirect_chain: list[str] = []
        if response is not None:
            request = response.request
            hop = request.redirected_from
            while hop is not None:
                redirect_chain.insert(0, hop.url)
                hop = hop.redirected_from

        status_code = response.status if response is not None else 0
        headers = await response.all_headers() if response is not None else {}

        return CrawledPage(
            url=url,
            status_code=status_code,
            html=html,
            headers=headers,
            load_time_ms=load_time_ms,
            redirect_chain=redirect_chain,
        )
    except Exception as exc:  # noqa: BLE001 -- a single page failing must not kill the crawl
        load_time_ms = (asyncio.get_event_loop().time() - start) * 1000
        return CrawledPage(
            url=url, status_code=0, html="", headers={}, load_time_ms=load_time_ms, fetch_error=str(exc)
        )
    finally:
        await context.close()


async def _load_page(browser: Browser, url: str) -> CrawledPage:
    # A transient nav failure on the seed/homepage URL is disproportionately
    # costly -- every downstream module that needs page HTML (onpage,
    # content, mobile) scores 0 with nothing to analyze, not just "missing
    # one page." Retries catch the common case (a slow/blocked load, or a
    # shared host momentarily struggling under concurrent load) without
    # meaningfully extending a healthy crawl's time (retries, and the
    # backoff delay before each one, only happen on failure -- a healthy
    # page pays none of this).
    result = await _load_page_once(browser, url)
    attempts = 0
    while result.fetch_error is not None and attempts < _LOAD_PAGE_RETRIES:
        await asyncio.sleep(_RETRY_BACKOFF_BASE_SECONDS * (2**attempts))
        attempts += 1
        result = await _load_page_once(browser, url)
    return result


_MAX_LINK_OCCURRENCES_PER_PAGE = 200  # bound memory on nav-heavy pages; occurrences are only used for issue reporting


def _anchor_label(anchor) -> str:
    text = anchor.get_text(strip=True)
    if text:
        return text
    # Icon-only buttons/links (nav toggles, social icons) have no visible
    # text -- fall back to accessible labels so the link is still nameable
    # in an issue description instead of showing up blank.
    return (anchor.get("aria-label") or anchor.get("title") or "").strip()


def _extract_links(page: CrawledPage, base_netloc: str, base_scheme: str) -> None:
    if not page.html:
        return
    soup = BeautifulSoup(page.html, "lxml")
    internal: set[str] = set()
    external: set[str] = set()
    occurrences: list[LinkOccurrence] = []
    for anchor in soup.find_all("a", href=True):
        href = urljoin(page.url, anchor["href"].strip())
        href = href.split("#", 1)[0]
        if not href or not _is_crawlable(href):
            continue
        if _is_same_domain(href, base_netloc):
            # Normalized so this matches the exact same-page URL string
            # used everywhere else (the `seen`/queue dedup, crawl.pages,
            # crawl.base_url) -- see _normalize_url for why this matters.
            # Not applied to external links: rewriting an unrelated site's
            # scheme to match ours would be meaningless (and we never
            # crawl external links anyway, only report them).
            href = _normalize_url(href, scheme=base_scheme)
            internal.add(href)
            if len(occurrences) < _MAX_LINK_OCCURRENCES_PER_PAGE:
                occurrences.append(LinkOccurrence(url=href, text=_anchor_label(anchor)))
        else:
            external.add(href)
    page.internal_links = sorted(internal)
    page.external_links = sorted(external)
    page.internal_link_occurrences = occurrences


async def crawl_site(
    url: str,
    *,
    # Covers a full small-to-medium business/marketing site with real
    # headroom -- measured a real 51-55 page site (sitemap pages + blog
    # posts discovered via links) fully crawling well under this cap.
    # Deliberately not "unlimited": a large catalog/blog site (thousands of
    # pages) would blow the time budget and hammer the target server for no
    # proportional benefit inside a single synchronous audit.
    max_pages: int = 75,
    # Real shared hosting can buckle under this many simultaneous Playwright
    # page loads -- measured directly against a live shared-hosting site:
    # 5 concurrent requests peaked at 8.8s; 8 concurrent produced 14 false
    # "broken" pages (real pages that just didn't respond fast enough under
    # that load) out of 51, 10 concurrent produced 24. That's not the site
    # being down, it's us self-inflicting timeouts that then get
    # misreported as broken links. Capped lower to keep results accurate on
    # slower hosts, at the cost of some crawl speed on hosts that could
    # truly handle more.
    concurrency: int = 5,
    # Must comfortably exceed real full-site timing at the settings above --
    # measured a real ~51-55 page site completing in 42-47s on one run, but
    # 103s+ (and getting cut short at 42 pages) on another -- shared-hosting
    # response times vary meaningfully run to run, so this needs real
    # margin above the best-case number, not just the best case itself.
    timeout: float = 150.0,
    on_progress: ProgressCallback | None = None,
) -> CrawlResult:
    base_netloc = _normalize_netloc(urlparse(url).netloc)
    base_scheme = urlparse(url).scheme
    # Normalized once, up front, so every use of `url` below (robots.txt/
    # sitemap discovery, the `seen` dedup set, the queue, and finally
    # CrawlResult.base_url) consistently uses the same canonical form that
    # discovered links get normalized to in _extract_links -- otherwise
    # the seed URL itself could mismatch the graph key a later-discovered
    # link for the same page ends up under. See _normalize_url.
    url = _normalize_url(url, scheme=base_scheme)

    async def _discover() -> tuple[str | None, str | None, list[str], str | None]:
        async with httpx.AsyncClient(
            timeout=_HTTP_TIMEOUT, follow_redirects=True, headers=BROWSER_REQUEST_HEADERS
        ) as client:
            robots_txt, robots_error, sitemap_hints = await _fetch_robots_txt(client, url)

            sitemap_candidates = (sitemap_hints or [urljoin(url, "/sitemap.xml")])[:_MAX_SITEMAP_CANDIDATES]
            results = await asyncio.gather(*(_fetch_sitemap_urls(client, c) for c in sitemap_candidates))
            sitemap_urls: list[str] = []
            sitemap_error: str | None = None
            for found, err in results:
                sitemap_urls.extend(found)
                if err and not found and sitemap_error is None:
                    sitemap_error = err
        return robots_txt, robots_error, sitemap_urls, sitemap_error

    # robots.txt + sitemap discovery used to have no deadline of its own --
    # a slow/unresponsive server here ran entirely outside the crawl's
    # timeout safety net below. A hard deadline with a graceful empty
    # fallback means a misbehaving site degrades to "no sitemap data"
    # instead of eating the whole audit's time budget before the actual
    # crawl has fetched a single page.
    try:
        robots_txt, robots_error, sitemap_urls, sitemap_error = await asyncio.wait_for(
            _discover(), timeout=_DISCOVERY_TIMEOUT
        )
    except asyncio.TimeoutError:
        robots_txt, robots_error = None, f"robots.txt/sitemap discovery exceeded {_DISCOVERY_TIMEOUT:.0f}s"
        sitemap_urls, sitemap_error = [], f"sitemap discovery exceeded {_DISCOVERY_TIMEOUT:.0f}s"

    robots_parser: RobotFileParser | None = None
    crawl_delay: float | None = None
    if robots_txt is not None:
        robots_parser = RobotFileParser()
        robots_parser.parse(robots_txt.splitlines())
        declared_delay = robots_parser.crawl_delay("*")
        if declared_delay is not None:
            crawl_delay = min(float(declared_delay), _MAX_CRAWL_DELAY)

    seen: set[str] = {url}
    queue: asyncio.Queue[str] = asyncio.Queue()
    await queue.put(url)
    for sitemap_url in sitemap_urls:
        if len(seen) >= max_pages:
            break
        if _is_same_domain(sitemap_url, base_netloc):
            sitemap_url = _normalize_url(sitemap_url, scheme=base_scheme)
            if sitemap_url not in seen:
                seen.add(sitemap_url)
                await queue.put(sitemap_url)

    pages: list[CrawledPage] = []
    lock = asyncio.Lock()

    async with async_playwright() as pw:
        browser = await pw.chromium.launch()

        async def worker() -> None:
            while True:
                async with lock:
                    if len(pages) >= max_pages:
                        return
                try:
                    next_url = queue.get_nowait()
                except asyncio.QueueEmpty:
                    return

                # Every dequeued item MUST get task_done() called exactly
                # once, no matter what happens while processing it -- a real
                # (messy) website can trip an edge case our clean test
                # fixture never exercises (a malformed href, an unusual
                # URL, ...). Without this try/finally, an uncaught exception
                # here leaves queue.join() below waiting forever with no
                # error and no log line: the audit just hangs at "crawling".
                try:
                    if robots_parser is not None and not robots_parser.can_fetch("*", next_url):
                        continue

                    crawled = await _load_page(browser, next_url)
                    try:
                        _extract_links(crawled, base_netloc, base_scheme)
                    except Exception:  # noqa: BLE001 -- a parsing quirk on one page must not sink the crawl
                        pass

                    async with lock:
                        if len(pages) < max_pages:
                            pages.append(crawled)
                        for link in crawled.internal_links:
                            if link not in seen and len(seen) < max_pages:
                                seen.add(link)
                                await queue.put(link)
                        page_count = len(pages)

                    if on_progress is not None:
                        await on_progress(page_count, max_pages)

                    if crawl_delay:
                        await asyncio.sleep(crawl_delay)
                finally:
                    queue.task_done()

        async def _drain() -> None:
            workers = [asyncio.create_task(worker()) for _ in range(concurrency)]
            try:
                # Workers exit once the queue is empty; re-check until it's
                # stable since discovered links get pushed back onto the
                # queue while other workers are still draining it.
                while True:
                    await queue.join()
                    if all(w.done() for w in workers) or len(pages) >= max_pages:
                        break
                    if queue.empty():
                        break
            finally:
                # Runs even if wait_for() below cancels us mid-loop on
                # timeout -- otherwise the worker tasks (and their open
                # Playwright browser contexts) would leak.
                for w in workers:
                    w.cancel()
                await asyncio.gather(*workers, return_exceptions=True)

        try:
            await asyncio.wait_for(_drain(), timeout=timeout)
        except asyncio.TimeoutError:
            # Bounded worst case is well under this, so hitting it means
            # something is stuck -- return whatever pages were collected
            # rather than hanging the whole audit indefinitely.
            pass

        await browser.close()

    return CrawlResult(
        base_url=url,
        pages=pages,
        sitemap_urls=sitemap_urls,
        robots_txt=robots_txt,
        robots_txt_error=robots_error,
        sitemap_error=sitemap_error,
    )
