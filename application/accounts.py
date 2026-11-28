"""Local pilot accounts, quotas, leads. No bank document data is stored here."""
import os, sqlite3, secrets, hashlib, hmac, time, re
from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Literal
import pypdfium2 as pdfium

router=APIRouter(prefix='/api')
DATA=Path(os.environ.get('BANKEXTRACT_DATA',Path(__file__).parent/'data'))
PLANS={'free':(20,1,0),'business':(300,3,1990),'plus':(1000,10,3990),'enterprise':(5000,100,0)}
COOKIE='bx_session'

def pw_hash(p,salt=None):
    salt=salt or secrets.token_hex(16)
    return salt+'$'+hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(salt),600000).hex()
def verify(p,h): return hmac.compare_digest(pw_hash(p,h.split('$')[0]),h)
def token_hash(t): return hashlib.sha256(t.encode()).hexdigest()
def month(): return datetime.now(timezone.utc).strftime('%Y-%m')
@contextmanager
def db():
    DATA.mkdir(mode=0o700,parents=True,exist_ok=True)
    c=sqlite3.connect(DATA/'accounts.sqlite3',timeout=10); c.row_factory=sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    try:
        yield c; c.commit()
    except: c.rollback(); raise
    finally: c.close()
def init():
    with db() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS orgs(id INTEGER PRIMARY KEY,name TEXT NOT NULL,plan TEXT NOT NULL,active INTEGER NOT NULL DEFAULT 1,created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE NOT NULL,password TEXT NOT NULL,org INTEGER REFERENCES orgs(id),role TEXT NOT NULL,active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,uid INTEGER REFERENCES users(id),guest TEXT,expiry INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS usage(owner TEXT,period TEXT,pages INTEGER NOT NULL,PRIMARY KEY(owner,period));
CREATE TABLE IF NOT EXISTS leads(id INTEGER PRIMARY KEY,name TEXT,email TEXT,company TEXT,message TEXT,created TEXT,status TEXT DEFAULT 'Nouveau');
CREATE TABLE IF NOT EXISTS attempts(key TEXT PRIMARY KEY,count INTEGER,until INTEGER);''')
        c.execute('BEGIN IMMEDIATE')
        if not c.execute("SELECT id FROM users WHERE role='admin'").fetchone():
            password=os.environ.get('BANKEXTRACT_ADMIN_PASSWORD') or secrets.token_urlsafe(20)
            if len(password)<12: raise RuntimeError('Mot de passe admin : 12 caractères minimum.')
            c.execute("INSERT INTO users(email,password,role) VALUES(?,?,'admin')",('admin',pw_hash(password)))
            if not os.environ.get('BANKEXTRACT_ADMIN_PASSWORD'):
                path=DATA/'admin_initial.txt'
                fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
                with os.fdopen(fd,'w') as f: f.write('Identifiant : admin\nMot de passe : '+password+'\nSupprimez ce fichier après avoir changé le mot de passe.\n')

def current(c,request):
    raw=request.cookies.get(COOKIE,'')
    if len(raw)>200: return None
    if not raw:return None
    return c.execute('''SELECT s.*,u.email,u.role,u.active AS user_active,u.org,o.name,o.plan,o.active AS org_active FROM sessions s LEFT JOIN users u ON u.id=s.uid LEFT JOIN orgs o ON o.id=u.org WHERE s.token=? AND s.expiry>?''',(token_hash(raw),int(time.time()))).fetchone()
def identity(c,request):
    s=current(c,request)
    if s and s['uid'] is not None:
        if not s['user_active'] or (s['role']!='admin' and not s['org_active']): raise HTTPException(403,'Compte désactivé.')
        if s['role']=='admin': return ('admin','enterprise',s)
        return ('org:'+str(s['org']),s['plan'],s)
    if s and s['guest']: return ('guest:'+s['guest'],'free',s)
    # Local-only fallback for direct API callers; shared rather than unlimited.
    return ('guest:direct','free',None)
def session(c,response,uid=None,guest=None):
    t=secrets.token_urlsafe(32)
    c.execute('DELETE FROM sessions WHERE expiry<=?',(int(time.time()),))
    c.execute('INSERT INTO sessions VALUES(?,?,?,?)',(token_hash(t),uid,guest,int(time.time())+86400*30))
    response.set_cookie(COOKIE,t,httponly=True,samesite='strict',secure=os.environ.get('BANKEXTRACT_SECURE_COOKIE')=='1',max_age=86400*30,path='/')
def used(c,owner):
    row=c.execute('SELECT pages FROM usage WHERE owner=? AND period=?',(owner,month())).fetchone()
    return row[0] if row else 0
def admin(c,request):
    _,_,s=identity(c,request)
    if not s or s['role']!='admin': raise HTTPException(403,'Accès administrateur requis.')
    return s

def throttle(c,key,limit,seconds):
    now=int(time.time()); row=c.execute('SELECT * FROM attempts WHERE key=?',(key,)).fetchone()
    if not row or row['until']<=now: c.execute('INSERT OR REPLACE INTO attempts VALUES(?,?,?)',(key,1,now+seconds))
    elif row['count']>=limit: raise HTTPException(429,'Trop de tentatives. Réessayez plus tard.')
    else: c.execute('UPDATE attempts SET count=count+1 WHERE key=?',(key,))

@router.get('/account')
def account(request:Request):
    with db() as c:
        owner,plan,s=identity(c,request)
        response=JSONResponse({'plan':plan,'role':s['role'] if s and s['uid'] else 'guest','email':s['email'] if s and s['uid'] else None,'company':s['name'] if s and s['uid'] else None,'used':used(c,owner) if s else 0,'limit':PLANS[plan][0],'period':month()})
        if not s: session(c,response,guest=secrets.token_hex(16))
        return response
class Login(BaseModel):
    email:str=Field(min_length=1,max_length=160); password:str=Field(min_length=1,max_length=200)
@router.post('/login')
def login(p:Login,request:Request):
    with db() as c: throttle(c,'login:'+str(request.client.host if request.client else 'local'),12,600)
    with db() as c:
        u=c.execute('SELECT * FROM users WHERE email=? AND active=1',(p.email.strip().lower(),)).fetchone()
        if not u or not verify(p.password,u['password']): raise HTTPException(401,'Identifiants incorrects.')
        if u['org'] and not c.execute('SELECT active FROM orgs WHERE id=?',(u['org'],)).fetchone()[0]: raise HTTPException(403,'Entreprise désactivée.')
        old=request.cookies.get(COOKIE,''); c.execute('DELETE FROM sessions WHERE token=?',(token_hash(old),))
        r=JSONResponse({'ok':True,'role':u['role']}); session(c,r,uid=u['id']); return r
@router.post('/logout')
def logout(request:Request):
    with db() as c: c.execute('DELETE FROM sessions WHERE token=?',(token_hash(request.cookies.get(COOKIE,'')),))
    r=JSONResponse({'ok':True}); r.delete_cookie(COOKIE); return r
class Password(BaseModel):
    old:str=Field(max_length=200); new:str=Field(min_length=12,max_length=200)
@router.post('/password')
def change_password(p:Password,request:Request):
    with db() as c:
        _,_,s=identity(c,request)
        if not s or not s['uid']: raise HTTPException(403,'Connexion requise.')
        u=c.execute('SELECT password FROM users WHERE id=?',(s['uid'],)).fetchone()
        if not verify(p.old,u[0]): raise HTTPException(401,'Mot de passe actuel incorrect.')
        c.execute('UPDATE users SET password=? WHERE id=?',(pw_hash(p.new),s['uid']))
        c.execute('DELETE FROM sessions WHERE uid=? AND token<>?',(s['uid'],s['token']))
        return {'ok':True}

def count_pages(b):
    if b.startswith(b'%PDF-'):
        try:
            doc=pdfium.PdfDocument(b)
            try: n=len(doc)
            finally: doc.close()
        except Exception: raise HTTPException(422,'PDF illisible ou protégé.')
        if not 1<=n<=25: raise HTTPException(422,'PDF : 1 à 25 pages par fichier.')
        return n
    return 1

def reserve(request,b):
    n=count_pages(b)
    with db() as c:
        c.execute('BEGIN IMMEDIATE'); owner,plan,s=identity(c,request)
        if owner=='admin': return
        if used(c,owner)+n>PLANS[plan][0]: raise HTTPException(429,'Quota mensuel insuffisant. Contactez-nous pour une offre Business.')
        c.execute('INSERT INTO usage VALUES(?,?,?) ON CONFLICT(owner,period) DO UPDATE SET pages=pages+excluded.pages',(owner,month(),n))

class Lead(BaseModel):
    name:str=Field(min_length=2,max_length=120); email:str=Field(min_length=3,max_length=160); company:str=Field(min_length=2,max_length=150); message:str=Field(default='',max_length=1000)
@router.post('/lead')
def lead(p:Lead,request:Request):
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',p.email): raise HTTPException(422,'Adresse e-mail invalide.')
    with db() as c:
        throttle(c,'lead:'+str(request.client.host if request.client else 'local'),8,3600)
        c.execute('INSERT INTO leads(name,email,company,message,created) VALUES(?,?,?,?,?)',(p.name,p.email,p.company,p.message,datetime.now(timezone.utc).isoformat()))
    return {'ok':True}
class Org(BaseModel):
    name:str=Field(min_length=2,max_length=150); email:str=Field(min_length=3,max_length=160); plan:Literal['business','plus','enterprise']='business'
class User(BaseModel):
    email:str=Field(min_length=3,max_length=160)
class Update(BaseModel):
    plan:Literal['business','plus','enterprise']; active:bool
class Active(BaseModel): active:bool
class LeadStatus(BaseModel): status:Literal['Nouveau','Contacté','Converti','Clos']
def add_user(c,org,email):
    email=email.strip().lower()
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email): raise HTTPException(422,'Adresse e-mail invalide.')
    if c.execute('SELECT 1 FROM users WHERE email=?',(email,)).fetchone(): raise HTTPException(409,'Adresse déjà utilisée.')
    password=secrets.token_urlsafe(18)
    c.execute("INSERT INTO users(email,password,org,role) VALUES(?,?,?,'member')",(email,pw_hash(password),org))
    return {'email':email,'password':password}
@router.get('/admin')
def admin_data(request:Request):
    with db() as c:
        admin(c,request)
        orgs=[]
        for o in c.execute('SELECT * FROM orgs ORDER BY id DESC').fetchall():
            d=dict(o); d['used']=used(c,'org:'+str(o['id'])); d['limit']=PLANS[o['plan']][0]; d['seats']=PLANS[o['plan']][1]; d['users']=[dict(u) for u in c.execute('SELECT id,email,active FROM users WHERE org=?',(o['id'],))]; orgs.append(d)
        mrr=sum(PLANS[o['plan']][2] for o in orgs if o['active'])/100
        return {'orgs':orgs,'leads':[dict(l) for l in c.execute('SELECT * FROM leads ORDER BY id DESC')],'mrr_theoretical':mrr,'free_pages':c.execute("SELECT COALESCE(SUM(pages),0) FROM usage WHERE owner LIKE 'guest:%' AND period=?",(month(),)).fetchone()[0],'period':month()}
@router.post('/admin/orgs')
def create_org(p:Org,request:Request):
    with db() as c:
        c.execute('BEGIN IMMEDIATE'); admin(c,request)
        org=c.execute('INSERT INTO orgs(name,plan,created) VALUES(?,?,?)',(p.name,p.plan,datetime.now(timezone.utc).isoformat())).lastrowid
        return add_user(c,org,p.email)
@router.post('/admin/orgs/{oid}/users')
def create_user(oid:int,p:User,request:Request):
    with db() as c:
        c.execute('BEGIN IMMEDIATE'); admin(c,request)
        o=c.execute('SELECT * FROM orgs WHERE id=?',(oid,)).fetchone()
        if not o: raise HTTPException(404,'Entreprise introuvable.')
        if c.execute('SELECT COUNT(*) FROM users WHERE org=? AND active=1',(oid,)).fetchone()[0]>=PLANS[o['plan']][1]: raise HTTPException(409,'Nombre de sièges atteint.')
        return add_user(c,oid,p.email)
@router.patch('/admin/orgs/{oid}')
def update_org(oid:int,p:Update,request:Request):
    with db() as c:
        c.execute('BEGIN IMMEDIATE'); admin(c,request)
        if c.execute('SELECT COUNT(*) FROM users WHERE org=? AND active=1',(oid,)).fetchone()[0]>PLANS[p.plan][1]: raise HTTPException(409,'Désactivez les comptes excédentaires avant de modifier le forfait.')
        if not c.execute('UPDATE orgs SET plan=?,active=? WHERE id=?',(p.plan,int(p.active),oid)).rowcount: raise HTTPException(404,'Entreprise introuvable.')
        if not p.active: c.execute('DELETE FROM sessions WHERE uid IN (SELECT id FROM users WHERE org=?)',(oid,))
        return {'ok':True}
@router.patch('/admin/users/{uid}')
def update_user(uid:int,p:Active,request:Request):
    with db() as c:
        c.execute('BEGIN IMMEDIATE'); admin(c,request)
        u=c.execute('SELECT u.*,o.plan FROM users u JOIN orgs o ON o.id=u.org WHERE u.id=?',(uid,)).fetchone()
        if not u: raise HTTPException(404,'Utilisateur introuvable.')
        if p.active and not u['active'] and c.execute('SELECT COUNT(*) FROM users WHERE org=? AND active=1',(u['org'],)).fetchone()[0]>=PLANS[u['plan']][1]: raise HTTPException(409,'Nombre de sièges atteint.')
        c.execute('UPDATE users SET active=? WHERE id=?',(int(p.active),uid))
        if not p.active:c.execute('DELETE FROM sessions WHERE uid=?',(uid,))
        return {'ok':True}
@router.patch('/admin/leads/{lid}')
def update_lead(lid:int,p:LeadStatus,request:Request):
    with db() as c:
        admin(c,request)
        if not c.execute('UPDATE leads SET status=? WHERE id=?',(p.status,lid)).rowcount: raise HTTPException(404,'Contact introuvable.')
        return {'ok':True}
