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
    if 'soort == "productie_invoer"' in web.read_text(encoding="utf-8-sig"):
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
