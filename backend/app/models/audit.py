from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, HttpUrl, field_validator

from app.services.scoring import WEIGHTS

# The 8 categories the worker knows how to audit (app/workers/tasks.py) --
# 7 of these are weighted into overall_score (WEIGHTS, above); `mobile` is
# audited and displayed but never scored (see scoring.py's docstring).
ALL_CATEGORIES = {"technical", "onpage", "content", "schema", "security", "mobile", "performance", "geo_aeo"}
WEIGHTED_CATEGORIES = set(WEIGHTS)


class AuditStatus(StrEnum):
    PENDING = "pending"
    CRAWLING = "crawling"
    ANALYZING = "analyzing"
    GENERATING_REPORT = "generating_report"
    COMPLETED = "completed"
    FAILED = "failed"


class AuditCreate(BaseModel):
    url: HttpUrl
    # None/omitted defaults to all 8 categories (matches the DB column's
    # own default, see 0006_audit_categories.sql) -- the frontend wizard
    # always sends an explicit selection, this is just a safe default for
    # any other API caller.
    categories: list[str] | None = None

    @field_validator("categories")
    @classmethod
    def _validate_categories(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        unknown = set(value) - ALL_CATEGORIES
        if unknown:
            raise ValueError(f"Unknown categories: {sorted(unknown)}")
        if not set(value) & WEIGHTED_CATEGORIES:
            raise ValueError("At least one scored category must be selected (mobile alone isn't enough)")
        return value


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
    requested_categories: list[str] = []


class AuditStatusOut(BaseModel):
    id: str
    status: AuditStatus
    progress: int


class AuditListItem(AuditOut):
    score: float | None = None
    grade: str | None = None


class AuditListOut(BaseModel):
    audits: list[AuditListItem]
