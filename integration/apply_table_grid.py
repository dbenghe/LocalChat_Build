"""Keep the original engine intact except for the post-OCR table hook."""
from pathlib import Path

HOOK = '''    if hasattr(page, "_mbs_ocr_spans"):
        if not hasattr(page, "_mbs_grid_rows"):
            original = page.rotation
            try:
                from import_audit import grid
                page.set_rotation(getattr(page, "_mbs_teksthoek", original))
                page._mbs_grid_rows = grid(page)
            except Exception as error:
                page._mbs_grid_rows = []
                page._mbs_grid_error = str(error)
            finally:
                if page.rotation != original:
                    page.set_rotation(original)
        if page._mbs_grid_rows:
            rows = [dict(row, rect=fitz.Rect(row["rect"]), aantal_n=_als_getal(row["aantal"]))
                    for row in page._mbs_grid_rows]
            area = rows[0]["rect"] | rows[-1]["rect"]
            page._mbs_tabelgebied = area
            return rows, area
'''


def apply(path):
    path = Path(path)
    text = path.read_bytes()
    newline = b'\r\n' if b'\r\n' in text else b'\n'
    hook = HOOK.encode().replace(b'\n', newline)
    if hook in text:
        text = text.replace(hook, b"")
    anchor = b'    alle = tekstwoorden(page)' + newline
    if text.count(anchor) != 1 or b'_mbs_grid_rows' in text:
        raise ValueError('Unexpected article table extractor')
    patched = text.replace(anchor, hook + anchor)
    # Preserve the installed mixed numeric/alphanumeric position ordering on upgrade.
    old = b"sorted(op_tekening.items(), key=lambda kv: int(kv[0]))"
    if patched.count(old) == 2:
        marker = b"    op_tekening = lees_wapening_tekening(page, gebied)" + newline
        if patched.count(marker) != 1:
            raise ValueError("Unexpected reinforcement reader")
        ordering = newline.join([b"    gesorteerde_posities = sorted(", b"        op_tekening.items(),",
            b"        key=lambda item: (0, int(item[0])) if item[0].isdecimal() else (1, item[0]),", b"    )", b""])
        patched = patched.replace(marker,marker+ordering).replace(old,b"gesorteerde_posities")
    compile(patched, str(path), 'exec')
    path.write_bytes(patched)
