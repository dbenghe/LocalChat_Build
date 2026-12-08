"""Trace a labelled chain to its native perpendicular return and its symbols."""
import math
import re
from collections import defaultdict

from mbs_axis_evidence import (_closed_circle_boxes,_has_tick,_solid_axes,
                               _value_on_segment)
from mbs_position_checks import scale_near_caption


def _connected_paths(edges, start, stop=None):
    """Follow endpoint-connected native segments, with a bound on ambiguity."""
    pending=[(start,())]
    paths=[]
    for _ in range(128):
        if not pending:
            return paths
        if len(paths) >= 8:
            return []
        point,path=pending.pop()
        if path and stop is not None and abs(point-stop)<=1:
            paths.append(path)
            continue
        choices=[item for item in edges if abs(item[0]-point)<=.9 and item[1]>point+.9]
        if len(path)>=12:
            continue
        if not choices and path and stop is None:
            paths.append(path)
        for item in choices:
            pending.append((item[1],path+(item,)))
    return []


def _axis_value_for_centres(words,thin,outline,xs,ys,elbow,chain_y,scale,x_left,x_right):
    result=[]
    vertical=sorted({(a,b) for h,c,a,b in thin if not h and abs(c-elbow)<=.6})
    for x,y in zip(xs,ys):
        values=set()
        for start,end in vertical:
            if abs(start-y)>.9 or end-start<8 or end>=chain_y-2:
                continue
            if not _has_tick(thin,False,elbow,start) or not _has_tick(thin,False,elbow,end):
                continue
            # A hatched slab edge can be a thin face line beside the solid
            # outline. Both must span the same known horizontal boundaries.
            def covers(edge, tolerance):
                return any(h and abs(c-end)<=tolerance and abs(lo-x_left)<=1
                           and abs(hi-x_right)<=1 and lo<x<hi for h,c,lo,hi in edge)
            if not (covers(outline,.9) or (covers(thin,.55) and covers(outline,2.5))):
                continue
            # The vertical proof must actually return to THIS labelled
            # horizontal line. A detached chain at the same height is not proof.
            if not _connected_paths(vertical,end,chain_y):
                continue
            value=_value_on_segment(words,False,elbow,start,end,scale)
            if value is not None:
                values.add(value)
        if len(values)!=1:
            return None
        result.append(values.pop())
    return result


def _native_geometry(page):
    cache=getattr(page,"_mbs_xy_position_vectors",None)
    if cache is None:
        drawings=page.get_drawings()
        thin,outline=_solid_axes(drawings)
        cache=(list(_closed_circle_boxes(drawings)),thin,outline)
        page._mbs_xy_position_vectors=cache
    return cache


def repeated_round_positions(page,row,labels,words,views,specs):
    quantity=row.get("aantal_n")
    if (not isinstance(quantity,int) or not 1<=quantity<=8
            or not re.search(r"\bsparing\b",row["omschrijving"],re.I)
            or len(specs)!=1 or specs[0][0]!="diameter"):
        return None
    top=[v["rect"] for v in views if v["soort"]=="boven"]
    if len(top)!=1:
        return None
    title=top[0]
    scale=scale_near_caption(words,title)
    labels=[label for label in labels if 0<title.y0-label.y1<page.rect.height*.14]
    if not scale or len(labels)!=1:
        return None
    label=labels[0]
    circle_diameter=specs[0][1]*72/(scale*25.4)
    if not 5<=circle_diameter<=60:
        return None
    circles,thin,outline=_native_geometry(page)
    candidates=[((box.x0+box.x1)/2,(box.y0+box.y1)/2,box) for box in circles
                if math.isclose(box.width,circle_diameter,abs_tol=max(.55,circle_diameter*.045))
                and label.y0-page.rect.height*.48 < (box.y0+box.y1)/2 < label.y0-10]
    if len(candidates)<quantity:
        return None
    bands=defaultdict(set)
    for h,c,lo,hi in thin:
        if h and label.y0<=c<=label.y1+5:
            bands[round(c,1)].add((lo,hi))
    solutions={}
    for y,segments in bands.items():
        edges=[]
        for lo,hi in sorted(segments):
            value=_value_on_segment(words,True,y,lo,hi,scale)
            if value is not None and all(_has_tick(thin,True,y,tick) for tick in (lo,hi)):
                edges.append((lo,hi,value))
        boundaries={b for a,b,_ in edges if abs(b-label.x0)<=9}
        for right in boundaries:
            for origin in {a for a,_,_ in edges}:
                for path in _connected_paths(edges,origin,right):
                    if len(path)!=quantity+1:
                        continue
                    ticks=[b for _,b,_ in path[:-1]]
                    options=[[candidate for candidate in candidates if abs(candidate[0]-tick)<=.9]
                             for tick in ticks]
                    if any(len(option)!=1 for option in options):
                        continue
                    symbols=[option[0] for option in options]
                    if len({(round(x,1),round(z,1)) for x,z,_ in symbols})!=quantity:
                        continue
                    xs,ys,boxes=zip(*symbols)
                    elbows={b for a,b in segments if abs(a-right)<=.9 and b>label.x1+5}
                    elbows|={a for a,b in segments if abs(b-origin)<=.9 and a<origin-8}
                    for elbow in elbows:
                        positions_y=_axis_value_for_centres(words,thin,outline,xs,ys,elbow,y,scale,origin,right)
                        if positions_y is None:
                            continue
                        accumulated=0
                        positions_x=[]
                        for _,_,dimension in path[:-1]:
                            accumulated+=dimension
                            positions_x.append(accumulated)
                        key=tuple(zip(positions_x,positions_y,xs,ys))
                        solutions[key]=list(zip(positions_x,positions_y,boxes))
    return next(iter(solutions.values())) if len(solutions)==1 else None


