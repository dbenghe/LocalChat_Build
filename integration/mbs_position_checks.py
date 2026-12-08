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

def _position_measure(words, horizontal, coord, start, end, scale):
    from mbs_axis_evidence import _value_on_segment
    value = _value_on_segment(words,horizontal,coord,start,end,scale)
    if value is not None:
        return value
    expected=(end-start)*scale*25.4/72
    for word in words:
        if word["horiz"] != horizontal or not re.fullmatch(r"[1-9][0-9]{0,4}",word["tekst"]):
            continue
        v=int(word["tekst"])
        r=word["rect"]
        left,right,near,far=(r.x0,r.x1,r.y0,r.y1) if horizontal else (r.y0,r.y1,r.x0,r.x1)
        if abs(v-expected)<1.1 and near-3<=coord<=far+3 and left<=end+17 and right>=start-17:
            return v
    return None


def _dimension_stations(lines, direction, coord, run, words, scale):
    from mbs_axis_evidence import _has_tick
    points=[p for p in sorted(run) if _has_tick(lines,direction,coord,p)]
    if len(points)<3:
        return None
    intervals=[_position_measure(words,direction,coord,a,b,scale) for a,b in zip(points,points[1:])]
    if any(v is None for v in intervals):
        return None
    return points, intervals


def gain_position_axes(page, article, words, captions, table):
    """Prove positional axes of numbered Gain inserts with their projected symbols."""
    from mbs_axis_evidence import _solid_axes, _has_tick
    from mbs_untagged_dimensions import _dimension_run, _short_dimension_lines

    mark=article["pos"]
    quantity=article.get("aantal_n")
    if not re.fullmatch(r"[A-Z0-9-]{2,12}",mark,re.I) or not isinstance(quantity,int) or not 1<=quantity<=50:
        return None
    captions=[c for c in captions if not table or not table.intersects(c["rect"])]
    labels=[c["rect"] for c in captions if c["horiz"] and c["tekst"].strip().casefold()==mark.casefold()]
    if not labels:
        return None
    views=[c for c in captions if re.match(r"^(?:Boven|Voor)aanzicht\b",c["tekst"],re.I)]
    if not views:
        return None
    drawings=page.get_drawings()
    lines,outline=_solid_axes(drawings)
    lines.extend(_short_dimension_lines(drawings))
    bands=[defaultdict(set),defaultdict(set)]
    for horizontal,at,a,b in lines:
        bands[int(horizontal)][at].add((a,b))
    ink=[item for path in drawings if path.get("color")== (0.,0.,0.)
         and path.get("dashes","").strip()=="[] 0"
         for item in path["items"] if item[0]=="l"]
    possible=set()
    for view in views:
        caption=view["rect"]
        scale=scale_near_caption(words,caption)
        if not scale:
            continue
        horizontal=[]
        for label in labels:
            if abs(label.y1-caption.y0)>page.rect.height*.52:
                continue
            for y,spans in bands[1].items():
                if not label.y1-2<y<label.y1+8:
                    continue
                anchors={a for a,b in spans if label.x0-25<=a<=label.x0 and b>=label.x1-1
                         and _has_tick(lines,True,y,a)}
                for anchor in anchors:
                    run=_dimension_run(spans,anchor,-1)
                    measured=_dimension_stations(lines,True,y,run,words,scale)
                    if not measured:
                        continue
                    xs,intervals=measured
                    if xs and xs[0]<(caption.x0+caption.x1)/2<xs[-1]:
                        corners={(x,y) for x in (run[-1],
                                                *(start for start,end in spans if abs(end-xs[0])<.13),
                                                *(end for start,end in spans if abs(start-anchor)<.13))
                                 if x<xs[0]-.8 or x>xs[-1]+.8}
                        horizontal.append((y,xs,corners,intervals))
        if not horizontal:
            continue
        for _,xs,_,_ in horizontal:
            left,right=xs[0],xs[-1]
            related=[(y,stations,corners,intervals) for y,stations,corners,intervals in horizontal
                     if abs(stations[0]-left)<.45 and abs(stations[-1]-right)<.45]
            # Keep the printed values for reporting. Use native tick coordinates
            # for the symbol check, including values rounded by the drafter.
            xbyvalue=defaultdict(set)
            for _,stations,_,intervals in related:
                for index,x in enumerate(stations[1:-1],1):
                    xbyvalue[sum(intervals[:index])].add(x)
            xlabels={sum(xs)/len(xs):value for value,xs in xbyvalue.items()}
            xlevels=set(xlabels)
            all_corners={point for _,_,corners,_ in related for point in corners}
            vertical=[]
            for x,spans in bands[0].items():
                if left-1<=x<=right+1:
                    continue
                tick_points={a for a,b in spans if _has_tick(lines,False,x,a)}
                for first in tick_points:
                    run=_dimension_run(spans,first,1)
                    measured=_dimension_stations(lines,False,x,run,words,scale)
                    if not measured:
                        continue
                    ys,intervals=measured
                    top,bottom=ys[0],ys[-1]
                    if not top<bottom<caption.y0:
                        continue
                    if any(bottom<other["rect"].y0<caption.y0
                           and left<(other["rect"].x0+other["rect"].x1)/2<right for other in views):
                        continue
                    if not all(_gain_view_edge(outline,lines,edge,left,right) for edge in (top,bottom)):
                        continue
                    attached=any(abs(x-cx)<.35 and any(min(abs(a-cy),abs(b-cy))<.35 for a,b in spans)
                                 for cx,cy in all_corners)
                    if not attached:
                        if caption.y0-bottom>page.rect.height*.20:
                            continue
                        labelled=any(not c["horiz"] and re.search(r"[a-z]",c["tekst"],re.I)
                                     and c["rect"].x0-6<x<c["rect"].x1+6
                                     and (abs(c["rect"].y0-bottom)<30 or abs(c["rect"].y1-top)<30)
                                     for c in captions)
                        joins_foreign=any(any(abs(c-x)<.13 or abs(d-x)<.13 for c,d in edges)
                                          for at,edges in bands[1].items()
                                          if any(abs(a-at)<.13 or abs(b-at)<.13 for a,b in spans
                                                 if a<top-4 or b>bottom+4))
                        if labelled or joins_foreign:
                            continue
                    positions=tuple((round(y,2),sum(intervals[index:])) for index,y in enumerate(ys[1:-1],1))
                    vertical.append((top,bottom,positions,attached))
            for top,bottom,positions,attached in vertical:
                if attached:
                    yvalues={pair for a,b,items,own in vertical
                             if own and abs(a-top)<.45 and abs(b-bottom)<.45 for pair in items}
                else:
                    # An unlabelled, separate chain must span the same view. Do not mix it with an owned chain.
                    if any(own and abs(a-top)<.45 and abs(b-bottom)<.45 for a,b,_,own in vertical):
                        continue
                    yvalues=set(positions)
                ylabels=dict(yvalues)
                if len(ylabels)!=len(yvalues):
                    continue
                ylevels=set(ylabels)
                matched={(x,y) for x in xlevels for y in ylevels if _gain_center(ink,x,y)}
                if len(matched)!=quantity or {x for x,_ in matched}!=set(xlevels) or {y for _,y in matched}!=ylevels:
                    continue
                points=tuple(sorted((xlabels[x],ylabels[y]) for x,y in matched))
                kind="Y" if view["tekst"].casefold().startswith("boven") else "Z"
                possible.add((kind,points,attached))
    return next(iter(possible)) if len(possible)==1 else None

