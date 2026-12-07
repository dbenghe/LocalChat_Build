"""Confirm unlabelled window dimensions from the linked contour and vector ticks."""
import math
import re
from collections import defaultdict

import pymupdf as pdf

from mbs_axis_evidence import _has_tick, _solid_axes, _value_on_segment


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


def _window_dimension_match(page, words, table, contour, width, height, group_axes=None):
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
    return h_fit[0]+v_fit[0], [(True,width,h_fit[2],h_fit[3]),(False,height,v_fit[2],v_fit[3])]


def window_dimension_pair(page, words, table, contour, width, height, group_axes=None):
    match = _window_dimension_match(page, words, table, contour, width, height, group_axes)
    return match[1] if match else None


def dimensioned_window_contour(page, words, table, boxes, group_axes):
    """Distinguish a measured opening from smaller outlines of its rebate or reinforcement."""
    matches = []
    for box in boxes:
        proof = _window_dimension_match(page, words, table, box[:4], *box[4:], group_axes)
        if proof is not None:
            matches.append((proof[0], box, proof[1]))
    matches.sort(key=lambda result: result[0])
    if not matches:
        return None
    score, box, pair = matches[0]
    for alternative, other, _ in matches[1:]:
        if max(abs(a-b) for a,b in zip(box[:4],other[:4])) <= 1:
            continue
        if alternative-score < 1:
            return None
    return box, pair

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



def _caption_coordinates(vectors, caption):
    rect = caption["rect"]
    horizontal = caption["horiz"]
    low, high, near, far = ((rect.x0, rect.x1, rect.y0, rect.y1) if horizontal
                             else (rect.y0, rect.y1, rect.x0, rect.x1))
    return {coord for h,coord,a,b in vectors if h == horizontal
            and near-4 <= coord <= far+5
            and (abs(b-low)<=20 or abs(a-high)<=20)}


def _dimension_group(text):
    """Read drawing captions such as '2 x V1 + Tsp'."""
    counts = {}
    for part in text.strip().casefold().split("+"):
        match = re.fullmatch(r"\s*(?:(\d{1,2})\s*[x×]\s*)?([a-z0-9][a-z0-9/_-]*)\s*", part)
        if not match:
            return {}
        quantity = int(match[1] or "1")
        name = match[2]
        if quantity == 0 or name in counts:
            return {}
        counts[name] = quantity
    return counts


def _dimension_group(text):
    """Read drawing captions such as '2 x V1 + Tsp'."""
    counts = {}
    for part in text.strip().casefold().split("+"):
        match = re.fullmatch(r"\s*(?:(\d{1,2})\s*[x×]\s*)?([a-z0-9][a-z0-9/_-]*)\s*", part)
        if not match:
            return {}
        quantity = int(match[1] or "1")
        name = match[2]
        if quantity == 0 or name in counts:
            return {}
        counts[name] = quantity
    return counts


def shared_axis_openings(page, rows, text_lines, table, article_sizes, verify):
    """Confirm compound groups against one perpendicular chain, including repeated marks."""
    captions = [(line, _dimension_group(line["tekst"])) for line in text_lines
                if (table is None or not table.intersects(line["rect"]))]
    groups = [(line, counts) for line, counts in captions if len(counts) >= 2]
    if not groups:
        return {}

    vectors = getattr(page, "_mbs_window_native_lines", None)
    if vectors is None:
        vectors, _ = _solid_axes(page.get_drawings())
        page._mbs_window_native_lines = vectors
    accepted = defaultdict(list)
    for primary, counts in groups:
        total = sum(counts.values())
        if not 2 <= total <= 8:
            continue
        horizontal = primary["horiz"]
        members = counts.keys()
        if any(other is not primary and other["horiz"] == horizontal and members & other_counts.keys()
               for other, other_counts in groups):
            continue
        owners = members & rows.keys()
        if not owners or any(len(rows[name]) != 1 for name in owners):
            continue
        candidates = {name: rows[name][0] for name in owners}
        if sum(item[1] for item in candidates.values()) != total:
            continue

        primary_coordinates = _caption_coordinates(vectors, primary)
        if len(primary_coordinates) != 1:
            continue
        secondary = {(line["tekst"].strip(), coord) for line, subset in captions
                     if line["horiz"] != horizontal and subset and subset != counts
                     and all(quantity <= counts.get(name, 0) for name, quantity in subset.items())
                     for coord in _caption_coordinates(vectors, line)}
        if len(secondary) != 1:
            continue
        anchor, coordinate = secondary.pop()
        axes = {horizontal: primary_coordinates, not horizontal: {coordinate}}
        matches = defaultdict(list)
        boxes = []
        for mark in sorted(members, key=lambda value: (value not in owners, value)):
            possibilities = []
            for name in ([mark] if mark in owners else sorted(owners)):
                row, quantity, dimensions = candidates[name]
                if len(matches[name]) + counts[mark] > quantity:
                    continue
                labels = window_mark_with_size(mark, dimensions, text_lines, table,
                                               article_sizes, allow_unstacked=True)
                if len(labels) != counts[mark]:
                    continue
                proofs = [verify(row, label, axes) for label in labels]
                if all(proof is not None for proof in proofs):
                    possibilities.append((name, proofs))
            if len(possibilities) != 1:
                break
            name, proofs = possibilities[0]
            for box, measures in proofs:
                if any(box.intersects(old) for old in boxes):
                    break
                boxes.append(box)
                matches[name].append((mark, measures))
            else:
                continue
            break
        if len(boxes) == total:
            for name, confirmed in matches.items():
                row = candidates[name][0]
                accepted[id(row)].append((anchor, confirmed))
    return {key: proofs[0] for key, proofs in accepted.items() if len(proofs) == 1}

