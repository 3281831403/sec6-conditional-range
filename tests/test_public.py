"""Public smoke tests for conditional range handling."""

from __future__ import annotations

from condrange import content_range, if_range_matches, parse_range, plan, select_ranges


def test_range_unit_is_case_insensitive() -> None:
    assert parse_range("BYTES=0-99") == [(0, 99)]


def test_range_specs_allow_inner_spaces() -> None:
    assert parse_range("bytes=0 - 99") == [(0, 99)]


def test_range_end_is_clamped_to_the_file() -> None:
    assert select_ranges(200, [(0, 999)]) == [(0, 199)]


def test_content_range_is_inclusive() -> None:
    assert content_range(200, 0, 99) == "bytes 0-99/200"


def test_weak_etag_never_satisfies_if_range() -> None:
    assert if_range_matches('W/"a"', 'W/"a"', None) is False
    assert plan(None, None, None, 200, "bytes=0-99") == ("partial", [(0, 99)])