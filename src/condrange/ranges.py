"""Range parsing, If-Range validation, and partial content planning."""

from __future__ import annotations

from email.utils import parsedate_to_datetime


def _is_digits(text):
    return bool(text) and all("0" <= ch <= "9" for ch in text)


def parse_range(value):
    if value is None:
        return None
    text = str(value).strip()
    unit, _, spec = text.partition("=")
    if unit.strip().lower() != "bytes":
        return None
    ranges = []
    for piece in spec.split(","):
        token = piece.strip()
        if not token:
            continue
        left, _, right = token.partition("-")
        left = left.strip()
        right = right.strip()
        if not left and not right:
            return None
        if not left:
            if not _is_digits(right):
                return None
            count = int(right)
            if count <= 0:
                return None
            ranges.append((None, count))
            continue
        if not _is_digits(left):
            return None
        start = int(left)
        if not right:
            ranges.append((start, None))
            continue
        if not _is_digits(right):
            return None
        end = int(right)
        if end < start:
            return None
        ranges.append((start, end))
    if not ranges:
        return None
    return ranges


def content_range(total, start, end):
    if total is None:
        return "bytes %d-%d/*" % (start, end)
    last = total - 1
    if end > last:
        end = last
    return "bytes %d-%d/%d" % (start, end, total)


def if_range_matches(if_range, etag, last_modified):
    text = str(if_range).strip() if if_range is not None else ""
    if not text:
        return False
    if text.startswith("W/"):
        return False
    if text.startswith('"'):
        if etag is None:
            return False
        tag = str(etag)
        if tag.startswith("W/"):
            return False
        return text == tag
    try:
        moment = parsedate_to_datetime(text)
    except (TypeError, ValueError):
        return False
    if moment is None or last_modified is None:
        return False
    try:
        stamp = parsedate_to_datetime(str(last_modified))
    except (TypeError, ValueError):
        return False
    return stamp <= moment


def select_ranges(total, ranges):
    if total is None or total <= 0:
        return []
    selected = []
    last = total - 1
    for start, end in ranges:
        if start is None:
            count = end
            if count is None or count <= 0:
                continue
            if count >= total:
                selected.append((0, last))
            else:
                selected.append((total - count, last))
            continue
        if start > last:
            continue
        stop = last if end is None else min(end, last)
        if start > stop:
            continue
        selected.append((start, stop))
    return selected


def plan(etag, last_modified, if_range, total, range_header):
    if range_header is None:
        return ("full", [])
    ranges = parse_range(range_header)
    if ranges is None:
        return ("full", [])
    if if_range is not None and not if_range_matches(if_range, etag, last_modified):
        return ("full", [])
    selected = select_ranges(total, ranges)
    if not selected:
        return ("unsatisfiable", [])
    return ("partial", selected)
