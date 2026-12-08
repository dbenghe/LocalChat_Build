"""MCP stdio: acces limitat la proiecte si verificari PDFCONTROL izolate."""
from collections import Counter
import contextlib
import traceback
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import uuid

PACKAGE = Path(os.path.expandvars(os.environ.get('PDFCONTROL_PACKAGE', str(Path(__file__).resolve().parent)))).expanduser().resolve()
PROJECTS = Path(os.path.expandvars(os.environ.get('PDFCONTROL_PROJECTS_ROOT', str(Path.home()/'Downloads/PRODUCTIE')))).expanduser().resolve()
APP = PACKAGE/'PDFCONTROL' if (PACKAGE/'PDFCONTROL/mbs_pdf_checker_pdfcontrol.py').is_file() else PACKAGE
SCHEMA_PROJECT = {'type':'string','pattern':'^[0-9]{6}$'}


def tool(name, description, properties, required, readonly=True):
    return {'name':name,'description':description,'inputSchema':{'type':'object','properties':properties,
        'required':required,'additionalProperties':False},'annotations':{'readOnlyHint':readonly,
        'destructiveHint':False,'openWorldHint':False}}


TOOLS = [
    tool('pdfcontrol_status','Disponibilitate pachet, OCR si radacina proiectelor.',{},[]),
    tool('pdfcontrol_project_files','Inventar surse proiect, paginat; implicit exclude copiile din joburi generate. pdf_source=true pentru PDF-uri sursa.',
         {'project':SCHEMA_PROJECT,'offset':{'type':'integer','minimum':0},'include_generated':{'type':'boolean','default':False}},['project']),
    tool('pdfcontrol_read_document','Markdown local: PDF/OCR, Word, Excel, email si text; paginat, fara API. Originalele raman intacte.',
         {'project':SCHEMA_PROJECT,'path':{'type':'string'},'offset':{'type':'integer','minimum':0}},['project','path']),
    tool('pdfcontrol_start_check','Control PDFCONTROL cu OCR pe PDF-uri selectate, in copie izolata.',
         {'project':SCHEMA_PROJECT,'files':{'type':'array','items':{'type':'string'},'minItems':1,'maxItems':100}},['project','files'],False),
    tool('pdfcontrol_job_status','Starea unui job si caile rezultatelor (results, artifacts). done nu aproba productia.',
         {'project':SCHEMA_PROJECT,'job_id':{'type':'string','pattern':'^[a-f0-9]{32}$'}},['project','job_id'])
]


TRACE = PACKAGE/'runtime/octop_mcp_trace.jsonl'

def trace_event(event):
    record={'utc':datetime.now(timezone.utc).isoformat(),'pid':os.getpid(),
            'event':event,'adapter_file':str(Path(__file__).resolve())}
    try:
        TRACE.parent.mkdir(parents=True,exist_ok=True)
        with TRACE.open('a',encoding='utf-8') as target:
            target.write(json.dumps(record,ensure_ascii=False)+'\n')
        return None
    except OSError as error:
        print('Diagnostic trace: '+str(error),file=sys.stderr,flush=True)
        return str(error)

# pdfcontrol_live_status is no longer advertised (duplicate of pdfcontrol_status); run_tool still accepts the old name.


def project_path(number):
    if not isinstance(number,str) or not re.fullmatch(r'[0-9]{6}',number):
        raise ValueError('Proiectul trebuie sa aiba exact sase cifre.')
    path=(PROJECTS/number).resolve()
    if path.parent!=PROJECTS or path.name!=number or not path.is_dir():
        raise ValueError('Proiect inexistent sau in afara radacinii configurate.')
    return path


def within(root, relative):
    if not isinstance(relative,str) or not relative or Path(relative).is_absolute():
        raise ValueError('Este necesara o cale relativa la proiect.')
    path=(root/relative).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError('Fisier inexistent sau in afara proiectului.')
    return path


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as inp:
        while chunk:=inp.read(1024*1024):h.update(chunk)
    return h.hexdigest()


def read_record(path):
    for attempt in range(60):
        try:return json.loads(path.read_text(encoding='utf-8'))
        except PermissionError:
            if attempt==59:raise
            time.sleep(.05)


def replace_retry(source,target):
    for attempt in range(60):
        try:os.replace(source,target);return
        except PermissionError:
            if attempt==59:raise
            time.sleep(.05)


def atomic(path,data):
    temp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    temp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    try:
        for attempt in range(60):
            try:os.replace(temp,path);return
            except PermissionError:
                if attempt==59:raise
                time.sleep(.05)
    finally:
        if temp.exists():temp.unlink(missing_ok=True)


def load_portable(require_ocr=False):
    file=PACKAGE/'portable.py'
    if file.is_file():
        spec=importlib.util.spec_from_file_location('pdfcontrol_portable',file)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        with contextlib.redirect_stdout(sys.stderr):
            module.prepare();ocr=module.prepare_ocr()
        return ocr
    if not (APP/'mbs_pdf_checker_pdfcontrol.py').is_file():
        raise ValueError('Aplicatia PDFCONTROL lipseste din radacina configurata.')
    with contextlib.redirect_stdout(sys.stderr):
        import pymupdf
    executable=next((str(p) for p in [
        Path(os.environ.get('PDFCONTROL_TESSERACT','__absent__')),
        PACKAGE/'runtime/ocr-windows-x64/tesseract.exe',
        PACKAGE/'runtime/ocr-windows-x64/bin/tesseract.exe',
        PACKAGE/'runtime/ocr-windows-x64/Library/bin/tesseract.exe',
        Path('C:/Program Files/Tesseract-OCR/tesseract.exe'),
        Path('C:/Program Files/PDF24/tesseract/tesseract.exe'),
        Path('C:/Program Files (x86)/Tesseract-OCR/tesseract.exe')
    ] if p.is_file()),None) or shutil.which('tesseract')
    ocr={'available':False,'languages':[],'required_languages':['eng','nld'],
         'python':sys.executable,'pymupdf':pymupdf.VersionBind,
         'note':'Aplicatia sursa foloseste propriile reguli OCR; limbile instalate nu garanteaza folosirea lor.'}
    if executable:
        executable=str(Path(executable).resolve())
        os.environ['PATH']=str(Path(executable).parent)+os.pathsep+os.environ.get('PATH','')
        data=next((str(p) for p in [
            Path(os.environ.get('TESSDATA_PREFIX','__absent__')),
            Path(os.environ.get('PDFCONTROL_TESSDATA','__absent__')),
            Path(executable).parent/'tessdata',
            Path(executable).parent.parent/'tessdata',
            Path(executable).parent.parent/'share/tessdata',
            Path.home()/'tessdata'
        ] if (p/'eng.traineddata').is_file() and (p/'nld.traineddata').is_file()),None)
        if data:os.environ['TESSDATA_PREFIX']=data
        try:
            # A cold first start of a freshly copied tesseract.exe (antivirus scan, disk cache) can exceed 20 s;
            # retry once with a longer limit before declaring OCR unavailable. A broken binary still fails fast (non-zero exit).
            try:probe=subprocess.run([executable,'--list-langs'],capture_output=True,text=True,timeout=20)
            except subprocess.TimeoutExpired:probe=subprocess.run([executable,'--list-langs'],capture_output=True,text=True,timeout=60)
            languages=[v.strip() for v in probe.stdout.splitlines()[1:] if v.strip()]
            ocr.update(executable=executable,languages=languages,
                       available=probe.returncode==0 and {'eng','nld'}.issubset(languages))
            if probe.returncode:ocr['error']=probe.stderr.strip()
        except (OSError,subprocess.TimeoutExpired) as error:ocr['error']=str(error)
    if require_ocr and not ocr['available']:
        raise ValueError('OCR indisponibil: verifica Tesseract cu eng si nld. Citirea PDF cu text si inventarul raman disponibile.')
    return ocr


