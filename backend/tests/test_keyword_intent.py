import pytest

from app.services.keyword_intent import classify_intent


@pytest.mark.parametrize("keyword,expected", [
    ("buy running shoes online", "transactional"),
    ("running shoes price", "transactional"),
    ("cheap running shoes", "transactional"),
    ("gmail login", "navigational"),
    ("facebook official site", "navigational"),
    ("best running shoes", "commercial"),
    ("nike vs adidas running shoes", "commercial"),
    ("running shoe reviews", "commercial"),
    ("how to choose running shoes", "informational"),
    ("what is a running shoe drop", "informational"),
    ("running shoe size guide", "informational"),
    ("running shoes", "informational"),  # no signal -> default bucket
    ("", "informational"),
])
def test_classify_intent(keyword, expected):
    assert classify_intent(keyword) == expected


def test_transactional_wins_over_informational_when_both_present():
    # "how to buy" -- "buy" (transactional) should win over "how to"
    # (informational) since it's the stronger commercial signal.
    assert classify_intent("how to buy the best running shoes") == "transactional"
