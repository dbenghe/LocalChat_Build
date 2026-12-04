"""Independent evidence for total dimensions and insert placement."""
from collections import defaultdict
import math
import re

import pymupdf as pdf

POSITION_REVIEW = "PLAATSMAAT_GAIN_MV50_ONBEVESTIGD"
TOTAL_REVIEW = "TOTAALMAAT_ONBEVESTIGD"


def position_family(description):
    if re.search(r"\bgaine?\b", description, re.I):
        return "Gain"
    if re.search(r"\bMV[ -]?50\b", description, re.I):
        return "MV50"
    return None


def dedicated_axes(page, labels, words, dimension_chain, locate_view, axis_for):
    """Only a primary caption and the nearest parallel chain prove an axis."""
    axes = set()
    for label in labels:
        candidates = [w for w in words if label.intersects(w["rect"])
                      and min(w["hoek"] % 90, 90 - w["hoek"] % 90) <= 2 and w["rect"].get_area() > 0
                      and (label & w["rect"]).get_area() >= w["rect"].get_area() * .45]
        directions = {w["horiz"] for w in candidates}
        if len(directions) != 1:
            continue
        horizontal = directions.pop()
        chains = dimension_chain(page, label, words, horizontaal=horizontal)
        if not chains:
            continue
        view = locate_view(chains[0])
        if view.get("soort") in {"voor", "boven", "zij", "doorsnede"}:
            axis = axis_for(page, view["soort"], horizontal)
            if axis in {"X", "Y", "Z"}:
                axes.add(axis)
    return axes


def _outline_segments(page, caption):
    buckets = defaultdict(set)
    for path in page.get_drawings():
        width, color = path.get("width"), path.get("color")
        if (width is None or width < .35 or not color or max(color) > .3
                or path.get("dashes", "[] 0").strip() != "[] 0"):
            continue
        for item in path["items"]:
            if item[0] == "l":
                points = (item[1], item[2])
                pairs = [points]
            elif item[0] == "re":
                rect = item[1]
                corners = (rect.tl, rect.tr, rect.br, rect.bl)
                pairs = zip(corners, corners[1:] + corners[:1])
            else:
                continue
            for a, b in pairs:
                if max(a.y, b.y) >= caption.y0 or min(a.y, b.y) < caption.y0 - page.rect.height * .52:
                    continue
                if max(abs(a.x - b.x), abs(a.y - b.y)) < .55:
                    continue
                if min(abs(a.x - b.x), abs(a.y - b.y)) > .4:
                    continue
                pair = tuple(sorted(((round(a.x, 1), round(a.y, 1)),
                                     (round(b.x, 1), round(b.y, 1)))))
                buckets[round(width, 2)].add(pair)
    return buckets.values()


def front_outline(page, caption):
    mid_x = (caption.x0 + caption.x1) / 2
    candidates = []
    for lines in _outline_segments(page, caption):
        graph = defaultdict(set)
        for a, b in lines:
            graph[a].add(b)
            graph[b].add(a)
        seen = set()
        for start in graph:
            if start in seen:
                continue
            pending = [start]
            component = set()
            while pending:
                point = pending.pop()
                if point in component:
                    continue
                component.add(point)
                pending.extend(graph[point] - component)
            seen.update(component)
            if len(component) < 4 or any(len(graph[point]) != 2 for point in component):
                continue
            xs, ys = zip(*component)
            box = pdf.Rect(min(xs), min(ys), max(xs), max(ys))
            if (box.x0 < mid_x < box.x1 and box.width >= page.rect.width * .20
                    and box.height >= page.rect.height * .02
                    and caption.y0 - box.y1 < page.rect.height * .19):
                candidates.append(box)
    candidates.sort(key=pdf.Rect.get_area, reverse=True)
    if not candidates or (len(candidates) > 1 and
            candidates[1].get_area() > candidates[0].get_area() * .65):
        return None
    return candidates[0]


def scale_near_caption(words, caption):
    scales = {int(m[1]) for w in words if
              (m := re.fullmatch(r"1\s*:\s*(\d{1,3})", w["tekst"].strip()))
              and abs((w["rect"].x0 + w["rect"].x1 - caption.x0 - caption.x1) / 2) <= 28
              and -4 <= w["rect"].y0 - caption.y1 <= 24}
    return next(iter(scales)) if len(scales) == 1 and min(scales) >= 5 else None


