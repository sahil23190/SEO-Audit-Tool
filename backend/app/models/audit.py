from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, HttpUrl


class AuditStatus(StrEnum):
    PENDING = "pending"
    CRAWLING = "crawling"
    ANALYZING = "analyzing"
    GENERATING_REPORT = "generating_report"
    COMPLETED = "completed"
    FAILED = "failed"


class AuditCreate(BaseModel):
    url: HttpUrl


class AuditOut(BaseModel):
    id: str
    url: str
    status: AuditStatus
    progress: int
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None = None
    user_id: str | None = None


class AuditStatusOut(BaseModel):
    id: str
    status: AuditStatus
    progress: int


class AuditListItem(AuditOut):
    score: float | None = None
    grade: str | None = None


class AuditListOut(BaseModel):
    audits: list[AuditListItem]
