"""Phase 2: weighted SEO scoring engine.

Weights per spec:
    Technical SEO   25%
    On-Page SEO     25%
    Performance     20%
    Content         15%
    Security        10%
    Schema           5%

Produces an overall 0-100 score and a letter grade (A+/A/B/C/D), matching
the `seo_scores` table columns.
"""

from dataclasses import dataclass

WEIGHTS = {
    "technical": 0.25,
    "onpage": 0.25,
    "performance": 0.20,
    "content": 0.15,
    "security": 0.10,
    "schema": 0.05,
}


@dataclass
class SectionScores:
    technical: float
    onpage: float
    performance: float
    content: float
    security: float
    schema: float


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


def compute_seo_score(sections: SectionScores) -> dict[str, float | str]:
    overall = (
        sections.technical * WEIGHTS["technical"]
        + sections.onpage * WEIGHTS["onpage"]
        + sections.performance * WEIGHTS["performance"]
        + sections.content * WEIGHTS["content"]
        + sections.security * WEIGHTS["security"]
        + sections.schema * WEIGHTS["schema"]
    )
    return {
        "overall_score": round(overall, 2),
        "grade": grade_for_score(overall),
        "technical_score": sections.technical,
        "onpage_score": sections.onpage,
        "performance_score": sections.performance,
        "content_score": sections.content,
        "security_score": sections.security,
        "schema_score": sections.schema,
    }