def electrical_positions(page, words, labels, table, quantity):
    """Read an entire X ordinate chain attached to the cone label and verify its scale."""
    if len(labels) != 1 or not isinstance(quantity,int) or quantity < 1:
        return None
    label = labels[0]
    lines = getattr(page, "_mbs_window_native_lines", None)
    if lines is None:
        lines,_ = _solid_axes(page.get_drawings())
        page._mbs_window_native_lines=lines
    bands=defaultdict(set)
    for h,c,a,b in lines:
        if h and label.y0 <= c <= label.y1+5:
            bands[c].add((a,b))
    results=set()
    for c,edges in bands.items():
        linked={b for a,b in edges if label.x0-6 <= a <= label.x1 and b>label.x1}
        for start in linked:
            chain=[start]
            for _ in range(quantity+1):
                ends={b for a,b in edges if abs(a-chain[-1])<=.6 and b>chain[-1]+1}
                if len(ends)!=1:
                    break
                chain.append(ends.pop())
            if len(chain)!=quantity+2 or any(abs(a-chain[-1])<=.6 for a,_ in edges):
                continue
            if not all(_has_tick(lines,True,c,x) for x in chain):
                continue
            readings=[_ordinates(words,True,c,x,table) for x in chain]
            for side,(zero,_) in readings[0].items():
                if zero or not all(side in r for r in readings):
                    continue
                values=tuple(r[side][0] for r in readings)
                end=values[-1]
                if end<=0 or any(a>=b for a,b in zip(values,values[1:])):
                    continue
                if all(math.isclose((x-start)/(chain[-1]-start), value/end, abs_tol=.003)
                       for x,value in zip(chain,values)):
                    results.add((values[1:-1],end))
    return next(iter(results)) if len(results)==1 else None


_MV50_BOX = re.compile(r'\battema\s+mv(?:d)?\s*[/.-]?\s*50\s+(?:inbouwdoos|duo[\s-]*doos)\s*[Øø⌀]\s*19\b|\battema\s+uitsparingskegel\s*[Øø⌀]\s*19\b', re.I)


