from collections import Counter
import math
from pathlib import Path
import re
import uuid

import fitz
import mbs_report_layout as layout


MISSING = frozenset({
    "MAAT_ONTBREEKT", "MAATVAK_ZONDER_MAAT", "MAAT_GAINE_LENGTE",
    "MAATKETEN_ONTBREEKT", "SPARING_ZONDER_MAAT",
})
ELECTRIC_OPENING = re.compile(r"\b(sparing(?:sblok)?|uitsparing|inkassing)\b", re.I)
ELECTRIC_APPLICATION = re.compile(r"\b(?:elektra|elektrisch(?:e)?|elektro)\b", re.I)
OPENING_SIZE = re.compile(r"\d+(?:[.,]\d+)?\s*[x×*]\s*\d+(?:[.,]\d+)?", re.I)
REPORT_DATE = re.compile(r"Datum: (\d{2}-\d{2}-\d{4})")
SOURCE_STREAM = re.compile(rb"\s*q\s+/fzFrm0\s+Do\s+Q\s*")
RED = (.80, .06, .12)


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

    candidates = {(item["code"], str(item.get("artikel") or "")) for item in records}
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
        key = code, article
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
        boxes.append((rect, code, article, message))
        successful.add((key, message))

    for annot in list(page.annots() or ()):
        page.delete_annot(annot)
    document.xref_set_key(page.xref, "Contents", f"[{refs[0]} 0 R]")
    for rect, code, article, message in boxes:
        outline = page.add_rect_annot(rect)
        outline.set_border(width=1.2)
        outline.set_colors(stroke=RED)
        outline.set_info(title="Maat ontbreekt",
                         subject=code, content="\n".join(filter(None, (article, message))))
        outline.update(opacity=.82)
        counts["kaders"] += 1
        counts["ontbrekend"] += 1

    remaining = sum(((item["code"], str(item.get("artikel") or "")),
                     str(item.get("tekst") or item.get("melding") or "")) not in successful
                    for item in records)
    counts["zonder_kader"] += remaining
    width, height = page.rect.width, page.rect.height
    layout._line(page, fitz.Rect(9, 3, width - 9, 16),
                 f"Productiecontrole | {name}", 9)
    if len(dates) == 1:
        layout._line(page, fitz.Rect(width-140, 16, width-9, 29),
                     "Datum: " + dates.pop(), 6.8)
    legend = "Rood: maat ontbreekt"
    if archived:
        legend += " | Archiefresultaat"
    if remaining:
        legend += f" | {remaining} zonder plaatskader: zie bevindingenrapport"
    layout._line(page, fitz.Rect(9, height - 13, width - 9, height - 2), legend, 7.5)
    return True


def generate(drawings, output, archived=False):
    """Return drawings with confirmed missing dimensions, or a zero-findings summary."""
    output = Path(output)
    counts = Counter(kaders=0, ontbrekend=0, controleren=0, zonder_kader=0)
    unavailable = []
    drawings = list(drawings)
    findings = 0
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
                    if not len(source) or not _clean_sheet(source[0], records, name, counts, archived):
                        raise ValueError("Volledig bronblad niet beschikbaar")
                    report.insert_pdf(source, from_page=0, to_page=0, annots=True)
            except (OSError, RuntimeError, ValueError):
                unavailable.append(name)

        sheets = len(report)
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
        temporary = output.with_name(f".{output.stem}-{uuid.uuid4().hex}.pdf")
        try:
            report.set_metadata({"title": "PDFCONTROL - Maatvoering"})
            report.save(temporary, garbage=3, deflate=True)
            temporary.replace(output)
        finally:
            temporary.unlink(missing_ok=True)
        return dict(info, pad=str(output))
