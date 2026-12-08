"""Install the X-only production rule in the shared drawing checker."""
from pathlib import Path


def apply(path):
    path = Path(path)
    text = path.read_text(encoding="utf-8-sig")
    if "from mbs_dimension_report import electrical_x_is_sufficient" in text:
        return

    def change(old, new):
        nonlocal text
        if text.count(old) != 1:
            raise ValueError(f"{path}: unsupported dimension rule anchor")
        text = text.replace(old, new, 1)

    change('        # De maten van het element staan al in de naam (90x110x40).',
           '''        from mbs_dimension_report import electrical_x_is_sufficient
        if s["primaire_ketens"] and electrical_x_is_sufficient(s["regel"]["omschrijving"], s["assen"].values()):
            s["verdict"] = "OK"
            s["dwarsmaat_niet_verplicht"] = True
            s["note"] = "X bevestigd op de eigen maatketen; geen afzonderlijke dwarsmaat vereist."
            continue

        # De maten van het element staan al in de naam (90x110x40).''')
    old = '''                if any(isinstance(z, str) for _, z, _, _ in verbindingen):
                    s["verdict"], s["tweede_onduidelijk"] = "CONTROLEREN", True
                    s["note"] = (f"X = {xwaarden} mm. De leidingen lopen naar {doos}; "
                                 f"de maatketens geven verschillende dwarsmaten ({zwaarden} mm). "
                                 "Laat de bedoelde maat bevestigen.")
                    bevindingen.append(Bevinding("MAAT_GEDEELDE_KETEN_CONFLICT", "CONTROLEREN",
                                                 s["kort"], s["note"], rect=s["labels"][0], bron="A"))
                    continue'''
    change(old, '''                if any(isinstance(z, str) for _, z, _, _ in verbindingen):
                    s["assen"].pop("vooraanzicht|V")
                    s["verdict"] = "OK"
                    s["dwarsmaat_niet_verplicht"] = True
                    s["note"] = f"X = {xwaarden} mm op de eigen maatketen; geen afzonderlijke dwarsmaat vereist."
                    continue''')
    change('''                s["verdict"], s["tweede_onduidelijk"] = "CONTROLEREN", True
                s["note"] = (f"X = {waarden} mm op de eigen maatketen. "
                             "Controleer de eigen dwarspositie van dezelfde symbolen.")
                bevindingen.append(Bevinding("MAAT_NIET_TE_KOPPELEN", "CONTROLEREN",
                                             s["kort"], s["note"], rect=s["labels"][0], bron="A"))
                continue''',
           '''                s["verdict"] = "OK"
                s["dwarsmaat_niet_verplicht"] = True
                s["note"] = f"X = {waarden} mm op de eigen maatketen; geen afzonderlijke dwarsmaat vereist."
                continue''')
    change('''                s["verdict"], s["tweede_onduidelijk"] = "CONTROLEREN", True
                s["note"] = (f"X = {positie} mm op de eigen maatketen. "
                             "Controleer de tweede fysieke positie-as bij hetzelfde symbool.")''',
           '''                if s["regel"].get("aantal_n") == 1:
                    s["verdict"] = "OK"
                    s["dwarsmaat_niet_verplicht"] = True
                    s["note"] = f"X = {positie} mm op de eigen maatketen; geen afzonderlijke dwarsmaat vereist."
                    continue
                s["verdict"], s["tweede_onduidelijk"] = "CONTROLEREN", True
                s["note"] = (f"Eén X-positie ({positie} mm) op de eigen maatketen; "
                             "de overige exemplaren zijn niet eenduidig gekoppeld.")''')
    change('            elif s.get("tweede_onduidelijk"):',
           '            elif s.get("tweede_onduidelijk") or s.get("dwarsmaat_niet_verplicht"):')
    compile(text, str(path), "exec")
    path.write_bytes(text.encode("utf-8"))
