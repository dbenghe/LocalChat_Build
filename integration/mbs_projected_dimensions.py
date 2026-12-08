"""Dimension evidence from aligned orthographic views."""
import re

import pymupdf as pdf

from mbs_axis_evidence import _has_tick, _solid_axes
from mbs_position_checks import (
    _position_measure,
)


def _long_solid_edges(drawings):
    """Include the finer contour strokes as well as thick outlines."""
    for path in drawings:
        if (path.get("dashes") or "").strip() != "[] 0" or path.get("color") != (0., 0., 0.):
            continue
        for item in path["items"]:
            if item[0] == "l":
                yield item[1:]


def _projection_profiles(drawings, top, base, diameter):
    """Centers of paired hidden edges, with coincident top and base."""
    xs = set()
    for path in drawings:
        if (path.get("dashes") or "[] 0").strip() == "[] 0" or path.get("color") != (0., 0., 0.):
            continue
        for item in path["items"]:
            if item[0] != "l":
                continue
            a, b = item[1:]
            lo, hi = sorted((a.y, b.y))
            if abs(a.x-b.x) < .15 and abs(lo-top) < .6 and abs(hi-base) < .6:
                xs.add(round(a.x, 2))
    result = []
    for left in sorted(xs):
        for right in sorted(xs):
            if right > left and abs(right-left-diameter) <= 1.2:
                center = (left+right)/2
                if not any(abs(center-other) < 1.25 for other in result):
                    result.append(center)
    return result


def gain_projected_height(page, article, words, captions):
    """Prove a Gain insert placed from a common baseline in front and side views."""
    mark = str(article.get("pos", "")).strip()
    description = article.get("omschrijving", "")
    spec = re.search(r"\bgaine?\s*[^\d]*(\d{2,3}).{0,14}\bl\s*=\s*(\d{2,5})\b", description, re.I)
    count = article.get("aantal_n")
    if not spec or not re.fullmatch(r"[A-Z0-9-]{2,12}", mark, re.I) or not isinstance(count, int) or not 2 <= count <= 50:
        return None
    label_pattern = re.compile(r"^pos(?:nr)?\.?\s*" + re.escape(mark) + r"\b(?:\s*\([ms]z\))?$", re.I)
    labels = [r["rect"] for r in captions if label_pattern.fullmatch(r["tekst"].strip()) and r["horiz"]]
    if len(labels) != 1:
        return None
    label = labels[0]
    fronts = [r["rect"] for r in captions if re.match(r"^Vooraanzicht\b", r["tekst"], re.I)
              and 0 <= r["rect"].y0-label.y0 < page.rect.height*.14
              and r["rect"].x0 < label.x0]
    sides = [r["rect"] for r in captions if re.match(r"^Zijaanzicht\b", r["tekst"], re.I)
             and 0 <= r["rect"].y0-label.y0 < page.rect.height*.14
             and r["rect"].x0 > label.x1]
    if len(fronts) != 1 or len(sides) != 1:
        return None
    front, side = fronts[0], sides[0]
    def view_scale(view):
        scales = {int(match[1]) for row in captions
                  if (match := re.match(r"^1\s*:\s*(\d{1,3})\b", row["tekst"]))
                  and 0 <= row["rect"].y0-view.y1 <= 24
                  and abs(row["rect"].x0-view.x0) <= 23}
        return next(iter(scales)) if len(scales)==1 else None
    scale = view_scale(front)
    if not scale or scale < 5 or scale != view_scale(side):
        return None
    diameter, length = map(int, spec.groups())
    factor = 72/25.4/scale
    drawings = page.get_drawings()
    lines, _ = _solid_axes(drawings)
    dims = {(y, lo, hi) for horizontal,y,lo,hi in lines if horizontal
            and label.y1-2 <= y <= label.y1+8 and lo<label.x0 and hi<=label.x0+2}
    for y, start, end in sorted(dims):
        if not (label.x0-9 <= end <= label.x0+2 and _has_tick(lines, True, y, end)):
            continue
        stations = []
        next_end = start
        # The nearest tick at the label, and the next distinct interior ticks,
        # define the projected insert centres. The end ticks are references.
        for _ in range(count):
            prior = {(lo,hi) for other,lo,hi in dims
                     if abs(other-y)<.2 and abs(hi-next_end)<.2
                     and _has_tick(lines,True,y,hi)}
            if len(prior)!=1:
                break
            lo,hi = prior.pop()
            if _position_measure(words, True, y, lo, hi, scale) is None:
                break
            stations.append(hi)
            next_end = lo
        if len(stations)!=count or _position_measure(words, True, y, start, end, scale) is None:
            continue
        side_x = (side.x0+side.x1)/2
        proofs = set()
        for horizontal,x,top,base in lines:
            if horizontal or not side_x-85 < x < side_x+85 or not 3 < y-base < 100:
                continue
            if _position_measure(words, False, x, top, base, scale)!=length:
                continue
            if not (_has_tick(lines,False,x,top) and _has_tick(lines,False,x,base)):
                continue
            profiles = _projection_profiles(drawings, top, base, diameter*factor)
            if not all(sum(abs(center-station)<.9 for center in profiles)==1 for station in stations):
                continue
            side_profiles = [c for c in profiles if abs(c-side_x)<max(18,side.width/2)]
            if len(side_profiles)!=1:
                continue
            # The end on the printed baseline must be on both actual views.
            def bottom_edge(left, right):
                return any(abs(a.y-base)<.25 and abs(b.y-base)<.25
                           and min(a.x,b.x)<=left+.3 and max(a.x,b.x)>=right-.3
                           for a,b in _long_solid_edges(drawings))
            if not bottom_edge(min(stations),max(stations)) or not bottom_edge(side_profiles[0],side_profiles[0]):
                continue
            proofs.add((round(top,1),round(base,1)))
        if len(proofs)==1:
            return length, count
    return None


