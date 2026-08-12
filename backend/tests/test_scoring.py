import pytest

from app.services import scoring


def test_all_seven_weighted_categories_matches_original_fixed_formula():
    scores = {
        "technical": 80.0, "onpage": 70.0, "performance": 60.0, "content": 90.0,
        "geo_aeo": 50.0, "security": 100.0, "schema": 40.0,
    }
    result = scoring.compute_seo_score(scores)
    expected = (
        80.0 * 0.20 + 70.0 * 0.20 + 60.0 * 0.15 + 90.0 * 0.15 + 50.0 * 0.15 + 100.0 * 0.10 + 40.0 * 0.05
    )
    assert result["overall_score"] == round(expected, 2)
    assert result["technical_score"] == 80.0
    assert result["schema_score"] == 40.0


def test_partial_selection_renormalizes_instead_of_zero_filling():
    # technical (.20) and onpage (.20) only -- renormalized weights should
    # be .5/.5, not the raw .20/.20 (which wouldn't sum to 1).
    result = scoring.compute_seo_score({"technical": 80.0, "onpage": 60.0})
    assert result["overall_score"] == 70.0  # (80*.5 + 60*.5)
    assert result["performance_score"] is None
    assert result["content_score"] is None
    assert result["geo_aeo_score"] is None
    assert result["security_score"] is None
    assert result["schema_score"] is None


def test_single_weighted_category_scores_exactly_that_category():
    result = scoring.compute_seo_score({"security": 42.0})
    assert result["overall_score"] == 42.0
    assert result["grade"] == scoring.grade_for_score(42.0)


def test_mobile_is_not_weighted_and_ignored_by_scoring():
    # mobile isn't in WEIGHTS at all -- passing it alongside a real
    # weighted category shouldn't change the result versus omitting it.
    with_mobile = scoring.compute_seo_score({"technical": 80.0, "mobile": 10.0})
    without_mobile = scoring.compute_seo_score({"technical": 80.0})
    assert with_mobile["overall_score"] == without_mobile["overall_score"] == 80.0
    assert "mobile_score" not in with_mobile


def test_empty_scores_raises():
    with pytest.raises(ValueError):
        scoring.compute_seo_score({})


def test_mobile_only_raises():
    with pytest.raises(ValueError):
        scoring.compute_seo_score({"mobile": 90.0})


@pytest.mark.parametrize("score,grade", [(97, "A+"), (90, "A"), (75, "B"), (55, "C"), (10, "D")])
def test_grade_for_score(score, grade):
    assert scoring.grade_for_score(score) == grade
