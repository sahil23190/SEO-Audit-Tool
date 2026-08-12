from datetime import datetime
from typing import Any

from pydantic import BaseModel


class SeoScoreOut(BaseModel):
    overall_score: float
    grade: str
    # None for a category that wasn't part of this audit's requested
    # scope (see the "Choose scope" picker) -- not the same as scoring 0.
    technical_score: float | None
    onpage_score: float | None
    performance_score: float | None
    content_score: float | None
    geo_aeo_score: float | None
    security_score: float | None
    schema_score: float | None


class AuditResultSection(BaseModel):
    section: str
    data: dict[str, Any]


class AuditResultsOut(BaseModel):
    audit_id: str
    sections: list[AuditResultSection]
    score: SeoScoreOut | None = None


class ReportOut(BaseModel):
    audit_id: str
    pdf_url: str
    file_size_bytes: int | None = None
    generated_at: datetime
