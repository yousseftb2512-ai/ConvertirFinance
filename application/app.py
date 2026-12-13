from __future__ import annotations
import csv, io, re, asyncio, threading
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse, Response, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
import xlsxwriter
from engine import extract_document
from accounts import router, init, reserve
from accounting import TYPES, COLS, extract_accounting, controls

ROOT=Path(__file__).resolve().parent
LIMIT=15*1024*1024
app=FastAPI(title='ConvertirFinance',docs_url=None,redoc_url=None,openapi_url=None)
lock=threading.BoundedSemaphore(1)
init()
app.include_router(router)
@app.middleware('http')
async def protect(request, call_next):
    # Protection d'un service local contre les appels cross-site et DNS rebinding.
    host=request.headers.get('host','').split(':')[0].lower()
    if host not in ('localhost','127.0.0.1','testserver'):
        return JSONResponse({'detail':'Hôte non autorisé.'},status_code=403)
    origin=request.headers.get('origin')
    if origin and origin not in ('http://'+request.headers.get('host',''),'https://'+request.headers.get('host','')):
        return JSONResponse({'detail':'Origine non autorisée.'},status_code=403)
    result=await call_next(request)
    result.headers['Cache-Control']='no-store'; result.headers['X-Content-Type-Options']='nosniff'
    result.headers['Referrer-Policy']='no-referrer'; result.headers['X-Frame-Options']='DENY'
    result.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    return result
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
@app.get('/')
def index(): return FileResponse(ROOT/'static/home.html')
@app.get('/convertir')
def converter(): return FileResponse(ROOT/'static/index.html')
@app.get('/outils-csv')
def outils_csv(): return FileResponse(ROOT/'static/tools-csv.html')
@app.get('/calculatrices')
def calculatrices(): return FileResponse(ROOT/'static/calculatrices.html')
@app.get('/factures')
def factures(): return FileResponse(ROOT/'static/factures.html')
@app.get('/guides')
def guides(): return FileResponse(ROOT/'static/guides.html')

@app.get('/confidentialite')
def confidentialite(): return FileResponse(ROOT/'static/confidentialite.html')
@app.get('/conditions')
def conditions(): return FileResponse(ROOT/'static/conditions.html')
@app.get('/blog')
def blog(): return FileResponse(ROOT/'static/blog.html')

@app.get('/comptabilite')
def comptabilite(): return FileResponse(ROOT/'static/accounting.html')
@app.get('/api/demo-comptable/{kind}')
def demo_comptable(kind:str):
    if kind not in TYPES: raise HTTPException(404,'Document inconnu.')
    return FileResponse(ROOT/'exemples'/f'{kind}_fictif.pdf',media_type='application/pdf')
@app.get('/admin')
def admin_page(): return FileResponse(ROOT/'static/admin.html')
@app.get('/api/demo')
def demo(): return FileResponse(ROOT/'exemples/releve_fictif.pdf',media_type='application/pdf')

async def bounded_body(request,limit):
    body=bytearray()
    async for chunk in request.stream():
        if len(body)+len(chunk)>limit: raise HTTPException(413,'Taille maximale dépassée.')
        body.extend(chunk)
    return bytes(body)

@app.post('/api/extract')
async def extract(request:Request, year:int|None=None):
    if year is not None and not 1900<=year<=2100: raise HTTPException(400,'Année hors limites.')
    if not lock.acquire(blocking=False): raise HTTPException(429,'Une conversion est déjà en cours.')
    try:
        b=await bounded_body(request,LIMIT)
        if not b: raise HTTPException(400,'Fichier vide.')
        if not (b.startswith(b'%PDF-') or b.startswith(b'\xff\xd8\xff') or b.startswith(b'\x89PNG\r\n\x1a\n')): raise HTTPException(400,'Seuls les fichiers PDF, JPEG et PNG sont acceptés.')
        await run_in_threadpool(reserve,request,b)
        try: return await run_in_threadpool(extract_document,b,year)
        except ValueError as e: raise HTTPException(422,str(e))
        except Exception: raise HTTPException(422,'Lecture impossible. Vérifiez le document et l’installation de Tesseract (français + anglais).')
    finally: lock.release()

class ExportRow(BaseModel):
    date:str=Field(default='',max_length=10)
    value_date:str=Field(default='',max_length=10)
    label:str=Field(max_length=2000)
    debit:str=Field(default='',max_length=32)
    credit:str=Field(default='',max_length=32)
    unknown:str=Field(default='',max_length=32)
    page:int=Field(ge=1,le=25)
    source:str=Field(default='',max_length=255)
    method:str=Field(default='',max_length=30)
    confirmed:bool=False
class ExportRequest(BaseModel):
    rows:list[ExportRow]=Field(min_length=1,max_length=20000)
    allow_unconfirmed:bool=False

def money(s):
    if not s: return None
    try:
        x=Decimal(s.replace(',','.'))
        if not x.is_finite() or x<0 or x>Decimal('999999999999.99') or x!=x.quantize(Decimal('.01')): raise ValueError()
        return x
    except (InvalidOperation,ValueError): raise HTTPException(422,'Montant invalide : utilisez un nombre positif à deux décimales maximum.')

