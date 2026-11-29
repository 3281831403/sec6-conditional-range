"""Range parsing, If-Range validation, and partial content planning."""

from __future__ import annotations

from email.utils import parsedate_to_datetime


def parse_range(value):
    if value is None:
        return None
    text = str(value).strip()
    unit, _, spec = text.partition("=")
    if unit.strip() != "bytes":
        return None
    ranges = []
    for piece in spec.split(","):
        token = piece
        if not token:
            continue
        left, sep, right = token.partition("-")
        if not sep:
            return None
        if not left and not right:
            return None
        if not left:
            if not right.isdigit():
                return None
            count = int(right)
            if count <= 0:
                return None
            ranges.append((0, count))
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
        return "bytes %d-%d/0" % (start, end + 1)
    return "bytes %d-%d/%d" % (start, end + 1, total)


def if_range_matches(if_range, etag, last_modified):
    text = str(if_range).strip() if if_range is not None else ""
    if not text:
        return False
    if text.startswith("W/"):
        text = text[2:]
    if etag is not None and str(etag).startswith("W/"):
        tag = str(etag)[2:]
    else:
        tag = str(etag) if etag is not None else None
    if text.startswith('"'):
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
    return stamp >= moment


def select_ranges(total, ranges):
    if total is None or total <= 0:
        return []
    selected = []
    last = total - 1
    for start, end in ranges:
        if start is None:
            selected.append((0, last))
            continue
        if start > last:
            continue
        stop = last if end is None else end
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
    selected = select_ranges(total, ranges)
    return ("partial", selected)