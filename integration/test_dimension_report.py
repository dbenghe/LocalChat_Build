from pathlib import Path
import sys
import tempfile

import pymupdf as pdf

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import mbs_dimension_report as report
import mbs_report_layout as layout


def finding(code, severity, article, text):
    return dict(code=code, ernst=severity, artikel=article, tekst=text)


with tempfile.TemporaryDirectory() as work:
    root = Path(work)
    source = pdf.open()
    original = source.new_page(width=800, height=600)
    original.insert_text((40, 100), "TEKENING")
    original.insert_text((630, 545), "TITELBLOK")
    original.insert_text((60, 545), "ARTIKELRENVOOI")
    ordinary = original.add_line_annot((100, 160), (250, 160))
    ordinary.set_info(content="450 mm")
    ordinary.update()
    assert not list(report.pdf_measurements(original))
    source.xref_set_key(ordinary.xref, "IT", "/LineDimension")
    assert not list(report.pdf_measurements(original))
    source.xref_set_key(ordinary.xref, "Measure", "<< /Type /Measure >>")
    assert [label for label, _ in report.pdf_measurements(original)] == ["450 mm"]
    assert report._records(dict(bevindingen=[
        finding("BUIGMAAT_CONTROLEREN", "CONTROLEREN", "W1", "Buigmaat"),
        finding("MAAT_ALLEEN_PDF_ANNOTATIE", "CONTROLEREN", "450 mm", "Controleer"),
        finding("SPARING_MAAT_OP_ZUSTERBLAD", "INFO", "S1", "Bevestigd"),
    ])) == [
        finding("BUIGMAAT_CONTROLEREN", "CONTROLEREN", "W1", "Buigmaat"),
        finding("MAAT_ALLEEN_PDF_ANNOTATIE", "CONTROLEREN", "450 mm", "Controleer"),
    ]
    absent = finding("MAAT_ONTBREEKT", "FOUT", "S1", "X-maat ontbreekt")
    review = finding("MAAT_NIET_TE_KOPPELEN", "CONTROLEREN", "S2", "Y-maat controleren")
    unplaced = finding("MAATVOERING_ONLEESBAAR", "CONTROLEREN", "S3", "Maat onleesbaar")
    unrelated = finding("POSNR_NIET_IN_TABEL", "FOUT", "S4", "Positie")
    marks = [dict(code=row["code"], article=row["artikel"], message=row["tekst"],
                  bbox=[x, 240, x + 24, 270], table=False)
             for x, row in enumerate((absent, review, unrelated), 5)]
    checked = pdf.open()
    layout.append_sheet(checked, source, 0, "Oude rapportkop", marks=marks)
    first = root / "first.pdf"
    checked.save(first)
    checked.close()
    checked = pdf.open()
    layout.append_sheet(checked, source, 0, "Oude rapportkop")
    second = root / "second.pdf"
    checked.save(second)
    checked.close()
    before = first.read_bytes()

    rows = [
        dict(bestand="E_V.pdf", project="200001", uitvoer=str(second), bevindingen=[]),
        dict(bestand="F_V.pdf", project="100001", uitvoer=str(first),
             bevindingen=[absent, review, unplaced, unrelated]),
        dict(bestand="G_V.pdf", project="100001", uitvoer=str(root / "absent.pdf"),
             bevindingen=[absent]),
    ]
    output = root / "Productiecontrolerapport.pdf"
    info = report.generate(rows, output, archived=True)
    assert (info["paginas"], info["kaders"], info["ontbrekend"], info["controleren"],
            info["zonder_kader"]) == (2, 2, 1, 1, 1), info
    assert len(info["ontbrekende_bijlagen"]) == 1
    assert first.read_bytes() == before
    with pdf.open(output) as final:
        first_page = final[0]
        text = first_page.get_text()
        assert "Project 100001" in text and "Project 200001" in final[1].get_text()
        assert "ARTIKELRENVOOI" in text and "TITELBLOK" in text and "TEKENING" in text
        assert "Oude rapportkop" not in text and "Archiefresultaat" in text
        assert "zonder plaatskader" in text
        assert {a.info["subject"] for a in first_page.annots()} == {
            absent["code"], review["code"]
        }
        assert all(not a.colors["fill"] for a in first_page.annots())
        assert not list(final[1].annots() or ())
    print("PASS: productiecontrolerapport, projectgroepering, onzekere/ontbrekende maat, volledige bronbladen")


