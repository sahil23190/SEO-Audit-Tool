"""End-to-end test of `workers.tasks.run_audit_job` against the local
fixture site, with a recording fake in place of the Supabase client so no
real database is needed. Proves the full crawl -> analyze -> score -> AI ->
PDF -> persist pipeline actually runs without exceptions and writes the
shapes we expect. No OpenAI key is configured, so the AI step exercises its
graceful-skip path -- the PDF step still runs for real (Chart.js + Playwright
need no external credentials at all).
"""

import asyncio
from types import SimpleNamespace

from app.workers import tasks


class _RecordingQuery:
    def __init__(self, client, table_name: str, op: str):
        self.client = client
        self.table_name = table_name
        self.op = op

    def eq(self, *_args, **_kwargs):
        return self

    def single(self):
        return self

    def maybe_single(self):
        return self

    def execute(self):
        if self.table_name == "audits" and self.op == "select":
            return SimpleNamespace(data={"url": self.client.url, "requested_categories": self.client.categories})
        return SimpleNamespace(data=None)


class _RecordingTable:
    def __init__(self, client, name: str):
        self.client = client
        self.name = name

    def select(self, *_args, **_kwargs):
        return _RecordingQuery(self.client, self.name, "select")

    def update(self, payload):
        if self.name == "audits":
            self.client.status_updates.append(payload)
        return _RecordingQuery(self.client, self.name, "update")

    def upsert(self, payload, **_kwargs):
        self.client.upserts.setdefault(self.name, []).append(payload)
        return _RecordingQuery(self.client, self.name, "upsert")

    def insert(self, payload):
        return _RecordingQuery(self.client, self.name, "insert")


class _RecordingBucket:
    def __init__(self, client, bucket: str):
        self.client = client
        self.bucket = bucket

    def upload(self, path, data, options=None):
        self.client.uploads.append({"bucket": self.bucket, "path": path, "size": len(data)})
        return {"path": path}


class _RecordingStorage:
    def __init__(self, client):
        self.client = client

    def from_(self, bucket: str):
        return _RecordingBucket(self.client, bucket)


class _RecordingClient:
    def __init__(self, url: str, categories: list[str] | None = None):
        self.url = url
        self.categories = categories
        self.status_updates: list[dict] = []
        self.upserts: dict[str, list[dict]] = {}
        self.uploads: list[dict] = []
        self.storage = _RecordingStorage(self)

    def table(self, name: str):
        return _RecordingTable(self, name)


def test_run_audit_job_pipeline(monkeypatch, fixture_site_url):
    client = _RecordingClient(fixture_site_url)
    monkeypatch.setattr(tasks, "get_supabase_admin", lambda: client)

    asyncio.run(tasks.run_audit_job({}, "test-audit-id"))

    statuses = [u["status"] for u in client.status_updates]
    assert statuses[0] == "crawling"
    assert "analyzing" in statuses
    assert "generating_report" in statuses
    assert statuses[-1] == "completed"

    result_sections = {u["section"] for u in client.upserts["audit_results"]}
    assert result_sections == {
        "technical", "onpage", "content", "schema", "security", "mobile", "performance", "geo_aeo",
        "ai_recommendations",
    }

    ai_result = next(u["data"] for u in client.upserts["audit_results"] if u["section"] == "ai_recommendations")
    assert ai_result["skipped"] is True  # no OPENAI_API_KEY configured in tests

    assert len(client.upserts["seo_scores"]) == 1
    score = client.upserts["seo_scores"][0]
    assert score["audit_id"] == "test-audit-id"
    assert 0 <= score["overall_score"] <= 100
    assert score["grade"] in {"A+", "A", "B", "C", "D"}

    assert len(client.uploads) == 1
    upload = client.uploads[0]
    assert upload["bucket"] == "reports"
    assert upload["path"] == "test-audit-id/report.pdf"
    assert upload["size"] > 1000  # a real PDF, not an empty stub

    assert len(client.upserts["reports"]) == 1
    report = client.upserts["reports"][0]
    assert report["storage_path"] == upload["path"]
    assert report["file_size_bytes"] == upload["size"]


def test_run_audit_job_pipeline_partial_categories(monkeypatch, fixture_site_url):
    # Only 3 of the 8 categories requested (technical/onpage are weighted,
    # mobile isn't) -- proves the worker only runs/persists what was asked
    # for, and that overall_score is a real renormalized weighted average
    # of just the selected weighted categories, not distorted by the 5
    # that were skipped.
    client = _RecordingClient(fixture_site_url, categories=["technical", "onpage", "mobile"])
    monkeypatch.setattr(tasks, "get_supabase_admin", lambda: client)

    asyncio.run(tasks.run_audit_job({}, "test-audit-id"))

    result_sections = {u["section"] for u in client.upserts["audit_results"]}
    assert result_sections == {"technical", "onpage", "mobile", "ai_recommendations"}

    score = client.upserts["seo_scores"][0]
    assert score["performance_score"] is None
    assert score["content_score"] is None
    assert score["geo_aeo_score"] is None
    assert score["security_score"] is None
    assert score["schema_score"] is None
    assert score["technical_score"] is not None
    assert score["onpage_score"] is not None

    # technical (.20) and onpage (.20) are the only weighted categories
    # present -- renormalized, each should carry exactly half the weight.
    expected = round(score["technical_score"] * 0.5 + score["onpage_score"] * 0.5, 2)
    assert score["overall_score"] == expected
