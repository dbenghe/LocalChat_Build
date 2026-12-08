"""Install shared detail-stamp and rectangular-opening recognition hooks."""
import shutil
from pathlib import Path


def patch(path, marker, old, new):
    raw=path.read_bytes()
    source=raw.decode("utf-8-sig").replace("\r\n","\n")
    if marker in source:
        return
    if source.count(old)!=1:
        raise ValueError(f"Unexpected recognition hook in {path.name}")
    updated=source.replace(old,new)
    compile(updated,str(path),"exec")
    if b"\r\n" in raw:
        updated=updated.replace("\n","\r\n")
    path.write_bytes(updated.encode("utf-8"))


def apply(package):
    package=Path(package)
    status=package/"mbs_tekeningstatus.py"
    if status.is_file():
        patch(status, 'from mbs_localchat_status import detail_revision_status',
              """    if not fields:
        return {'ok':False,'waarde':'','tekst':'Geen STATUS aangetroffen; niet definitief.'}
""",
              """    if not fields:
        from mbs_localchat_status import detail_revision_status
        revision=detail_revision_status(words,size)
        if revision is None:
            return {'ok':False,'waarde':'','tekst':'Geen STATUS aangetroffen; niet definitief.'}
        ok=is_definitief(revision)
        value=revision or '(leeg)'
        message='definitief.' if ok else 'niet definitief.'
        return {'ok':ok,'waarde':value,'tekst':f'Nieuwste detailrevisie: {value}; {message}',
                'bron':'Actuele revisieregel in detailstempel'}
""")
    extra=package/"mbs_controles_extra.py"
    if extra.is_file():
        patch(extra, 'from mbs_repeated_openings import rectangular_internal_opening',
              """        if directe is None and h_ketens and aantal_richtingen(assen) < 2:
            sleuven = mirrored_slot_positions(page, regel, primaire_labels, woorden, aanzichten)
""",
              """        if primaire_labels and aantal_richtingen(assen) < 2:
            from mbs_repeated_openings import rectangular_internal_opening
            binnen = rectangular_internal_opening(page, regel, primaire_labels, woorden, aanzichten,
                                                  _artikel_maten(regel["omschrijving"]))
            if binnen is not None:
                x, y, contour = binnen
                assen = {
                    "Bovenaanzicht|H": f"X in Bovenaanzicht ({x} mm vanaf links; maatketen op dezelfde contour)",
                    "Bovenaanzicht|V": f"Y in Bovenaanzicht ({y} mm vanaf boven; maatketen op dezelfde contour)",
                }
                regel["positie_symbool_rect"] = list(contour)
                regel["positie_contour_bewijs"] = {"X": x, "Y": y}
        if directe is None and h_ketens and aantal_richtingen(assen) < 2:
            sleuven = mirrored_slot_positions(page, regel, primaire_labels, woorden, aanzichten)
""")
    if status.is_file():
        shutil.copy2(Path(__file__).with_name("mbs_localchat_status.py"),package/"mbs_localchat_status.py")
