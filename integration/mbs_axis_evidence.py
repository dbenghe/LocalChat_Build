"""Position evidence from a physical symbol and native dimension chain ticks."""
from collections import defaultdict
import math
import re

import pymupdf as pdf
from mbs_position_checks import scale_near_caption


def _point_tuple(point):
    return round(point.x, 1), round(point.y, 1)


def _closed_circle_boxes(drawings):
    """Join only connected, circular solid strokes on the same ink style."""
    groups = defaultdict(dict)
    for path in drawings:
        width = path.get("width") or 0
        if width < .35 or path.get("dashes", "").strip() != "[] 0":
            continue
        if not path["items"] or any(curve[0] != "c" for curve in path["items"]):
            continue
        bounds = path["rect"]
        if max(bounds.width, bounds.height) > 85:
            continue
        a, b = _point_tuple(path["items"][0][1]), _point_tuple(path["items"][-1][-1])
        if any(_point_tuple(x[-1]) != _point_tuple(y[1]) for x,y in zip(path["items"],path["items"][1:])):
            continue
        groups[round(width, 2),path.get("color")][tuple(sorted((a,b))),tuple(bounds)] = (
            a,b,bounds,[curve[1] for curve in path["items"]])
    for group in groups.values():
        incident = defaultdict(set)
        paths = list(group.values())
        for i,(a,b,_,_) in enumerate(paths):
            incident[a].add(i)
            incident[b].add(i)
        seen = set()
        for i in range(len(paths)):
            if i in seen:
                continue
            todo = [i]
            indexes = set()
            while todo:
                j=todo.pop()
                if j in indexes:
                    continue
                indexes.add(j)
                a,b,_,_ = paths[j]
                todo.extend((incident[a] | incident[b])-indexes)
            seen.update(indexes)
            degrees=defaultdict(int)
            rect=pdf.Rect()
            points=[]
            for j in indexes:
                a,b,bounds,nodes=paths[j]
                degrees[a]+=1
                degrees[b]+=1
                rect |= bounds
                points.extend(nodes)
            if (not all(d==2 for d in degrees.values()) or len(points)<4 or rect.width<4
                    or abs(rect.width-rect.height)>max(.55,rect.width*.07)):
                continue
            r=(rect.width+rect.height)/4
            center=(rect.tl+rect.br)/2
            if all(abs(abs(point-center)-r)<=max(.5,r*.15) for point in points):
                yield rect


def _solid_axes(drawings):
    thin,outline = [],[]
    for path in drawings:
        width=path.get("width") or 0
        if width <= 0 or path.get("dashes", "").strip() != "[] 0":
            continue
        target=thin if width < .35 else outline
        for item in path["items"]:
            if item[0]!="l":
                continue
            _,p,q=item
            dx,dy=abs(p.x-q.x),abs(p.y-q.y)
            if dx>=3 and dy<=.35:
                target.append((True,(p.y+q.y)/2,min(p.x,q.x),max(p.x,q.x)))
            elif dy>=3 and dx<=.35:
                target.append((False,(p.x+q.x)/2,min(p.y,q.y),max(p.y,q.y)))
    return thin,outline


def _value_on_segment(words,h,coord,start,end,scale):
    expected=(end-start)*scale*25.4/72
    values=set()
    for word in words:
        if word["horiz"]!=h or not re.fullmatch(r"[1-9]\d{0,4}",word["tekst"].strip()):
            continue
        r=word["rect"]
        lo,hi,cross_lo,cross_hi=(r.x0,r.x1,r.y0,r.y1) if h else (r.y0,r.y1,r.x0,r.x1)
        if cross_lo-2<=coord<=cross_hi+3 and start<=lo and hi<=end:
            value=int(word["tekst"])
            if math.isclose(value,expected,abs_tol=max(2.5,expected*.004)):
                values.add(value)
    return next(iter(values)) if len(values)==1 else None


def _has_tick(lines,h,coord,tick):
    return any(d!=h and abs(c-tick)<=.9 and lo<coord-1 and hi>coord+1 and hi-lo<=36
               for d,c,lo,hi in lines)


def _vertical_proof(words, lines, outline, x, y, x_left, x_right, scale):
    for h,coord,start,end in lines:
        if h or coord<x_left-200 or coord>x_right+200 or x_left<coord<x_right-2:
            continue
        if abs(start-y)>.9 or end-start<8:
            continue
        if not _has_tick(lines,False,coord,start) or not _has_tick(lines,False,coord,end):
            continue
        if not any(d and abs(c-end)<=.9 and lo<x<hi and hi-lo>=40 for d,c,lo,hi in outline):
            continue
        if not any(w["tekst"].strip()=="0" and abs(w["rect"].y1-end)<=4
                   and w["rect"].x0>=coord-3 and w["rect"].x0<=coord+12 for w in words):
            continue
        value=_value_on_segment(words,False,coord,start,end,scale)
        if value is not None:
            yield value