from mbs_position_checks import dedicated_axes, position_family, total_reviews


def word(rect, value, horizontal=True):
    return dict(rect=pdf.Rect(rect), tekst=value, horiz=horizontal, hoek=0 if horizontal else 90)


with pdf.open() as sample:
    page = sample.new_page(width=800, height=650)
    left, top = 100, 160
    right = left + 3000 * 72 / (25.4 * 20)
    bottom = top + 1500 * 72 / (25.4 * 20)
    page.draw_rect(pdf.Rect(left, top, right, bottom), width=.7)
    page.draw_line((left, 130), (right, 130), width=.2)
    width_word = word((290, 119, 331, 132), "3000")
    label = pdf.Rect(270, 405, 355, 415)
    view = [dict(soort="voor", rect=label)]
    scale = word((300, 416, 320, 427), "1:20")
    assert not total_reviews(page, [width_word], view)
    candidates = total_reviews(page, [width_word, scale], view)
    assert len(candidates) == 1 and "1500 mm" in candidates[0][1]
    # Matching numbers alone do not prove a total. A vector line must span
    # the whole contour, at the same coordinate as the printed value.
    vertical = word((547, 248, 561, 285), "1500", False)
    page.draw_line((560, top), (560, bottom - 30), width=.2)
    assert len(total_reviews(page, [width_word, scale, vertical], view)) == 1
    page.draw_line((560, top), (560, bottom), width=.2)
    assert not total_reviews(page, [width_word, scale, vertical], view)
    assert not total_reviews(page, [width_word, scale, vertical], view + view)

    horizontal_a = word((100, 480, 128, 490), "2247")
    horizontal_b = word((100, 500, 128, 510), "2247")
    vertical_a = word((175, 480, 185, 515), "2247", False)
    parallel = [horizontal_a, horizontal_b]
    labels = [x["rect"] for x in parallel]
    chains = lambda p, l, w, horizontaal: [horizontaal]
    view_for = lambda c: {"soort": "voor"}
    axis_for = lambda p, kind, horizontal: "X" if horizontal else "Z"
    assert dedicated_axes(page, labels, parallel, chains, view_for, axis_for) == {"X"}
    assert dedicated_axes(page, labels + [vertical_a["rect"]], parallel + [vertical_a],
                          chains, view_for, axis_for) == {"X", "Z"}
    assert position_family("Gain 42 [met vulslang]") == "Gain"
    assert position_family("Attema MV-50 inbouwdoos") == "MV50"
    assert position_family("Gainleiding") is None
print("PASS: bewezen totalen, ontbrekende buitenmaat, parallelle en onafhankelijke plaatsmaten")


from mbs_position_checks import _short_extension

# A 25-point (220 mm at 1:25) span with an external 29-point label leader.
base_line = (False, 128.8, 583.2, 608.1)
ext_line = (False, 128.8, 553.7, 583.2)
ticks = [(True, y, 118.9, 140.7) for y in (583.2, 608.1)]
assert _short_extension([base_line, ext_line, *ticks], False, 128.8, 583.2, 608.1, 568)
assert not _short_extension([base_line, ext_line, ticks[0]], False, 128.8, 583.2, 608.1, 568)
assert not _short_extension([base_line, *ticks], False, 128.8, 583.2, 608.1, 568)
print("PASS: verplaatste maattekst op korte maatlijn vereist maatstrepen en verlenglijn")
