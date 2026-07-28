"""Mobile SEO audit: viewport meta tag, mobile responsiveness (horizontal
overflow), and touch target sizing. Runs a focused Playwright pass over the
homepage at a mobile viewport rather than inferring this from static HTML,
since real overflow/tap-target measurement needs a rendered layout. Returns
a dict matching `audit_results.data` for section="mobile", with a 0-100
`score`.
"""

from typing import Any

from bs4 import BeautifulSoup
from playwright.async_api import Browser, async_playwright

from app.services.crawler import CrawlResult

_MOBILE_VIEWPORT = {"width": 390, "height": 844}
_MIN_TAP_TARGET_PX = 44

_TAP_TARGET_SCRIPT = """
() => {
    const selectors = 'a, button, input[type=button], input[type=submit]';
    const elements = Array.from(document.querySelectorAll(selectors));
    let small = 0;
    for (const el of elements) {
        const rect = el.getBoundingClientRect();
        if (rect.width > 0 && rect.height > 0 && (rect.width < %(min)d || rect.height < %(min)d)) {
            small += 1;
        }
    }
    return { total: elements.length, small };
}
""" % {"min": _MIN_TAP_TARGET_PX}


def _audit_viewport_tag(html: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "lxml")
    tag = soup.find("meta", attrs={"name": "viewport"})
    if tag is None:
        return {"present": False, "content": None, "valid": False}
    content = tag.get("content", "")
    valid = "width=device-width" in content.replace(" ", "")
    return {"present": True, "content": content, "valid": valid}


_ERROR_RESULT_TEMPLATE: dict[str, Any] = {
    "has_horizontal_overflow": None,
    "scroll_width": None,
    "viewport_width": None,
    "tap_targets": None,
}


async def _measure_once(browser: Browser, url: str) -> dict[str, Any]:
    try:
        context = await browser.new_context(viewport=_MOBILE_VIEWPORT, is_mobile=True)
        try:
            page = await context.new_page()
            await page.goto(url, wait_until="domcontentloaded", timeout=8_000)

            scroll_width = await page.evaluate("() => document.documentElement.scrollWidth")
            client_width = await page.evaluate("() => document.documentElement.clientWidth")
            tap_targets = await page.evaluate(_TAP_TARGET_SCRIPT)

            return {
                "has_horizontal_overflow": scroll_width > client_width + 5,
                "scroll_width": scroll_width,
                "viewport_width": client_width,
                "tap_targets": tap_targets,
                "error": None,
            }
        finally:
            await context.close()
    except Exception as exc:  # noqa: BLE001
        return {**_ERROR_RESULT_TEMPLATE, "error": str(exc)}


async def _measure_mobile_layout(url: str) -> dict[str, Any]:
    # One retry on a transient nav failure -- same reasoning as the crawler:
    # a one-off blip shouldn't leave the whole mobile section degraded.
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        try:
            result = await _measure_once(browser, url)
            if result["error"] is not None:
                result = await _measure_once(browser, url)
            return result
        finally:
            await browser.close()


def _compute_score(viewport: dict, layout: dict) -> float:
    score = 100.0
    if not viewport["present"]:
        score -= 35
    elif not viewport["valid"]:
        score -= 20

    if layout["error"] is None:
        if layout["has_horizontal_overflow"]:
            score -= 25
        tap = layout["tap_targets"]
        if tap and tap["total"] > 0:
            small_ratio = tap["small"] / tap["total"]
            score -= min(small_ratio * 100 * 0.4, 25)

    return max(round(score, 2), 0.0)


async def audit_mobile(crawl: CrawlResult) -> dict[str, Any]:
    homepage = next((p for p in crawl.pages if p.url == crawl.base_url), crawl.pages[0] if crawl.pages else None)
    if homepage is None or not homepage.html:
        return {"score": 0.0, "viewport": {"present": False, "content": None, "valid": False}, "layout": None, "issues": ["Homepage could not be crawled"], "passed": []}

    viewport = _audit_viewport_tag(homepage.html)
    layout = await _measure_mobile_layout(crawl.base_url)

    issues: list[str] = []
    if not viewport["present"]:
        issues.append("Missing viewport meta tag")
    elif not viewport["valid"]:
        issues.append("Viewport meta tag does not set width=device-width")
    if layout["error"]:
        issues.append(f"Could not measure mobile layout: {layout['error']}")
    elif layout["has_horizontal_overflow"]:
        issues.append("Page has horizontal overflow on mobile viewport")
    if layout.get("tap_targets") and layout["tap_targets"]["small"] > 0:
        issues.append(f"{layout['tap_targets']['small']} touch target(s) smaller than {_MIN_TAP_TARGET_PX}px")

    score = _compute_score(viewport, layout)

    return {
        "score": score,
        "viewport": viewport,
        "layout": layout,
        "issues": issues,
        "passed": [] if issues else ["No mobile usability issues detected"],
    }
