"""Phase 2: weighted SEO scoring engine.

Weights (of the 7 categories that count toward the overall score):
    Technical SEO    20%
    On-Page SEO      20%
    Performance      15%
    Content          15%
    GEO/AEO          15%  -- AI-answer-engine citability, see services/geo_aeo_audit.py
    Security         10%
    Schema            5%

`mobile` is audited and displayed but never scored into `overall_score`.

Since audits can now run a partial set of categories (see the "Choose
scope" picker), `compute_seo_score` accepts whatever weighted categories
are present and renormalizes their weights to sum to 1.0, rather than
assuming all 7 are always there. The caller (app/workers/tasks.py) is
responsible for guaranteeing at least one weighted category is present --
enforced upstream by `AuditCreate`'s validator, so this never has to decide
what a scoreless audit means.

Produces an overall 0-100 score and a letter grade (A+/A/B/C/D), matching
the `seo_scores` table columns.
"""

WEIGHTS = {
    "technical": 0.20,
    "onpage": 0.20,
    "performance": 0.15,
    "content": 0.15,
    "geo_aeo": 0.15,
    "security": 0.10,
    "schema": 0.05,
}


def grade_for_score(score: float) -> str:
    if score >= 95:
        return "A+"
    if score >= 85:
        return "A"
    if score >= 70:
        return "B"
    if score >= 50:
        return "C"
    return "D"


def compute_seo_score(scores: dict[str, float]) -> dict[str, float | str | None]:
    """`scores` maps a subset of WEIGHTS' keys to their 0-100 category
    score. Weights for the present keys are renormalized to sum to 1.0, so
    a partial selection still produces a meaningful 0-100 overall_score
    rather than one silently dragged down by "missing" categories."""
    present_weights = {key: WEIGHTS[key] for key in scores if key in WEIGHTS}
    total_weight = sum(present_weights.values())
    if total_weight == 0:
        raise ValueError("compute_seo_score requires at least one weighted category")

    overall = sum(scores[key] * (weight / total_weight) for key, weight in present_weights.items())

    result: dict[str, float | str | None] = {
        "overall_score": round(overall, 2),
        "grade": grade_for_score(overall),
    }
    for key in WEIGHTS:
        result[f"{key}_score"] = scores.get(key)
    return result
