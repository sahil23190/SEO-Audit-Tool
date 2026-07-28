import asyncio
import http.server
import json
import threading

from app.services.webhook import notify


class _CapturingHandler(http.server.BaseHTTPRequestHandler):
    received: list[dict] = []

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        _CapturingHandler.received.append(json.loads(body))
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, format, *args):  # noqa: A002
        pass


def _start_sink():
    _CapturingHandler.received = []
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _CapturingHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_address[1]
    return server, f"http://127.0.0.1:{port}"


def test_notify_posts_real_json_payload():
    server, url = _start_sink()
    try:
        asyncio.run(notify("audit.completed", {"audit_id": "abc123", "url": "https://example.com"}, webhook_url=url))
        assert len(_CapturingHandler.received) == 1
        payload = _CapturingHandler.received[0]
        assert payload["event"] == "audit.completed"
        assert payload["audit_id"] == "abc123"
        assert payload["url"] == "https://example.com"
    finally:
        server.shutdown()
        server.server_close()


def test_notify_is_a_noop_without_a_webhook_url():
    # Should return cleanly with no network call at all.
    asyncio.run(notify("audit.completed", {"audit_id": "abc123"}, webhook_url=""))


def test_notify_swallows_delivery_failures():
    # Nothing is listening on this port -- delivery fails, must not raise.
    asyncio.run(notify("audit.completed", {"audit_id": "abc123"}, webhook_url="http://127.0.0.1:1"))