def _row_words(words, anchor, lo, hi):
    return [word for word in sorted(words, key=lambda w: w["rect"].x0)
            if lo <= word["rect"].x0 <= hi
            and abs(word["rect"].y0-anchor.y0)<2.5]


def _printed_vertical_value(page, rect, orientation):
    """Read the printed segment, independently at two magnifications."""
    import os
    import subprocess
    import mbs_webapp as web

    command = 'C:/Program Files/Tesseract-OCR/tesseract.exe'
    if not os.path.isfile(command):
        command = web._tesseract_cmd()
    if not command:
        return None
    data = web._tessdata_prefix()
    args = [command, "stdin", "stdout", "--psm", "7", "-l", "eng",
            "-c", "tessedit_char_whitelist=0123456789"]
    if data:
        args += ["--tessdata-dir", data]
    values = set()
    for zoom in (6, 8):
        matrix = pdf.Matrix(zoom,zoom).prerotate((orientation+90)%360)
        pix = page.get_pixmap(matrix=matrix,clip=rect,alpha=False)
        try:
            result = subprocess.run(args,input=pix.tobytes("png"),capture_output=True,timeout=12)
        except (OSError,subprocess.TimeoutExpired):
            return None
        value = result.stdout.decode("ascii",errors="ignore").strip()
        if result.returncode or not re.fullmatch(r"[1-9]\d{1,4}",value):
            return None
        values.add(int(value))
    return next(iter(values)) if len(values)==1 else None