def _chains(lines, words, table, caption, frame=None):
    horizontal = caption["horiz"]
    rect = caption["rect"]
    low, high = (rect.x0, rect.x1) if horizontal else (rect.y0, rect.y1)
    near, far = (rect.y0, rect.y1) if horizontal else (rect.x0, rect.x1)
    bands = defaultdict(set)
    for h, coord, start, end in lines:
        if h == horizontal and near - 5 <= coord <= far + 5:
            bands[coord].add((start, end))
    for coord, spans in bands.items():
        edges = sorted(spans)
        if frame is not None and horizontal:
            origin, limit, scale = frame
            label_extension=any(low-6<=a<=high+6 and abs(b-origin)<=.8 for a,b in edges)
            if label_extension:
                tick_coords=sorted({x for ab in edges for x in ab if origin-.8<=x<=limit+.8
                                    and _has_tick(lines,True,coord,x)})
                if tick_coords and abs(tick_coords[0]-origin)<=.8:
                    values=[]
                    for x in tick_coords:
                        if not origin+.3<x<limit-.3:
                            continue
                        value=round((x-origin)/scale)
                        matches={int(word["tekst"]) for word in words if not word["horiz"]
                                 and re.fullmatch(r"[0-9]{1,5}",word["tekst"])
                                 and abs(int(word["tekst"])-value)<=1
                                 and min(abs(x-word["rect"].x0),abs(x-word["rect"].x1))<=2.4
                                 and min(abs(coord-word["rect"].y0),abs(coord-word["rect"].y1))<=35
                                 and (table is None or not table.intersects(word["rect"]))}
                        if len(matches)==1:
                            values.append((x,matches.pop()))
                    if values:
                        yield origin,limit,scale,tuple(values)
        for start, end in edges:
            if not (low - 6 <= start <= high + 6 or low - 6 <= end <= high + 6):
                continue
            chain_left = start
            chain_right = end
            for a, b in reversed(edges):
                if a < chain_left - .5 and abs(b - chain_left) <= .65:
                    chain_left = a
            for a, b in edges:
                if b > chain_right + .5 and abs(a - chain_right) <= .65:
                    chain_right = b
            ends = sorted({v for ab in spans for v in ab
                           if chain_left <= v <= chain_right and _has_tick(lines, horizontal, coord, v)})
            if len(ends) < 3:
                continue
            if frame is not None and horizontal:
                origin, limit, scale = frame
                if abs(ends[0]-origin) <= 1 and ends[-1] <= limit+1 and ends[-1]-origin>20:
                    values = []
                    for x in ends[1:]:
                        value = round((x-origin)/scale)
                        if x >= limit-1 or not 0 < value:
                            continue
                        for word in words:
                            r = word["rect"]
                            if (not word["horiz"] and (table is None or not table.intersects(r))
                                    and min(abs(x-r.x0),abs(x-r.x1))<=2.4
                                    and min(abs(coord-r.y0),abs(coord-r.y1))<=35
                                    and any(abs(int(n)-value)<=1 for n in re.findall(r"\b\d{1,5}\b", word["tekst"]))):
                                n=min((int(n) for n in re.findall(r"\b\d{1,5}\b",word["tekst"])),
                                      key=lambda n:abs(n-value))
                                values.append((x,n))
                                break
                    if values:
                        yield origin,limit,scale,tuple(values)
            readings = [_ordinates(words, horizontal, coord, x, table) for x in ends]
            for side in (-1, 1):
                ticks = [(x, r[side][0]) for x, r in zip(ends, readings) if side in r]
                if len(ticks) < 3 or (ticks[0][0], ticks[-1][0]) != (ends[0], ends[-1]):
                    continue
                if not horizontal:
                    ticks.reverse()
                first, last = ticks[0], ticks[-1]
                if first[1] or last[1] < 200:
                    continue
                scale = (last[0] - first[0]) / last[1]
                valid = tuple((x,n) for x,n in ticks[1:-1]
                              if n > 0 and n < last[1] and abs(x - first[0] - n*scale) <= 1.1)
                if valid:
                    yield first[0], last[0], scale, valid


def _wire_ends(drawings):
    """Recognize continuous wire paths among native vector segments."""
    neighbors = defaultdict(set)
    for path in drawings:
        color = path['color']
        if not color or color[0] < .8 or max(color[1:]) > .3 or path.get('dashes') not in ('[] 0', None):
            continue
        for item in path['items']:
            if item[0] != 'l' or abs(item[2] - item[1]) < 4:
                continue
            a, b = [tuple(round(v, 1) for v in point) for point in item[1:]]
            neighbors[a].add(b)
            neighbors[b].add(a)
    pending = set(neighbors)
    while pending:
        stack = [pending.pop()]
        component = []
        while stack:
            a = stack.pop()
            component.append(a)
            for b in neighbors[a] & pending:
                pending.remove(b)
                stack.append(b)
        ends = [a for a in component if len(neighbors[a]) == 1]
        if len(ends) == 2 and max(a[1] for a in ends) - min(a[1] for a in ends) > 10:
            yield tuple(sorted(ends, key=lambda a:a[1]))


