"""Typed wrappers around the Supabase table API used by both the FastAPI
routes and the Arq worker. Keeping raw `.table(...)` calls out of route/task
bodies makes the pipeline (which calls these same helpers from inside
`run_audit_job`) straightforward to wire up."""

from typing import Any

from supabase import Client


def create_audit(
    db: Client, *, url: str, user_id: str | None = None, categories: list[str] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {"url": url, "user_id": user_id}
    if categories is not None:
        payload["requested_categories"] = categories
    result = db.table("audits").insert(payload).execute()
    return result.data[0]


def list_audits_for_user(db: Client, *, user_id: str) -> list[dict[str, Any]]:
    result = (
        db.table("audits")
        .select("*, seo_scores(overall_score, grade)")
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .execute()
    )
    return result.data


def get_audit_row(db: Client, *, audit_id: str) -> dict[str, Any]:
    result = db.table("audits").select("url, requested_categories").eq("id", audit_id).single().execute()
    return result.data


def log_usage(db: Client, *, action: str, audit_id: str | None = None, metadata: dict[str, Any] | None = None) -> None:
    db.table("usage_logs").insert({"audit_id": audit_id, "action": action, "metadata": metadata or {}}).execute()


def get_audit(db: Client, *, audit_id: str) -> dict[str, Any] | None:
    result = db.table("audits").select("*").eq("id", audit_id).maybe_single().execute()
    return result.data if result else None


def update_audit_status(
    db: Client,
    *,
    audit_id: str,
    status: str,
    progress: int | None = None,
    error_message: str | None = None,
) -> None:
    payload: dict[str, Any] = {"status": status}
    if progress is not None:
        payload["progress"] = progress
    if error_message is not None:
        payload["error_message"] = error_message
    if status == "completed":
        payload["completed_at"] = "now()"
    db.table("audits").update(payload).eq("id", audit_id).execute()


def upsert_audit_result(db: Client, *, audit_id: str, section: str, data: dict[str, Any]) -> None:
    db.table("audit_results").upsert(
        {"audit_id": audit_id, "section": section, "data": data},
        on_conflict="audit_id,section",
    ).execute()


def get_audit_results(db: Client, *, audit_id: str) -> list[dict[str, Any]]:
    result = db.table("audit_results").select("*").eq("audit_id", audit_id).execute()
    return result.data


def upsert_seo_score(db: Client, *, audit_id: str, score: dict[str, Any]) -> None:
    db.table("seo_scores").upsert(
        {"audit_id": audit_id, **score},
        on_conflict="audit_id",
    ).execute()


def get_seo_score(db: Client, *, audit_id: str) -> dict[str, Any] | None:
    result = (
        db.table("seo_scores").select("*").eq("audit_id", audit_id).maybe_single().execute()
    )
    return result.data if result else None


def get_report(db: Client, *, audit_id: str) -> dict[str, Any] | None:
    result = db.table("reports").select("*").eq("audit_id", audit_id).maybe_single().execute()
    return result.data if result else None


def upsert_report(db: Client, *, audit_id: str, storage_path: str, file_size_bytes: int) -> None:
    db.table("reports").upsert(
        {"audit_id": audit_id, "storage_path": storage_path, "file_size_bytes": file_size_bytes},
        on_conflict="audit_id",
    ).execute()
