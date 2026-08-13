"""Rule-based search intent classification from keyword text alone --
genuinely computed (simple pattern matching), never a fabricated/invented
number. There's no ML model or external data source behind this; it's the
same kind of heuristic a human skimming the keyword would apply, made
explicit and consistent."""

from typing import Literal

Intent = Literal["informational", "commercial", "transactional", "navigational"]

# Checked in this order -- transactional/navigational patterns are the most
# specific signals, informational the broadest, so more specific patterns
# are checked first to avoid a generic word in a longer phrase stealing the
# match (e.g. "how to buy the best running shoes" should read as
# transactional intent, not informational, since "buy" is the stronger signal).
_TRANSACTIONAL_PATTERNS = (
    "buy", "price", "prices", "pricing", "cheap", "discount", "deal", "deals",
    "coupon", "order", "purchase", "for sale", "shop", "cost of",
)
_NAVIGATIONAL_PATTERNS = ("login", "sign in", "official site", "official website")
_COMMERCIAL_PATTERNS = (
    "best", "top", "review", "reviews", "vs", "versus", "compare", "comparison", "alternative", "alternatives",
)
_INFORMATIONAL_PATTERNS = (
    "how to", "how do", "what is", "what are", "why", "guide", "tutorial", "tips", "examples", "meaning", "definition", "learn",
)


def classify_intent(keyword: str) -> Intent:
    text = keyword.strip().lower()
    if not text:
        return "informational"

    if any(p in text for p in _TRANSACTIONAL_PATTERNS):
        return "transactional"
    if any(p in text for p in _NAVIGATIONAL_PATTERNS):
        return "navigational"
    if any(p in text for p in _COMMERCIAL_PATTERNS):
        return "commercial"
    if any(p in text for p in _INFORMATIONAL_PATTERNS):
        return "informational"
    # No recognizable pattern -- broad head terms ("running shoes",
    # "project management software") default to informational, the most
    # common bucket for unqualified queries.
    return "informational"