def run_tool(name,args):
    if name=='pdfcontrol_live_status':name='pdfcontrol_status'
    if name=='pdfcontrol_review_report':
        check_arguments(name,args)
        project=project_path(args['project']);selected_sources(project,args['files'])
        from mbs_report_layout import review_report
        return review_report(project,args['files'],args['findings'])
    definition=next((t for t in TOOLS if t['name']==name),None)
    if definition is None:raise ValueError('Unealta necunoscuta.')
    if not isinstance(args,dict) or set(args)-set(definition['inputSchema']['properties']):
        raise ValueError('Argumente neacceptate.')
    if not all(k in args for k in definition['inputSchema']['required']):raise ValueError('Lipsesc argumente obligatorii.')
    if name=='pdfcontrol_status':
        ocr=load_portable()
        trace_error=trace_event('status_executed')
        return {'diagnostic_id':'DIAGNOSTIC-OCTOP-20261018-A','checked_at_utc':datetime.now(timezone.utc).isoformat(),
                'server_pid':os.getpid(),'adapter_file':str(Path(__file__).resolve()),'trace_file':str(TRACE),'trace_error':trace_error,
                'package':str(PACKAGE),'projects_root':str(PROJECTS),'projects_root_exists':PROJECTS.is_dir(),
                'ocr':ocr,'note':'Acest conector nu descarca emailuri/linkuri, nu copiaza pe server si nu publica in ChatGPT.'}
    project=project_path(args['project'])
    if name=='pdfcontrol_project_files':
        offset=args.get('offset',0)
        if type(offset) is not int or offset<0:raise ValueError('Offset invalid.')
        include_generated=args.get('include_generated',False)
        if type(include_generated) is not bool:raise ValueError('include_generated trebuie sa fie boolean.')
        files=[];excluded=0
        for parent,dirs,names in os.walk(project,followlinks=False):
            dirs[:]=sorted(d for d in dirs if d!='.git' and not (Path(parent)/d).is_symlink())
            if not include_generated:
                omitted=[d for d in dirs if d.casefold() in {'octop-pdfcontrol','checked','_checked','pdfcompare','rapoarte','reports'}]
                excluded+=len(omitted);dirs[:]=[d for d in dirs if d not in omitted]
            for filename in sorted(names):
                path=Path(parent)/filename
                if path.is_file() and path.resolve().is_relative_to(project):
                    files.append({'path':path.relative_to(project).as_posix(),'bytes':path.stat().st_size,'pdf_source':path.suffix.lower()=='.pdf' and source_rejection(project,path) is None})
        return {'project':args['project'],'files':files[offset:offset+100],'total':len(files),
                'next_offset':offset+100 if offset+100<len(files) else None,
                'include_generated':include_generated,'excluded_generated_folders':excluded,
                'note':'Inventarul pastreaza folderele sursa necunoscute. Pentru auditul complet al joburilor foloseste include_generated=true.'}
    if name=='pdfcontrol_read_document':
        path=within(project,args['path']);offset=args.get('offset',0)
        if type(offset) is not int or offset<0:raise ValueError('Offset invalid.')
        if path.stat().st_size>100*1024*1024:raise ValueError('Fisier prea mare pentru citire prin conector.')
        script=APP/'mbs_document_markdown.py'
        if not script.is_file():raise ValueError('Lipseste cititorul local de documente din pachetul PDFCONTROL.')
        spec=importlib.util.spec_from_file_location('mbs_document_markdown',script)
        reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
        result=reader.read_isolated({'path':str(path),'unit':'characters','offset':offset,'limit':12000},PACKAGE/'cache/document-markdown')
        result['path']=args['path']
        return result
    raise ValueError('Unealta de citire necunoscuta.')


FILES_SCHEMA={'type':'array','description':'Cai relative din inventar (pdf_source=true).','items':{'type':'string'},'minItems':1,'maxItems':500}
for definition in TOOLS:
    if definition['name']=='pdfcontrol_start_check':
        definition['inputSchema']['properties']['files']=FILES_SCHEMA
        definition['inputSchema']['properties']['include_drawings']={'type':'boolean','default':True}
        definition['description']='Control OCR: sumar si PDF-uri NIET OK/CONTROLEREN cu planse. Intoarce job_id dupa control.'
    if definition['name']=='pdfcontrol_job_status':
        definition['inputSchema']['properties'].update(wait_seconds={'type':'integer','minimum':0,'maximum':20},artifact_offset={'type':'integer','minimum':0})
        definition['description']='Starea unui job existent (wait_seconds 0-20, implicit 10; artifact_offset pentru pagina urmatoare). Pornirea asteapta deja starea finala: apeleaza numai pentru un job_id cunoscut.'
for name,description in [
    ('pdfcontrol_start_extract','Extrage planse din brosuri si completeaza perechi V/W (reguli originale). PDF-uri separate, provenienta, raport PDF.'),
    ('pdfcontrol_start_pairs','Perechi V/W individuale: copiaza numai armarea confirmata. Pastreaza cartusul. PDF cu lipsuri/provenienta.'),
    ('pdfcontrol_start_workflow','Flux complet: extragere, perechi confirmate, control OCR si raport PDF cu planse marcate.')]:
    TOOLS.append(tool(name,description,{'project':SCHEMA_PROJECT,'files':FILES_SCHEMA,'include_drawings':{'type':'boolean','default':True}},['project','files'],False))
TOOLS.append(tool('pdfcontrol_start_compare','Compara OUD/NIEUW (motor original): Vergelijking_OUD_NIEUW.pdf, PDF diferente T/B, PDF per pereche. Nu modifica sursele.',
                  {'project':SCHEMA_PROJECT,'old_files':FILES_SCHEMA,'new_files':FILES_SCHEMA},['project','old_files','new_files'],False))
TOOLS.append(tool('pdfcontrol_regenerate_report','Raport PDF nou dintr-un job de control existent; fara reluarea controlului.',
                  {'project':SCHEMA_PROJECT,'job_id':{'type':'string'},'include_drawings':{'type':'boolean','default':True}},['project','job_id'],False))
TOOLS.append(tool('pdfcontrol_cancel_job','Anuleaza un job PDFCONTROL; rezultatele partiale raman cancelled, nu done.',
                  {'project':SCHEMA_PROJECT,'job_id':{'type':'string'}},['project','job_id'],False))

for definition in TOOLS:
    if definition['name'] in {'pdfcontrol_start_check','pdfcontrol_start_workflow','pdfcontrol_regenerate_report'}:
        definition['inputSchema']['properties']['report_type']={
            'type':'string','enum':['general','production'],'default':'general',
            'description':'production: raport de cote în olandeză.'}
    if definition['name'] in {'pdfcontrol_start_check','pdfcontrol_start_workflow'}:
        definition['inputSchema']['properties']['factory']={'type':'string','enum':['soest','alphen','veenoord','lelystad'],
            'description':'Fabrica confirmata a lotului; nu o deduce din litera discului. Optional.'}

_read_tool=run_tool
OPERATIONS={'pdfcontrol_start_check':'check','pdfcontrol_start_extract':'extract','pdfcontrol_start_pairs':'pairs',
            'pdfcontrol_start_compare':'compare','pdfcontrol_start_workflow':'workflow','pdfcontrol_regenerate_report':'report'}

def job_file(project,identifier):
    if not isinstance(identifier,str) or not re.fullmatch('[a-f0-9]{32}',identifier):raise ValueError('Job invalid.')
    return within(project,f'Controle/Octop-PDFCONTROL/{identifier}/job.json')

def source_rejection(project,path):
    parts=[part.casefold() for part in path.relative_to(project).parts]
    if path.suffix.lower()!='.pdf':return 'Selecteaza numai PDF-uri.'
    if any(part in {'octop-pdfcontrol','checked','_checked','pdfcompare','rapoarte','reports'} or part.startswith('run-') for part in parts[:-1]):
        return 'Rezultatele generate nu sunt surse pentru o noua lucrare.'
    name=path.name.casefold()
    if '_checked' in name or name.startswith(('rapport','vergelijking_oud_nieuw','verschillen_')):
        return 'Un raport sau un desen deja marcat nu este sursa originala.'
    return None


