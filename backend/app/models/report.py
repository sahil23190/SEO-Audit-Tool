from datetime import datetime
from typing import Any

from pydantic import BaseModel


class SeoScoreOut(BaseModel):
    overall_score: float
    grade: str
    technical_score: float
    onpage_score: float
    performance_score: float
    content_score: float
    geo_aeo_score: float
    security_score: float
    schema_score: float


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
