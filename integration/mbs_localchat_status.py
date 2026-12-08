"""Approved aliases for an explicit drawing status cell (not arbitrary page text)."""
def final_status_token(token):
    # Whitespace/punctuation removal and negative-status checks belong to the caller.
    # VORM identifies the drawing type; it does not weaken a DEFINITIEF status.
    return token[4:] if token.startswith('vormdef') else token


def detail_revision_status(words, size):
    """Use the newest row of a recognised detail-sheet revision table."""
    from datetime import date
    import re

    footer = [(rect, text) for rect, text in words if rect.y0 > size.height * .69]

    def word(name):
        return [r for r,t in footer if t.casefold().rstrip(':')==name]

    headers = [word(name) for name in ('datum','omschrijving','getekend','werknummer','detailnummer')]
    if any(len(group)!=1 for group in headers):
        return None
    datum, description, signature, work, detail = (group[0] for group in headers)
    if not (size.width*.35 < datum.x0 < description.x0 < signature.x0
            and abs(datum.y0-description.y0)<2 and abs(signature.y0-datum.y0)<2
            and datum.y1 < work.y0 < detail.y0 and abs(signature.x0-work.x0)<12):
        return None
    revisions=[]
    for rect,text in footer:
        match=re.fullmatch(r'(\d{2})[./-](\d{2})[./-](\d{4})',text)
        if not match or abs(rect.x0-datum.x0)>15 or not 0<datum.y0-rect.y1<=90:
            continue
        day,month,year=map(int,match.groups())
        try:
            revision_date=date(year,month,day)
        except ValueError:
            continue
        row=sorted((r.x0,t) for r,t in footer
                   if description.x0-3<=r.x0<signature.x0-3
                   and abs((r.y0+r.y1-rect.y0-rect.y1)/2)<3)
        revisions.append((revision_date,' '.join(text for _,text in row)))
    if not revisions:
        return None
    latest=max(day for day,_ in revisions)
    values={value for day,value in revisions if day==latest}
    return values.pop() if len(values)==1 else ""
