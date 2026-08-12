"""Route-level tests for the auth wiring on POST /audit and GET /audits.
Uses FastAPI's dependency_overrides + a small recording fake in place of
the Supabase client (same pattern as test_worker_pipeline.py's
_RecordingClient) and a monkeypatched create_pool so no real
Redis/Supabase is needed.
"""

from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.api.deps import get_db
from app.main import app

_USER_ID = "22222222-2222-2222-2222-222222222222"

_AUDIT_ROW = {
    "id": "test-audit-id",
    "url": "https://example.com",
    "status": "pending",
    "progress": 0,
    "error_message": None,
    "created_at": "2026-01-01T00:00:00+00:00",
    "updated_at": "2026-01-01T00:00:00+00:00",
    "completed_at": None,
}


class _FakeInsertQuery:
    def __init__(self, recorder: list[dict], payload: dict, return_row: dict):
        recorder.append(payload)
        self._row = {
            **return_row,
            **{k: v for k, v in payload.items() if k in return_row or k in ("user_id", "requested_categories")},
        }

    def execute(self):
        return SimpleNamespace(data=[self._row])


class _FakeSelectQuery:
    def __init__(self, rows: list[dict]):
        self._rows = rows

    def eq(self, *_args, **_kwargs):
        return self

    def order(self, *_args, **_kwargs):
        return self

    def execute(self):
        return SimpleNamespace(data=self._rows)


class _FakeTable:
    def __init__(self, client, name: str):
        self.client = client
        self.name = name

    def insert(self, payload):
        recorder = self.client.inserts.setdefault(self.name, [])
        return _FakeInsertQuery(recorder, payload, _AUDIT_ROW)

    def select(self, *_args, **_kwargs):
        return _FakeSelectQuery(self.client.list_rows if self.name == "audits" else [])


class _FakeClient:
    def __init__(self, list_rows: list[dict] | None = None):
        self.inserts: dict[str, list[dict]] = {}
        self.list_rows = list_rows or []

    def table(self, name: str):
        return _FakeTable(self, name)


def _override_redis(monkeypatch):
    async def _fake_create_pool(_settings):
        class _FakeRedis:
            async def enqueue_job(self, *_args, **_kwargs):
                return None

            async def close(self):
                return None

        return _FakeRedis()

    monkeypatch.setattr("app.api.routes.audit.create_pool", _fake_create_pool)


def test_post_audit_without_token_returns_401(monkeypatch):
    # Audit-taking used to be fully anonymous; that changed when sign-up
    # became a mandatory step in the onboarding wizard -- this is the
    # regression test for that reversal, mirroring the old fail-open test
    # it replaces.
    _override_redis(monkeypatch)
    fake_db = _FakeClient()
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        response = client.post("/audit", json={"url": "https://example.com"})
        assert response.status_code == 401
        assert "audits" not in fake_db.inserts
    finally:
        app.dependency_overrides.clear()


def test_post_audit_with_garbled_token_returns_401(monkeypatch):
    _override_redis(monkeypatch)
    fake_db = _FakeClient()
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        response = client.post(
            "/audit", json={"url": "https://example.com"}, headers={"Authorization": "Bearer garbled-nonsense"},
        )
        assert response.status_code == 401
        assert "audits" not in fake_db.inserts
    finally:
        app.dependency_overrides.clear()


def test_post_audit_with_valid_token_attaches_user_id(monkeypatch, make_token):
    _override_redis(monkeypatch)
    fake_db = _FakeClient()
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        token = make_token(sub=_USER_ID)
        response = client.post(
            "/audit", json={"url": "https://example.com"}, headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 201
        assert response.json()["user_id"] == _USER_ID
        assert fake_db.inserts["audits"][0]["user_id"] == _USER_ID
    finally:
        app.dependency_overrides.clear()


def test_post_audit_with_categories_persists_selection(monkeypatch, make_token):
    _override_redis(monkeypatch)
    fake_db = _FakeClient()
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        token = make_token(sub=_USER_ID)
        response = client.post(
            "/audit",
            json={"url": "https://example.com", "categories": ["technical", "onpage", "security"]},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 201
        assert response.json()["requested_categories"] == ["technical", "onpage", "security"]
        assert fake_db.inserts["audits"][0]["requested_categories"] == ["technical", "onpage", "security"]
    finally:
        app.dependency_overrides.clear()


def test_post_audit_rejects_categories_with_no_weighted_selection(monkeypatch, make_token):
    # mobile is audited but never scored -- selecting only mobile leaves
    # nothing for overall_score to be computed from.
    _override_redis(monkeypatch)
    fake_db = _FakeClient()
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        token = make_token(sub=_USER_ID)
        response = client.post(
            "/audit", json={"url": "https://example.com", "categories": ["mobile"]},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 422
        assert "audits" not in fake_db.inserts
    finally:
        app.dependency_overrides.clear()


def test_post_audit_rejects_unknown_category(monkeypatch, make_token):
    _override_redis(monkeypatch)
    fake_db = _FakeClient()
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        token = make_token(sub=_USER_ID)
        response = client.post(
            "/audit", json={"url": "https://example.com", "categories": ["not-a-real-category"]},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 422
        assert "audits" not in fake_db.inserts
    finally:
        app.dependency_overrides.clear()


def test_get_audits_without_token_returns_401():
    fake_db = _FakeClient()
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        response = client.get("/audits")
        assert response.status_code == 401
    finally:
        app.dependency_overrides.clear()


def test_get_audits_with_valid_token_returns_scoped_rows(make_token):
    row = {**_AUDIT_ROW, "user_id": _USER_ID, "seo_scores": {"overall_score": 87.5, "grade": "B"}}
    fake_db = _FakeClient(list_rows=[row])
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        token = make_token(sub=_USER_ID)
        response = client.get("/audits", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
        body = response.json()
        assert len(body["audits"]) == 1
        assert body["audits"][0]["score"] == 87.5
        assert body["audits"][0]["grade"] == "B"
    finally:
        app.dependency_overrides.clear()
