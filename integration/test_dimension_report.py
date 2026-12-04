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