def _short_segment_value(words, horizontal, coord, start, end, scale):
    value = _value_on_segment(words, horizontal, coord, start, end, scale)
    if value is not None:
        return value

    # Short dimension text may extend across the ticks while its centre still
    # falls on the dimension line. Confirm the printed value against vector scale.
    expected = (end - start) * scale * 25.4 / 72
    values = set()
    for word in words:
        label = word["tekst"].strip()
        if word["horiz"] != horizontal or not re.fullmatch(r"[1-9]\d{0,3}", label):
            continue
        rect = word["rect"]
        point = (rect.x0 + rect.x1) / 2 if horizontal else (rect.y0 + rect.y1) / 2
        cross = rect.y1 if horizontal else rect.x0
        if start < point < end and abs(cross - coord) <= 2:
            value = int(label)
            if math.isclose(value, expected, abs_tol=max(2.5, expected * .004)):
                values.add(value)
    return next(iter(values)) if len(values) == 1 else None


def rectangular_edge_opening(page, row, labels, words, views, specs):
    """Match both printed axes of one rectangular notch to its actual outline."""
    if (row.get("aantal_n") != 1 or len(specs) != 1 or specs[0][0] != "box"
            or not re.search(r"\bsparing\b", row["omschrijving"], re.I)):
        return None
    top = [v["rect"] for v in views if v["soort"] == "boven"]
    if len(top) != 1:
        return None
    labels = [r for r in labels if 0 < top[0].y0 - r.y1 < page.rect.height * .14]
    scale = scale_near_caption(words, top[0])
    if len(labels) != 1 or not scale:
        return None
    from pymupdf import Rect

    label = labels[0]
    _, thin, outline = _native_geometry(page)
    bands = defaultdict(set)
    for horizontal, coord, start, end in thin:
        if horizontal and label.y0 <= coord <= label.y1 + 5:
            bands[coord].add((start, end))

    def adjacent(lines, coordinate):
        return [(start, end) for start, end in lines if abs(start-coordinate) <= .9]

    results = {}
    widths = {round(v) for v in specs[0][1]}
    for y, segments in bands.items():
        edges = [(start, end, _short_segment_value(words, True, y, start, end, scale))
                 for start, end in segments if _has_tick(thin, True, y, start)
                 and _has_tick(thin, True, y, end)]
        edges = [edge for edge in edges if edge[2] is not None]
        for x0, x1, width in edges:
            if width not in widths:
                continue
            before = [e for e in edges if abs(e[1] - x0) <= .9]
            after = [e for e in edges if abs(e[0] - x1) <= .9 and abs(e[1]-label.x0)<=9]
            if len(before) != 1 or len(after) != 1:
                continue
            slab_left, _, position = before[0]
            slab_right = after[0][1]
            for _, elbow in adjacent(segments, slab_right):
                if elbow <= label.x1 + 5:
                    continue
                vertical = {(lo,hi) for h,c,lo,hi in thin if not h and abs(c-elbow)<=.6}
                for top_y, edge_y in vertical:
                    if not (top_y < edge_y < y - 2 and _has_tick(thin, False, elbow, top_y)
                            and _has_tick(thin, False, elbow, edge_y)
                            and _connected_paths(vertical, edge_y, y)):
                        continue
                    height = _short_segment_value(words, False, elbow, top_y, edge_y, scale)
                    if height is None or sorted((width, height)) != sorted(round(v) for v in specs[0][1]):
                        continue
                    def stroke(lines, horizontal, coord, start, end, tol=.9):
                        return any(h == horizontal and abs(c-coord)<=tol and abs(a-start)<=.9
                                   and abs(b-end)<=.9 for h,c,a,b in lines)
                    if not stroke(outline, True, edge_y, slab_left, slab_right):
                        continue
                    if not (stroke(outline, True, top_y, x0, x1)
                            and stroke(thin, False, x0, top_y, edge_y)
                            and stroke(thin, False, x1, top_y, edge_y)):
                        continue
                    results[(position,width,height,x0,x1,top_y,edge_y)] = (
                        position, width, height, Rect(x0,top_y,x1,edge_y))
    return next(iter(results.values())) if len(results) == 1 else None