def round_opening_position(page, row, labels, words, views, specs):
    """A unique measured circular symbol can establish the perpendicular axis."""
    if (str(row.get("aantal_n")) != "1" or not re.search(r"\bsparing\b",row["omschrijving"],re.I)
            or len(specs)!=1 or specs[0][0]!="diameter"):
        return None
    tops=[v for v in views if v["soort"]=="boven"]
    if len(tops)!=1:
        return None
    title=tops[0]["rect"]
    scale=scale_near_caption(words,title)
    labels=[label for label in labels if 0<title.y0-label.y1<page.rect.height*.14]
    if not scale or len(labels)!=1:
        return None
    label=labels[0]
    diameter=specs[0][1]*72/(scale*25.4)
    if diameter<5 or diameter>60:
        return None
    cache=getattr(page,"_mbs_xy_position_vectors",None)
    if cache is None:
        drawings=page.get_drawings()
        thin,outline=_solid_axes(drawings)
        cache=(list(_closed_circle_boxes(drawings)),thin,outline)
        page._mbs_xy_position_vectors=cache
    circles,thin,outline=cache
    chains=[(coord,left,right) for h,coord,left,right in thin if h and
            label.y0 <= coord <= label.y1+5 and right-left>=35]
    answers={}
    for circle in circles:
        x,y=(circle.tl+circle.br)/2
        if (not math.isclose(circle.width,diameter,abs_tol=max(.55,diameter*.045))
                or not label.y0-page.rect.height*.48 < y < label.y0-10):
            continue
        for coord,x_left,x_end in chains:
            if abs(x_end-x)>.9 or not _has_tick(thin,True,coord,x_left) or not _has_tick(thin,True,coord,x_end):
                continue
            right={end for at,start,end in chains if abs(at-coord)<=.6 and abs(start-x_end)<=.9
                   and abs(end-label.x0)<=9}
            if len(right)!=1:
                continue
            x_right=right.pop()
            x_value=_value_on_segment(words,True,coord,x_left,x_end,scale)
            y_values=set(_vertical_proof(words,thin,outline,x,y,x_left,x_right,scale))
            if x_value is not None and len(y_values)<=1:
                answers[(round(x,1),round(y,1),x_value,next(iter(y_values),None))]=circle
    if len(answers)!=1:
        return None
    (_,_,x_value,y_value),circle=next(iter(answers.items()))
    return x_value,y_value,circle

def round_opening_xy(page, row, labels, words, views, specs):
    result = round_opening_position(page, row, labels, words, views, specs)
    return result if result is not None and result[1] is not None else None


POSITION_FINDINGS = frozenset({
    "MAATVOERING_EEN_AS", "MAATKETEN_ONTBREEKT", "MAAT_NIET_TE_KOPPELEN",
    "MAAT_ONTBREEKT", "MAATRICHTING_ONDUIDELIJK", "MAATKETEN_KOPPELING_CONTROLEREN",
    "ARTIKEL_HERKEND_PLAATSMAAT_ONBEVESTIGD", "PLAATSMAAT_GAIN_MV50_ONBEVESTIGD",
    "PLAATSMAAT_KOPPELING_ONBEVESTIGD", "SPARING_3D_ONDUIDELIJK", "SPARING_ZONDER_MAAT",
    "MAAT_GAINE_LENGTE", "MAATVOERING_ONLEESBAAR",
})


def _printed_article_text(page, row, rect):
    position = str(row.get("pos", "")).strip().casefold()
    description = re.findall(r"[^\W_]+", row.get("omschrijving", "").casefold())
    if not position or not description:
        return None
    words = [(pdf.Rect(w[:4]),w[4].casefold()) for w in page.get_text("words",clip=rect+(-1,-1,1,1))]
    hits=[r for r,t in words if t==position and rect.contains((r.tl+r.br)/2)]
    if len(hits)!=1:
        return None
    pos=hits[0]
    following=sorted(((r,t) for r,t in words
                     if r.x0>=pos.x1 and abs((r.y0+r.y1-pos.y0-pos.y1)/2)<max(2,pos.height*.38)
                     and r.x0-pos.x1<rect.width*.65),key=lambda entry: entry[0].x0)
    if not following or description[0] not in re.findall(r"[^\W_]+",following[0][1]):
        return None
    text=pos | following[0][0]
    for r,t in following[1:4]:
        if not re.search(r"[a-z]",t,re.I) or r.x0-text.x1>12:
            break
        text |= r
    return (text+(-1,-.35,1,.35)) & rect


def article_regions(code, article, rows, area, display, page=None):
    """Mark a unique drawing symbol, or the verified renvooi row if unknown."""
    if code not in POSITION_FINDINGS or not article:
        return []
    matches = [row for row in rows if display(row).casefold() == article.casefold()]
    if len(matches) != 1:
        return []
    row = matches[0]
    symbol = row.get("positie_symbool_rect")
    if symbol:
        return [(pdf.Rect(symbol) + (-2, -2, 2, 2), False)]
    if row.get("rect") is not None and area is not None:
        rect = pdf.Rect(row["rect"]) & pdf.Rect(area)
        if not rect.is_empty:
            text = _printed_article_text(page, row, rect) if page is not None else None
            if text is not None and not text.is_empty:
                return [(text, "text-row")]
            return [(rect, True)]
    return []
