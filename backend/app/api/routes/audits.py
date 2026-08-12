"""A logged-in user's audit *collection* -- kept separate from audit.py
(which is entirely id-scoped, zero-auth, single-resource operations)
since this is a genuinely different concern with different auth
requirements: anyone with a link can still view one audit, but listing
"audits I own" requires knowing who's asking.
"""

from fastapi import APIRouter, Depends
from supabase import Client

from app.api.deps import get_db
from app.core.security import get_current_user_id_required
from app.db.queries import list_audits_for_user
from app.models.audit import AuditListItem, AuditListOut

router = APIRouter(prefix="/audits", tags=["audits"])


@router.get("", response_model=AuditListOut)
def list_my_audits(
    user_id: str = Depends(get_current_user_id_required),
    db: Client = Depends(get_db),
) -> AuditListOut:
    rows = list_audits_for_user(db, user_id=user_id)
    items = []
    for row in rows:
        scores = row.pop("seo_scores", None) or {}
        items.append(AuditListItem(**row, score=scores.get("overall_score"), grade=scores.get("grade")))
    return AuditListOut(audits=items)