def selected_sources(project,names):
    if not isinstance(names,list) or not 1<=len(names)<=500 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names):
        raise ValueError('Selecteaza intre 1 si 500 PDF-uri distincte.')
    paths=[]
    for name in names:
        try:path=within(project,name)
        except ValueError as error:
            raise ValueError(str(error)+' Foloseste calea relativa completa din pdfcontrol_project_files, cu subfoldere, nu doar numele fisierului. Nu este necesar accesul la server.') from error
        reason=source_rejection(project,path)
        if reason:raise ValueError(reason+' Fisier: '+name)
        if path.stat().st_size>200*1024*1024:raise ValueError('PDF peste 200 MB.')
        paths.append(path)
    if len(set(paths))!=len(paths):raise ValueError('Acelasi PDF a fost selectat prin cai diferite.')
    if sum(p.stat().st_size for p in paths)>2*1024**3:raise ValueError('Lot peste 2 GB; separa loturile.')
    return paths


def partial_report_notice(target,record):
    """The delivered PDF itself states the limits; the untouched engine PDF remains in the job."""
    import pymupdf
    if record.get('report_type') == 'production':
        from mbs_report_layout import _line

        # Keep the existing drawing-only pages. Their second header line is free.
        temporary = target.with_name(target.name + '.notice.tmp')
        try:
            with pymupdf.open(target) as sheets:
                for page in sheets:
                    box = pymupdf.Rect(9, 16, page.rect.width - 9, 29)
                    _line(page, box,
                          'Uitvoering gedeeltelijk | Geen productie- of importvrijgave | Zie controlemanifest.',
                          7.5, (.65, .34, 0))
                sheets.save(temporary, garbage=4, deflate=True)
            replace_retry(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)
        return
    import mbs_rapport
    notice=pymupdf.open();layout=mbs_rapport.Blad(notice,'PDFCONTROL - Uitvoeringsgrenzen')
    layout.titel('Uitvoering gedeeltelijk')
    layout.regel('Project '+record['project']+' | Job '+record['job_id'])
    layout.regel('Geen productie- of importvrijgave. De volgende paginas tonen de uitgevoerde controles.')
    if record.get('catalogue') is not None and not record['catalogue'].get('available'):
        layout.regel('Fabriekscatalogus niet bevestigd of niet beschikbaar.')
        layout.regel('Artikelbenamingen zijn niet volledig tegen de fabriekscatalogus getoetst.')
    if record.get('pair_summary',{}).get('unresolved'):
        layout.regel('Niet bevestigde V/W-koppelingen: '+str(record['pair_summary']['unresolved']))
        layout.regel('Zie ook het afzonderlijke rapport RAPPORT_PERECHI.pdf.')
    if record.get('summary',{}).get('mislukt'):
        layout.regel('Niet verwerkte bronnen: '+str(record['summary']['mislukt']))
    sources=record.get('source_files') or list(record.get('sources_sha256',{}))
    layout.titel('Geselecteerde bronnen',size=13)
    layout.tabel([('Bestand',760)],[[Path(name).name] for name in sources])
    with pymupdf.open(target) as original:notice.insert_pdf(original)
    temporary=target.with_name(target.name+'.notice.tmp')
    try:notice.save(temporary,garbage=4,deflate=True)
    finally:notice.close()
    replace_retry(temporary,target)


def deliver_outputs(project,run,record,artifacts,state,cancel):
    """Publish only verified outputs from this job; never overwrite an earlier delivery."""
    destination=project/'Controle/PDFCONTROL/Rapoarte'
    if not destination.resolve().is_relative_to(project):raise ValueError('Destinatia rapoartelor iese din proiect.')
    destination.mkdir(parents=True,exist_ok=True)
    folder=destination/(record['operation']+'_'+record['job_id']+('_PARTIAL' if state=='partial' else ''))
    staging=destination/('.delivery-'+uuid.uuid4().hex)
    if folder.exists():raise ValueError('Destinatia acestui job exista deja; nu suprascriu raportul anterior.')
    staging.mkdir()
    delivered=[];mapping={}
    try:
        for item in artifacts:
            if cancel():raise InterruptedError('Anulat inainte de livrarea rapoartelor.')
            source=Path(item['path']).resolve()
            if not source.is_relative_to(run.resolve()):raise ValueError('Artefact in afara jobului.')
            rel=source.relative_to(run.resolve());target=staging/rel
            target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
            fingerprint=sha(source)
            if sha(target)!=fingerprint:raise ValueError('Copie raport invalida.')
            if state=='partial' and str(source)==str(Path(record.get('report','')).resolve()):partial_report_notice(target,record)
            import pymupdf
            with pymupdf.open(target) as pdf:pages=len(pdf)
            mapping[str(source)]=str(folder/rel)
            delivered.append(dict(item,path=str(folder/rel),pages=pages,bytes=target.stat().st_size,sha256=sha(target),engine_output_sha256=fingerprint,job_id=record['job_id']))
        source_manifest=record['sources_sha256']
        if record.get('parent_job'):
            source_manifest=read_record(job_file(project,record['parent_job'])).get('sources_sha256',{})
        atomic(staging/'MANIFEST.json',{'project':record['project'],'job_id':record['job_id'],'operation':record['operation'],'status':state,
            'sources_sha256':source_manifest,'engine_fingerprint':record.get('engine_fingerprint'),'catalogue':record.get('catalogue'),'limitations':record.get('limitations',[]),'artifacts':delivered,'transfer_approved':False})
        if cancel():raise InterruptedError('Anulat inainte de livrarea rapoartelor.')
        for attempt in range(60):
            if cancel():raise InterruptedError('Anulat inainte de livrarea rapoartelor.')
            try:os.replace(staging,folder);break
            except PermissionError:
                if attempt==59:raise
                time.sleep(.05)
    finally:
        if staging.exists() and staging.parent.resolve()==destination.resolve():shutil.rmtree(staging)
    original=record.get('report');record['original_report']=original
    if original:record['report']=mapping.get(str(Path(original).resolve()),original)
    if isinstance(record.get('report_info'),dict):record['report_info']=dict(record['report_info'],pad=record['report'],paginas=next((item['pages'] for item in delivered if item['path']==record['report']),record['report_info'].get('paginas')))
    if isinstance(record.get('report_info'),dict):
        info=record['report_info']
        for report in info.get('reports_by_status',{}).values():
            report['pad']=mapping.get(str(Path(report['pad']).resolve()),report['pad'])
    if record.get('differences_report'):record['differences_report']=mapping.get(str(Path(record['differences_report']).resolve()),record['differences_report'])
    record.update(delivery_folder=str(folder),delivery_manifest=str(folder/'MANIFEST.json'),delivery_verified=True,
                  source_count=len(source_manifest),source_files=list(source_manifest))
    return delivered


def public_record(record,offset=0):
    # The full source/engine manifests remain on disk; polling must not exhaust model context.
    value={k:v for k,v in record.items() if k not in {'files','groups','sources_sha256','engine_sha256','artifacts'}}
    if record.get('status') not in {'done','partial'}:
        for key in ('report','differences_report','original_report','report_info','delivery_folder','delivery_manifest'):value.pop(key,None)
    value['source_count']=record.get('source_count',len(record.get('sources_sha256',{})))
    outputs=record.get('artifacts',[]);value['artifact_total']=len(outputs);value['artifacts']=outputs[offset:offset+20]
    value['next_artifact_offset']=offset+20 if offset+20<len(outputs) else None
    return value

def process_alive(pid):
    if sys.platform=='win32':
        import ctypes
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.OpenProcess.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];kernel.OpenProcess.restype=ctypes.c_void_p
        handle=kernel.OpenProcess(0x1000,0,pid)
        if not handle:return ctypes.get_last_error()==5  # access denied is unknown, not proof of death
        try:
            code=ctypes.c_ulong();kernel.GetExitCodeProcess.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_ulong)]
            return not kernel.GetExitCodeProcess(handle,ctypes.byref(code)) or code.value==259
        finally:
            kernel.CloseHandle.argtypes=[ctypes.c_void_p];kernel.CloseHandle(handle)
    try:os.kill(pid,0);return True
    except ProcessLookupError:return False
    except PermissionError:return True

