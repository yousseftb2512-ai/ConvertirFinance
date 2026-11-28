import csv,io
from pathlib import Path
from fastapi.testclient import TestClient
from app import app
from accounting import parse_amount, extract_accounting
ROOT=Path(__file__).resolve().parents[1]

def test_three_accounting_documents():
    c=TestClient(app); c.get('/api/account')
    for kind,count,key,amount in [('bilan',7,'Total actif','130000'),('resultat',8,'Résultat net','25000'),('tresorerie',6,'Flux d’investissement','-20000')]:
        r=c.post(f'/api/comptabilite/extract?kind={kind}&year=2026&unit=EUR',content=(ROOT/f'exemples/{kind}_fictif.pdf').read_bytes());assert r.status_code==200,r.text
        x=r.json();assert len(x['rows'])==count and len(x['checks'])==2 and all(i['difference']=='0' for i in x['checks']);assert next(a for a in x['rows'] if a['label']==key)['n']==amount
        assert not any(a['confirmed'] for a in x['rows']);p={**x,'source':'@fictif.pdf'}
        assert c.post('/api/comptabilite/export',json=p).status_code==422
        for a in p['rows']:a['confirmed']=True
        rr=c.post('/api/comptabilite/export',json=p);assert rr.status_code==200,rr.text
        rows=list(csv.reader(io.StringIO(rr.content.decode('utf-8-sig')),delimiter=';'));assert len(rows)==count+1 and rows[1][10]=="'@fictif.pdf"
        p['rows'][-1]['n']='123.45'; assert c.post('/api/comptabilite/controls',json=p).status_code==200
    assert c.get('/api/account').json()['used']==3

def test_accounting_ocr():
    x=extract_accounting((ROOT/'exemples/resultat_fictif_scan.png').read_bytes(),'resultat',2026,'EUR');assert len(x['rows'])==8 and all(r['method']=='OCR' and not r['confirmed'] for r in x['rows']);assert all(i['difference']=='0' for i in x['checks'])

def test_amounts_and_blank():
    assert parse_amount('(1 200,50)')=='-1200.50';assert parse_amount('1.200')=='1200';assert parse_amount('') is None
    x=extract_accounting((ROOT/'exemples/bilan_fictif.pdf').read_bytes(),'bilan',2026,'EUR');assert x['rows'][1]['amort']=='' and x['rows'][1]['n']=='30000'

def test_accounting_bad_export():
    c=TestClient(app);p={'kind':'bilan','year':2026,'unit':'EUR','rows':[{'section':'Non précisée','label':'Test','n':'1','page':1,'confirmed':True}]};assert c.post('/api/comptabilite/export',json=p).status_code==422
    p['rows'][0].update(section='Actif',n='=1+2');assert c.post('/api/comptabilite/export',json=p).status_code==422
    assert c.post('/api/comptabilite/extract?kind=bad&year=2026',content=b'bad').status_code==400
