"""Evidence-backed import classes, separate from physical drawing dimensions.

Private factory rules are data, never included in the repository. No nearest-size
search, rotations, rounding, catalogue-name fallback or physical substitutions.
"""
import hashlib,json,re
from decimal import Decimal
from pathlib import Path

PATTERN=re.compile(r'\s*sparing\s*(\d+(?:[.,]\d+)?)\s*[*x×]\s*(\d+(?:[.,]\d+)?)\s*[*x×]\s*(\d+(?:[.,]\d+)?)\s*(?:mm)?\s*',re.I)

def rule_file(catalogue):
    return Path(getattr(catalogue,'import_rules_path',Path(__file__).parent/'data_lokaal/import-article-rules.json'))

def resolve(description,catalogue):
    if catalogue.data.get('factory')!='alphen':return None
    match=PATTERN.fullmatch(str(description))
    if not match:return None
    dims=tuple(Decimal(v.replace(',','.'))for v in match.groups())
    def unresolved(reason):
        return {'status':'importklasse_onbevestigd','naam_herkend':False,'basisnaam':description,
                'tekeninggegevens':description,'matches':[], 'import_classification_error':reason}
    if any(v<=0 or v!=int(v)for v in dims):return unresolved('No confirmed rule for these exact dimensions')
    dims=tuple(map(int,dims))
    path=rule_file(catalogue)
    try:
        raw=path.read_bytes()
        if len(raw)>1024*1024:raise ValueError('Rules file too large')
        data=json.loads(raw.decode('utf-8-sig'))
        if data.get('schema_version')!=1 or data.get('factory')!='alphen':raise ValueError('Rule factory/schema mismatch')
        entries=data['entries'];keys=[]
        for entry in entries:
            key=entry['dimensions_mm']
            if len(key)!=3 or any(type(v)is not int or v<=0 for v in key):raise ValueError('Invalid exact dimensions')
            if entry.get('kind')!='import_classification' or not entry.get('evidence') or not entry.get('id'):raise ValueError('Missing approval/evidence')
            if not re.fullmatch(r'MBS\d+',entry['code']) or not entry.get('target'):raise ValueError('Invalid import target')
            keys.append(tuple(key))
        if len(set(keys))!=len(keys):raise ValueError('Duplicate/contradictory dimension rule')
    except (OSError,ValueError,TypeError,KeyError) as error:return unresolved('rules_unavailable: '+str(error))
    entries=[entry for entry in entries if tuple(entry['dimensions_mm'])==dims]
    if not entries:return unresolved('No confirmed rule for this exact dimension combination')
    entry=entries[0];target=catalogue.zoek(entry['target'],'alphen')
    if target.get('status')!='catalogus_uniek' or {r['code']for r in target.get('matches',[])}!={entry['code']}:
        return unresolved('Confirmed target is not unique/current in selected import catalogue')
    target=dict(target,basisnaam=entry['target'],tekeninggegevens='*'.join(map(str,dims))+'mm')
    target['import_classification']={'id':entry['id'],'dimensions_mm':list(dims),
        'article_length_mm':dims[2],'evidence':entry['evidence'],'rules_sha256':hashlib.sha256(raw).hexdigest(),
        'physical_dimensions_changed':False,'physical_equivalence_verified':False}
    return target
