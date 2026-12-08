import json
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
    with pdf.open() as reviewed:
        sheet = reviewed.new_page(width=800, height=600)
        sheet.insert_text((100, 120), "Original source")
        registry = root / "confirmed.json"
        registry.write_text(json.dumps({"schema": 1, "bladen": {
            report.reviewed_sheet_key(sheet): [
                dict(artikel="F1", tekst="X-maat 150 mm ontbreekt vanaf de rechterrand.",
                     bbox=[110, 150, 135, 170]),
                dict(artikel="F1", tekst="Y-maat 555 mm ontbreekt vanaf de bovenrand.",
                     bbox=[110, 150, 135, 170]),
            ],
        }}), encoding="utf-8")
        evidence = report.reviewed_dimensions(sheet, lambda *args: args, registry)
        assert len(evidence) == 2 and all(row[:2] == (report.REVIEW_CODE, "FOUT") for row in evidence)
        with pdf.open() as extracted:
            extracted.insert_pdf(reviewed)
            changed = extracted[0]
            assert report.reviewed_dimensions(changed, lambda *args: args, registry) == evidence
            changed.add_text_annot((100, 160), "X = 150")
            assert not report.reviewed_dimensions(changed, lambda *args: args, registry)
        sheet.insert_text((200, 190), "150")
        assert not report.reviewed_dimensions(sheet, lambda *args: args, registry)
    assert report.electrical_x_is_sufficient("Elektrakegel 21.8 Malzijde", ["X in vooraanzicht"])
    assert report.electrical_x_is_sufficient("Sparing elektra 90x110x40", ["X in vooraanzicht"])
    assert report.electrical_x_is_sufficient("Sparingsblok elektra onder", ["X op eigen maatketen"])
    assert not report.electrical_x_is_sufficient("Elektrakegel 21.8", ["Y in zijaanzicht"])
    assert not report.electrical_x_is_sufficient("Attema MV50 inbouwdoos", ["X in vooraanzicht"])
    assert not report.electrical_x_is_sufficient("Sparing rechthoek 90x110", ["X in vooraanzicht"])
    assert not report._records(dict(bevindingen=[
        finding("BUIGMAAT_CONTROLEREN", "CONTROLEREN", "W1", "Buigmaat"),
        finding("MAAT_ALLEEN_PDF_ANNOTATIE", "CONTROLEREN", "450 mm", "Controleer"),
        finding("MAATVOERING_EEN_AS", "FOUT", "PG1", "X bevestigd"),
        finding("PLAATSMAAT_GAIN_MV50_ONBEVESTIGD", "CONTROLEREN", "MV50", "Y onduidelijk"),
        finding("MAAT_GEDEELDE_KETEN_CONFLICT", "CONTROLEREN", "6805", "348/350 mm"),
        finding("MAAT_ONTBREEKT", "FOUT", "dit onderdeel", "Onbekend artikel"),
        finding("SPARING_MAAT_OP_ZUSTERBLAD", "INFO", "S1", "Bevestigd"),
    ]))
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
    checked[0].insert_text((650, 25), "Datum: 04-12-2026", fontsize=7)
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
            info["zonder_kader"]) == (1, 1, 1, 0, 0), info
    assert len(info["ontbrekende_bijlagen"]) == 1
    assert first.read_bytes() == before
    with pdf.open(output) as final:
        first_page = final[0]
        text = first_page.get_text()
        assert "Project 100001" in text and len(final) == 1
        assert "ARTIKELRENVOOI" in text and "TITELBLOK" in text and "TEKENING" in text
        assert "Oude rapportkop" not in text and "Archiefresultaat" in text
        assert "Datum: 04-12-2026" in text
        assert "Maat controleren" not in text
        assert not list(first_page.annots() or ())
        assert "S1: maat ontbreekt" in text
        assert first_page.get_drawings(), "the red outline must print without annotations"
        empty = root / "Geen_ontbrekende_maten.pdf"
    import mbs_rapport
    from mbs_split_report import generate as generate_detailed

    detailed = generate_detailed(mbs_rapport, {"tekeningen": [
        dict(rows[1], status="NIET_OK", bureau="MBS"),
        dict(rows[0], status="CONTROLEREN", bureau="MBS", bevindingen=[review]),
    ]}, root / "Controlerapport.pdf")
    statuses = detailed["reports_by_status"]
    for status, filename in (("NIET_OK", "F_V.pdf"), ("CONTROLEREN", "E_V.pdf")):
        result = statuses[status]
        assert result["tekeningen"] == result["bijgevoegde_tekeningen"] == 1
        with pdf.open(result["pad"]) as document:
            assert f"Controlerapport tekeningen - {status.replace('_', ' ')}" in document[0].get_text()
            drawings = [p for p in document if "TITELBLOK" in p.get_text()]
            assert len(drawings) == 1
            text = drawings[0].get_text()
            assert filename in text and "ARTIKELRENVOOI" in text
            assert ("S1: maat ontbreekt" in text) == (status == "NIET_OK")
            assert "Y-maat controleren" not in text and not list(drawings[0].annots() or ())
    assert first.read_bytes() == before
    clean = report.generate(rows[:1], empty)
    assert clean["tekeningen"] == 0 and clean["bevestigde_bevindingen"] == 0
    with pdf.open(empty) as summary:
        assert len(summary) == 1 and "Geen bevestigde ontbrekende maatvoering" in summary[0].get_text()
        assert not list(summary[0].annots() or ())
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