def att_if_aligned(page, words, orientation):
    """Pair a footer-table MV50 row and an actual insert with its dimension chains."""
    if orientation not in (90,270):
        return None
    matrix = pdf.Matrix(orientation)
    # OCR words use unrotated page coordinates. Normalize into the orientation
    # of the technical content while keeping the original coordinate transform.
    bounds = page.rect * matrix
    matrix.e -= bounds.x0
    matrix.f -= bounds.y0
    words = [dict(w,rect=w["rect"]*matrix) for w in words
             if round(w.get("hoek",0))%360==orientation]
    att = [w["rect"] for w in words if w["tekst"].casefold()=="attema"]
    if len(att)!=2:
        return None
    label, row = sorted(att,key=lambda r:r.y0)
    if row.y0 < .65*bounds.height or label.y0 > row.y0-40:
        return None

    def designation(anchor):
        parts = _row_words(words,anchor,anchor.x0-.2,anchor.x1+95)
        text = " ".join(w["tekst"] for w in parts)
        return re.match(r"Attema\s+MV\s*50\s+(\d{1,3})\s*mm\s*\(([ms]z)\)",text,re.I)
    table_article, caption_article = designation(row), designation(label)
    if (not table_article or not caption_article
            or table_article.group(0).casefold()!=caption_article.group(0).casefold()):
        return None
    # The number in the description is not itself a measurement. The matching
    # caption has its own quantity; a single symbol can only prove quantity one.
    if [w["tekst"].casefold() for w in _row_words(words,label,label.x0-25,label.x0-.3)][-2:] != ["1","x"]:
        return None
    footer = [w for w in words if row.y0+3 < w["rect"].y0 < row.y0+95
              and row.x0-30 < w["rect"].x0 < row.x0+205]
    header = [(w["tekst"].casefold().strip("|[]:."),w["rect"]) for w in footer]
    if not any(t=="omschrijving" and abs(r.x0-row.x0)<30
               and any(t2=="aantal" and r2.x0>row.x1 and abs(r.y0-r2.y0)<5 for t2,r2 in header)
               and any(t3=="pos" and r3.x0<r.x0 and abs(r.y0-r3.y0)<5 for t3,r3 in header)
               for t,r in header):
        return None
    drawings = page.get_drawings()
    lines = set()
    for a,b in _long_solid_edges(drawings):
        a,b = a*matrix,b*matrix
        for horizontal in (True,False):
            x0,y0,x1,y1 = (*a,*b) if horizontal else (a.y,a.x,b.y,b.x)
            if abs(y0-y1)<.15 and abs(x0-x1)>5:
                lo,hi = sorted((x0,x1))
                lines.add((horizontal,round((y0+y1)/2,2),round(lo,2),round(hi,2)))
    # Look for the full horizontal stroke under the callout and the fine
    # parallel vertical chain that meets it on the left. Some PDF exports
    # leave a tiny gap at the bend to avoid printing over the terminal tick.
    rails = [(y,a,b) for h,y,a,b in lines if h and label.y1-1 <= y <= label.y1+7
             and a < label.x0-40 and b > label.x1 and b-a>100]
    red = [d["rect"]*matrix for d in drawings if (d.get("fill") or d.get("color"))==(1.,0.,0.)
           and max(d["rect"].height,d["rect"].width)<4]
    results = set()
    for y,left,right in rails:
        segments = sorted((a,b) for h,cy,a,b in lines if h and abs(cy-y)<.2 and left<=a<b<label.x0
                          and b-a>18)
        for start,station in segments:
            following = [b for a,b in segments if a==station]
            if len(following)!=1:
                continue
            end = following[0]

            def width_value(lo,hi):
                hits = {int(w["tekst"]) for w in words if re.fullmatch(r"[1-9]\d{1,4}",w["tekst"])
                        and lo < (w["rect"].x0+w["rect"].x1)/2 < hi
                        and y-9 < w["rect"].y0 < y and w["rect"].y1 <= y+2}
                return next(iter(hits)) if len(hits)==1 else None
            first,rest = width_value(start,station),width_value(station,end)
            if not first or not rest:
                continue
            factor = (end-station)/rest
            if abs((station-start)-first*factor)>max(4,first*factor*.08):
                continue
            red_points = sorted((r.y0+r.y1)/2 for r in red if abs((r.x0+r.x1)/2-station)<1.2
                                and y+16<r.y0<row.y0-10)
            if not red_points or red_points[-1]-red_points[0]>2.5:
                continue
            center_y = red_points[len(red_points)//2]
            chains = sorted({x for h,x,a,b in lines if not h and .1<left-x<4.6 and a<=y<=b})
            for x in chains:
                vertical = [(a,b) for h,col,a,b in lines if not h and col==x]
                covered = y
                for start_y, end_y in sorted(vertical):
                    if start_y <= covered+.4:
                        covered = max(covered,end_y)
                if covered < center_y-.9:
                    continue
                spans = [(lo,hi) for lo,hi in vertical if abs(lo-center_y)<.9 and hi-lo>10]
                if len(spans)!=1:
                    continue
                lo,hi = spans[0]
                edge_parts = [(level,a,b) for h,level,a,b in lines
                              if h and b-a>=12 and 0<=hi-level<=6]
                baselines = {level for level,a,b in edge_parts
                             if a <= station+.3 <= b
                             or (0 <= station-b <= 3 and
                                 any(other==level and 0 <= c-station <= 3 for other,c,_ in edge_parts))}
                if len(baselines)!=1:
                    continue
                base = baselines.pop()
                # Focus only on the vertical label of this verified interval.
                area = pdf.Rect(x-9,lo+2,x-1,base-1)
                height = _printed_vertical_value(page,area*~matrix,orientation)
                if height is not None and abs((base-lo)-height*factor)<max(1.3,height*factor*.05):
                    results.add((first,height))
    if len(results)==1:
        x,y = results.pop()
        return table_article.group(0),x,y
    return None
