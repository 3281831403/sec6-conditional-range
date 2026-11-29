"""Public interface for the sec6-conditional-range exercise."""

from .ranges import (
    content_range,
    if_range_matches,
    parse_range,
    plan,
    select_ranges,
)

__all__ = [
    "parse_range",
    "content_range",
    "if_range_matches",
    "select_ranges",
    "plan",
]