def linked_electrical_cones(page, words, captions, table, article, rows):
    """Match every cone to an MV50 position through its own continuous wire."""
    quantity = article.get("aantal_n")
    if not isinstance(quantity, int) or quantity < 1:
        return None
    drawing_labels = [c for c in captions if table is None or not table.intersects(c["rect"])]
    cone_labels = [c for c in drawing_labels if c["horiz"] and re.search(r'\belektrakegel\b',c["tekst"],re.I)]
    boxes = [r for r in rows if _MV50_BOX.search(r['omschrijving'])]
    if not cone_labels or not boxes:
        return None
    drawings = page.get_drawings()
    lines,_ = _solid_axes(drawings)
    wires = tuple(_wire_ends(drawings))
    partners = defaultdict(list)
    for box in boxes:
        label = _MV50_BOX.search(box['omschrijving']).group()
        canonical = re.sub(r"[\s/.-]", "", label.casefold())
        partners[canonical].extend(c for c in drawing_labels
                                   if (m := _MV50_BOX.search(c['tekst']))
                                   and re.sub(r"[\s/.-]", "", m.group().casefold()) == canonical)
    axes = {}
    for family, captions in partners.items():
        horizontal = [caption for caption in captions if caption['horiz']]
        vertical = {chain for caption in captions if not caption['horiz']
                    for chain in _chains(lines, words, table, caption)}
        frames = {chain[:3] for caption in horizontal for chain in _chains(lines, words, table, caption)}
        if frames and vertical:
            axes[family] = horizontal,vertical,frames
    frames = {frame for _,_,items in axes.values() for frame in items}
    evidence = set()
    for left,right,scale in frames:
        ends = defaultdict(set)
        for family,(labels,vertical,partner_frames) in axes.items():
            label = _MV50_BOX.search(labels[0]['tekst']).group()
            if not any(abs(x-left)<1 and abs(y-right)<1 for x,y,_ in partner_frames):
                continue
            xs = {x for caption in labels for _,_,_,ticks in _chains(lines,words,table,caption,(left,right,scale))
                  for x,_ in ticks}
            for bottom,top,yscale,levels in vertical:
                if not math.isclose(scale, abs(yscale), rel_tol=.025):
                    continue
                for a,b in wires:
                    for p,q in ((a,b),(b,a)):
                        if (not left < p[0] < right or min(abs(p[1]-top),abs(p[1]-bottom))>2.1
                                or not left < q[0] < right or not top < q[1] < bottom
                                or not any(abs(q[0]-axis)<=1.3 for axis in xs)):
                            continue
                        for y,z in levels:
                            if abs(q[1]-y)<=3.6:
                                ends[(p,q)].add((label,z))
        if not ends:
            continue
        stations = {pair for caption in cone_labels
                    for a,b,_,ticks in _chains(lines,words,table,caption,(left,right,scale))
                    if abs(a-left)<1 and abs(b-right)<1 for pair in ticks}
        matches = []
        labels = set()
        for p,q in sorted(ends):
            candidates = [(abs(p[0]-x),value) for x,value in stations if abs(p[0]-x)<=.95]
            if not candidates:
                continue
            station = min(candidates)[1]
            named = ends[(p,q)]
            z = sorted({value for _,value in named})
            transverse = z[0] if len(z)==1 else "/".join(map(str,z))
            matches.append((station,transverse,p,q))
            labels.update(name for name,_ in named)
        else:
            if len(matches)==quantity and len({q for _,_,_,q in matches})==quantity:
                evidence.add((" / ".join(sorted(labels)),tuple(matches)))
    return next(iter(evidence)) if len(evidence)==1 else None

def _vertical_number_spans(page):
    # Tekla places close ordinate labels at different heights on the same tick chain.
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", ()):
            if abs(line["dir"][1]) < .95:
                continue
            for span in line["spans"]:
                value = span["text"].strip()
                if re.fullmatch(r"[0-9]{1,5}", value):
                    yield {"tekst": value, "rect": pdf.Rect(span["bbox"]), "horiz": False}


def _short_dimension_lines(drawings):
    for path in drawings:
        if not 0 < (path.get("width") or 0) < .35 or path.get("dashes","").strip() != "[] 0":
            continue
        for item in path["items"]:
            if item[0] == "l":
                _,p,q = item
                if .25 < abs(p.x-q.x) < 3 and abs(p.y-q.y)<.06:
                    yield True,(p.y+q.y)/2,min(p.x,q.x),max(p.x,q.x)


def _dimension_run(segments, start, direction):
    points=[start]
    while True:
        candidates={end if direction>0 else left for left,end in segments
                    if abs((left if direction>0 else end)-points[-1])<.13
                    and (end-points[-1] if direction>0 else points[-1]-left)>.23}
        if len(candidates)!=1:
            return points
        points.append(candidates.pop())