from mbs_axis_evidence import round_opening_xy

with pdf.open() as sample:
    page = sample.new_page(width=800, height=650)
    k = 72 / (25.4 * 20)
    x0, xc, yc = 120, 120 + 2400*k, 260
    y0 = yc + 445*k
    x_right, vertical_line, horizontal_line = 560, 590, 490
    page.draw_circle(pdf.Point(xc,yc),160*k/2,width=.7)
    page.draw_line((x0,y0),(x_right,y0),width=.7)
    page.draw_line((x0,horizontal_line),(xc,horizontal_line),width=.2)
    page.draw_line((xc,horizontal_line),(x_right,horizontal_line),width=.2)
    for x in (x0,xc):
        page.draw_line((x,horizontal_line-5),(x,horizontal_line+5),width=.2)
    page.draw_line((vertical_line,yc),(vertical_line,y0),width=.2)
    for y in (yc,y0):
        page.draw_line((vertical_line-5,y),(vertical_line+5,y),width=.2)
    main_title=pdf.Rect(325,520,395,535)
    label=pdf.Rect(564,475,630,487)
    words=[word((346,537,369,548),"1:20"),
           word((265,478,315,490),"2400"),
           word((579,281,590,298),"445",False),
           word((594,y0-10,600,y0),"0")]
    views=[dict(soort="boven",rect=main_title)]
    row=dict(aantal_n=1,omschrijving="sparing Ø160")
    spec=[("diameter",160)]
    assert round_opening_xy(page,row,[label],words,views,spec)[:2]==(2400,445)
    assert round_opening_xy(page,row,[label],words[:-1],views,spec) is None
    assert round_opening_xy(page,row,[label],words,views,[("diameter",125)]) is None
    assert round_opening_xy(page,dict(row,aantal_n=2),[label],words,views,spec) is None
    wrong=[*words[:2], word((579,281,590,298),"455",False), words[-1]]
    assert round_opening_xy(page,row,[label],wrong,views,spec) is None
print("PASS: zelfstandige rondopeningassen, nulpuntsbewijs, verkeerde maat en dubbel aantal")


from types import SimpleNamespace
from mbs_axis_evidence import article_regions

with pdf.open() as sample, pdf.open() as output:
    page = sample.new_page(width=800,height=600)
    page.insert_text((42,420),"Instortvoorzieningen")
    page.insert_text((44,438),"Pos.")
    page.insert_text((86,438),"Omschrijving")
    page.insert_text((240,438),"Aantal")
    page.insert_text((44,455),"S031")
    page.insert_text((86,455),"Stekanker")
    page.insert_text((240,455),"1")
    page.insert_text((500,455),"UITGEWERKT DOOR")
    row=dict(pos="S031",omschrijving="Stekanker",rect=pdf.Rect(43,441,255,460))
    area=pdf.Rect(40,430,260,462)
    review=SimpleNamespace(code="MAATKETEN_ONTBREEKT",ernst="FOUT",artikel="S031",
                            tekst="Plaatsmaat controleren",rect=pdf.Rect(300,110,330,120))
    review.positie_kaders=article_regions(review.code,review.artikel,[row],area,lambda item:item["pos"],page)
    assert review.positie_kaders and review.positie_kaders[0][1]=="text-row"
    assert review.positie_kaders[0][0].x1<200
    layout.collect_finding(page,review)
    mapped=layout.append_sheet(output,sample,0,marks=page._mbs_report_marks)
    placed=list(mapped.annots())
    assert len(placed)==2
    assert any(a.info["title"].endswith(" [renvooitekst]") for a in placed)
    assert all(not a.colors["fill"] for a in placed)
    counts={"kaders":0,"ontbrekend":0,"controleren":0,"zonder_kader":0}
    assert report._clean_sheet(mapped,[dict(code=review.code,ernst=review.ernst,
                                             artikel=review.artikel,tekst=review.tekst)],
                              "Proef",counts,False) is not False
    assert counts["kaders"]==2
    assert not list(mapped.annots() or ())
