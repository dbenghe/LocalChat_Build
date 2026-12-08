from collections import Counter
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from types import SimpleNamespace

import fitz
import mbs_report_layout as layout


MISSING = frozenset({
    "MAAT_ONTBREEKT", "MAATVAK_ZONDER_MAAT", "MAAT_GAINE_LENGTE",
    "MAATKETEN_ONTBREEKT", "SPARING_ZONDER_MAAT", "MAAT_ONTBREEKT_NAGEZIEN",
})
ELECTRIC_OPENING = re.compile(r"\b(sparing(?:sblok)?|uitsparing|inkassing)\b", re.I)
ELECTRIC_APPLICATION = re.compile(r"\b(?:elektra|elektrisch(?:e)?|elektro)\b", re.I)
OPENING_SIZE = re.compile(r"\d+(?:[.,]\d+)?\s*[x×*]\s*\d+(?:[.,]\d+)?", re.I)
REPORT_DATE = re.compile(r"Datum: (\d{2}-\d{2}-\d{4})")
SOURCE_STREAM = re.compile(rb"\s*q\s+/fzFrm0\s+Do\s+Q\s*")
RED = (.80, .06, .12)


REVIEW_FILE = Path(__file__).resolve().parent / "data_lokaal" / "bevestigde_maatvoering.json"
REVIEW_CODE = "MAAT_ONTBREEKT_NAGEZIEN"
VISIBLE_MEASURE = re.compile(r"^(?:(?:X|Y|Z)-maat|Totaalmaat) (?:[0-9]+(?:[.,][0-9]+)? mm) ontbreekt\b")


def reviewed_sheet_key(page):
    """Match the original sheet content, even after extracting it from a bundle."""
    from mbs_ifc_reference import fingerprint

    visual = getattr(page, "_mbs_reference_source_fingerprint", None) or fingerprint(page)
    digest = hashlib.sha256(page.read_contents())
    digest.update(visual.encode("ascii"))
    digest.update(repr((tuple(page.cropbox), page.rotation)).encode("ascii"))
    return digest.hexdigest()


@lru_cache(maxsize=4)
def _load_review_file(path, modified, size):
    with path.open(encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, dict) or data.get("schema") != 1 or not isinstance(data.get("bladen"), dict):
        raise ValueError("Ongeldig register bevestigde maatvoering")
    return data["bladen"]


def reviewed_dimensions(page, finding, registry=None):
    """Apply local, visually verified evidence only to the same unannotated revision."""
    registry = REVIEW_FILE if registry is None else Path(registry)
    try:
        version = registry.stat()
    except FileNotFoundError:
        return []
    if not 0 < version.st_size <= 2_000_000:
        raise ValueError("Register bevestigde maatvoering heeft een ongeldige grootte")
    if page.first_annot is not None or page.first_widget is not None or page.first_link is not None:
        return []
    rows = _load_review_file(registry, version.st_mtime_ns, version.st_size).get(reviewed_sheet_key(page), [])
    if not isinstance(rows, list) or len(rows) > 100:
        raise ValueError("Ongeldige bevindingen in register bevestigde maatvoering")
    bounds = page.rect * page.derotation_matrix
    result = []
    for row in rows:
        article, message, coords = row["artikel"], row["tekst"], row["bbox"]
        if (not isinstance(article, str) or not 1 <= len(article) <= 100
                or not isinstance(message, str) or len(message) > 500 or not VISIBLE_MEASURE.match(message)
                or not isinstance(coords, list) or len(coords) != 4
                or not all(type(v) in (float, int) and math.isfinite(v) for v in coords)):
            raise ValueError("Ongeldige maat in lokaal register")
        rect = fitz.Rect(coords)
        if rect.is_empty or not bounds.contains(rect):
            raise ValueError("Maatlocatie valt buiten het bronblad")
        result.append(finding(REVIEW_CODE, "FOUT", article, message, rect, "visueel bronbewijs"))
    return result


def _finding_key(code, article, message):
    return code, article, message


def _label_text(article, message):
    value = VISIBLE_MEASURE.match(message)
    if value:
        ref, _, _ = article.partition(" / ")
        return f"{ref}: {value[0]}"
    return f"{article}: maat ontbreekt"


