"""A tiny in-memory HTTP site used to test the crawler and audit modules
end-to-end without depending on the public internet. Deliberately encodes
one issue per audit dimension so tests can assert real detection, not just
"it didn't crash": duplicate title (index/contact), missing meta description
(about), multiple H1 (about), missing alt text (contact), a broken link
(missing.html -> 404), a redirect (redirect-me -> about.html), an orphan
page (only reachable via sitemap.xml), no security headers, and no HTTPS.
"""

import http.server
import threading
from urllib.parse import urlparse

_LONG_PARAGRAPH = " ".join(
    [
        "Automated search engine optimization audits crawl every reachable page of a website, "
        "parse the rendered markup, and evaluate technical structure, on page signals, and content "
        "quality so that teams can prioritize fixes with the highest expected impact on organic visibility."
    ]
    * 8
)

_PAGES: dict[str, str] = {
    "/": f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Home | Sanddex Test Site</title>
<meta name="description" content="A short test homepage used to validate the Sanddex SEO audit engine end to end reliably.">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="canonical" href="/">
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"Organization","name":"Sanddex Test Co","url":"/"}}</script>
</head><body>
<h1>Welcome to the Sanddex Test Site</h1>
<p>This is a short homepage used purely to exercise the SEO audit engine end to end in an automated test.</p>
<nav>
<a href="/about.html">About</a>
<a href="/contact.html">Contact</a>
<a href="/privacy.html">Privacy Policy</a>
<a href="/blog/post1.html">Blog Post</a>
<a href="/missing.html">Broken link</a>
<a href="/redirect-me">Redirecting link</a>
</nav>
</body></html>""",
    "/about.html": """<!doctype html>
<html><head><title>About Us | Sanddex Test Site</title></head>
<body>
<h1>About Us</h1>
<h1>Duplicate H1 On Purpose</h1>
<p>About page content used to test multiple H1 detection and a missing meta description.</p>
<a href="/">Home</a>
</body></html>""",
    "/contact.html": """<!doctype html>
<html><head><title>Home | Sanddex Test Site</title>
<meta name="description" content="Contact page description for the Sanddex test site, reasonably sized for the length validation check.">
</head>
<body>
<h1>Contact</h1>
<img src="/photo.jpg">
<a href="/">Home</a>
</body></html>""",
    "/privacy.html": """<!doctype html>
<html><head><title>Privacy Policy | Sanddex Test Site</title>
<meta name="description" content="Our privacy policy explaining how the Sanddex test site handles user data, cookies, and third parties.">
</head>
<body><h1>Privacy Policy</h1><p>We respect your privacy and only collect what is required to operate this test site.</p><a href="/">Home</a></body></html>""",
    "/blog/post1.html": f"""<!doctype html>
<html><head><title>How SEO Audits Work | Sanddex Blog</title>
<meta name="description" content="A deep dive into how automated SEO audits crawl, analyze, and score a website across technical and content dimensions.">
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{{"@type":"Question","name":"What is an SEO audit?","acceptedAnswer":{{"@type":"Answer","text":"An SEO audit reviews a website across technical, content, and performance dimensions."}}}}]}}</script>
</head>
<body>
<h1>How SEO Audits Work</h1>
<h2>Technical Checks</h2>
<p>{_LONG_PARAGRAPH}</p>
<h2>Content Checks</h2>
<p>{_LONG_PARAGRAPH}</p>
<a href="/">Home</a>
<a href="/author/jane-doe.html">Jane Doe, Author</a>
</body></html>""",
    "/orphan.html": """<!doctype html>
<html><head><title>Orphan Page | Sanddex Test Site</title>
<meta name="description" content="An orphan page only discoverable through the sitemap, used to test orphan page detection logic.">
</head>
<body><h1>Orphan Page</h1><p>This page is intentionally not linked from anywhere else on the site.</p></body></html>""",
}

_SITEMAP_PATHS = ["/", "/about.html", "/contact.html", "/privacy.html", "/blog/post1.html", "/orphan.html"]


class FixtureSiteHandler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _send(self, code: int, body: str, content_type: str) -> None:
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_HEAD(self) -> None:
        path = urlparse(self.path).path
        if path in _PAGES or path == "/robots.txt" or path == "/sitemap.xml":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
        elif path == "/redirect-me":
            self.send_response(301)
            self.send_header("Location", "/about.html")
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def do_GET(self) -> None:  # noqa: N802 -- http.server naming convention
        path = urlparse(self.path).path
        host = self.headers.get("Host", "localhost")

        if path == "/robots.txt":
            body = f"User-agent: *\nDisallow: /private.html\nSitemap: http://{host}/sitemap.xml\n"
            self._send(200, body, "text/plain")
        elif path == "/sitemap.xml":
            urls = "".join(f"<url><loc>http://{host}{p}</loc></url>" for p in _SITEMAP_PATHS)
            body = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>'
            self._send(200, body, "application/xml")
        elif path == "/redirect-me":
            self.send_response(301)
            self.send_header("Location", "/about.html")
            self.send_header("Content-Length", "0")
            self.end_headers()
        elif path == "/server-error":
            self._send(500, "internal error", "text/plain")
        elif path in _PAGES:
            self._send(200, _PAGES[path], "text/html")
        else:
            self._send(404, "not found", "text/plain")

    def log_message(self, format: str, *args) -> None:  # noqa: A002 -- silence request logging in tests
        pass


def start_fixture_site() -> tuple[http.server.ThreadingHTTPServer, str]:
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FixtureSiteHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_address[1]
    return server, f"http://127.0.0.1:{port}"