# ---- 1.28.0: compact read-only tools over the job's real engine outputs -------------------------------------------
BRIDGE_VERSION='2.3.1'
FACTORIES=('soest','alphen','veenoord','lelystad')
JOB_ID={'type':'string','pattern':'^[a-f0-9]{32}$'}
OFFSET={'type':'integer','minimum':0}
TOOLS.extend([
    tool('pdfcontrol_job_summary','Rezumat compact al unui job: stare, contori, livrare verificata, rapoarte. Prefera-l citirii resultaten.json.',
         {'project':SCHEMA_PROJECT,'job_id':JOB_ID},['project','job_id']),
    tool('pdfcontrol_job_findings','Constatari reale ale unui job, paginate (offset, filter, max_chars). Dupa job_summary.',
         {'project':SCHEMA_PROJECT,'job_id':JOB_ID,'offset':OFFSET,'filter':{'type':'string','maxLength':80},
          'max_chars':{'type':'integer','minimum':500,'maximum':12000}},['project','job_id']),
    tool('pdfcontrol_list_projects','Proiectele din radacina (cele noi primele), paginat.',{'offset':OFFSET},[]),
    tool('pdfcontrol_catalogue_status','Catalog confirmat si reguli FAST ale unei fabrici (doar citire); optional project, article.',
         {'factory':{'type':'string','enum':list(FACTORIES)},'project':SCHEMA_PROJECT,'article':{'type':'string','maxLength':120}},['factory'])])
TOOLS.append(tool('pdfcontrol_review_report','Maak een lokaal beoordelings-PDF: volledige bronbladen, kleine marge-etiketten. Geen nieuwe controle of goedkeuring.',
    {'project':SCHEMA_PROJECT,'files':{'type':'array','items':{'type':'string'},'minItems':1,'maxItems':100},
     'findings':{'type':'array','maxItems':1000,'items':{'type':'object','additionalProperties':False,
       'properties':{'file':{'type':'string'},'page':{'type':'integer','minimum':1},'article':{'type':'string'},
        'message':{'type':'string'},'severity':{'type':'string','enum':['FOUT','CONTROLEREN','WAARSCHUWING','OK']},
        'bbox':{'type':'array','items':{'type':'number'},'minItems':4,'maxItems':4,'description':'Ongeroteerde PDF-coordinaten; niet raden.'}},
       'required':['file','page','message']}}},['project','files','findings'],False))

NEW_READ_TOOLS={'pdfcontrol_job_summary','pdfcontrol_job_findings','pdfcontrol_list_projects','pdfcontrol_catalogue_status'}
FINDINGS_DEFAULT_CHARS=6000

def check_arguments(name,args):
    definition=next(t for t in TOOLS if t['name']==name)
    if not isinstance(args,dict) or set(args)-set(definition['inputSchema']['properties']) or any(k not in args for k in definition['inputSchema']['required']):
        raise ValueError('Argumente neacceptate sau obligatorii lipsa.')

def page_offset(args):
    offset=args.get('offset',0)
    if type(offset) is not int or offset<0:raise ValueError('Offset invalid.')
    return offset

def engine_module(name):
    """Load an ORIGINAL engine module read-only from the package (None when unavailable)."""
    file=APP/(name+'.py')
    if not file.is_file():return None
    if name in sys.modules:return sys.modules[name]
    added=str(APP) not in sys.path
    if added:sys.path.insert(0,str(APP))
    try:
        with contextlib.redirect_stdout(sys.stderr):return importlib.import_module(name)
    except Exception:return None
    finally:
        if added and str(APP) in sys.path:sys.path.remove(str(APP))

def clip(value,limit):
    text=str(value if value is not None else '')
    return text if len(text)<=limit else text[:limit-1]+'\u2026'

def live_record(path):
    record=read_record(path)
    pid=path.parent/'worker.pid'
    if record.get('status') in {'pending','running'} and pid.is_file():
        try:alive=process_alive(int(pid.read_text(encoding='ascii')))
        except (ValueError,OSError):alive=True
        if not alive:
            record=read_record(path)
            if record.get('status') in {'pending','running'}:
                record.update(status='failed',error='Procesul motorului s-a oprit neasteptat; rezultatele nu sunt confirmate.')
    return record

def job_results(project,record,folder):
    """The job's own engine output (resultaten.json / vergelijking.json), confined to the project; None when absent."""
    for candidate in (record.get('results'),str(folder/'engine/checked/resultaten.json')):
        if not candidate:continue
        try:target=Path(candidate).resolve()
        except (OSError,ValueError):continue
        if target.is_file() and target.is_relative_to(project) and target.stat().st_size<=60*1024*1024:
            try:return target,json.loads(target.read_text(encoding='utf-8-sig'))
            except (OSError,ValueError):return None,None
    return None,None

def silent_checks(folder):
    file=folder/'stille_fouten.json'
    try:data=json.loads(file.read_text(encoding='utf-8-sig')) if file.is_file() and file.stat().st_size<=5*1024*1024 else {}
    except (OSError,ValueError):return []
    return [x for x in data.get('items',[]) if isinstance(x,dict)] if isinstance(data,dict) else []

def flatten_findings(data,silent):
    """Findings exactly as the engine wrote them (bevindingen, non-OK article rows, drawing status), plus silent check failures."""
    items=[]
    drawings=data.get('tekeningen') if isinstance(data,dict) else None
    for drawing in drawings if isinstance(drawings,list) else []:
        if not isinstance(drawing,dict):continue
        name=clip(drawing.get('bestand',''),120)
        state=drawing.get('tekeningstatus')
        if isinstance(state,dict) and state.get('ok') is False:
            items.append({'file':name,'code':'TEKENINGSTATUS','sev':'FOUT','art':'','text':clip(state.get('tekst',''),240)})
        for finding in drawing.get('bevindingen') or []:
            if isinstance(finding,dict):
                items.append({'file':name,'code':clip(finding.get('code',''),60),'sev':clip(finding.get('ernst',''),20),
                              'art':clip(finding.get('artikel',''),80),'text':clip(finding.get('tekst',''),300)})
        for row in drawing.get('artikelen') or []:
            if isinstance(row,dict) and str(row.get('status','OK')).upper() not in {'OK',''}:
                items.append({'file':name,'code':'ARTIKEL_'+clip(row.get('status',''),24).upper(),'sev':'','art':clip(row.get('omschrijving',''),80),
                              'text':clip(row.get('note',''),240)})
    for fault in silent:
        items.append({'file':clip(fault.get('blad',''),120),'code':'SILENT_'+clip(fault.get('waar',''),40),'sev':'SILENT','art':'',
                      'text':clip('%s: %s'%(fault.get('soort',''),fault.get('boodschap','')),240)})
    return items

def project_factory(number):
    """Factory explicitly confirmed in project-state.json (same rule as the engine's catalogus_voor_project; never inferred)."""
    state=PROJECTS/number/'Controle/PDFCONTROL/project-state.json'
    try:
        data=json.loads(state.read_text(encoding='utf-8-sig')) if state.is_file() and state.stat().st_size<=1024*1024 else None
    except (OSError,ValueError):return None
    if not isinstance(data,dict) or str(data.get('project',''))!=number:return None
    if 'destinations' in data:
        choices=data['destinations']
        if not isinstance(choices,list) or len(choices)!=1 or not isinstance(choices[0],dict):return None
        value=choices[0].get('factory','')
    else:value=data.get('factory','')
    value=str(value).casefold().strip()
    value=value[4:] if value.startswith('mbs ') else value
    return value if value in FACTORIES else None

