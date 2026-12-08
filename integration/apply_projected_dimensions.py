"""Install shared orthographic placement checks in the private engine."""
from pathlib import Path


def patch(root):
    root=Path(root)
    extra=root/'mbs_controles_extra.py'
    source=extra.read_text(encoding="utf-8-sig")
    anchor='                if len(axes) < 2:\n                    goed = '
    marker='                    projectie = gain_projected_height('
    if marker not in source:
        assert source.count(anchor)==1
        source=source.replace(anchor,'''                if axes == {"X"} and family == "Gain":
                    from mbs_projected_dimensions import gain_projected_height
                    projectie = gain_projected_height(page, s["regel"], woorden, tekstregels(page))
                    if projectie:
                        hoogte, aantal = projectie
                        richting = as_van(page, "zij", False)
                        if richting in {"Y", "Z"}:
                            s["assen"]["Zijaanzicht|V"] = f"{richting} in Zijaanzicht ({hoogte} mm vanaf de onderrand)"
                            s["note"] += (f". Alle {aantal} Gain-profielen: {hoogte} mm vanaf de gemeenschappelijke "
                                          f"onderrand, bevestigd in voor- en zijaanzicht.")
                            axes.add(richting)
                            s["positie_strikte_assen"] = sorted(axes)
'''+anchor,1)
        compile(source,str(extra),'exec')
        extra.write_bytes(source.encode('utf8'))
    checker=root/'mbs_pdf_checker_pdfcontrol.py'
    source=checker.read_text(encoding='utf-8-sig')
    if 'Attema maatkoppeling' not in source:
        anchor="    leeshoek = dominante_teksthoek(page)"
        assert source.count(anchor)==1
        source=source.replace(anchor,"""    leeshoek = dominante_teksthoek(page)
    att_bewijs = None
    if extra is not None and page.rect.height > page.rect.width and len(cache.tekst(page).strip()) < 100:
        from mbs_projected_dimensions import att_if_aligned
        from mbs_report_layout import move_export_date
        # Probe a private copy first; keep the original OCR for unrelated layouts.
        for hoek in (270, 90):
            with fitz.open() as proef:
                proef.insert_pdf(doc, from_page=0, to_page=0)
                blad = proef[0]
                if not move_export_date(blad):
                    break
                try:
                    artikel_ocr.aanvullen(blad, hoek)
                    att_bewijs = att_if_aligned(blad, extra.tekstwoorden(blad), hoek)
                except (OSError, RuntimeError, ValueError) as fout:
                    stil.meld("Attema maatkoppeling", fout)
                if att_bewijs:
                    page._mbs_export_date = move_export_date(page)
                    leeshoek = hoek
                    break""",1)
        anchor='                leeshoek = getattr(page, "_mbs_ocr_leeshoek", page.rotation)'
        assert source.count(anchor)==1
        source=source.replace(anchor,'                if not att_bewijs:\n    '+anchor,1)
        anchor='            bevindingen, overzicht = extra.extra_controles(page, controle_pad)'
        assert source.count(anchor)==1
        source=source.replace(anchor,anchor+'''
            if att_bewijs:
                naam_attema, maat_x, maat_z = att_bewijs
                vroege_bevindingen[:] = [b for b in vroege_bevindingen if b.code != "RENVOOI_ONTBREEKT"]
                diametertekst = next((deel for deel in naam_attema.split() if deel.endswith("mm")), "")
                bevindingen[:] = [b for b in bevindingen
                                  if not (b.code == "MAAT_ONTBREEKT" and b.artikel == "dit onderdeel"
                                          and diametertekst and f"'{diametertekst}'" in b.tekst)]
''',1)
        anchor='    if status_controleren:\n        results.append(CheckResult('
        assert source.count(anchor)==1
        source=source.replace(anchor,'''    if att_bewijs:
        naam_attema, maat_x, maat_z = att_bewijs
        results = [r for r in results if not (r.pos == "-" and (
            "renvooi" in r.omschrijving.casefold() or "artikeltabel" in r.omschrijving.casefold()))]
        results.append(CheckResult(
            pos="", omschrijving=naam_attema, found_on_drawing=True,
            x_dim=True, y_dim=True, status="OK",
            note=f"X = {maat_x} mm; hoogte = {maat_z} mm vanaf de onderrand. "
                 "Bevestigd via de aansluitende maatketen en het Attema-symbool.",
            positiebewijs={"contour_mm": {"X": maat_x, "Z": maat_z}}))

'''+anchor,1)
        compile(source,str(checker),'exec')
        checker.write_bytes(source.encode('utf8'))