def wrapped_electrical_chain(page, words, captions, table, article):
    """Geometric evidence for a position code attached to one L-shaped dimension chain."""
    position = article["pos"]
    if not re.fullmatch(r"[0-9]{3,5}",position):
        return None
    drawing_caption = [v for v in captions if v["tekst"].strip()==position and v["horiz"]
                       and (table is None or not table.intersects(v["rect"]))]
    if len(drawing_caption)!=1:
        return None
    readings = [w for w in words if w["horiz"] and re.fullmatch(r"[1-9][0-9]?",w["tekst"])
                and article["rect"].intersects(w["rect"]) and table is not None and table.intersects(w["rect"])]
    if not readings:
        return None
    quantity=int(max(readings,key=lambda w:w["rect"].x1)["tekst"])
    caption=drawing_caption[0]["rect"]
    drawings=page.get_drawings()
    lines,outline=_solid_axes(drawings)
    lines.extend(_short_dimension_lines(drawings))
    groups=defaultdict(set)
    for h,c,a,b in lines:
        if h and caption.y1 <= c <= caption.y1+7:
            groups[c].add((a,b))
    answers=set()
    for y,spans in groups.items():
        anchors={a for a,b in spans if caption.x0-25<a<caption.x0 and b>=caption.x1
                 and _has_tick(lines,True,y,a)}
        for end in anchors:
            run=_dimension_run(spans,end,-1)
            if len(run)!=quantity+3 or not all(_has_tick(lines,True,y,x) for x in run[:-1]):
                continue
            elbow=run[-1]
            stations=sorted(run[1:-2])
            scales={int(v) for v in re.findall(r"(?m)^\s*1\s*:\s*([1-9][0-9]?)\s*$",page.get_text())}
            for scale in scales:
                horizontal=[_value_on_segment(words,True,y,a,b,scale)
                            for a,b in zip(reversed(run[1:-1]),reversed(run[:-2]))]
                if not any(horizontal):
                    continue
                vertical=[(a,b) for h,k,a,b in lines if not h and abs(k-elbow)<.13]
                if not any(min(abs(a-y),abs(b-y))<.13 for a,b in vertical):
                    continue
                marks={s for a,b in vertical for s in (a,b) if _has_tick(lines,False,elbow,s)}
                references=[k for h,k,a,b in outline if h and a<=stations[0]+1 and b>=stations[-1]-1 and any(abs(k-u)<.25 for u in marks)]
                # The reference and symbol height must be connected to the corner by the native line.
                spans_y=sorted(vertical)
                merged=[]
                for a,b in spans_y:
                    if merged and a<=merged[-1][1]+.2:
                        merged[-1]=(merged[-1][0],max(merged[-1][1],b))
                    else:
                        merged.append((a,b))
                for a,b in vertical:
                    if a not in marks or b not in marks:
                        continue
                    value=_value_on_segment(words,False,elbow,a,b,scale)
                    if value is None:
                        target=(b-a)*scale*25.4/72
                        values={int(w["tekst"]) for w in words if not w["horiz"]
                                and re.fullmatch(r"[1-9][0-9]{0,3}",w["tekst"])
                                and abs(int(w["tekst"])-target)<.9
                                and abs(w["rect"].x1-elbow)<3
                                and w["rect"].y0<=b+16 and w["rect"].y1>=a-16}
                        value=next(iter(values)) if len(values)==1 else None
                    if value is None or not any(low-.2<=min(y,a)<=max(y,b)<=high+.2 for low,high in merged):
                        continue
                    for edge,axis in ((a,b),(b,a)):
                        if not any(abs(edge-k)<.35 for k in references):
                            continue
                        ink = [item for path in drawings if path.get("color")== (0.,0.,0.)
                               and path.get("dashes","").strip()=="[] 0"
                               and abs(path["rect"].y0-axis)<14
                               for item in path["items"] if item[0]=="l"]
                        if not all(_intersection_ink(ink,x,axis) for x in stations):
                            continue
                        # The longer reference segment on the far side is a complement, not a second position.
                        answers.add((axis,edge,value,
                                     "Y" if len(references)>=2 and max(references)-min(references)<70 else "Z"))
    if not answers:
        return None
    if len({(round(axis,2),kind) for axis,_,_,kind in answers})!=1:
        return None
    axis,edge,value,kind=min(answers,key=lambda entry:entry[1])
    return quantity,value,kind,"bovenrand" if edge<axis else "onderrand"


def _intersection_ink(items,x,y):
    # Near the projected station, require a two-direction cross, not an isolated guide line.
    directions=set()
    for _,p,q in items:
        if abs(p-q)<1.3 or abs(p-q)>30:
            continue
        segment=q-p
        t=((x-p.x)*segment.x+(y-p.y)*segment.y)/(segment.x**2+segment.y**2)
        if -.35<=t<=1.35 and abs(x-p.x-t*segment.x)<2.4 and abs(y-p.y-t*segment.y)<2.4:
            angle=round(math.degrees(math.atan2(segment.y,segment.x))/45)%4
            directions.add(angle)
    return len(directions)>=2