def job_summary(args):
    project=project_path(args['project']);path=job_file(project,args['job_id']);record=live_record(path);status=record.get('status')
    done=status in {'done','partial'}
    value={'job_id':args['job_id'],'project':args['project'],'operation':record.get('operation'),'status':status,
           'delivery_verified':bool(record.get('delivery_verified')),'manual_review_required':True,'transfer_approved':False}
    if isinstance(record.get('progress'),dict):value['phase']=record['progress'].get('phase')
    if record.get('error'):value['error']=clip(record['error'],300)
    value['source_count']=record.get('source_count',len(record.get('sources_sha256',{})))
    if record.get('factory'):value['factory']=record['factory']
    if isinstance(record.get('catalogue'),dict):value['catalogue']={k:record['catalogue'].get(k) for k in ('available','factory')}
    if record.get('limitation_codes'):value['limitation_codes']=record['limitation_codes']
    if record.get('limitations'):value['limitations']=[clip(x,200) for x in record['limitations'][:3]]
    for key in ('summary','pair_summary'):
        if isinstance(record.get(key),dict):value[key]=record[key]
    if done:
        reports=record.get('report_info',{}).get('reports_by_status',{})
        if reports:value['reports_by_status']=reports
        for key in ('report','differences_report','delivery_folder','delivery_manifest'):
            if record.get(key):value[key]=record[key]
        outputs=[a.get('path') if isinstance(a,dict) else a for a in record.get('artifacts',[])]
        value['artifact_total']=len(outputs);value['artifacts']=outputs[:5]
        if len(outputs)>5:value['more_artifacts']='pdfcontrol_job_status cu artifact_offset'
    target,data=job_results(project,record,path.parent)
    silent=silent_checks(path.parent)
    if silent:value['silent_checks']=len(silent)
    if isinstance(data,dict) and isinstance(data.get('tekeningen'),list):
        items=flatten_findings(data,silent);drawings=[d for d in data['tekeningen'] if isinstance(d,dict)]
        counters={'drawings':len(drawings),'findings':len(items),
                  'by_drawing_status':dict(sorted(Counter(str(d.get('status','')) for d in drawings).items())),
                  'by_severity':dict(sorted(Counter(i['sev'] or '-' for i in items).items())),
                  'top_codes':dict(Counter(i['code'] for i in items).most_common(8))}
        module=engine_module('mbs_tekeningstatus')
        if module is not None:
            try:
                groups,deviations=module.samenvatting(drawings)
                counters['drawing_status']={'checked':sum(g['totaal'] for g in groups.values()),'not_final':sum(g['niet_definitief'] for g in groups.values()),
                                            'not_final_files':[d[2] for d in deviations[:5]]}
            except Exception:pass
        value['counters']=counters;value['findings_total']=len(items)
        if items:value['next']='pdfcontrol_job_findings (filter pentru cod/fisier/articol)'
    elif isinstance(data,dict):
        sheets=data.get('bladen')
        value['counters']={'compare_sheets':len(sheets) if isinstance(sheets,list) else None,'compare_status':data.get('status')}
        value['note']='Compararea nu are lista de constatari: foloseste PDF-urile din report/differences_report.'
    elif done:value['note']='Nu exista resultaten.json pentru acest job; nu declar constatari.'
    return value

def job_findings(args):
    project=project_path(args['project']);path=job_file(project,args['job_id']);record=live_record(path);status=record.get('status')
    offset=page_offset(args);budget=args.get('max_chars',FINDINGS_DEFAULT_CHARS)
    if type(budget) is not int or not 500<=budget<=12000:raise ValueError('max_chars trebuie intre 500 si 12000.')
    needle=args.get('filter','')
    if not isinstance(needle,str) or len(needle)>80:raise ValueError('filter invalid.')
    value={'job_id':args['job_id'],'status':status,'offset':offset}
    if status in {'pending','running'}:
        value.update(total=0,items=[],next_offset=None,note='Jobul nu s-a terminat; foloseste pdfcontrol_job_status.');return value
    target,data=job_results(project,record,path.parent);silent=silent_checks(path.parent)
    if not isinstance(data,dict) or not isinstance(data.get('tekeningen'),list):
        value.update(total=len(silent),items=[],next_offset=None,
                     note='Jobul nu are resultaten.json cu desene; nu exista constatari de listat. Rapoartele PDF raman sursa.' if not silent else 'Doar controale oprite silentios.')
        if not silent:return value
        data={}
    items=flatten_findings(data,silent);words=needle.casefold().split()
    matched=[i for i in items if all(w in ' '.join(i.values()).casefold() for w in words)]
    page=[];size=0;limit=max(budget-400,100)
    for item in matched[offset:]:
        cost=len(json.dumps(item,ensure_ascii=False))+1
        if page and size+cost>limit:break
        page.append(item);size+=cost
    end=offset+len(page)
    value.update(total=len(items),matched=len(matched),returned=len(page),items=page,next_offset=end if end<len(matched) else None)
    if silent:value['silent_checks']=len(silent)
    if page and value['next_offset'] is not None:value['note']='Urmatoarea pagina: offset=next_offset (acelasi filter).'
    return value

def list_projects(args):
    offset=page_offset(args)
    names=sorted((p.name for p in PROJECTS.iterdir() if re.fullmatch(r'[0-9]{6}',p.name) and p.is_dir() and not p.is_symlink()),reverse=True) if PROJECTS.is_dir() else []
    items=[]
    for name in names[offset:offset+50]:
        jobs=PROJECTS/name/'Controle/Octop-PDFCONTROL'
        count=sum(1 for c in jobs.iterdir() if re.fullmatch('[a-f0-9]{32}',c.name)) if jobs.is_dir() and not jobs.is_symlink() else 0
        items.append({'project':name,'jobs':count,'factory':project_factory(name)})
    end=offset+len(items)
    return {'total':len(names),'offset':offset,'items':items,'next_offset':end if end<len(names) else None,
            'note':'factory = confirmata in project-state.json (null = neconfirmata; nu o deduce).'}

def fast_rules_status(factory):
    file=PACKAGE.parent/'fast-import-rules.json'
    try:data=json.loads(file.read_text(encoding='utf-8-sig')) if file.is_file() and file.stat().st_size<=1024*1024 else None
    except (OSError,ValueError):return {'available':False,'error':'fast-import-rules.json ilizibil'}
    if not isinstance(data,dict):return {'available':False}
    rules=[r for r in data.get('rules',[]) if isinstance(r,dict) and r.get('factory')==factory]
    articles=[str(r.get('article','')) for r in rules]
    supported=all(r.get('calculation')=='pir_area_as_fast_length' and r.get('units_per_metre')==1000 and r.get('rounding')=='half_down' for r in rules)
    unique=len(articles)==len(set(articles))
    return {'available':True,'rules':len(rules),'articles':articles[:20],'supported':supported,'unambiguous':unique,'ready':bool(rules) and supported and unique}

