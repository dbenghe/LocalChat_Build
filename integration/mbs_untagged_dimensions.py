"""Confirm unlabelled window dimensions from the linked contour and vector ticks."""
import math
import re
from collections import defaultdict

import pymupdf as pdf

from mbs_axis_evidence import _has_tick, _solid_axes


def _numbers(words, horizontal, coordinate, low, high, table):
    for word in words:
        if bool(word["horiz"]) != horizontal or not re.fullmatch(r"\d{1,5}", word["tekst"].strip()):
            continue
        r = word["rect"]
        if table is not None and table.intersects(r):
            continue
        a, b = (r.x0, r.x1) if horizontal else (r.y0, r.y1)
        c, d = (r.y0, r.y1) if horizontal else (r.x0, r.x1)
        if a >= low - 2 and b <= high + 2 and c - 3 <= coordinate <= d + 3:
            yield int(word["tekst"]), r


def _ordinates(words, horizontal, coordinate, edge, table):
    groups = defaultdict(list)
    for word in words:
        if bool(word["horiz"]) == horizontal or not re.fullmatch(r"\d{1,5}", word["tekst"].strip()):
            continue
        r = word["rect"]
        if table is not None and table.intersects(r):
            continue
        a, b = (r.x0, r.x1) if horizontal else (r.y0, r.y1)
        c, d = (r.y0, r.y1) if horizontal else (r.x0, r.x1)
        if min(abs(a-edge),abs(b-edge)) > 1.5:
            continue
        if coordinate <= c <= coordinate+16:
            groups[1].append((int(word["tekst"]),r))
        elif coordinate-16 <= d <= coordinate:
            groups[-1].append((int(word["tekst"]),r))
    return {side:items[0] for side,items in groups.items() if len({value for value,_ in items})==1}


def _axis_evidence(lines, words, table, box, horizontal, required, coordinates):
    lo, hi = (box.x0, box.x1) if horizontal else (box.y0, box.y1)
    near, far = (box.y0, box.y1) if horizontal else (box.x0, box.x1)
    tolerance = min(3.6,max(1.0,(hi-lo)*.035))
    found = []
    for direction,coord,start,end in lines:
        if (direction != horizontal or coordinates is not None and coord not in coordinates
                or near-2 <= coord <= far+2
                or abs(start-lo)>tolerance or abs(end-hi)>tolerance
                or not _has_tick(lines,horizontal,coord,start)
                or not _has_tick(lines,horizontal,coord,end)):
            continue
        ordinates_a = _ordinates(words,horizontal,coord,start,table)
        ordinates_b = _ordinates(words,horizontal,coord,end,table)
        if ordinates_a.keys() & ordinates_b.keys():
            candidates = [(abs(a-b),ra | rb,f"ordinaten {max(a,b)} - {min(a,b)} = {abs(a-b)}")
                          for side,(a,ra) in ordinates_a.items() if side in ordinates_b
                          for b,rb in [ordinates_b[side]]]
        else:
            readings = list(_numbers(words,horizontal,coord,start,end,table))
            candidates = [(v,r,f"maat {v}") for v,r in readings] if len({v for v,_ in readings})==1 else []
        if len({v for v,_,_ in candidates}) != 1:
            continue
        value, rect, caption = candidates[0]
        if abs(value-required)<=1:
            score=abs(start-lo)+abs(end-hi)
            found.append((score,(end-start)/value,rect,caption))
    return sorted(found,key=lambda candidate: candidate[0])


def window_dimension_pair(page, words, table, contour, width, height, group_axes=None):
    """Both dimensions must span the same confirmed window contour at one scale."""
    cache=getattr(page,"_mbs_xy_position_vectors",None)
    lines = cache[1] if cache is not None else getattr(page,"_mbs_window_native_lines",None)
    if lines is None:
        lines,_=_solid_axes(page.get_drawings())
        page._mbs_window_native_lines=lines
    box=pdf.Rect(contour)
    h=_axis_evidence(lines,words,table,box,True,width,(group_axes or {}).get(True))
    v=_axis_evidence(lines,words,table,box,False,height,(group_axes or {}).get(False))
    matches=[(a,b) for a in h for b in v if math.isclose(a[1],b[1],rel_tol=.013)]
    if not matches:
        return None
    h_fit,v_fit=min(matches,key=lambda pair: pair[0][0]+pair[1][0])
    return [(True,width,h_fit[2],h_fit[3]),(False,height,v_fit[2],v_fit[3])]