def mirrored_slot_positions(page, row, labels, words, views):
    """Trace both banks of repeated slab slots to their own side chains."""
    quantity = row.get("aantal_n")
    if (not isinstance(quantity, int) or not 2 <= quantity <= 24
            or not re.fullmatch(r"kop\s*sleuf\s*sparing(?:en)?", row["omschrijving"], re.I)):
        return None
    top = [v["rect"] for v in views if v["soort"] == "boven"]
    if len(top) != 1:
        return None
    scale = scale_near_caption(words, top[0])
    labels = [r for r in labels if 0 < top[0].y0-r.y1 < page.rect.height*.14]
    if not scale or len(labels) != 1:
        return None
    label = labels[0]
    _, thin, outline = _native_geometry(page)
    bands = defaultdict(set)
    for h,c,a,b in thin:
        if h:
            bands[c].add((a,b))

    def numbered(y, pairs):
        result = []
        for a,b in pairs:
            if not all(_has_tick(thin,True,y,x) for x in (a,b)):
                continue
            value = _short_segment_value(words,True,y,a,b,scale)
            if value is None and b-a < 13:
                # A tip label may be placed just outside its two witness ticks.
                length = (b-a)*scale*25.4/72
                candidates = {int(w["tekst"]) for w in words if w["horiz"]
                              and re.fullmatch(r"[1-9]\d{1,2}",w["tekst"])
                              and abs(w["rect"].y1-y)<=1.2
                              and (0<=a-w["rect"].x1<=4 or 0<=w["rect"].x0-b<=4)
                              and abs(int(w["tekst"])-length)<=2.5}
                if len(candidates)==1:
                    value=candidates.pop()
            if value is not None:
                result.append((a,b,value))
        return result

    def side(elbow, upper_y, x0, x1, opposite):
        vertical={(a,b) for h,c,a,b in thin if not h and abs(c-elbow)<=.6}
        beginnings={b for a,b in vertical if abs(a-upper_y)<=.9 and b>upper_y+15}
        outcomes={}
        for start in beginnings:
            for path in _connected_paths(vertical,start):
                stop=path[-1][1]
                datum=sorted((x0,opposite))
                if not any(h and abs(c-stop)<=.9 and abs(a-datum[0])<=.9 and abs(b-datum[1])<=.9
                           for h,c,a,b in outline):
                    continue
                total=0
                locations=[]
                for a,b in path:
                    value=_short_segment_value(words,False,elbow,a,b,scale)
                    if value is None or not all(_has_tick(thin,False,elbow,t) for t in (a,b)):
                        break
                    total+=value
                    if b==stop:
                        outcomes[tuple(locations)]=locations
                        break
                    marks=[]
                    for x in (x0,x1):
                        heights={round((lo+hi)/2,1) for h,c,lo,hi in thin if not h
                                 and abs(c-x)<=.6 and 7<=hi-lo<=19 and abs((lo+hi)/2-b)<=.6}
                        marks.append(heights)
                    if not any(abs(a-b)<=.4 for a in marks[0] for b in marks[1]):
                        break
                    locations.append(total)
        return next(iter(outcomes.values())) if len(outcomes)==1 else None

    answers={}
    for lower_y,segments in bands.items():
        if not label.y0 <= lower_y <= label.y1+5:
            continue
        edges=numbered(lower_y,segments)
        for right in {b for a,b,v in edges if 0<=label.x0-b<=26}:
            for left in {a for a,b,v in edges}:
                for path in _connected_paths(edges,left,right):
                    if len(path)!=5 or path[0][2]!=path[-1][2] or path[1][2]!=path[-2][2]:
                        continue
                    if not (10<=path[0][2]<=180 and path[1][2]>=500):
                        continue
                    for upper_y,pairs in bands.items():
                        if lower_y-upper_y<page.rect.height*.2:
                            continue
                        if not all(any(abs(a-x)<=.9 and abs(b-z)<=.9 for x,z in pairs) for a,b,_ in path):
                            continue
                        above=numbered(upper_y,pairs)
                        if not all(any(abs(a-x)<=.9 and abs(b-z)<=.9 and v==w for x,z,w in above)
                                   for a,b,v in path):
                            continue
                        left_elbows={a for a,b in pairs if abs(b-left)<=.9 and a<left-10}
                        right_elbows={b for a,b in pairs if abs(a-right)<=.9 and b>right+10}
                        for elbow_left in left_elbows:
                            ys_left=side(elbow_left,upper_y,left,path[1][1],right)
                            if not ys_left:
                                continue
                            for elbow_right in right_elbows:
                                ys_right=side(elbow_right,upper_y,right,path[-2][0],left)
                                if ys_right and len(ys_left)+len(ys_right)==quantity:
                                    key=(left,right,tuple(ys_left),tuple(ys_right),upper_y)
                                    answers[key]=([v for _,_,v in path],ys_left,ys_right)
    return next(iter(answers.values())) if len(answers)==1 else None