def catalogue_status(args):
    factory=args['factory']
    if factory not in FACTORIES:raise ValueError('Fabrica invalida.')
    value={'factory':factory,'catalogue':{'available':False},'fast_rules':fast_rules_status(factory),
           'note':'Doar citire. Fabrica se confirma per proiect (project-state.json); acest tool nu o confirma si nu o deduce.'}
    folder=APP/'data_lokaal';snapshot=folder/('catalogus_'+factory+'.json');module=engine_module('mbs_artikelcatalogus');catalogue=None
    if snapshot.is_file():
        try:
            data=json.loads(snapshot.read_text(encoding='utf-8-sig'))
            if data.get('factory')!=factory:raise ValueError('snapshot de alta fabrica')
            records=data['records'];catalogue=module.Catalogus(data) if module is not None else None
            info={'available':True,'records':len(records),'import_records':sum(1 for r in records if r.get('category')=='import'),
                  'excluded_rows':len(data.get('excluded_rows',[])),'source_sha256':clip(data.get('source_sha256',''),16)}
            if catalogue is not None:info.update(import_codes=len(catalogue.by_code),conflict_codes=len(catalogue.conflicts))
            registry=folder/'catalogues_registry.json'
            try:stamp=data.get('verified_at') or json.loads(registry.read_text(encoding='utf-8-sig')).get(factory,{}).get('verified_at')
            except (OSError,ValueError,AttributeError):stamp=data.get('verified_at')
            info['verified_at']=stamp
            source=Path(str(data.get('source','')))
            info['source_matches']=(sha(source)==data.get('source_sha256')) if data.get('source') and source.is_file() else None
            if info['source_matches'] is False:info['warning']='Sursa XLSX s-a schimbat; reconstruieste snapshotul inainte de folosire.'
            value['catalogue']=info
        except (OSError,ValueError,KeyError,TypeError,AttributeError) as error:
            value['catalogue']={'available':False,'error':clip(error,160)}
    if 'project' in args:
        project_path(args['project']);confirmed=project_factory(args['project'])
        value['project']={'project':args['project'],'confirmed_factory':confirmed,'matches':confirmed==factory if confirmed else None}
    article=args.get('article')
    if article is not None:
        if not isinstance(article,str) or not article.strip() or len(article)>120:raise ValueError('article invalid.')
        if catalogue is None:value['lookup']={'status':'catalog_indisponibil','note':'Nu valida denumirea fara catalog.'}
        else:
            found=catalogue.zoek(article,factory)
            brief=lambda r:{'code':r['code'],'description':clip(r['description'],100),'unit':r['fields'].get('eenheid') or r['fields'].get('verkoopeenheid')}
            value['lookup']={'status':found['status'],'normalisation_allowed':found['normalisatie_toegestaan'],'base_name':clip(found.get('basisnaam',''),100),
                             'matches':[brief(r) for r in found['matches'][:5]],'candidates':[brief(r) for r in found['candidates'][:5]],
                             'physical_equivalence_verified':False}
    return value

def model_status(full):
    """What the model sees: no PIDs, trace/adapter/package/python/executable paths. Diagnostics stay local."""
    ocr=full.get('ocr') if isinstance(full.get('ocr'),dict) else {}
    required=ocr.get('required_languages',['eng','nld']);present=set(ocr.get('languages',[]))
    shown={'available':bool(ocr.get('available')),'required_languages':required,'missing_languages':[l for l in required if l not in present]}
    if ocr.get('error'):shown['error']=clip(str(ocr['error']).replace(str(PACKAGE),'<package>').replace(str(Path.home()),'~'),160)
    return {'ready':bool(ocr.get('available')) and PROJECTS.is_dir(),'bridge_version':full['bridge_version'],'checked_at_utc':full['checked_at_utc'],
            'projects_root':full['projects_root'],'projects_root_exists':full['projects_root_exists'],'ocr':shown,
            'workflows':full['workflows'],'reports':full['reports'],'note':full['note']}

def local_diagnostics():
    """Full status for local troubleshooting (--self-test and runtime/octop_status_diagnostic.json); never sent to the model."""
    full=_read_tool('pdfcontrol_status',{})
    full.update(bridge_version=BRIDGE_VERSION,workflows=list(OPERATIONS),reports='PDF with marked drawings',engine_manifest=str(APP/'localchat_engine_manifest.json'))
    return full