def electrical_ordinate(page, words, labels, table):
    """Read a single native position inside a labelled x-ordinate chain."""
    if len(labels)!=1:
        return None
    label=labels[0]
    lines=getattr(page,"_mbs_window_native_lines",None)
    if lines is None:
        lines,_=_solid_axes(page.get_drawings())
        page._mbs_window_native_lines=lines
    readings=set()
    for horizontal,coordinate,tick,end in lines:
        if not horizontal or not label.y0 <= coordinate <= label.y1+5 or end-tick<8:
            continue
        ends=_ordinates(words,True,coordinate,end,table)
        mids=_ordinates(words,True,coordinate,tick,table)
        if not _has_tick(lines,True,coordinate,tick) or not _has_tick(lines,True,coordinate,end):
            continue
        for direction,at,origin,next_tick in lines:
            if not direction or abs(at-coordinate)>.5 or abs(next_tick-tick)>.8 or origin-label.x1>32:
                continue
            zeros=[w for w in words if w["tekst"].strip()=="0" and
                   min(abs(w["rect"].x0-origin),abs(w["rect"].x1-origin))<=2 and
                   w["rect"].y0-2<=coordinate<=w["rect"].y1+5]
            if not zeros or not _has_tick(lines,True,coordinate,origin):
                continue
            for side,(pos,_) in mids.items():
                total=ends.get(side,(0,None))[0]
                if not 0<pos<total:
                    continue
                if math.isclose((tick-origin)/(end-origin),pos/total,abs_tol=.006):
                    readings.add((pos,total,round(origin,1),round(tick,1),round(end,1)))
    return next(iter(readings)) if len(readings)==1 else None

def window_mark_with_size(mark, dimensions, lines, table, article_sizes, allow_unstacked=False):
    """Short IDs are accepted only in a stacked, dimensioned window caption."""
    if not mark or not dimensions:
        return []
    matches=[]
    for line in lines:
        r=line["rect"]
        if (not line["horiz"] or line["tekst"].strip().casefold()!=mark.casefold()
                or table is not None and table.intersects(r)):
            continue
        length=r.height
        center=(r.x0+r.x1)/2
        sizes = set()
        for other in lines:
            o=other["rect"]
            if (other["horiz"] and -1<=o.y0-r.y1<=max(6,length)
                    and abs((o.x0+o.x1)/2-center)<=max(4,length*.6)):
                if size := article_sizes(other["tekst"]):
                    sizes.add(size)
        if (sizes <= {dimensions} if allow_unstacked else dimensions in sizes):
            matches.append(r)
    return matches



def shared_window_chain(page, mark, quantity, dimensions, text_lines, table, article_sizes, other_marks):
    """Resolve a compound caption only when every named opening has its own mark."""
    if not isinstance(quantity, int) or quantity < 2:
        return None
    mark = mark.casefold()
    layouts = defaultdict(list)
    for line in text_lines:
        text = line["tekst"].strip()
        if not re.fullmatch(r"[a-z0-9][a-z0-9/_-]*(?:\s*\+\s*[a-z0-9][a-z0-9/_-]*)+", text, re.I):
            continue
        if table is not None and table.intersects(line["rect"]):
            continue
        members = frozenset(part.strip().casefold() for part in text.split("+"))
        if mark in members:
            layouts[members].append(line)
    if len(layouts) != 1:
        return None
    members, captions = next(iter(layouts.items()))
    if len(members) != quantity or members.intersection(other_marks):
        return None
    labels = [window_mark_with_size(name, dimensions, text_lines, table, article_sizes, allow_unstacked=True)
              for name in sorted(members)]
    if not all(len(matches) == 1 for matches in labels):
        return None

    cache = getattr(page, "_mbs_window_native_lines", None)
    if cache is None:
        cache,_ = _solid_axes(page.get_drawings())
        page._mbs_window_native_lines = cache
    axes = defaultdict(set)
    for caption in captions:
        rect = caption["rect"]
        horizontal = caption["horiz"]
        low, high, near, far = ((rect.x0, rect.x1, rect.y0, rect.y1) if horizontal
                                 else (rect.y0, rect.y1, rect.x0, rect.x1))
        coordinates = {coord for h,coord,a,b in cache if h == horizontal
                       and near-4 <= coord <= far+5
                       and (abs(b-low)<=20 or abs(a-high)<=20)}
        if len(coordinates) != 1:
            return None
        axes[horizontal].update(coordinates)
    if any(len(coordinates) != 1 for coordinates in axes.values()):
        return None
    return [matches[0] for matches in labels], dict(axes), sorted(members)