def _place_labels(page, boxes, record_keys):
    """Paint the red callout in the printable PDF layer, with an appendix fallback."""
    if not record_keys:
        return set()
    background = layout.label_background(page)
    placed = []
    labels = set()
    pending = {}
    regions = [rect for rect, _ in boxes]
    size = min(16, max(9, page.rect.width / 100))
    for coords in sorted(set(tuple(region) for region in regions)):
        page.draw_rect(fitz.Rect(coords), color=RED, width=0.85, stroke_opacity=.82)
    for rect, key in boxes:
        if key in labels:
            continue
        _, article, message = key
        value = _label_text(article, message)
        width = fitz.get_text_length(value, fontname="hebo", fontsize=size) + 6
        height = size * 1.42
        box = None
        for distance in (4, 10, 20, 35, 55, 85, 125):
            positions = [
                (rect.x1+distance, (rect.y0+rect.y1-height)/2),
                (rect.x0-distance-width, (rect.y0+rect.y1-height)/2),
                (rect.x0, rect.y0-distance-height),
                (rect.x0, rect.y1+distance),
                (rect.x1-width, rect.y0-distance-height),
                (rect.x1-width, rect.y1+distance),
            ]
            for x, y in positions:
                candidate = fitz.Rect(x, y, x + width, y + height)
                if (fitz.Rect(8, 29, page.rect.width-8, page.rect.height-15).contains(candidate)
                        and not any(candidate.intersects(other) for other in (*placed, *regions))
                        and layout._blank(background, candidate)):
                    box = candidate
                    break
            if box is not None:
                break
        if box is None:
            pending.setdefault(key, (rect, value))
            continue
        placed.append(box)
        labels.add(key)
        page.insert_text((box.x0+3, box.y1-3), value, fontname="hebo", fontsize=size, color=RED)
        mid = (box.tl + box.br) / 2
        end = fitz.Point(min(max(mid.x, rect.x0), rect.x1), min(max(mid.y, rect.y0), rect.y1))
        start = fitz.Point(min(max(end.x, box.x0), box.x1), min(max(end.y, box.y0), box.y1))
        page.draw_line(start, end, color=RED, width=.65, stroke_opacity=.60)
    pending = [(key, rect, value) for key, (rect, value) in pending.items() if key not in labels]
    if pending:
        original = page.rect
        spacing = size * 2.25
        capacity = max(0, int((original.height - 70) // spacing))
        visible = pending[:capacity]
        if visible:
            panel_width = max(fitz.get_text_length(value, fontname="hebo", fontsize=size)
                              for _, _, value in visible) + 60
            page.set_mediabox(fitz.Rect(0, 0, original.width + panel_width, original.height))
            page.insert_text((original.width + 12, 31), "Ontbrekende maten",
                             fontname="hebo", fontsize=size, color=RED)
            for index, (key, rect, value) in enumerate(visible, 1):
                tag = f"[{index}]"
                tag_width = fitz.get_text_length(tag, fontname="hebo", fontsize=size) + 3
                box = None
                for gap in (3, 8, 15, 25, 45, 70):
                    inner = fitz.Rect(8, 30, original.width-8, original.height-15)
                    for x, y in ((rect.x1+gap, rect.y0), (rect.x0-gap-tag_width, rect.y0),
                                 (rect.x0, rect.y0-gap-size*1.35), (rect.x1-tag_width, rect.y1+gap),
                                 (rect.x1+gap, rect.y1-size*1.35)):
                        candidate = fitz.Rect(x, y, x + tag_width, y + size*1.35)
                        if (inner.contains(candidate)
                                and not any(candidate.intersects(other) for other in (*placed, *regions))
                                and layout._blank(background, candidate)):
                            box = candidate
                            break
                    if box is not None:
                        break
                opacity = 1
                if box is None:
                    # Use only transparent ink near the target if the drawing is dense.
                    x = min(max(rect.x1 + 3, 8), original.width - tag_width - 8)
                    y = max(rect.y0 - size * 1.35, 29)
                    while any(fitz.Rect(x, y, x+tag_width, y+size*1.35).intersects(p)
                              for p in placed) and y+size*2.7 < original.height-15:
                        y += size*1.4
                    box = fitz.Rect(x, y, x+tag_width, y+size*1.35)
                    opacity = .68
                placed.append(box)
                page.insert_text((box.x0+1, box.y1-3), tag, fontname="hebo", fontsize=size,
                                 color=RED, fill_opacity=opacity)
                mid = (box.tl + box.br) / 2
                end = fitz.Point(min(max(mid.x, rect.x0), rect.x1), min(max(mid.y, rect.y0), rect.y1))
                page.draw_line(mid, end, color=RED, width=.55, stroke_opacity=.55)
                page.insert_text((original.width+12, 39+index*spacing), f"{tag} {value}",
                                 fontname="hebo", fontsize=size, color=RED)
                labels.add(key)
    return labels


def pdf_measurements(page):
    """Return original PDF measurement objects that warrant checking the CAD drawing."""
    area = page.rect * page.derotation_matrix
    for annot in page.annots() or ():
        if annot.type[1] != "Line":
            continue
        document = page.parent
        label = (annot.info.get("content") or "").strip()
        if (document.xref_get_key(annot.xref, "IT") != ("name", "/LineDimension")
                or document.xref_get_key(annot.xref, "Measure")[0] not in {"xref", "dict"}
                or not re.fullmatch(r"[0-9][0-9.,\s]*\s*(?:mm|cm|m)", label, re.I)):
            continue
        rect = annot.rect
        if not rect.is_empty and all(math.isfinite(value) for value in rect) and area.contains(rect):
            yield label, (rect + (-3, -3, 3, 3)) & area


def electrical_x_is_sufficient(description, axes):
    """Classify a placement rule only when its required X dimension was read."""
    if not any(re.match(r"^X\b", axis) for axis in axes):
        return False
    if re.search(r"\belektrakegel\b", description, re.I):
        return True
    return (bool(ELECTRIC_OPENING.search(description) and ELECTRIC_APPLICATION.search(description))
            and bool(OPENING_SIZE.search(description) or re.search(r"\bsparingsblok\b", description, re.I)))


def _records(drawing):
    # A missing automatic association is not a missing dimension. This
    # excludes the older one-axis error code and all review-only findings.
    return [item for item in drawing.get("bevindingen") or []
            if item.get("code") in MISSING and item.get("ernst") == "FOUT"
            and str(item.get("artikel") or "").strip().casefold() not in ("", "-", "dit onderdeel")]


def _clean_sheet(page, records, name, counts, archived):
    """Reuse the full drawing form produced by the engine's frame renderer."""
    document = page.parent
    if not any(item[1] == "fzFrm0" and item[2] == 0 for item in page.get_xobjects()):
        return False

    refs = [xref for xref in page.get_contents()
            if SOURCE_STREAM.fullmatch(document.xref_stream(xref))]
    if len(refs) != 1:
        return False

    candidates = {_finding_key(item["code"], str(item.get("artikel") or ""),
                               str(item.get("tekst") or item.get("melding") or ""))
                  for item in records}
    dates = {match[1] for block in page.get_text("blocks")
             if block[3] < 31 and (match := REPORT_DATE.fullmatch(block[4].strip()))}
    tables = layout._article_tables(page)
    boxes = []
    successful = set()
    for annot in list(page.annots() or ()):
        info = annot.info
        if annot.type[1] != "Square" or not info.get("title", "").startswith("Bevinding "):
            continue
        article, _, message = (info.get("content") or "").partition("\n")
        code = info.get("subject", "")
        key = _finding_key(code, article, message)
        if key not in candidates:
            continue
        rect = annot.rect + (1, 1, -1, -1)
        if (rect.is_empty or not page.rect.contains(rect)
                or not all(math.isfinite(value) for value in rect)):
            continue
        if info.get("title", "").endswith(" [renvooi]"):
            rect = layout._table_mark_rect(rect, {"article": article, "table": True}, tables, padding=.4)
            if rect is None:
                continue
        elif (not info.get("title", "").endswith(" [renvooitekst]")
              and any(bounds.intersects(rect * rotate) for rotate, bounds, *_ in tables)):
            continue
        boxes.append((rect, key))
        successful.add(key)

    for annot in list(page.annots() or ()):
        page.delete_annot(annot)
    document.xref_set_key(page.xref, "Contents", f"[{refs[0]} 0 R]")
    visible = _place_labels(page, boxes, candidates)
    counts["kaders"] += len(set(tuple(rect) for rect, _ in boxes))
    counts["ontbrekend"] += len(successful)
    remaining = len(candidates - successful)
    counts["zonder_kader"] += remaining
    details = sorted(candidates - visible)
    width, height = page.rect.width, page.rect.height
    layout._line(page, fitz.Rect(9, 3, width - 9, 16),
                 f"Productiecontrole | {name}", 9)
    if len(dates) == 1:
        layout._line(page, fitz.Rect(width-140, 16, width-9, 29),
                     "Datum: " + dates.pop(), 6.8)
    legend = "Rood: maat ontbreekt"
    if archived:
        legend += " | Archiefresultaat"
    if details:
        legend += " | Zie volgende pagina voor overige maatregels"
    layout._line(page, fitz.Rect(9, height - 13, width - 9, height - 2), legend, 7.5)
    return details


def append_detailed_drawing(report, drawing, archived=False):
    """Attach the full sheet and print only confirmed missing dimension labels."""
    records = _records(drawing)
    filename = drawing["bestand"]
    name = f"Project {drawing.get('project') or 'onbekend'} | {filename}"
    with fitz.open(drawing.get("uitvoer") or "") as source:
        if not len(source):
            raise ValueError("Volledig bronblad niet beschikbaar")
        layout.clip_preframed_sheets(source)
        for page in source:
            details = _clean_sheet(page, records, name, Counter(), archived)
            if details is False:
                # Legacy attachments may not contain a separate, clean drawing form.
                # Preserve their page content and list any confirmed measures separately.
                details = sorted({_finding_key(item["code"], item["artikel"],
                                               item.get("tekst") or item.get("melding") or "")
                                  for item in records})
            number = len(report) + 1
            report.insert_pdf(source, from_page=page.number, to_page=page.number, annots=False)
            if details:
                layout._legend(report, [dict(article=article, severity="MAAT ONTBREEKT",
                                             message=message, file=filename, page=number)
                                        for _, article, message in details])


def generate(drawings, output, archived=False):
    """Return drawings with confirmed missing dimensions, or a zero-findings summary."""
    output = Path(output)
    counts = Counter(kaders=0, ontbrekend=0, controleren=0, zonder_kader=0)
    unavailable = []
    drawings = list(drawings)
    findings = 0
    sheets = 0
    with fitz.open() as report:
        for drawing in sorted(drawings, key=lambda row: (str(row.get("project") or ""), row.get("bestand") or "")):
            records = _records(drawing)
            if not records:
                continue
            findings += len(records)
            project = str(drawing.get("project") or "onbekend")
            name = "Project " + project + " | " + (drawing.get("bestand") or "Onbekende tekening")
            try:
                with fitz.open(drawing.get("uitvoer") or "") as source:
                    details = _clean_sheet(source[0], records, name, counts, archived) if len(source) else False
                    if details is False:
                        raise ValueError("Volledig bronblad niet beschikbaar")
                    report.insert_pdf(source, from_page=0, to_page=0, annots=False)
                    sheets += 1
                    if details:
                        layout._legend(report, [dict(article=article, severity="MAAT ONTBREEKT",
                                                     message=message, file=name, page=sheets)
                                                for _, article, message in details])
            except (OSError, RuntimeError, ValueError):
                unavailable.append(name)

        if drawings and not findings:
            page = report.new_page()
            layout._line(page, fitz.Rect(36, 26, 550, 56), "Productiecontrole | Maatvoering", 16)
            layout._line(page, fitz.Rect(36, 64, 550, 86), "Geen bevestigde ontbrekende maatvoering", 13)
            layout._line(page, fitz.Rect(36, 94, 550, 111), f"Gecontroleerde tekeningen: {len(drawings)}", 10)
            if archived:
                layout._line(page, fitz.Rect(36, 117, 550, 134), "Archiefresultaat", 9)
        info = dict(counts, ontbrekende_bijlagen=unavailable, paginas=len(report), tekeningen=sheets,
                    gecontroleerd=len(drawings), bevestigde_bevindingen=findings)
        if not len(report):
            return info
        report.set_metadata({"title": "PDFCONTROL - Maatvoering"})
        # The results folder can be cleaned while the drawings are being
        # checked. Create the destination only when the PDF is ready to save.
        for attempt in range(2):
            temporary = None
            try:
                output.parent.mkdir(parents=True, exist_ok=True)
                with NamedTemporaryFile(dir=output.parent, prefix=f".{output.stem}-",
                                        suffix=".pdf", delete=False) as stream:
                    temporary = Path(stream.name)
                    # PyMuPDF reopens named handles on Windows. Pass only
                    # the stream operations so it writes to the held file.
                    sink = SimpleNamespace(write=stream.write, seek=stream.seek,
                                           tell=stream.tell, truncate=stream.truncate)
                    report.save(sink, garbage=3, deflate=True)
                temporary.replace(output)
                break
            except FileNotFoundError:
                if attempt:
                    raise
            finally:
                if temporary is not None:
                    temporary.unlink(missing_ok=True)
        return dict(info, pad=str(output))
