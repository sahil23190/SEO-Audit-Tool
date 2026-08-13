"""Typed wrappers around the Supabase table API used by both the FastAPI
routes and the Arq worker. Keeping raw `.table(...)` calls out of route/task
bodies makes the pipeline (which calls these same helpers from inside
`run_audit_job`) straightforward to wire up."""

from datetime import date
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


# ---------------------------------------------------------------------------
# Keyword Research (Google Search Console)
# ---------------------------------------------------------------------------

def get_gsc_connection(db: Client, *, user_id: str) -> dict[str, Any] | None:
    result = db.table("gsc_connections").select("*").eq("user_id", user_id).maybe_single().execute()
    return result.data if result else None


def upsert_gsc_connection(
    db: Client,
    *,
    user_id: str,
    refresh_token_encrypted: str,
    access_token_encrypted: str,
    access_token_expires_at: str,
) -> dict[str, Any]:
    result = (
        db.table("gsc_connections")
        .upsert(
            {
                "user_id": user_id,
                "refresh_token_encrypted": refresh_token_encrypted,
                "access_token_encrypted": access_token_encrypted,
                "access_token_expires_at": access_token_expires_at,
            },
            on_conflict="user_id",
        )
        .execute()
    )
    return result.data[0]


def update_gsc_connection_tokens(
    db: Client, *, connection_id: str, access_token_encrypted: str, access_token_expires_at: str,
) -> None:
    db.table("gsc_connections").update(
        {"access_token_encrypted": access_token_encrypted, "access_token_expires_at": access_token_expires_at},
    ).eq("id", connection_id).execute()


def update_gsc_connection_sync_time(db: Client, *, connection_id: str) -> None:
    db.table("gsc_connections").update({"last_synced_at": "now()"}).eq("id", connection_id).execute()


def select_gsc_property(db: Client, *, connection_id: str, property: str) -> None:
    db.table("gsc_connections").update({"selected_property": property}).eq("id", connection_id).execute()


def delete_gsc_connection(db: Client, *, user_id: str) -> None:
    db.table("gsc_connections").delete().eq("user_id", user_id).execute()


def upsert_gsc_query_stats(db: Client, *, rows: list[dict[str, Any]]) -> None:
    # Chunked to stay well under PostgREST's request-size limits on sites
    # with a large query history.
    chunk_size = 1000
    for i in range(0, len(rows), chunk_size):
        db.table("gsc_query_stats").upsert(
            rows[i : i + chunk_size], on_conflict="connection_id,property,date,query,page",
        ).execute()


def get_gsc_query_stats(
    db: Client, *, connection_id: str, property: str, start_date: date, end_date: date, query: str | None = None,
) -> list[dict[str, Any]]:
    request = (
        db.table("gsc_query_stats")
        .select("*")
        .eq("connection_id", connection_id)
        .eq("property", property)
        .gte("date", start_date.isoformat())
        .lte("date", end_date.isoformat())
    )
    if query is not None:
        request = request.eq("query", query)
    return request.execute().data


def get_bing_keyword_cache(db: Client, *, query: str, country: str, language: str) -> dict[str, Any] | None:
    result = (
        db.table("bing_keyword_cache")
        .select("*")
        .eq("query", query)
        .eq("country", country)
        .eq("language", language)
        .maybe_single()
        .execute()
    )
    return result.data if result else None


def upsert_bing_keyword_cache(
    db: Client, *, query: str, country: str, language: str, estimated_monthly_searches: int | None,
    weeks_of_data: int, weekly_series: list[dict[str, Any]] | None = None,
) -> None:
    db.table("bing_keyword_cache").upsert(
        {
            "query": query,
            "country": country,
            "language": language,
            "estimated_monthly_searches": estimated_monthly_searches,
            "weeks_of_data": weeks_of_data,
            "weekly_series": weekly_series,
            "fetched_at": "now()",
        },
        on_conflict="query,country,language",
    ).execute()


def get_trends_related_cache(db: Client, *, keyword: str) -> dict[str, Any] | None:
    result = (
        db.table("trends_related_cache")
        .select("*")
        .eq("keyword", keyword)
        .maybe_single()
        .execute()
    )
    return result.data if result else None


def upsert_trends_related_cache(
    db: Client, *, keyword: str, top_queries: list[dict[str, Any]], rising_queries: list[dict[str, Any]],
) -> None:
    db.table("trends_related_cache").upsert(
        {
            "keyword": keyword,
            "top_queries": top_queries,
            "rising_queries": rising_queries,
            "fetched_at": "now()",
        },
        on_conflict="keyword",
    ).execute()


def get_cached_dates(
    db: Client, *, connection_id: str, property: str, start_date: date, end_date: date,
) -> set[date]:
    result = (
        db.table("gsc_query_stats")
        .select("date")
        .eq("connection_id", connection_id)
        .eq("property", property)
        .gte("date", start_date.isoformat())
        .lte("date", end_date.isoformat())
        .execute()
    )
    return {date.fromisoformat(row["date"]) for row in result.data}
