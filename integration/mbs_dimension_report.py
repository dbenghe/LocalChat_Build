from collections import Counter
import math
from pathlib import Path
import re
import uuid

import fitz
import mbs_report_layout as layout


MISSING = frozenset({
    "MAAT_ONTBREEKT", "MAATVAK_ZONDER_MAAT", "MAATVOERING_EEN_AS",
    "MAAT_GAINE_LENGTE", "MAATKETEN_ONTBREEKT", "SPARING_ZONDER_MAAT",
    "TEMPEX_SPARING_ONTBREEKT",
})
REVIEW = frozenset({
    "MAAT_NIET_TE_KOPPELEN", "PROFIEL_PLAATSMAAT_ONBEVESTIGD",
    "MAATVOERING_ONLEESBAAR", "SPARING_DIKTE_ONDUIDELIJK",
    "SPARING_3D_ONDUIDELIJK", "ARTIKEL_HERKEND_PLAATSMAAT_ONBEVESTIGD",
    "BUIGMAAT_CONTROLEREN", "KOZIJNMAAT_VERSCHIL", "MAATKETEN_KOPPELING_CONTROLEREN",
    "PLAATSMAAT_KOPPELING_ONBEVESTIGD", "PLAATSMAAT_HERHALING_ONBEVESTIGD",
    "MAATRICHTING_ONDUIDELIJK", "WAPENINGSLENGTE_TE_KORT",
    "MAAT_ALLEEN_PDF_ANNOTATIE", "PLAATSMAAT_GAIN_MV50_ONBEVESTIGD", "TOTAALMAAT_ONBEVESTIGD",
})
SOURCE_STREAM = re.compile(rb"\s*q\s+/fzFrm0\s+Do\s+Q\s*")
RED = (.80, .06, .12)
AMBER = (.77, .39, .02)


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


def _records(drawing):
    return [item for item in drawing.get("bevindingen") or []
            if item.get("code") in MISSING | REVIEW
            and item.get("ernst") in ("FOUT", "CONTROLEREN")]


def _clean_sheet(page, records, name, counts, archived):
    """Reuse the full drawing form produced by the engine's frame renderer."""
    document = page.parent
    if not any(item[1] == "fzFrm0" and item[2] == 0 for item in page.get_xobjects()):
        return False

    refs = [xref for xref in page.get_contents()
            if SOURCE_STREAM.fullmatch(document.xref_stream(xref))]
    if len(refs) != 1:
        return False

    candidates = {}
    for item in records:
        key = (item["code"], str(item.get("artikel") or ""))
        candidates.setdefault(key, set()).add(item["ernst"])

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
        missing = code in MISSING and candidates[key] == {"FOUT"}
        boxes.append((rect, missing, code, article, message))
        successful.add((key, message))

    for annot in list(page.annots() or ()):
        page.delete_annot(annot)
    document.xref_set_key(page.xref, "Contents", f"[{refs[0]} 0 R]")
    for rect, missing, code, article, message in boxes:
        outline = page.add_rect_annot(rect)
        outline.set_border(width=1.2)
        outline.set_colors(stroke=RED if missing else AMBER)
        outline.set_info(title="Maat ontbreekt" if missing else "Maat controleren",
                         subject=code, content="\n".join(filter(None, (article, message))))
        outline.update(opacity=.82)
        counts["kaders"] += 1
        counts["ontbrekend" if missing else "controleren"] += 1

    remaining = sum(((item["code"], str(item.get("artikel") or "")),
                     str(item.get("tekst") or item.get("melding") or "")) not in successful
                    for item in records)
    counts["zonder_kader"] += remaining
    width, height = page.rect.width, page.rect.height
    layout._line(page, fitz.Rect(9, 3, width - 9, 16),
                 f"Productiecontrole | {name}", 9)
    legend = "Rood: maat ontbreekt | Oranje: maat controleren"
    if archived:
        legend += " | Archiefresultaat"
    if remaining:
        legend += f" | {remaining} zonder plaatskader: zie bevindingenrapport"
    layout._line(page, fitz.Rect(9, height - 13, width - 9, height - 2), legend, 7.5)
    return True


def generate(drawings, output, archived=False):
    """Return visual sheets only, preserving unresolved findings in the existing report."""
    output = Path(output)
    counts = Counter(kaders=0, ontbrekend=0, controleren=0, zonder_kader=0)
    unavailable = []
    with fitz.open() as report:
        for drawing in sorted(drawings, key=lambda row: (str(row.get("project") or ""), row.get("bestand") or "")):
            records = _records(drawing)
            project = str(drawing.get("project") or "onbekend")
            name = "Project " + project + " | " + (drawing.get("bestand") or "Onbekende tekening")
            try:
                with fitz.open(drawing.get("uitvoer") or "") as source:
                    if not len(source) or not _clean_sheet(source[0], records, name, counts, archived):
                        raise ValueError("Volledig bronblad niet beschikbaar")
                    report.insert_pdf(source, from_page=0, to_page=0, annots=True)
            except (OSError, RuntimeError, ValueError):
                unavailable.append(name)

        info = dict(counts, ontbrekende_bijlagen=unavailable, paginas=len(report), tekeningen=len(report))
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