def clean_rows(payload):
    result=[]
    for i,r in enumerate(payload.rows,1):
        try:
            d=date.fromisoformat(r.date)
            if r.value_date: date.fromisoformat(r.value_date)
        except ValueError: raise HTTPException(422,f'Ligne {i} : date invalide ou manquante.')
        debit,credit,unknown=map(money,(r.debit,r.credit,r.unknown))
        if unknown is not None or (debit is None)==(credit is None): raise HTTPException(422,f'Ligne {i} : choisissez un seul montant, débit ou crédit.')
        if not r.confirmed and not payload.allow_unconfirmed: raise HTTPException(422,f'Ligne {i} : validation requise.')
        result.append((r,d,debit,credit))
    return result

# Protection des consommateurs de CSV contre l'injection de formules.
def safe_csv(s):
    return "'"+s if s.lstrip().startswith(('=','+','-','@','\t','\r','\n')) or s.startswith(('\t','\r','\n')) else s

@app.post('/api/export/{fmt}')
async def export(fmt:str,request:Request):
    if fmt not in ('xlsx','csv','json'): raise HTTPException(404,'Format inconnu.')
    try: payload=ExportRequest.model_validate_json(await bounded_body(request,12*1024*1024))
    except HTTPException: raise
    except Exception: raise HTTPException(422,'Données d’export invalides.')
    rows=clean_rows(payload)
    if fmt=='json':
        operations=[]
        for r,d,de,cr in rows:
            operations.append({'date':d.isoformat(),'date_valeur':r.value_date or None,'libelle':r.label,
                               'debit':str(de) if de is not None else None,
                               'credit':str(cr) if cr is not None else None,
                               'montant_net':str((cr or Decimal(0))-(de or Decimal(0))),
                               'source':r.source,'page':r.page,'methode':r.method,'valide':r.confirmed})
        return JSONResponse({'transactions':operations},headers={'Content-Disposition':'attachment; filename=releve_bancaire.json'})
    headers=['Date','Date de valeur','Libellé','Débit','Crédit','Montant net','Fichier source','Page','Méthode','Contrôle']
    if fmt=='csv':
        stream=io.StringIO(newline=''); writer=csv.writer(stream,delimiter=';',quoting=csv.QUOTE_MINIMAL); writer.writerow(headers)
        def f(v): return '' if v is None else f'{v:.2f}'.replace('.',',')
        for r,d,de,cr in rows:
            writer.writerow([d.strftime('%d/%m/%Y'),date.fromisoformat(r.value_date).strftime('%d/%m/%Y') if r.value_date else '',safe_csv(r.label),f(de),f(cr),f((cr or Decimal(0))-(de or Decimal(0))),safe_csv(r.source),r.page,safe_csv(r.method),'Validé' if r.confirmed else 'À vérifier'])
        return Response(stream.getvalue().encode('utf-8-sig'),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':'attachment; filename=releve_bancaire.csv'})
    out=io.BytesIO()
    wb=xlsxwriter.Workbook(out,{'in_memory':True,'strings_to_formulas':False,'strings_to_urls':False}); ws=wb.add_worksheet('Transactions')
    hdr=wb.add_format({'bold':True,'bg_color':'#17324D','font_color':'#FFFFFF','text_wrap':True,'valign':'vcenter'})
    dt=wb.add_format({'num_format':'dd/mm/yyyy'}); num=wb.add_format({'num_format':'#,##0.00;[Red](#,##0.00)'})
    ws.set_row(0,30)
    for c,h in enumerate(headers): ws.write_string(0,c,h,hdr)
    for col,width in enumerate([14,16,49,15,15,16,30,9,14,16]): ws.set_column(col,col,width)
    for i,(r,d,de,cr) in enumerate(rows,1):
        ws.write_datetime(i,0,datetime.combine(d,datetime.min.time()),dt)
        if r.value_date: ws.write_datetime(i,1,datetime.combine(date.fromisoformat(r.value_date),datetime.min.time()),dt)
        ws.write_string(i,2,r.label)
        if de is not None: ws.write_number(i,3,float(de),num)
        if cr is not None: ws.write_number(i,4,float(cr),num)
        ws.write_formula(i,5,f'=E{i+1}-D{i+1}',num,float((cr or Decimal(0))-(de or Decimal(0))))
        ws.write_string(i,6,r.source); ws.write_number(i,7,r.page); ws.write_string(i,8,r.method); ws.write_string(i,9,'Validé' if r.confirmed else 'À vérifier')
    ws.autofilter(0,0,len(rows),len(headers)-1); ws.freeze_panes(1,3)
    info=wb.add_worksheet('Synthèse'); info.set_column('A:A',31); info.set_column('B:B',25)
    for i,(label,formula,value) in enumerate([
        ('Nombre de transactions',f'=COUNTA(Transactions!A2:A{len(rows)+1})',len(rows)),
        ('Total débits',f'=SUM(Transactions!D2:D{len(rows)+1})',float(sum((de or Decimal(0)) for _,_,de,_ in rows))),
        ('Total crédits',f'=SUM(Transactions!E2:E{len(rows)+1})',float(sum((cr or Decimal(0)) for _,_,_,cr in rows))),
        ('Flux net','=B4-B3',float(sum((cr or Decimal(0))-(de or Decimal(0)) for _,_,de,cr in rows)))],1):
        info.write_string(i,0,label); info.write_formula(i,1,formula,None if i==1 else num,value)
    info.write_string(0,0,'ConvertirFinance — Synthèse',hdr); info.write_string(6,0,'Extraction assistée : vérifier avec le relevé original.'); wb.close()
    return Response(out.getvalue(),media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':'attachment; filename=releve_bancaire.xlsx'})

@app.post('/api/comptabilite/extract')
async def extract_compta(request:Request,kind:str,year:int,unit:str='EUR'):
    if kind not in TYPES or unit not in ('EUR','kEUR','MEUR') or not 1900<=year<=2100: raise HTTPException(400,'Type, exercice ou unité invalides.')
    if not lock.acquire(blocking=False): raise HTTPException(429,'Une conversion est déjà en cours.')
    try:
        b=await bounded_body(request,LIMIT)
        if not b.startswith((b'%PDF-',b'\xff\xd8\xff',b'\x89PNG\r\n\x1a\n')): raise HTTPException(400,'PDF, JPEG ou PNG requis.')
        await run_in_threadpool(reserve,request,b)
        try: return await run_in_threadpool(extract_accounting,b,kind,year,unit)
        except ValueError as e: raise HTTPException(422,str(e))
        except Exception: raise HTTPException(422,'Lecture impossible. Vérifiez le format et Tesseract.')
    finally: lock.release()

class AccountingRow(BaseModel):
    section:str=Field(max_length=150)
    label:str=Field(min_length=1,max_length=2000)
    brut:str=Field(default='',max_length=32)
    amort:str=Field(default='',max_length=32)
    n:str=Field(default='',max_length=32)
    n1:str=Field(default='',max_length=32)
    page:int=Field(ge=1,le=25)
    method:str=Field(default='',max_length=32)
    confirmed:bool=False
class AccountingExport(BaseModel):
    kind:str
    year:int
    unit:str
    source:str=Field(default='',max_length=255)
    rows:list[AccountingRow]=Field(min_length=1,max_length=10000)

def signed_money(s):
    if s=='':return ''
    if not re.fullmatch(r'[+-]?\d{1,14}(?:[,.]\d{1,2})?',s):raise HTTPException(422,'Montant comptable invalide.')
    return str(Decimal(s.replace(',','.')))

@app.post('/api/comptabilite/export')
async def export_compta(request:Request):
    try:p=AccountingExport.model_validate_json(await bounded_body(request,12*1024*1024))
    except HTTPException:raise
    except Exception:raise HTTPException(422,'Données invalides.')
    if p.kind not in TYPES or p.unit not in ('EUR','kEUR','MEUR') or not 1900<=p.year<=2100:raise HTTPException(422,'Paramètres invalides.')
    rows=[]
    for i,r in enumerate(p.rows,1):
        if not r.confirmed or not r.label.strip():raise HTTPException(422,f'Ligne {i} : validation nécessaire.')
        if p.kind=='bilan' and r.section not in ('Actif','Passif'):raise HTTPException(422,f'Ligne {i} : préciser Actif ou Passif.')
        row=r.model_dump()
        for c in COLS:row[c]=signed_money(row[c])
        if not any(row[c]!='' for c in COLS):raise HTTPException(422,f'Ligne {i} : montant manquant.')
        if p.kind!='bilan' and (row['brut'] or row['amort']):raise HTTPException(422,'Colonnes brut/amortissements réservées au bilan.')
        rows.append(row)
    stream=io.StringIO(newline='');w=csv.writer(stream,delimiter=';')
    w.writerow(['Type de document','Rubrique','Poste','Exercice N','Exercice N-1','Unité','Brut N','Amortissements N','Montant N','Montant N-1','Source','Page','Méthode','Contrôle'])
    for r in rows:
        vals=[r[c].replace('.',',') for c in COLS]
        w.writerow([TYPES[p.kind],safe_csv(r['section']),safe_csv(r['label']),p.year,p.year-1,p.unit,*vals,safe_csv(p.source),r['page'],safe_csv(r['method']),'Validé par utilisateur'])
    return Response(stream.getvalue().encode('utf-8-sig'),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':f'attachment; filename={p.kind}_{p.year}.csv'})

@app.post('/api/comptabilite/controls')
async def controls_compta(request:Request):
    try:p=AccountingExport.model_validate_json(await bounded_body(request,12*1024*1024))
    except HTTPException:raise
    except Exception:raise HTTPException(422,'Données invalides.')
    if p.kind not in TYPES:raise HTTPException(422,'Type invalide.')
    rows=[r.model_dump() for r in p.rows]
    for r in rows:
        for c in COLS:r[c]=signed_money(r[c])
    return {'checks':controls(p.kind,rows)}

if __name__=='__main__':
    import uvicorn
    uvicorn.run(app,host='127.0.0.1',port=8000,access_log=False)
