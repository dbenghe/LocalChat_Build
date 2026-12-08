"""Install the production-check report controls in the owned PDFCONTROL web app."""
from pathlib import Path


def apply(root):
    root = Path(root)
    web = root / "mbs_webapp.py"
    if not web.is_file():
        return
    edits = {}

    def change(path, old, new):
        text = edits.get(path)
        if text is None:
            text = path.read_text(encoding="utf-8-sig")
        if text.count(old) != 1:
            raise ValueError(f"{path}: ontbrekend of dubbel aanknopingspunt voor productiecontrole")
        edits[path] = text.replace(old, new)

    extra = root / "mbs_controles_extra.py"
    if (extra.is_file() and (root / "mbs_position_checks.py").is_file()
            and "from mbs_position_checks import dedicated_axes" not in extra.read_text(encoding="utf-8-sig")):
        change(extra, '            r = dict(s["regel"])', """            from mbs_position_checks import dedicated_axes, position_family, POSITION_REVIEW
            family = position_family(s["regel"]["omschrijving"])
            if family and s.get("verdict") == "OK" and s["primaire_ketens"]:
                labels = [fitz.Rect(rect) for rect in sorted(s["primaire_ketens"])]
                axes = dedicated_axes(page, labels, woorden, maatketen_alle,
                                      lambda chain: aanzicht_van(aanzichten, keten_rect(chain)), as_van)
                if len(axes) < 2:
                    goed = ", ".join(sorted(axes)) or "geen zekere as"
                    note = (f"Plaatsmaat {family}: alleen {goed} is met een eigen maatketen bevestigd. "
                            "Controleer de positie in de andere as bij het gemarkeerde artikel.")
                    s["verdict"], s["note"], s["maat_onduidelijk"] = "CONTROLEREN", note, True
                    bevindingen.append(Bevinding(POSITION_REVIEW, "CONTROLEREN", s["kort"],
                                                 note, rect=labels[0], bron="A"))
            r = dict(s["regel"])""")
        change(extra, "    bevindingen += controle_gaine_lengte(page, woorden)",
               """    from mbs_position_checks import total_reviews, TOTAL_REVIEW
    for name, note, rect in total_reviews(page, woorden, vind_aanzichten(page)):
        bevindingen.append(Bevinding(TOTAL_REVIEW, "CONTROLEREN", name, note, rect=rect, bron="A"))
    bevindingen += controle_gaine_lengte(page, woorden)""")
        compile(edits[extra], str(extra), "exec")

    if (extra.is_file() and (root / "mbs_axis_evidence.py").is_file()
            and "from mbs_axis_evidence import round_opening_" not in edits.get(extra, extra.read_text(encoding="utf-8-sig"))):
        change(extra, '        status.append({',
               """        if directe is None and h_ketens and aantal_richtingen(assen) < 2:
            from mbs_axis_evidence import round_opening_xy
            bewijs = round_opening_xy(page, regel, primaire_labels, woorden, aanzichten,
                                      _artikel_maten(regel["omschrijving"]))
            if bewijs is not None:
                x, y, _ = bewijs
                assen = {f"Bovenaanzicht|{richting}": f"{asnaam} in Bovenaanzicht ({waarde} mm; maatstrepen op hetzelfde ronde symbool)"
                         for richting, asnaam, waarde in (("H", "X", x), ("V", "Y", y))}
                regel["positie_contour_bewijs"] = {"X": x, "Y": y}
        status.append({""")
        change(extra, '                    if voldoet or klasse == "buis":',
               """                    if klasse == "doos" and voldoet and not kring:
                        s["verdict"], s["tweede_onduidelijk"] = "CONTROLEREN", True
                        s["note"] = ("De plaatsmaat van een nabijgelegen sparing of kegel is gevonden, "
                                     "maar de fysieke koppeling met deze doos is niet bevestigd.")
                        bevindingen.append(Bevinding("PLAATSMAAT_KOPPELING_ONBEVESTIGD", "CONTROLEREN",
                                                     s["kort"], s["note"],
                                                     rect=(s["labels"][0] if s["labels"] else s["regel"].get("rect")), bron="A"))
                        continue
                    if voldoet or klasse == "buis":""")
        change(extra, '                    s["verdict"], s["note"], s["maat_onduidelijk"] = "CONTROLEREN", note, True',
               """                    s["verdict"], s["note"], s["maat_onduidelijk"] = "CONTROLEREN", note, True
                    s["positie_strikte_assen"] = sorted(axes)""")
        change(extra, '            r["assen_fysiek"] = sorted(letters)',
               """            r["assen_fysiek"] = sorted(letters)
            expliciet = {value.split()[0] for key, value in s["assen"].items()
                         if "|" in key and key.split("|")[-1] != "algemeen"
                         and "(algemene maatketen)" not in value and value.split()
                         and value.split()[0] in AS_UITLEG}
            r["positie_eigen_assen"] = s.get("positie_strikte_assen", sorted(expliciet))
            r["positie_bronnen"] = dict(s["assen"])""")
        compile(edits[extra], str(extra), "exec")

    layout = root / "mbs_report_layout.py"
    if (extra.is_file() and layout.is_file() and (root / "mbs_axis_evidence.py").is_file()
            and "finding.positie_kaders" not in edits.get(extra, extra.read_text(encoding="utf-8-sig"))):
        change(extra, "            from mbs_axis_evidence import round_opening_xy",
               "            from mbs_axis_evidence import round_opening_position")
        change(extra, '            bewijs = round_opening_xy(page, regel, primaire_labels, woorden, aanzichten,',
               '            bewijs = round_opening_position(page, regel, primaire_labels, woorden, aanzichten,')
        change(extra, "            if bewijs is not None:\n                x, y, _ = bewijs",
               """            if bewijs is not None:
                x, y, symbool = bewijs
                regel["positie_symbool_rect"] = list(symbool)
            if bewijs is not None and y is not None:""")
        change(extra, "    return bevindingen, (overzicht or regels)",
               """    from mbs_axis_evidence import article_regions
    for finding in bevindingen:
        if finding.ernst in {"FOUT", "CONTROLEREN"}:
            finding.positie_kaders = article_regions(finding.code, finding.artikel,
                                                    overzicht or regels, tabelgebied, _toon, page)
    return bevindingen, (overzicht or regels)""")
        compile(edits[extra], str(extra), "exec")
    if (layout.is_file() and (root / "mbs_axis_evidence.py").is_file()
            and "getattr(finding, 'positie_kaders'" not in layout.read_text(encoding="utf-8-sig")):
        change(layout, "    for region,ink,table in regions:",
               """    extra_regions = getattr(finding, 'positie_kaders', ())
    for region,table in extra_regions:
        regions.append((region,color,table))
    for region,ink,table in regions:""")
        change(layout, "        if item not in marks:marks.append(item)",
               """        role = next((role for box,role in extra_regions if role and box == region), False)
        if role:
            item["position_row"] = "tekst" if role == "text-row" else "rij"
            item["table"] = role != "text-row"
        if not any(all(old.get(key) == item[key] for key in ("code","article","bbox")) for old in marks):
            marks.append(item)
        elif item.get("position_row"):
            for old in marks:
                if all(old.get(key) == item[key] for key in ("code","article","bbox")):
                    old["position_row"] = item["position_row"]
                    old["table"] = item["table"]""")
        change(layout, "annotation.set_info(title='Bevinding '+str(i),",
               "annotation.set_info(title='Bevinding '+str(i)+(' [renvooitekst]' if mark.get('position_row') == 'tekst' else ' [renvooi]' if mark.get('position_row') else ''),")
        compile(edits[layout], str(layout), "exec")

    if (extra.is_file() and (root / "mbs_untagged_dimensions.py").is_file()
            and "from mbs_untagged_dimensions import window_dimension_pair" not in edits.get(extra, extra.read_text(encoding="utf-8-sig"))):
        change(extra, '        primaire_labels = zoek_labels(page, regel, tabelgebied)\n        labels = zoek_labels(page, regel, tabelgebied, regels=regels, toewijzing=toewijzing)',
               """        primaire_labels = zoek_labels(page, regel, tabelgebied)
        labels = zoek_labels(page, regel, tabelgebied, regels=regels, toewijzing=toewijzing)
        if not labels:
            merk = _kozijnmerk(regel["omschrijving"])
            if merk and sum((_kozijnmerk(eigen["omschrijving"]) or "").casefold() == merk.casefold()
                            for eigen in regels) == 1:
                from mbs_untagged_dimensions import window_mark_with_size
                labels = window_mark_with_size(merk, _artikel_maten(regel["omschrijving"]),
                                               tekstregels(page), tabelgebied, _artikel_maten)""")
        change(extra, "    found = []\n    contour_found = False", """    found = []
    unlabelled = set()
    contour_found = False""")
        change(extra, "        x0,y0,x1,y1,width,height = inner\n        for horizontal, value",
               """        x0,y0,x1,y1,width,height = inner
        if re.search(r"kozijnsparing|kozijnmerk", regel["omschrijving"], re.I):
            from mbs_untagged_dimensions import window_dimension_pair
            pair = window_dimension_pair(page, woorden, tabelgebied, (x0,y0,x1,y1), width,height)
            if pair is not None:
                unlabelled.add((x0,y0,x1,y1))
                bewijs_cache = getattr(page, "_mbs_directe_maat_bronnen", {})
                for direction,value,bbox,caption in pair:
                    bewijs_cache[(direction,value,tuple(bbox))] = caption
                    found.append((direction,value,bbox))
                page._mbs_directe_maat_bronnen = bewijs_cache
                page._mbs_sparing_3d_view = getattr(page, "_mbs_sparing_3d_view", {})
                page._mbs_sparing_3d_view[id(regel)] = {"soort":"voor","naam":"gevelcontour"}
                continue
        for horizontal, value""")
        change(extra, "    return found if contour_found else None",
               """    if unlabelled:
        regel["kozijn_maatcontouren"] = len(unlabelled)
    return found if contour_found else None""")
        change(extra, '            r = dict(s["regel"])',
               """            aantal = s["regel"].get("aantal_n") or 0
            gekoppeld = s["regel"].get("kozijn_maatcontouren")
            if s.get("verdict") == "OK" and gekoppeld and aantal > gekoppeld:
                s["verdict"] = "CONTROLEREN"
                note = (f"Beide richtingen zijn gekoppeld voor {gekoppeld} contour(en); "
                        f"het renvooi noemt er {aantal}. Controleer de overige exemplaren.")
                s["note"] += ". " + note
                bevindingen.append(Bevinding("PLAATSMAAT_HERHALING_ONBEVESTIGD", "CONTROLEREN",
                                             s["kort"], note, rect=s["labels"][0], bron="A"))
            r = dict(s["regel"])""")
        change(extra, """        # KERNCONTROLE: het artikel moet in TWEE richtingen vastliggen.""",
               """        if (aantal_richtingen(s["assen"]) < 2 and
                re.search(r"\\belektrakegel\\b", s["regel"]["omschrijving"], re.I)):
            from mbs_untagged_dimensions import electrical_ordinate
            bewijs = electrical_ordinate(page, woorden, s["labels"], tabelgebied)
            if bewijs is not None:
                positie, eind, _, _, _ = bewijs
                s["assen"] = {"keten|H": f"X in eigen maatketen (ordinaat {positie} mm vanaf 0; eindordinaat {eind} mm)"}
                s["verdict"], s["tweede_onduidelijk"] = "CONTROLEREN", True
                s["note"] = (f"X = {positie} mm op de eigen maatketen. "
                             "Controleer de tweede fysieke positie-as bij hetzelfde symbool.")
                bevindingen.append(Bevinding("MAAT_NIET_TE_KOPPELEN", "CONTROLEREN",
                                             s["kort"], s["note"], rect=s["labels"][0], bron="A"))
                continue

        # KERNCONTROLE: het artikel moet in TWEE richtingen vastliggen.""")
        compile(edits[extra], str(extra), "exec")

    if (extra.is_file() and (root / "mbs_repeated_openings.py").is_file()
            and "mirrored_slot_positions(page, regel, primaire_labels"
            not in edits.get(extra, extra.read_text(encoding="utf-8-sig"))):
        change(extra, '        status.append({',
               """        if directe is None and h_ketens and aantal_richtingen(assen) < 2:
            from mbs_repeated_openings import (mirrored_slot_positions, rectangular_edge_opening,
                                               repeated_round_positions)
            posities = repeated_round_positions(page, regel, primaire_labels, woorden, aanzichten,
                                                 _artikel_maten(regel["omschrijving"]))
            if posities is not None:
                assen = {}
                for richting, asnaam, index in (("H", "X", 0), ("V", "Y", 1)):
                    waarden = ", ".join(str(item[index]) for item in posities)
                    assen[f"Bovenaanzicht|{richting}"] = (
                        f"{asnaam} in Bovenaanzicht ({waarden} mm; maatstrepen op dezelfde ronde symbolen)")
                if len(posities) == 1:
                    x, y, symbool = posities[0]
                    regel["positie_symbool_rect"] = list(symbool)
                    regel["positie_contour_bewijs"] = {"X": x, "Y": y}
            else:
                rechthoek = rectangular_edge_opening(page, regel, primaire_labels, woorden, aanzichten,
                                                     _artikel_maten(regel["omschrijving"]))
                if rechthoek is not None:
                    positie, breedte, hoogte, symbool = rechthoek
                    assen = {
                        "Bovenaanzicht|H": f"X in Bovenaanzicht ({positie} mm vanaf de rand; breedte {breedte} mm)",
                        "Bovenaanzicht|V": f"Y in Bovenaanzicht ({hoogte} mm vanaf de rand; maatstrepen op dezelfde contour)",
                    }
                    regel["positie_symbool_rect"] = list(symbool)
                    regel["positie_contour_bewijs"] = {"X": positie, "Y": hoogte}
        if directe is None and h_ketens and aantal_richtingen(assen) < 2:
            sleuven = mirrored_slot_positions(page, regel, primaire_labels, woorden, aanzichten)
            if sleuven is not None:
                breedten, links, rechts = sleuven
                keten = " + ".join(str(item) for item in breedten)
                lpos = ", ".join(str(item) for item in links)
                rpos = ", ".join(str(item) for item in rechts)
                assen = {
                    "Bovenaanzicht|H": f"X in Bovenaanzicht ({keten} mm; maatstrepen op beide sleufgroepen)",
                    "Bovenaanzicht|V": (f"Y in Bovenaanzicht (links {lpos} mm; rechts {rpos} mm "
                                         "vanaf de bovenrand; beide zijketens sluiten aan)"),
                }
        status.append({""")
        compile(edits[extra], str(extra), "exec")

    if (extra.is_file() and (root / "mbs_untagged_dimensions.py").is_file()
            and "from mbs_untagged_dimensions import shared_window_chain"
            not in edits.get(extra, extra.read_text(encoding="utf-8-sig"))):
        change(extra, "def _directe_sparingmaten(page, regel, labels, woorden, tabelgebied):",
                     "def _directe_sparingmaten(page, regel, labels, woorden, tabelgebied, group_axes=None):")
        change(extra, "(x0,y0,x1,y1), width,height)",
                     "(x0,y0,x1,y1), width,height, group_axes)")
        change(extra, "        for horizontal, value, start, end, low, high in",
                     "        if group_axes is not None:\n            continue\n"
                     "        for horizontal, value, start, end, low, high in")
        change(extra, '        regel["kozijn_maatcontouren"] = len(unlabelled)',
                      '        regel["kozijn_maatcontouren"] = len(unlabelled)\n'
                      '        if group_axes is not None:\n'
                      '            regel["kozijn_groepscontour"] = fitz.Rect(next(iter(unlabelled)))')
        change(extra, '        directe = _directe_sparingmaten(page, regel, labels, woorden, tabelgebied)',
               """        directe = None
        if (regel.get("aantal_n") or 0) > 1 and (merk := _kozijnmerk(regel["omschrijving"])):
            from mbs_untagged_dimensions import shared_window_chain
            andere_merken = {naam.casefold() for item in regels if item is not regel
                             if (naam := _kozijnmerk(item["omschrijving"]))}
            groep = shared_window_chain(page, merk, regel.get("aantal_n"),
                                        _artikel_maten(regel["omschrijving"]), tekstregels(page),
                                        tabelgebied, _artikel_maten, andere_merken)
            if groep is not None:
                groepslabels, groepsassen, namen = groep
                contouren, maten, groepen = [], [], []
                for naam, label in zip(namen, groepslabels):
                    proef = dict(regel)
                    kandidaat = _directe_sparingmaten(page, proef, [label], woorden, tabelgebied, groepsassen)
                    contour = proef.get("kozijn_groepscontour")
                    if not kandidaat or contour is None or any(contour.intersects(vak) for vak in contouren):
                        break
                    contouren.append(contour)
                    maten.extend(kandidaat)
                    bronnen = page._mbs_directe_maat_bronnen
                    richtingen = "; ".join(
                        f"{'X' if horizontaal else 'Z'} {bronnen[(horizontaal, waarde, tuple(vak))]}"
                        for horizontaal, waarde, vak in kandidaat)
                    groepen.append(f"{naam.upper()} ({richtingen})")
                if len(contouren) == len(namen):
                    regel["kozijn_maatcontouren"] = len(contouren)
                    regel["kozijn_groepsmerken"] = groepen
                    page._mbs_sparing_3d_view[id(regel)] = {"soort":"voor","naam":"gevelcontour"}
                    directe = maten
        if directe is None:
            directe = _directe_sparingmaten(page, regel, labels, woorden, tabelgebied)""")
        change(extra, '            aantal = s["regel"].get("aantal_n") or 0',
               """            if merken := s["regel"].get("kozijn_groepsmerken"):
                s["note"] += (". Gedeelde maatketen: " + " + ".join(merken)
                              + f"; {len(merken)} afzonderlijke contouren in beide richtingen bevestigd.")
            aantal = s["regel"].get("aantal_n") or 0""")
        compile(edits[extra], str(extra), "exec")

    if (extra.is_file() and (root / "mbs_untagged_dimensions.py").is_file()
            and "from mbs_untagged_dimensions import shared_axis_openings"
            not in edits.get(extra, extra.read_text(encoding="utf-8-sig"))):
        change(extra, '        if re.search(r"kozijnsparing|kozijnmerk", regel["omschrijving"], re.I):',
                     '        if group_axes is not None or re.search(r"kozijnsparing|kozijnmerk", regel["omschrijving"], re.I):')
        change(extra, "    toewijzing = _caption_varianten(page, tabelgebied, regels)",
               """    from mbs_untagged_dimensions import shared_axis_openings

    def gedeeld_contour(regel, label, assen):
        proef = dict(regel)
        maten = _directe_sparingmaten(page, proef, [label], woorden, tabelgebied, assen)
        contour = proef.get("kozijn_groepscontour")
        return (contour, maten) if contour is not None and maten else None

    gegroepeerde_regels = defaultdict(list)
    for rij in regels:
        merk = (_kozijnmerk(rij["omschrijving"]) or rij["pos"]).casefold()
        specificatie = _artikel_maten(rij["omschrijving"])
        aantal = rij.get("aantal_n")
        rechthoek = (len(specificatie) == 1 and specificatie[0][0] == "box"
                     and len(specificatie[0][1]) == 2)
        if rechthoek and isinstance(aantal, int) and aantal > 0:
            gegroepeerde_regels[merk].append((rij, aantal, specificatie))
        else:
            gegroepeerde_regels[merk].append((rij, 0, ()))
    gedeeld = shared_axis_openings(page, gegroepeerde_regels, tekstregels(page), tabelgebied,
                                    _artikel_maten, gedeeld_contour)
    toewijzing = _caption_varianten(page, tabelgebied, regels)""")
        change(extra, '        if directe is None:\n            directe = _directe_sparingmaten(page, regel, labels, woorden, tabelgebied)',
               """        if direct_groep := gedeeld.get(id(regel)):
            referentie, leden = direct_groep
            directe = [maat for _, maten in leden for maat in maten]
            regel["kozijn_maatcontouren"] = len(leden)
            bronnen = page._mbs_directe_maat_bronnen
            regel["kozijn_groepsmerken"] = [
                f"{naam.upper()} (" + ", ".join(
                    f"{'X' if horizontaal else 'Z'} {bronnen[(horizontaal, waarde, tuple(vak))]}"
                    for horizontaal, waarde, vak in maten) + ")"
                for naam, maten in leden
            ]
            regel["kozijn_groepsreferentie"] = referentie.upper()
            page._mbs_sparing_3d_view[id(regel)] = {"soort":"voor","naam":"gevelcontour"}
        if directe is None:
            directe = _directe_sparingmaten(page, regel, labels, woorden, tabelgebied)""")
        change(extra, '            aantal = s["regel"].get("aantal_n") or 0',
               """            if referentie := s["regel"].get("kozijn_groepsreferentie"):
                s["note"] += f" De gedeelde dwarsmaat staat bij {referentie}."
            aantal = s["regel"].get("aantal_n") or 0""")
        compile(edits[extra], str(extra), "exec")

    if (extra.is_file() and (root / "mbs_untagged_dimensions.py").is_file()
            and "from mbs_untagged_dimensions import dimensioned_window_contour"
            not in edits.get(extra, extra.read_text(encoding="utf-8-sig"))):
        change(extra, "        if not boxes or (len(boxes)>1",
               """        if len(boxes)>1 and (group_axes is not None or
                re.search(r"kozijnsparing|kozijnmerk", regel["omschrijving"], re.I)):
            from mbs_untagged_dimensions import dimensioned_window_contour
            bewezen = dimensioned_window_contour(page, woorden, tabelgebied, boxes, group_axes)
            if bewezen is not None:
                contour, pair = bewezen
                contour_found = True
                unlabelled.add(contour[:4])
                bronnen = getattr(page, "_mbs_directe_maat_bronnen", {})
                for direction,value,bbox,caption in pair:
                    bronnen[(direction,value,tuple(bbox))] = caption
                    found.append((direction,value,bbox))
                page._mbs_directe_maat_bronnen = bronnen
                page._mbs_sparing_3d_view = getattr(page, "_mbs_sparing_3d_view", {})
                page._mbs_sparing_3d_view[id(regel)] = {"soort":"voor","naam":"gevelcontour"}
                continue
        if not boxes or (len(boxes)>1""")
        change(extra, '        for lb in ([] if directe is not None else labels):',
               """        kegel = bool(re.search(r"\\belektrakegel\\b", regel["omschrijving"], re.I))
        kegel_tekst = tekstregels(page) if kegel else ()
        for lb in ([] if directe is not None else labels):""")
        change(extra, '            for horizontaal, bak in ((True, h_ketens), (False, v_ketens)):',
               """            for horizontaal, bak in ((True, h_ketens), (False, v_ketens)):
                if kegel and not horizontaal and not any(
                        not lijn["horiz"] and lijn["rect"].intersects(lb)
                        and (re.search(r"\\belektrakegel\\b", lijn["tekst"], re.I)
                             or lijn["tekst"].strip().casefold() == regel["pos"].casefold())
                        for lijn in kegel_tekst):
                    continue""")
        change(extra, '            from mbs_untagged_dimensions import electrical_ordinate',
               """            from mbs_untagged_dimensions import electrical_ordinate, electrical_positions
            keten = electrical_positions(page, woorden, s["labels"], tabelgebied, s["regel"].get("aantal_n"))
            if keten is not None:
                plaatsen, eind = keten
                waarden = ", ".join(str(maat) for maat in plaatsen)
                s["assen"] = {"keten|H": f"X in eigen maatketen ({waarden} mm vanaf 0, eindordinaat {eind} mm)"}
                s["verdict"], s["tweede_onduidelijk"] = "CONTROLEREN", True
                s["note"] = (f"X = {waarden} mm op de eigen maatketen. "
                             "Controleer de eigen dwarspositie van dezelfde symbolen.")
                bevindingen.append(Bevinding("MAAT_NIET_TE_KOPPELEN", "CONTROLEREN",
                                             s["kort"], s["note"], rect=s["labels"][0], bron="A"))
                continue""")
        compile(edits[extra], str(extra), "exec")


    if (extra.is_file() and (root / "mbs_untagged_dimensions.py").is_file()
            and "from mbs_untagged_dimensions import linked_electrical_cones"
            not in edits.get(extra, extra.read_text(encoding="utf-8-sig"))):
        change(extra, '            from mbs_untagged_dimensions import electrical_ordinate, electrical_positions',
               """            from mbs_untagged_dimensions import electrical_ordinate, electrical_positions
            from mbs_untagged_dimensions import linked_electrical_cones
            koppeling = linked_electrical_cones(page, woorden, tekstregels(page), tabelgebied, s["regel"], regels)
            if koppeling:
                doos, verbindingen = koppeling
                xwaarden = ", ".join(str(x) for x, _, _, _ in verbindingen)
                zwaarden = ", ".join(str(z) for _, z, _, _ in verbindingen)
                s["assen"] = {
                    "vooraanzicht|H": f"X op eigen maatketen ({xwaarden} mm)",
                    "vooraanzicht|V": f"Z aan het aangesloten uiteinde ({zwaarden} mm, via {doos})",
                }
                s["verdict"] = "OK"
                s["note"] = (f"X = {xwaarden} mm op de eigen maatketen. "
                             f"Z = {zwaarden} mm bij {doos}, gevolgd via een doorlopende leiding "
                             "voor elk exemplaar in hetzelfde aanzicht.")
                continue""")
        compile(edits[extra], str(extra), "exec")


    if (extra.is_file() and (root / "mbs_untagged_dimensions.py").is_file()
            and "from mbs_untagged_dimensions import wrapped_electrical_chain"
            not in edits.get(extra, extra.read_text(encoding="utf-8-sig"))):
        change(extra, '            from mbs_untagged_dimensions import linked_electrical_cones',
               """            from mbs_untagged_dimensions import wrapped_electrical_chain
            from mbs_untagged_dimensions import linked_electrical_cones
            doorlopend = wrapped_electrical_chain(page, woorden, tekstregels(page), tabelgebied, s["regel"])
            if doorlopend:
                aantal, maat, dwarsas, rand = doorlopend
                s["regel"]["aantal_n"] = aantal
                s["regel"]["aantal"] = str(aantal)
                aanzicht = "bovenaanzicht" if dwarsas == "Y" else "vooraanzicht"
                s["assen"] = {
                    f"{aanzicht}|H": f"X op de eigen maatketen ({aantal} posities)",
                    f"{aanzicht}|V": f"{dwarsas} = {maat} mm vanaf de {rand}, zelfde omgezette maatketen",
                }
                s["verdict"] = "OK"
                s["note"] = (f"X: {aantal} posities in de eigen maatketen. "
                             f"{dwarsas} = {maat} mm vanaf de {rand} op de omgezette keten; "
                             f"maatstrepen en symbolen sluiten aan in het {aanzicht}.")
                continue""")
        change(extra, '                s["verdict"] = "OK"\n                s["note"] = (f"X = {xwaarden}',
               """                if any(isinstance(z, str) for _, z, _, _ in verbindingen):
                    s["verdict"], s["tweede_onduidelijk"] = "CONTROLEREN", True
                    s["note"] = (f"X = {xwaarden} mm. De leidingen lopen naar {doos}; "
                                 f"de maatketens geven verschillende dwarsmaten ({zwaarden} mm). "
                                 "Laat de bedoelde maat bevestigen.")
                    bevindingen.append(Bevinding("MAAT_GEDEELDE_KETEN_CONFLICT", "CONTROLEREN",
                                                 s["kort"], s["note"], rect=s["labels"][0], bron="A"))
                    continue
                s["verdict"] = "OK"
                s["note"] = (f"X = {xwaarden}""")
        compile(edits[extra], str(extra), "exec")




    if (extra.is_file() and (root / "mbs_position_checks.py").is_file()
            and "from mbs_position_checks import gain_position_axes"
            not in edits.get(extra, extra.read_text(encoding="utf-8-sig"))):
        change(extra, '                if len(axes) < 2:\n                    goed = ',
               """                if len(axes) < 2 and family == "Gain":
                    from mbs_position_checks import gain_position_axes
                    bewijs = gain_position_axes(page, s["regel"], woorden, tekstregels(page), tabelgebied)
                    if bewijs is not None:
                        richting, punten, omgezette_keten = bewijs
                        bewijssoort = ("doorlopende maatketen om de hoek" if omgezette_keten
                                       else "losse maatketen, gekoppeld via dezelfde symbolen en elementranden")
                        as_x = ", ".join(map(str, sorted({x for x, _ in punten})))
                        as_dwars = ", ".join(map(str, sorted({y for _, y in punten})))
                        aanzicht = "Bovenaanzicht" if richting == "Y" else "Vooraanzicht"
                        s["assen"][f"{aanzicht}|H"] = f"X = {as_x} mm; eigen maatketen"
                        s["assen"][f"{aanzicht}|V"] = f"{richting} = {as_dwars} mm; {bewijssoort}"
                        s["note"] += (f". Alle {len(punten)} Gain-posities: X = {as_x} mm en "
                                      f"{richting} = {as_dwars} mm, via {bewijssoort}.")
                        axes.update(("X", richting))
                        s["positie_strikte_assen"] = sorted(axes)
                if len(axes) < 2:
                    goed = """)
        compile(edits[extra], str(extra), "exec")

    checker = root / "mbs_pdf_checker_pdfcontrol.py"
    if checker.is_file() and "from mbs_dimension_report import pdf_measurements" not in checker.read_text(encoding="utf-8-sig"):
        change(checker, "    if vroege_bevindingen:\n", """    if extra is not None:
        from mbs_dimension_report import pdf_measurements
        try:
            vroege_bevindingen.extend(
                extra.Bevinding("MAAT_ALLEEN_PDF_ANNOTATIE", "CONTROLEREN", label,
                                "Controleer of deze toegevoegde PDF-maat ook in het tekenbestand staat.",
                                rect, "pdf-maatannotatie")
                for label, rect in pdf_measurements(page)
            )
        except (RuntimeError, ValueError) as fout:
            stil.meld("PDF-maatannotaties lezen", fout)

    if vroege_bevindingen:
""")
        compile(edits[checker], str(checker), "exec")
    if (checker.is_file() and "from mbs_dimension_report import reviewed_dimensions"
            not in edits.get(checker, checker.read_text(encoding="utf-8-sig"))):
        change(checker, "    # Recover vector/image lettering before article, axis and status controls.",
               """    beoordeelde_maten = []
    if extra is not None:
        from mbs_dimension_report import reviewed_dimensions
        try:
            beoordeelde_maten = reviewed_dimensions(page, extra.Bevinding)
        except (OSError, RuntimeError, TypeError, ValueError, KeyError) as fout:
            stil.meld("Bevestigde maatvoering lezen", fout)

    # Recover vector/image lettering before article, axis and status controls.""")
        change(checker, "    if vroege_bevindingen:\n",
               "    vroege_bevindingen.extend(beoordeelde_maten)\n    if vroege_bevindingen:\n")
        compile(edits[checker], str(checker), "exec")
    if (checker.is_file() and (root / "mbs_axis_evidence.py").is_file()
            and "positiebewijs: dict" not in edits.get(checker, checker.read_text(encoding="utf-8-sig"))):
        change(checker, "    naam_catalogus: dict = None",
               "    naam_catalogus: dict = None\n    positiebewijs: dict = None")
        change(checker, "                naam_catalogus=o.get('naam_catalogus'),",
               """                naam_catalogus=o.get('naam_catalogus'),
                positiebewijs={"eigen_assen": o.get("positie_eigen_assen", []),
                                "herkende_assen": o.get("assen_fysiek", []),
                                "bronnen": o.get("positie_bronnen", {}),
                                **({"contour_mm": o["positie_contour_bewijs"]}
                                   if o.get("positie_contour_bewijs") else {})},""")
        change(checker, '                         "status": r.status, "note": r.note,',
               """                         "status": r.status, "note": r.note,
                         **({"positiebewijs": r.positiebewijs} if r.positiebewijs is not None else {}),""")
        compile(edits[checker], str(checker), "exec")
    if 'def start_rapport(soort="algemeen"):' in web.read_text(encoding="utf-8-sig"):
        if '"productie_invoer_uitgebreid"' not in web.read_text(encoding="utf-8-sig"):
            change(web, 'if soort == "productie_invoer":',
                   'if soort in {"productie_invoer", "productie_invoer_uitgebreid"}:')
            change(web, '                            info = generate(data.get("tekeningen", []), output)',
                   """                            if soort == "productie_invoer_uitgebreid":
                                from mbs_split_report import generate as generate_detailed
                                info = generate_detailed(
                                    mbs_rapport, data, target / "Controlerapport.pdf",
                                    progress=voortgang)
                            else:
                                info = generate(data.get("tekeningen", []), output)""")
            change(web, '{"algemeen", "productie", "productie_invoer"}',
                   '{"algemeen", "productie", "productie_invoer", "productie_invoer_uitgebreid"}')
            anchor = '      acties.push(actie("Open resultaten (checked)", openMap, false));'
            change(root / "webapp/index.html", anchor,
                   '      acties.push(actie("Uitgebreid rapport PDF_NOU", function () { maakRapport("productie_invoer_uitgebreid"); }, bezig || bezigUpload || !!(st.rapport && st.rapport.bezig) || !invoer.length));\n' + anchor)
            anchor = '    ["Rapport genereren",'
            change(root / "webapp/vendor/pdfcontrol-i18n.js", anchor,
                   '    ["Uitgebreid rapport PDF_NOU", "Raport detaliat din PDF_NOU", "Informe detallado de PDF_NOU", "Szczegółowy raport z PDF_NOU", "Detailed report from PDF_NOU", "PDF_NOU ayrıntılı raporu"],\n' + anchor)
            compile(edits[web], str(web), "exec")
        current = edits.get(web, web.read_text(encoding="utf-8-sig"))
        if "                                target.mkdir(parents=True, exist_ok=True)" not in current:
            change(web, "                target.mkdir(parents=True)\n", "")
            change(web, "                            if soort == \"productie_invoer_uitgebreid\":\n",
                   "                            if soort == \"productie_invoer_uitgebreid\":\n"
                   "                                target.mkdir(parents=True, exist_ok=True)\n")
            compile(edits[web], str(web), "exec")
        for path, text in edits.items():
            path.write_bytes(text.encode("utf-8"))
        return

    change(web, "def start_rapport():", '''def start_rapport(soort="algemeen"):''')
    change(web, "            info = mbs_rapport.genereer(voortgang=voortgang)", '''            if soort == "algemeen":
                info = mbs_rapport.genereer(voortgang=voortgang)
            else:
                from pathlib import Path
                from uuid import uuid4
                from mbs_dimension_report import generate
                target = Path(OUTPUT_DIR) / "productierapporten" / uuid4().hex
                target.mkdir(parents=True)
                output = target / "Productiecontrolerapport.pdf"
                if soort == "productie_invoer":
                    import tempfile
                    import mbs_pdf_checker_pdfcontrol as checker
                    importlib.reload(checker)
                    with tempfile.TemporaryDirectory(prefix="productiecontrole-") as work:
                        vorige = checker.OUTPUT_DIR
                        try:
                            checker.OUTPUT_DIR = work
                            summary = checker.process_folder(
                                INPUT_DIR, interactief=False,
                                voortgang=lambda n, t, f: voortgang(f, n, t))
                            result = Path(work) / "resultaten.json"
                            if not result.is_file():
                                raise ValueError("Geen controleerbare PDF-bestanden in PDF_NOU.")
                            data = json.loads(result.read_text(encoding="utf-8-sig"))
                            info = generate(data.get("tekeningen", []), output)
                            if summary.get("mislukt"):
                                log("Productiecontrole: niet alle PDF-bestanden konden worden verwerkt.")
                        finally:
                            checker.OUTPUT_DIR = vorige
                else:
                    info = generate(mbs_rapport.laad().get("tekeningen", []), output, archived=True)
                if not info.get("pad"):
                    raise ValueError("Geen volledige gecontroleerde bronbladen beschikbaar. Start de controle opnieuw.")
                if info.get("ontbrekende_bijlagen"):
                    log(f"Productiecontrole: {len(info['ontbrekende_bijlagen'])} blad(en) zonder volledige bronbijlage.")''')
    change(web, '            gestart = start_rapport()\n            return self._json({"ok": gestart,',
           '''            soort = parse_qs(ontleed.query).get("type", ["algemeen"])[0]
            if soort not in {"algemeen", "productie", "productie_invoer"}:
                return self._json({"ok": False, "fout": "Onbekend rapporttype."}, 400)
            gestart = start_rapport(soort)
            return self._json({"ok": gestart,''')
    html = root / "webapp/index.html"
    change(html, 'function maakRapport() {\n      api("/api/rapport",',
           'function maakRapport(soort) {\n      var route = typeof soort === "string" ? "/api/rapport?type=" + soort : "/api/rapport";\n      api(route,')
    anchor = '      acties.push(actie("Open resultaten (checked)", openMap, false));'
    change(html, anchor, '''      acties.push(actie("Productiecontrolerapport", function () { maakRapport("productie"); }, bezig || !!(st.rapport && st.rapport.bezig) || !res.length));
      acties.push(actie("Productiecontrole PDF_NOU", function () { maakRapport("productie_invoer"); }, bezig || bezigUpload || !!(st.rapport && st.rapport.bezig) || !invoer.length));
''' + anchor)
    anchor = '    ["Rapport genereren",'
    change(root / "webapp/vendor/pdfcontrol-i18n.js", anchor, '''    ["Productiecontrolerapport", "Raport de verificare a producției", "Informe de control de producción", "Raport kontroli produkcji", "Production check report", "Üretim kontrol raporu"],
    ["Productiecontrole PDF_NOU", "Verifică producția din PDF_NOU", "Control de producción de PDF_NOU", "Kontrola produkcji z PDF_NOU", "Production check from PDF_NOU", "PDF_NOU üretim kontrolü"],
''' + anchor)
    compile(edits[web], str(web), "exec")
    for path, text in edits.items():
        path.write_bytes(text.encode("utf-8"))
    apply(root)
