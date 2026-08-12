from arq import create_pool
from fastapi import APIRouter, Depends, HTTPException, status
from supabase import Client

from app.api.deps import get_db
from app.core.config import get_settings
from app.core.redis_settings import get_redis_settings
from app.core.security import get_current_user_id_optional
from app.core.url_safety import UnsafeUrlError, assert_public_http_url
from app.db.queries import create_audit, get_audit, get_audit_results, get_report, get_seo_score, log_usage
from app.models.audit import AuditCreate, AuditOut, AuditStatusOut
from app.models.report import AuditResultSection, AuditResultsOut, ReportOut, SeoScoreOut

router = APIRouter(prefix="/audit", tags=["audit"])


@router.post("", response_model=AuditOut, status_code=status.HTTP_201_CREATED)
async def start_audit(
    payload: AuditCreate,
    db: Client = Depends(get_db),
    user_id: str | None = Depends(get_current_user_id_optional),
) -> AuditOut:
    url = str(payload.url)
    try:
        assert_public_http_url(url)
    except UnsafeUrlError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    # user_id is None for a logged-out visitor -- audit-taking stays fully
    # anonymous, this only attaches ownership when a valid session exists.
    audit = create_audit(db, url=url, user_id=user_id)
    log_usage(db, audit_id=audit["id"], action="audit.started", metadata={"url": url})

    settings = get_settings()
    redis = await create_pool(get_redis_settings(settings.redis_url))
    try:
        await redis.enqueue_job("run_audit_job", audit["id"])
    finally:
        await redis.close()

    return AuditOut(**audit)


@router.get("/{audit_id}", response_model=AuditOut)
def read_audit(audit_id: str, db: Client = Depends(get_db)) -> AuditOut:
    audit = get_audit(db, audit_id=audit_id)
    if audit is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Audit not found")
    return AuditOut(**audit)


@router.get("/{audit_id}/status", response_model=AuditStatusOut)
def read_audit_status(audit_id: str, db: Client = Depends(get_db)) -> AuditStatusOut:
    audit = get_audit(db, audit_id=audit_id)
    if audit is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Audit not found")
    return AuditStatusOut(id=audit["id"], status=audit["status"], progress=audit["progress"])


@router.get("/{audit_id}/results", response_model=AuditResultsOut)
def read_audit_results(audit_id: str, db: Client = Depends(get_db)) -> AuditResultsOut:
    audit = get_audit(db, audit_id=audit_id)
    if audit is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Audit not found")

    sections = get_audit_results(db, audit_id=audit_id)
    score = get_seo_score(db, audit_id=audit_id)

    return AuditResultsOut(
        audit_id=audit_id,
        sections=[AuditResultSection(**s) for s in sections],
        score=SeoScoreOut(**score) if score else None,
    )


@router.get("/{audit_id}/pdf", response_model=ReportOut)
def read_audit_pdf(audit_id: str, db: Client = Depends(get_db)) -> ReportOut:
    audit = get_audit(db, audit_id=audit_id)
    if audit is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Audit not found")

    report = get_report(db, audit_id=audit_id)
    if report is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Report not generated yet")

    signed = db.storage.from_("reports").create_signed_url(report["storage_path"], 3600)

    return ReportOut(
        audit_id=audit_id,
        pdf_url=signed["signedURL"],
        file_size_bytes=report.get("file_size_bytes"),
        generated_at=report["generated_at"],
    )