print("PASS: apart artikelkader in de juiste regel blijft zichtbaar in productiecontrole")


from mbs_untagged_dimensions import window_dimension_pair, window_mark_with_size

with pdf.open() as sample:
    page = sample.new_page(width=700,height=650)
    k=.0567
    width,height=2010,2483
    x0,z0=120,220
    x1,z1=x0+width*k,z0+height*k
    chain_z,chain_x=400,380
    page.draw_line((x0,chain_z),(x1,chain_z),width=.2)
    page.draw_line((chain_x,z0),(chain_x,z1),width=.2)
    for x in (x0,x1):
        page.draw_line((x,chain_z-5),(x,chain_z+5),width=.2)
    for z in (z0,z1):
        page.draw_line((chain_x-5,z),(chain_x+5,z),width=.2)
    hword=word((156,388,182,400),"2010")
    top=word((382,z0-9,407,z0),"2858")
    bottom=word((382,z1-9,407,z1),"375")
    box=(x0,z0,x1,z1)
    pair=window_dimension_pair(page,[hword,top,bottom],None,box,width,height)
    assert pair and pair[1][3]=="ordinaten 2858 - 375 = 2483"
    from mbs_untagged_dimensions import dimensioned_window_contour
    smaller = (x0,z0,x1,z1-14,height,width)
    specified = (x0,z0,x1,z1,width,height)
    chosen = dimensioned_window_contour(page,[hword,top,bottom],None,[smaller,specified],None)
    assert chosen and chosen[0]==specified
    assert dimensioned_window_contour(page,[hword,top],None,[smaller,specified],None) is None

    assert window_dimension_pair(page,[hword,top,bottom],None,box,width,2473) is None
    other=word((414,z1-9,438,z1),"375")
    assert window_dimension_pair(page,[hword,top,other],None,box,width,height) is None
    ambiguous=word((382,z1-9,407,z1),"385")
    assert window_dimension_pair(page,[hword,top,bottom,ambiguous],None,box,width,height) is None
    mark=word((159,251,170,260),"U")
    sizes=word((149,263,180,271),"690*1967")
    specs=(("box",(690.,1967.)),)
    parse=lambda text: specs if text=="690*1967" else ()
    assert window_mark_with_size("U",specs,[mark,sizes],None,parse)==[mark["rect"]]
    assert window_mark_with_size("U",specs,[mark,word((500,263,530,271),"690*1967")],None,parse)==[]
print("PASS: gekoppelde contourmaten, ordinateverschil, afwijzing van nabije en conflicterende waarden")


from mbs_repeated_openings import _connected_paths, _short_segment_value

# A centred value may straddle both ticks on a genuinely short dimension.
width = 125 * 72 / (30 * 25.4)
short = word((98, 91, 102 + width, 100), "125")
assert _short_segment_value([short], True, 100, 100, 100 + width, 30) == 125
assert _short_segment_value([short], True, 105, 100, 100 + width, 30) is None
wrong = word((98, 91, 102 + width, 100), "140")
assert _short_segment_value([wrong], True, 100, 100, 100 + width, 30) is None
assert _connected_paths([(20, 40), (40.2, 60)], 20, 60)
assert not _connected_paths([(20, 40), (44, 60)], 20, 60)
print("PASS: korte maattekst, schaal en fysieke aansluiting van maatketens")

from mbs_untagged_dimensions import shared_window_chain

