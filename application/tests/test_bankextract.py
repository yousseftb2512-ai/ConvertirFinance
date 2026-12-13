from pathlib import Path
from decimal import Decimal
import io, csv, zipfile
from fastapi.testclient import TestClient
from engine import extract_document, extract_rows, amount
from app import app

ROOT=Path(__file__).resolve().parents[1]
client=TestClient(app)

def test_documents():
    for name in ['releve_fictif.pdf','releve_fictif_scan.pdf','releve_fictif_scan.png']:
        response=client.post('/api/extract',content=(ROOT/'exemples'/name).read_bytes())
        assert response.status_code==200,response.text
        data=response.json(); rows=data['rows']; assert len(rows)==8
        assert sum(Decimal(r['debit'] or '0') for r in rows)==Decimal('1103.60')
        assert sum(Decimal(r['credit'] or '0') for r in rows)==Decimal('3000.00')
        assert Decimal(data['balances']['opening'])+Decimal('1896.40')==Decimal(data['balances']['closing'])
        assert all(r['confirmed'] == ('scan' not in name) for r in rows)

def test_ambiguous_amount_not_guessed():
    doc=extract_rows([{'number':1,'method':'PDF texte','lines':[('01/11/2026 OPERATION 123,45',[]),('02/11/2026 OPERATION - 30,00',[])]}])
    assert doc['rows'][0]['unknown']=='123.45' and not doc['rows'][0]['confirmed']
    assert doc['rows'][1]['debit']=='30.00'

def test_cross_year_and_no_year():
    p={'number':1,'method':'PDF texte','lines':[('Période du 20/12/2025 au 15/01/2026',[]),('29/12 ACHAT -12,50',[]),('02/01 VIREMENT +10,00',[])]}
    rows=extract_rows([p])['rows']; assert [r['date'] for r in rows]==['2025-12-29','2026-01-02']
    assert not rows[0]['confirmed']
    p['lines']=p['lines'][1:]; assert not extract_rows([p])['rows'][0]['date']

def test_exports_and_formula_injection():
    row={'date':'2026-11-01','label':'=1+1','debit':'10.10','credit':'','unknown':'','page':1,'source':'@danger.pdf','method':'PDF texte','confirmed':True}
    r=client.post('/api/export/csv',json={'rows':[row]}); assert r.status_code==200
    parsed=list(csv.reader(io.StringIO(r.content.decode('utf-8-sig')),delimiter=';'))
    assert parsed[1][2]=="'=1+1" and parsed[1][3]=='10,10' and parsed[1][6]=="'@danger.pdf"
    r=client.post('/api/export/xlsx',json={'rows':[row]}); assert r.status_code==200
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        assert '<f>E2-D2</f>' in z.read('xl/worksheets/sheet1.xml').decode()
        assert '=1+1' in z.read('xl/sharedStrings.xml').decode()
        assert '<f>1+1</f>' not in z.read('xl/worksheets/sheet1.xml').decode()
    row['confirmed']=False; assert client.post('/api/export/xlsx',json={'rows':[row]}).status_code==422
    assert client.post('/api/export/xlsx',json={'rows':[row],'allow_unconfirmed':True}).status_code==200
    row['unknown']='10.10'; assert client.post('/api/export/csv',json={'rows':[row],'allow_unconfirmed':True}).status_code==422

def test_protection():
    assert client.post('/api/extract',content=b'test').status_code==400
    assert client.post('/api/extract',content=b'x'*(15*1024*1024+1)).status_code==413
    assert client.get('/',headers={'host':'evil.example'}).status_code==403
    assert client.get('/',headers={'origin':'https://evil.example'}).status_code==403
    assert client.get('/').headers['cache-control']=='no-store'
