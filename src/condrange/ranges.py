"""Range parsing, If-Range validation, and partial content planning."""

from __future__ import annotations

from email.utils import parsedate_to_datetime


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
        left, sep, right = token.partition("-")
        if not sep:
            return None
        left = left.strip()
        right = right.strip()
        if not left and not right:
            return None
        if not left:
            if not right.isdigit():
                return None
            count = int(right)
            if count <= 0:
                return None
            ranges.append((None, count))
            continue
        if not left.isdigit():
            return None
        start = int(left)
        if not right:
            ranges.append((start, None))
            continue
        if not right.isdigit():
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
    if end > total - 1:
        end = total - 1
    return "bytes %d-%d/%d" % (start, end, total)


def if_range_matches(if_range, etag, last_modified):
    text = str(if_range).strip() if if_range is not None else ""
    if not text:
        return False
    if text.startswith('"') or text.startswith("W/"):
        if text.startswith("W/") or etag is None:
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
    if stamp is None:
        return False
    return stamp <= moment


def select_ranges(total, ranges):
    if total is None or total <= 0:
        return []
    selected = []
    last = total - 1
    for start, end in ranges:
        if start is None:
            if end is None or end <= 0:
                continue
            first = max(0, total - end)
            selected.append((first, last))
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