def _edge_coverage(outline, y, left, right):
    covered, last = 0, left
    for a,b in sorted((max(a,left),min(b,right)) for h,k,a,b in outline
                      if h and abs(k-y)<.6 and a<right and b>left):
        if b>last:
            covered+=b-max(a,last)
            last=b
    return covered/(right-left)


def _gain_center(items,x,y):
    # Require ink that is actually centered on both tick projections.
    angles=set()
    for _,a,b in items:
        if not (abs(a.x-x)<9 and abs(a.y-y)<9 and abs(b.x-x)<9 and abs(b.y-y)<9):
            continue
        vector=b-a
        squared=vector.x**2+vector.y**2
        if squared<.36:
            continue
        t=((x-a.x)*vector.x+(y-a.y)*vector.y)/squared
        if -.24<=t<=1.24 and abs(x-a.x-t*vector.x)<.7 and abs(y-a.y-t*vector.y)<.7:
            angles.add(round(math.degrees(math.atan2(vector.y,vector.x))/45)%4)
    return len(angles)>=2

def _gain_view_edge(outline, thin, edge, left, right):
    if _edge_coverage(outline, edge, left, right) > .55:
        return True
    # Some precast drawings use a thin outer contour backed by a bold
    # parallel detail line a few points inside the slab. The thin line must
    # match the full span at the dimension tick; a nearby bold line alone
    # does not establish an element edge.
    offset_support = {at for h,at,a,b in outline
                      if h and .6<abs(at-edge)<=3
                      and a<right and b>left}
    return (_edge_coverage(thin,edge,left,right)>.94
            and any(_edge_coverage(outline,at,left,right)>.90 for at in offset_support))


def dimension_reference_caption(page, caption, words, dimension_band):
    """A label on its own native dimension line is not a separate view."""
    caption_words = [word for word in words if caption.intersects(word['rect'])]
    directions = {word['horiz'] for word in caption_words}
    has_scale = any(re.fullmatch(r'1\s*:\s*\d+', word['tekst'])
                    and 0 <= word['rect'].y0 - caption.y1 <= 20
                    and abs((word['rect'].x0 + word['rect'].x1 - caption.x0 - caption.x1) / 2) < 35
                    for word in words)
    return (len(directions) == 1 and not has_scale
            and bool(dimension_band(page, caption, words, next(iter(directions)))))