_wrapped_run_tool=None
def run_tool(name,args):
    if name=='pdfcontrol_live_status':name='pdfcontrol_status'
    if name in NEW_READ_TOOLS:
        check_arguments(name,args)
        return {'pdfcontrol_job_summary':job_summary,'pdfcontrol_job_findings':job_findings,'pdfcontrol_list_projects':list_projects,
                'pdfcontrol_catalogue_status':catalogue_status}[name](args)
    if name=='pdfcontrol_status':
        check_arguments(name,args)
        full=local_diagnostics()
        try:
            target=PACKAGE/'runtime/octop_status_diagnostic.json';target.parent.mkdir(parents=True,exist_ok=True);atomic(target,full)
        except OSError:pass
        return model_status(full)
    if name not in OPERATIONS and name not in {'pdfcontrol_job_status','pdfcontrol_cancel_job'}:
        return _read_tool(name,args)
    definition=next(t for t in TOOLS if t['name']==name)
    if not isinstance(args,dict) or set(args)-set(definition['inputSchema']['properties']) or any(k not in args for k in definition['inputSchema']['required']):
        raise ValueError('Argumente neacceptate sau obligatorii lipsa.')
    project=project_path(args['project'])
    if name in {'pdfcontrol_job_status','pdfcontrol_cancel_job'}:
        path=job_file(project,args['job_id'])
        if name=='pdfcontrol_cancel_job':
            record=read_record(path)
            if record['status'] in {'pending','running'}:(path.parent/'cancel.request').touch()
            return {'job_id':args['job_id'],'cancel_requested':record['status'] in {'pending','running'},'status':record['status']}
        delay=args.get('wait_seconds',10);offset=args.get('artifact_offset',0)
        if type(delay) is not int or not 0<=delay<=20 or type(offset) is not int or offset<0:raise ValueError('Paginare/asteptare invalida.')
        until=time.monotonic()+delay
        while True:
            record=live_record(path)
            if record['status'] not in {'pending','running'} or time.monotonic()>=until:break
            time.sleep(.25)
        return public_record(record,offset)
    operation=OPERATIONS[name]
    factory=args.get('factory')
    if factory is not None and factory not in {'soest','alphen','veenoord','lelystad'}:raise ValueError('Fabrica invalida.')
    include=args.get('include_drawings',True)
    if type(include) is not bool:raise ValueError('include_drawings trebuie boolean.')
    report_type=args.get('report_type','general')
    if report_type not in {'general','production'}:raise ValueError('Tip de raport invalid.')
    if operation=='report':
        previous=job_file(project,args['job_id']);parent=read_record(previous)
        if parent.get('status') not in {'done','partial'} or not (previous.parent/'engine/checked/resultaten.json').is_file():
            raise ValueError('Raportul necesita un job de control terminat, cu rezultate disponibile.')
        files=[];groups={};hashes={};parent_job=args['job_id']
    else:
        groups={key:args[key] for key in ('old_files','new_files')} if operation=='compare' else {'files':args['files']}
        hashes={};files=[]
        for key,names in groups.items():
            paths=selected_sources(project,names)
            if len({p.name.casefold() for p in paths})!=len(paths):raise ValueError('Nume PDF duplicate in acelasi lot; separa loturile.')
            for rel,path in zip(names,paths):hashes[rel]=sha(path)
            files+=names
        parent_job=None
    load_portable(require_ocr=operation in {'check','workflow'})
    identifier=uuid.uuid4().hex;run=project/'Controle/Octop-PDFCONTROL'/identifier
    if not run.parent.resolve().is_relative_to(project):raise ValueError('Folderul Controle iese din proiect.')
    run.mkdir(parents=True)
    record={'project':args['project'],'job_id':identifier,'operation':operation,'status':'pending','files':files,'groups':groups,
            'sources_sha256':hashes,'factory':factory,'include_drawings':include,'report_type':report_type,'parent_job':parent_job,'transfer_approved':False,'run_folder':str(run)}
    atomic(run/'job.json',record)
    env=dict(os.environ,PDFCONTROL_PACKAGE=str(PACKAGE),PDFCONTROL_PROJECTS_ROOT=str(PROJECTS),PDFCONTROL_PRODUCTIE_ROOT=str(PROJECTS))
    try:
        with (run/'worker.log').open('ab') as log:
            process=subprocess.Popen([sys.executable,'-I','-B',str(Path(__file__).resolve()),'--worker',args['project'],identifier],stdout=log,stderr=log,stdin=subprocess.DEVNULL,env=env,
                             creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            (run/'worker.pid').write_text(str(process.pid),encoding='ascii')
    except OSError as error:
        record.update(status='failed',error=str(error));atomic(run/'job.json',record);raise
    return public_record(record)

def worker(number,identifier):
    project=project_path(number);record_path=job_file(project,identifier);run=record_path.parent
    record=read_record(record_path);cancel=lambda:(run/'cancel.request').exists()
    def progress(phase,current=0,total=0,item=''):
        record['progress']={'phase':str(phase),'current':current,'total':total,'item':str(item)};atomic(record_path,record)
        if cancel():raise InterruptedError('Anulat de utilizator.')
    def verify_sources():
        return all(sha(within(project,name))==value for name,value in record['sources_sha256'].items())
    def pdf_artifacts():
        import pymupdf
        files=sorted(run.rglob('*.pdf'),key=lambda p:(p.name!='RAPPORT.pdf',p.name not in {'RAPPORT_NIET_OK.pdf','RAPPORT_CONTROLEREN.pdf'},p.name!='Vergelijking_OUD_NIEUW.pdf',str(p)))
        artifacts=[]
        for path in files:
            rel=path.relative_to(run)
            if any(part in {'bronnen','OUD','NIEUW'} for part in rel.parts):continue
            if rel.parts[:2]==('engine','PDF_NOU') and path.name.casefold() in {Path(n).name.casefold() for n in record['files']}:continue
            if not path.resolve().is_relative_to(run):raise ValueError('Artefact in afara lucrarii.')
            with pymupdf.open(path) as doc:
                if not len(doc):raise ValueError('PDF fara pagini: '+str(path))
                artifacts.append({'path':str(path),'pages':len(doc),'bytes':path.stat().st_size})
        return artifacts
    try:
        if record['project']!=number or record['job_id']!=identifier:raise ValueError('Identitate job invalida.')
        record.update(status='running',started=time.time());progress('engine_snapshot')
        load_portable(require_ocr=record['operation'] in {'check','workflow'})
        engine=run/'engine';engine.mkdir();manifest={}
        for path in APP.iterdir():
            if path.is_file() and (path.name in {'bureaus.json','bureaus_prive.json','mbs_artikelnamen.json','mbs_catalogus.json','kennisbank.json','lower_right_ignored_labels.json','localchat_engine_manifest.json'} or path.suffix=='.py' and (path.name.startswith('mbs_') or path.name=='leer_van_tekenfouten.py')):
                shutil.copy2(path,engine/path.name);manifest[path.name]=sha(engine/path.name)
        for name in ('catalogus_soest.json','catalogus_alphen.json','catalogus_veenoord.json',
                     'catalogus_lelystad.json','bevestigde_maatvoering.json'):
            source=APP/'data_lokaal'/name
            if source.is_file():
                target=engine/'data_lokaal'/name;target.parent.mkdir(exist_ok=True);shutil.copy2(source,target)
                if sha(source)!=sha(target):raise ValueError(f'Copie de date locale invalida: {name}')
                manifest['data_lokaal/'+name]=sha(target)
        if record.get('factory'):
            context=run/'catalog_context';context_state=context/number/'Controle/PDFCONTROL/project-state.json'
            context_state.parent.mkdir(parents=True);atomic(context_state,{'project':number,'factory':record['factory']})
            approval_relative = 'Controle/PDFCONTROL/catalogue-approvals.json'
            approvals = project / approval_relative
            if approvals.is_file():
                approvals = within(project, approval_relative)
                if approvals.stat().st_size > 1024 * 1024:
                    raise ValueError('Bestand met projectgoedkeuringen is te groot.')
                snapshot = context_state.with_name(approvals.name)
                shutil.copy2(approvals, snapshot)
                if sha(approvals) != sha(snapshot):
                    raise ValueError('Projectgoedkeuringen gewijzigd tijdens kopiëren.')
                manifest['catalog_context/catalogue-approvals.json'] = sha(snapshot)
            os.environ['PDFCONTROL_PRODUCTIE_ROOT']=str(context)
        record['engine_sha256']=manifest;atomic(run/'ENGINE.json',manifest);record['engine_manifest']=str(run/'ENGINE.json');record['engine_fingerprint']=hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest();sys.path.insert(0,str(engine))
        inp=engine/'PDF_NOU';inp.mkdir()
        for group,names in record.get('groups',{}).items():
            dest=engine/('OUD' if group=='old_files' else 'NIEUW') if record['operation']=='compare' else inp
            dest.mkdir(exist_ok=True)
            for name in names:
                progress('copy_sources',item=name);source=within(project,name)
                if sha(source)!=record['sources_sha256'][name]:raise ValueError('Sursa s-a schimbat: '+name)
                shutil.copy2(source,dest/source.name)
                if sha(dest/source.name)!=record['sources_sha256'][name]:raise ValueError('Copie invalida: '+name)
        operation=record['operation'];partial=False
        if operation in {'extract','pairs','workflow'}:
            import mbs_webapp as legacy
            actions=[];unresolved=[];stamped_unknown=[]
            for phase in (['bundel','los'] if operation in {'extract','workflow'} else ['los']):
                progress('extract' if phase=='bundel' else 'pairs')
                plan=legacy.plan_wapening(str(inp),stop=cancel,fase=phase,prefix='')
                for step in plan:
                    progress('pairs',step.get('nummer',0),step.get('totaal',0),step.get('vorm',''))
                    kind=step['soort'];entry=dict(step)
                    if kind in {'extract','kopie'}:
                        target=(inp/step['doel']).resolve();source=(inp/step['bron']).resolve()
                        if target.parent!=inp or source.parent!=inp:raise ValueError('Cale nepermisa in planul motorului.')
                        created=legacy.schrijf_pagina(str(source),step['pagina'],str(target)) if kind=='extract' else legacy.kopieer_als_nieuw(str(source),str(target))
                        entry.update(created=created,output=str(target),source_sha256=sha(source))
                    actions.append(entry)
                    if kind=='onbevestigd':stamped_unknown.append(entry)
                if phase=='los':unresolved=[s for s in plan if s['soort'] not in {'aanwezig','kopie','extract'}]
            unresolved.extend(stamped_unknown)
            if not actions:unresolved=[{'vorm':'(lot)','soort':'nerecunoscut','reden':'Motorul nu a identificat planse/perechi. Verificare manuala necesara.'}]
            record['pair_summary']={'created':sum(bool(s.get('created')) for s in actions),'unresolved':len(unresolved)}
            atomic(run/'PROVENIENTA.json',{'actions':actions,'unresolved':unresolved,'engine_sha256':manifest})
            record['provenance']=str(run/'PROVENIENTA.json');partial=bool(unresolved)
            # PDF summary supplements the original split/copy engine; it never invents engineering findings.
            import pymupdf
            import mbs_rapport as report_layout
            doc=pymupdf.open();layout=report_layout.Blad(doc,'PDFCONTROL - Extract / V-W')
            layout.titel('Extract / V-W | '+number)
            layout.regel('Original engine | Sources unchanged | Manual review required')
            layout.regel('Created: '+str(record['pair_summary']['created'])+' | Unresolved: '+str(len(unresolved)))
            rows=[[str(item.get('vorm','')),str(item['soort']),str(item.get('bron','')),str(item.get('doel',''))] for item in actions]
            layout.tabel([('Drawing',190),('Action',90),('Source',240),('Output',250)],rows)
            if unresolved:
                layout.titel('Manual review',size=13)
                layout.tabel([('Drawing',250),('Missing / reason',520)],[[str(item.get('vorm','')),str(item.get('gezocht',item.get('reden','')))] for item in unresolved])
            doc.save(run/'RAPPORT_PERECHI.pdf',garbage=4,deflate=True);doc.close()
            record['report']=str(run/'RAPPORT_PERECHI.pdf')
        if operation in {'check','workflow'}:
            import mbs_artikelcatalogus
            try:
                catalogue=mbs_artikelcatalogus.catalogus_voor_project(number)
                record['catalogue']={'available':catalogue is not None,'factory':catalogue.data['factory'] if catalogue else record.get('factory'),
                    'source_sha256':catalogue.data.get('source_sha256') if catalogue else None}
                if catalogue is None:
                    record['limitation_codes']=['factory_catalogue_unavailable']
                    record.setdefault('limitations',[]).append('Catalogul fabricii nu este confirmat sau disponibil. Controlul PDF nu valideaza complet denumirile fata de catalog.');partial=True
            except (OSError,ValueError,KeyError,TypeError) as error:
                record['catalogue']={'available':False,'factory':record.get('factory'),'error':str(error)}
                record['limitation_codes']=['factory_catalogue_invalid']
                record.setdefault('limitations',[]).append('Catalogul fabricii nu poate fi validat: '+str(error));partial=True
            import mbs_pdf_checker_pdfcontrol as checker
            selected=None
            if operation=='workflow':
                import mbs_webapp as legacy
                selected=[p.name for p in inp.glob('*.pdf') if re.search(r'_[VW]\.pdf$',p.name,re.I)]
                if not selected:raise ValueError('Nu au fost identificate planse V/W; nu declar controlul complet.')
            summary=checker.process_folder(str(inp),interactief=False,stop_check=cancel,voortgang=lambda *a:progress('check',item=str(a)),bestanden=selected)
            try:
                import mbs_stille_fouten as quiet_checks
                quiet=quiet_checks.alles()
                if quiet:
                    atomic(run/'stille_fouten.json',{'count':len(quiet),'items':quiet[:2000]});record['silent_checks']=len(quiet)
                    record.setdefault('limitation_codes',[]).append('silent_checks')
                    record.setdefault('limitations',[]).append('%d controale s-au oprit silentios (motorul a continuat); acolo nu s-a controlat. Vezi pdfcontrol_job_findings cu filter SILENT.'%len(quiet))
            except Exception:traceback.print_exc()
            progress('report');results=engine/'checked/resultaten.json'
            if not results.is_file():raise ValueError('Motorul nu a produs resultaten.json.')
            import mbs_rapport
            if record.get('report_type')=='production':
                from mbs_dimension_report import generate
                info=generate(mbs_rapport.laad().get('tekeningen',[]), run/'Productiecontrolerapport.pdf',
                              archived=operation=='report')
                if not info.get('pad'):
                    raise ValueError('Geen volledige gecontroleerde bronbladen voor het productiecontrolerapport.')
            else:
                info=mbs_rapport.genereer(uit_pad=str(run/'RAPPORT.pdf'),tekeningen_bijvoegen=record['include_drawings'],alleen_problemen=False,voortgang=lambda *a:progress('report',item=str(a)))
            record.update(summary=summary,results=str(results),report=info['pad'],report_info=info)
            partial=partial or bool(summary.get('mislukt')) or bool(summary.get('afgebroken')) or summary.get('verwerkt')!=summary.get('totaal')
        elif operation=='compare':
            import mbs_vergelijk as compare
            progress('compare');viewer,_=compare.maak_rapport(voortgang=lambda *a:progress('compare',item=str(a)),stop=cancel)
            folder=Path(viewer).parent;data=json.loads((folder/'vergelijking.json').read_text(encoding='utf-8'))
            if data.get('status')!='complete':raise ValueError('Comparatie incompleta.')
            record.update(report=str(folder/data['exports']['pdf']),differences_report=str(folder/data['exports']['verschillen_pdf']),viewer=viewer,results=str(folder/'vergelijking.json'))
            partial=any(bool(v) for v in data.get('dubbele_ids',{}).values()) if isinstance(data.get('dubbele_ids'),dict) else bool(data.get('dubbele_ids'))
        elif operation=='report':
            previous=job_file(project,record['parent_job']);parent=read_record(previous);previous_results=previous.parent/'engine/checked/resultaten.json'
            before=sha(previous_results)
            import mbs_rapport
            mbs_rapport.CHECKED=str(previous_results.parent);mbs_rapport.GEGEVENS=str(previous_results)
            if record.get('report_type')=='production':
                from mbs_dimension_report import generate
                info=generate(mbs_rapport.laad().get('tekeningen',[]), run/'Productiecontrolerapport.pdf',
                              archived=operation=='report')
                if not info.get('pad'):
                    raise ValueError('Geen volledige gecontroleerde bronbladen voor het productiecontrolerapport.')
            else:
                info=mbs_rapport.genereer(uit_pad=str(run/'RAPPORT.pdf'),tekeningen_bijvoegen=record['include_drawings'],alleen_problemen=False,voortgang=lambda *a:progress('report',item=str(a)))
            if sha(previous_results)!=before:raise ValueError('Rezultatele sursa s-au schimbat.')
            record.update(report=info['pad'],report_info=info,results=str(previous_results))
            partial=parent.get('status')=='partial'
            for key in ('catalogue','limitations','limitation_codes','pair_summary','source_files'):
                if key in parent:record[key]=parent[key]
            record['parent_engine_fingerprint']=parent.get('engine_fingerprint')
        status_reports=record.get('report_info',{}).get('reports_by_status',{})
        missing_drawings=sum(len(entry.get('ontbrekende_bijlagen',[])) for entry in status_reports.values())
        missing_drawings+=len(record.get('report_info',{}).get('ontbrekende_bijlagen',[]))
        if missing_drawings:
            partial=True
            record.setdefault('limitation_codes',[]).append('report_drawings_missing')
            record.setdefault('limitations',[]).append(f'{missing_drawings} gemarkeerde tekeningen konden niet worden bijgevoegd. Zie de afzonderlijke rapporten.')
        progress('validate_outputs')
        if not verify_sources():raise ValueError('O sursa originala s-a schimbat; reverifica lucrarea.')
        artifacts=pdf_artifacts()
        if not artifacts:raise ValueError('Lucrarea nu a produs PDF-uri valide.')
        state='partial' if partial else 'done'
        progress('deliver_reports')
        artifacts=deliver_outputs(project,run,record,artifacts,state,cancel)
        record.update(status=state,artifacts=artifacts,source_unchanged=True,manual_review_required=True,transfer_approved=False,finished=time.time())
    except InterruptedError as error:record.update(status='cancelled',error=str(error),finished=time.time())
    except Exception as error:
        traceback.print_exc();record.update(status='failed',error=str(error),finished=time.time())
    atomic(record_path,record)



def response(message):
    if not isinstance(message,dict):return {'jsonrpc':'2.0','id':None,'error':{'code':-32600,'message':'Invalid request'}}
    if 'id' not in message:return None
    result={'jsonrpc':'2.0','id':message['id']}
    method=message.get('method');params=message.get('params') or {}
    if isinstance(method,str):trace_event(method)
    if message.get('jsonrpc')!='2.0' or not isinstance(method,str) or not isinstance(params,dict):
        result['error']={'code':-32600,'message':'Invalid request'}
        return result
    if method=='initialize':
        offered=params.get('protocolVersion')
        result['result']={'protocolVersion':offered if offered in {'2024-11-05','2025-03-26','2025-06-18','2025-11-25'} else '2025-03-26',
                          'serverInfo':{'name':'pdfcontrol-octop','version':BRIDGE_VERSION},'capabilities':{'tools':{'listChanged':False}}}
    elif method=='ping':result['result']={}
    elif method=='tools/list':result['result']={'tools':TOOLS}
    elif method=='tools/call':
        try:
            value=run_tool(params.get('name'),params.get('arguments',{}))
            result['result']={'content':[{'type':'text','text':json.dumps(value,ensure_ascii=False)}]}
        except Exception as error:
            trace_event('tool_error: '+traceback.format_exc())
            result['result']={'content':[{'type':'text','text':str(error)}],'isError':True}
    else:result['error']={'code':-32601,'message':'Method not found'}
    return result


def main():
    trace_event('process_started')
    if sys.argv[1:]==['--self-test']:
        print(json.dumps(local_diagnostics(),ensure_ascii=False,indent=2));return
    if len(sys.argv)==4 and sys.argv[1]=='--worker':return worker(sys.argv[2],sys.argv[3])
    sys.stdin.reconfigure(encoding='utf-8');sys.stdout.reconfigure(encoding='utf-8')
    for line in sys.stdin:
        try:
            message=json.loads(line)
            value=([response(m) for m in message] if isinstance(message,list) else response(message))
            if isinstance(value,list):value=[r for r in value if r is not None] or None
        except (ValueError,TypeError):
            value={'jsonrpc':'2.0','id':None,'error':{'code':-32700,'message':'Parse error'}}
        if value is not None:print(json.dumps(value,ensure_ascii=False),flush=True)


if __name__=='__main__':main()