def rectangular_internal_opening(page, row, labels, words, views, specs):
    """Confirm an internal contour between two native chains on the same plan."""
    if (row.get("aantal_n")!=1 or len(specs)!=1 or specs[0][0]!="box"
            or not re.search(r"\bsparing\b",row["omschrijving"],re.I)):
        return None
    tops=[view["rect"] for view in views if view["soort"]=="boven"]
    if len(tops)!=1:
        return None
    title=tops[0]
    scale=scale_near_caption(words,title)
    labels=[label for label in labels if 0<title.y0-label.y1<page.rect.height*.50]
    if not scale or len(labels)!=1:
        return None

    from pymupdf import Rect
    label=labels[0]
    _, thin, outline=_native_geometry(page)
    segments=set((h,round(c,2),round(a,2),round(b,2)) for h,c,a,b in thin+outline)
    bands=defaultdict(set)
    for horizontal,coord,start,end in segments:
        bands[horizontal,coord].add((start,end))

    def close(a,b):
        return abs(a-b)<=.65

    def line(horizontal,coord,start,end):
        return any(h==horizontal and close(c,coord) and close(a,start) and close(b,end)
                   for h,c,a,b in segments)

    def triplets(edges,start,end):
        left=[(a,b) for a,b in edges if close(b,start)]
        right=[(a,b) for a,b in edges if close(a,end)]
        return [(a,d) for a,b in left for c,d in right]

    results={}
    sizes=sorted(round(v) for v in specs[0][1])
    for (horizontal,y),edges in bands.items():
        if not horizontal or not label.y0<=y<=label.y1+5:
            continue
        for x0,x1 in edges:
            width=_short_segment_value(words,True,y,x0,x1,scale)
            if width not in sizes or x1 >= label.x0:
                continue
            for slab_left,slab_right in triplets(edges,x0,x1):
                if not 0 <= label.x0-slab_right <= 25:
                    continue
                xpos=_short_segment_value(words,True,y,slab_left,x0,scale)
                tail_x=_short_segment_value(words,True,y,x1,slab_right,scale)
                if xpos is None or tail_x is None:
                    continue
                for (is_horizontal,x),verticals in bands.items():
                    if is_horizontal or not (slab_left-225<x<slab_left-10 or slab_right+10<x<slab_right+225):
                        continue
                    for y0,y1 in verticals:
                        if not y+8<y0<y1<title.y0:
                            continue
                        height=_short_segment_value(words,False,x,y0,y1,scale)
                        if height is None or height not in sizes or (height==width and sizes.count(width)<2):
                            continue
                        if not all((line(True,y0,x0,x1),line(True,y1,x0,x1),
                                    line(False,x0,y0,y1),line(False,x1,y0,y1))):
                            continue
                        for slab_top,slab_bottom in triplets(verticals,y0,y1):
                            if not y<slab_top<y0<y1<slab_bottom<title.y0:
                                continue
                            bottom=any(h and close(c,slab_bottom) and close(a,slab_left)
                                       and b>=slab_right-(slab_right-slab_left)*.05 and b>x1
                                       for h,c,a,b in segments)
                            if not line(True,slab_top,slab_left,slab_right) or not bottom:
                                continue
                            ypos=_short_segment_value(words,False,x,slab_top,y0,scale)
                            tail_y=_short_segment_value(words,False,x,y1,slab_bottom,scale)
                            if ypos is not None and tail_y is not None:
                                results[xpos,ypos,x0,y0,x1,y1]=(xpos,ypos,Rect(x0,y0,x1,y1))
    return next(iter(results.values())) if len(results)==1 else None