def _dimension_value(word):
    value = word["tekst"].strip()
    return int(value.replace(".", "")) if re.fullmatch(r"\d{2,5}|\d{1,2}\.\d{3}", value) else None


def native_lines(page):
    """Native straight strokes only, with no manufactured range across gaps."""
    for path in page.get_drawings():
        width = path.get("width")
        if width is None or width >= .35 or path.get("dashes", "[] 0").strip() != "[] 0":
            continue
        for item in path["items"]:
            if item[0] != "l":
                continue
            _, p, q = item
            dx, dy = abs(p.x-q.x), abs(p.y-q.y)
            if dx >= 4 and dy <= .6:
                yield True, (p.y+q.y)/2, min(p.x,q.x), max(p.x,q.x)
            elif dy >= 4 and dx <= .6:
                yield False, (p.x+q.x)/2, min(p.y,q.y), max(p.y,q.y)


def _short_extension(lines, horizontal, coord, start, end, midpoint):
    """A displaced label on a short dimension needs both ticks and a leader."""
    if end - start > 55:
        return False

    def has_tick(endpoint):
        return any(direction != horizontal and abs(at - endpoint) <= .8
                   and low < coord - 1 and high > coord + 1
                   and high - low <= 35 for direction, at, low, high in lines)

    for direction, at, low, high in lines:
        if direction != horizontal or abs(at - coord) > .6 or not low - 2 <= midpoint <= high + 2:
            continue
        length = high - low
        if not 4 <= length <= 45:
            continue
        before = abs(high - start) <= .8 and midpoint < start
        after = abs(low - end) <= .8 and midpoint > end
        if (before or after) and has_tick(start) and has_tick(end):
            return True
    return False


def _total_proven(box, horizontal, expected, words, lines, displaced=False):
    lo, hi = (box.x0, box.x1) if horizontal else (box.y0, box.y1)
    orth0, orth1 = (box.y0, box.y1) if horizontal else (box.x0, box.x1)
    span = hi - lo
    tolerance = max(3, span * .013)
    for direction, coord, start, end in lines:
        if (direction != horizontal or orth0 <= coord <= orth1
                or abs(start-lo)>tolerance or abs(end-hi)>tolerance):
            continue
        # The value must sit on its own full-span line outside the outline.
        for word in words:
            if word["horiz"] != horizontal:
                continue
            value = _dimension_value(word)
            if value is None or not math.isclose(value, expected, abs_tol=max(4, expected*.006)):
                continue
            w = word["rect"]
            midpoint = (w.x0 + w.x1 if horizontal else w.y0 + w.y1) / 2
            near = w.y0 - 4 <= coord <= w.y1 + 6 if horizontal else w.x0 - 6 <= coord <= w.x1 + 6
            if not near:
                continue
            if not displaced and end - start >= 25 and abs(midpoint - (lo + hi) / 2) <= max(9, span * .095):
                return True
            if displaced and _short_extension(lines, horizontal, coord, start, end, midpoint):
                return True
    return False


def total_reviews(page, words, views):
    """Check totals only for a closed main outline calibrated by one native total."""
    fronts = [view for view in views if view["soort"] == "voor"]
    if len(fronts) != 1:
        return []
    caption = fronts[0]["rect"]
    scale = scale_near_caption(words, caption)
    box = front_outline(page, caption) if scale else None
    if box is None:
        return []
    width, height = (part * scale * 25.4 / 72 for part in (box.width, box.height))
    lines = list(native_lines(page))
    proof = [_total_proven(box, horizontal, value, words, lines)
             for horizontal, value in [(True, width), (False, height)]]
    if proof == [True, False] and not _total_proven(box, False, height, words, lines, displaced=True):
        region = pdf.Rect(box.x1 - 4, box.y0, box.x1 + 11, box.y1)
        return [("Totale hoogte (Z)", f"Geen eenduidige totaalmaat over de volledige hoogte van het vooraanzicht. "
                 f"Controleer de buitenmaat in het tekenbestand (schaalindicatie circa {round(height / 5) * 5} mm).", region)]
    if proof == [False, True] and not _total_proven(box, True, width, words, lines, displaced=True):
        region = pdf.Rect(box.x0, box.y0 - 11, box.x1, box.y0 + 4)
        return [("Totale breedte (X)", f"Geen eenduidige totaalmaat over de volledige breedte van het vooraanzicht. "
                 f"Controleer de buitenmaat in het tekenbestand (schaalindicatie circa {round(width / 5) * 5} mm).", region)]
    return []