with pdf.open() as sample:
    page = sample.new_page(width=700,height=650)
    page.draw_line((60,300),(300,300),width=.2)
    group_label = word((304,289,349,299),"Rsp + U")
    labels = [word((127,139,145,151),"Rsp"), word((112,154,160,163),"690*1967"),
              word((256,139,266,151),"U"), word((237,154,285,163),"690*1967")]
    dimensions = (("box",(690.,1967.)),)
    parse = lambda value: dimensions if value=="690*1967" else ()
    group = shared_window_chain(page,"Rsp",2,dimensions,[group_label,*labels],None,parse,set())
    assert group and group[2]==["rsp","u"] and group[1]=={True:{300}}
    assert not shared_window_chain(page,"Rsp",3,dimensions,[group_label,*labels],None,parse,set())
    assert not shared_window_chain(page,"Rsp",2,dimensions,[group_label,*labels],None,parse,{"u"})
    assert not shared_window_chain(page,"Rsp",2,dimensions,[group_label,*labels[:-2]],None,parse,set())
    detached = word((370,289,415,299),"Rsp + U")
    assert not shared_window_chain(page,"Rsp",2,dimensions,[detached,*labels],None,parse,set())
print("PASS: gedeelde kozijnketen met afzonderlijke merken; aantal, eigendom en aansluiting gecontroleerd")

from mbs_untagged_dimensions import shared_axis_openings

with pdf.open() as sample:
    page = sample.new_page(width=700,height=650)
    page.draw_line((60,300),(370,300),width=.2)
    page.draw_line((470,119),(470,250),width=.2)
    primary = word((374,289,450,299),"Tsp + V2 + Ssp")
    secondary = dict(word((459,91,469,115),"Ssp"),horiz=False)
    tsp, ssp = {}, {}
    labels = [word((127,139,145,151),"Tsp"), word((217,139,233,151),"V2"),
              word((317,139,339,151),"Ssp")]
    dims = {"tsp": (("box",(1020.,1530.)),), "ssp": (("box",(690.,1530.)),)}
    rows = {"tsp": [(tsp,2,dims["tsp"])], "ssp": [(ssp,1,dims["ssp"])]}
    def prove(row, caption, axes):
        assert axes == {True:{300}, False:{470}}
        if row is ssp and caption.x0 < 300 or row is tsp and caption.x0 > 300:
            return None
        return caption, ["maten"]
    captions = [primary,secondary,*labels]
    found = shared_axis_openings(page,rows,captions,None,lambda _: (),prove)
    assert [mark for mark,_ in found[id(tsp)][1]] == ["tsp","v2"]
    assert [mark for mark,_ in found[id(ssp)][1]] == ["ssp"]
    assert not shared_axis_openings(page,rows,[primary,*labels],None,lambda _: (),prove)
    assert not shared_axis_openings(page,rows,captions,None,lambda _: (),
                                  lambda row,label,axes: prove(row,label,axes) if label.x0 != 217 else None)

    # Repeated labels and a perpendicular caption that lists only part of the group.
    repeated = dict(primary,tekst="2 x Tsp + V2 + Ssp")
    partial = dict(secondary,tekst="Ssp + V2")
    repeated_caption = word((174,139,190,151),"Tsp")
    repeated_rows = {"tsp": [(tsp,3,dims["tsp"])], "ssp": [(ssp,1,dims["ssp"])]}
    found = shared_axis_openings(page,repeated_rows,[repeated,partial,*labels,repeated_caption],None,
                                 lambda _: (),prove)
    assert [mark for mark,_ in found[id(tsp)][1]] == ["tsp","tsp","v2"]
    assert not shared_axis_openings(page,repeated_rows,[repeated,partial,*labels],None,lambda _: (),prove)

print("PASS: gedeelde dwarsmaat met een merk, afzonderlijke aantallen en ontbrekend contourbewijs")

from mbs_untagged_dimensions import electrical_positions

with pdf.open() as sample:
    page = sample.new_page(width=700,height=650)
    for a,b in ((36,100),(100,140),(140,200),(200,300)):
        page.draw_line((a,200),(b,200),width=.2)
    positions = ((100,"0"),(140,"200"),(200,"500"),(300,"1000"))
    values=[]
    for x,value in positions:
        page.draw_line((x,195),(x,205),width=.2)
        values.append(dict(word((x-8,181,x-.7,198),value),horiz=False))
    label=word((36,189,76,199),"Elektrakegel 21.8")["rect"]
    assert electrical_positions(page,values,[label],None,2)==((200,500),1000)
    assert electrical_positions(page,values,[label],None,1) is None
    assert electrical_positions(page,[values[0],*values[2:]],[label],None,2) is None
