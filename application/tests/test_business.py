from fastapi.testclient import TestClient
from pathlib import Path
from app import app
from accounts import PLANS
import uuid
ROOT=Path(__file__).resolve().parents[1]
PDF=(ROOT/'exemples/releve_fictif.pdf').read_bytes()

def test_business_workflow(monkeypatch):
    import accounts
    # Each run uses a fresh isolated database; never touch a user's runtime data.
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        monkeypatch.setattr(accounts,'DATA',Path(tmp))
        monkeypatch.setenv('BANKEXTRACT_ADMIN_PASSWORD','TestOnly123456!')
        accounts.init()
        free=TestClient(app); admin=TestClient(app); member=TestClient(app); second=TestClient(app)
        assert free.get('/').status_code==200 and free.get('/convertir').status_code==200
        assert free.get('/api/admin').status_code==403
        assert free.get('/api/account').json()['limit']==20
        monkeypatch.setitem(PLANS,'free',(1,1,0))
        assert free.post('/api/extract',content=PDF).status_code==200
        assert free.get('/api/account').json()['used']==1
        assert free.post('/api/extract',content=PDF).status_code==429
        assert free.post('/api/lead',json={'name':'Test contact','email':'test@example.com','company':'Fictif','message':'Essai'}).status_code==200
        assert admin.post('/api/login',json={'email':'admin','password':'TestOnly123456!'}).status_code==200
        c=admin.post('/api/admin/orgs',json={'name':'Société fictive','email':'test@example.com','plan':'business'}); assert c.status_code==200,c.text
        p=c.json(); assert member.post('/api/login',json=p).status_code==200
        d=admin.get('/api/admin').json(); oid=d['orgs'][0]['id']; assert d['mrr_theoretical']==19.90; assert len(d['leads'])==1
        assert member.get('/api/admin').status_code==403
        assert member.get('/api/account').json()['limit']==300
        assert member.post('/api/extract',content=PDF).status_code==200
        p2=admin.post(f'/api/admin/orgs/{oid}/users',json={'email':'second@example.com'}).json()
        assert second.post('/api/login',json=p2).status_code==200
        assert second.get('/api/account').json()['used']==1
        assert second.post('/api/extract',content=PDF).status_code==200
        assert member.get('/api/account').json()['used']==2
        assert admin.post(f'/api/admin/orgs/{oid}/users',json={'email':'third@example.com'}).status_code==200
        assert admin.post(f'/api/admin/orgs/{oid}/users',json={'email':'fourth@example.com'}).status_code==409
        assert second.post('/api/password',json={'old':p2['password'],'new':'NewPassword123456!'}).status_code==200
        assert admin.patch(f'/api/admin/orgs/{oid}',json={'plan':'plus','active':True}).status_code==200
        assert member.get('/api/account').json()['limit']==1000
        assert admin.patch(f'/api/admin/orgs/{oid}',json={'plan':'plus','active':False}).status_code==200
        assert member.get('/api/account').json()['role']=='guest'
        assert member.post('/api/login',json=p).status_code==403
        assert free.get('/api/admin').status_code==403
        assert admin.patch('/api/admin/leads/'+str(d['leads'][0]['id']),json={'status':'Contacté'}).status_code==200
        assert admin.get('/api/admin').json()['leads'][0]['status']=='Contacté'