print("PASS: alle eigen ordinaten, ontbrekende waarden en selectie van de gedimensioneerde opening")

from mbs_untagged_dimensions import _wire_ends

with pdf.open() as sample:
    page = sample.new_page()
    page.draw_line((50, 100), (50, 130), color=(1, 0, 0))
    page.draw_line((50, 130), (43, 175), color=(1, 0, 0))
    page.draw_line((70, 100), (70, 125), color=(1, 0, 0))
    page.draw_line((70, 135), (70, 160), color=(1, 0, 0))
    paths = page.get_drawings()
    assert ((50, 100), (43, 175)) in set(_wire_ends(paths))
    assert ((70, 100), (70, 160)) not in set(_wire_ends(paths))
    assert ((50, 100), (43, 175)) not in set(_wire_ends(paths[:1]))
print("PASS: volg verbonden leiding; overbrug geen ontbrekend lijnstuk")

from mbs_untagged_dimensions import _dimension_run, _intersection_ink

assert _dimension_run({(10,20),(20,21),(21,30)},30,-1)==[30,21,20,10]
assert _dimension_run({(10,20),(21,30)},30,-1)==[30,21]
assert _dimension_run({(10,20),(14,20),(20,30)},30,-1)==[30,20]
ink=[("l",pdf.Point(45,50),pdf.Point(55,50)),("l",pdf.Point(50,45),pdf.Point(50,55))]
assert _intersection_ink(ink,50,50)
assert not _intersection_ink(ink[:1],50,50)
assert not _intersection_ink(ink,56,50)
print("PASS: ondubbelzinnige omgezette keten en echt snijpunt op het symbool")

from mbs_position_checks import _edge_coverage, _gain_center

assert _edge_coverage([(True,10,0,45),(True,10,50,100)],10,0,100)==.95
assert _edge_coverage([(True,10,0,45),(True,10,10,50)],10,0,100)==.5
gain_ink=[("l",pdf.Point(45,50),pdf.Point(55,50)),("l",pdf.Point(50,45),pdf.Point(50,55))]
assert _gain_center(gain_ink,50,50) and not _gain_center(gain_ink,51,50)
print("PASS: verspringende elementrand en gemeten kruising vallen op het symbool")

from mbs_position_checks import _gain_view_edge

assert _gain_view_edge([(True,12.4,0,100)],[(True,10,0,100)],10,0,100)
assert not _gain_view_edge([(True,12.4,0,100)],[],10,0,100)
assert not _gain_view_edge([],[(True,10,0,100)],10,0,100)
print("PASS: dunne buitenrand vereist eigen maatspoor en ondersteuning door de contour")


from mbs_position_checks import dimension_reference_caption

caption=pdf.Rect(100,100,170,112)
caption_words=[{"rect":caption,"horiz":True,"tekst":"Detail 3"}]
assert dimension_reference_caption(None,caption,caption_words,lambda *_:[1,2])
assert not dimension_reference_caption(None,caption,caption_words,lambda *_:None)
assert not dimension_reference_caption(None,caption,caption_words+[
    {"rect":pdf.Rect(116,117,146,127),"horiz":True,"tekst":"1:30"},
],lambda *_:[1,2])
print("PASS: maatbijschrift wordt geen apart detailaanzicht")


from tempfile import NamedTemporaryFile
from unittest.mock import patch

with tempfile.TemporaryDirectory() as work:
    target = Path(work) / "checked" / "productierapporten" / "nieuw" / "Productiecontrolerapport.pdf"
    attempts = 0

    def temporary_after_cleanup(*args, **kwargs):
        global attempts
        attempts += 1
        if attempts == 1:
            target.parent.rmdir()  # A cleanup races the first write.
        return NamedTemporaryFile(*args, **kwargs)

    with patch.object(report, "NamedTemporaryFile", temporary_after_cleanup):
        info = report.generate([{"bestand": "V.pdf"}], target)
    assert attempts == 2 and info["pad"] == str(target)
    assert list(target.parent.iterdir()) == [target]
    with pdf.open(target) as saved:
        assert len(saved) == 1 and "Gecontroleerde tekeningen: 1" in saved[0].get_text()
print("PASS: uitvoermap kan ontbreken of tussen aanmaken en opslaan verdwijnen")
