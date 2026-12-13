"""Extraction comptable assistée, à partir des colonnes visibles. Aucun montant inventé."""
import re
from decimal import Decimal, InvalidOperation
from statistics import median
from engine import read_pages, norm

TYPES={'bilan':'Bilan','resultat':'Compte de résultat','tresorerie':'Tableau de flux de trésorerie'}
COLS=('brut','amort','n','n1')
# Les montants français peuvent être entiers, signés, entre parenthèses ou décimaux.
NUM=re.compile(r'^(?:\(\s*)?[+\-−]?\s*(?:\d{1,3}(?:[ .\u00a0\u202f]\d{3})+|\d+)(?:[,.]\d{1,2})?\s*(?:\)|-)?$')
def parse_amount(s):
    s=s.strip().replace('−','-')
    if not NUM.fullmatch(s): return None
    neg=s.startswith(('(','-')) or s.endswith('-')
    s=re.sub(r'[()\s+\-]','',s)
    if ',' in s: s=s.replace('.','').replace(',','.')
    elif re.fullmatch(r'\d{1,3}(?:\.\d{3})+',s): s=s.replace('.','')
    try: v=Decimal(s);return str(-v if neg else v)
    except InvalidOperation: return None

def header(txt,spans,year):
    result={}
    for a,b,x0,x1 in spans:
        w=norm(txt[a:b]).strip(':.,()')
        c=None
        if w in ('brut','bruts'): c='brut'
        elif w in ('amortissements','amort.','amort','depreciations','amort./dep.'): c='amort'
        elif w in ('n-1','n−1',str(year-1)): c='n1'
        elif w in ('n','net','nets',str(year)): c='n'
        if c:
            if c in result: return None
            result[c]=(x0+x1)/2
    if not {'n','n1'}<=result.keys() and not {'brut','amort','n'}<=result.keys():return None
    if not re.search(r'\b(?:poste|libelle|rubrique|exercice|brut|net|montant|n-1)\b',norm(txt)) and not ({str(year),str(year-1)}<=set(txt.split())):return None
    return result

def section_for(txt,kind):
    s=norm(txt).strip(' :–-')
    if kind=='bilan' and s in ('actif','passif','bilan actif','bilan passif'):return 'Actif' if s.endswith('actif') else 'Passif'
    if kind=='resultat':
        for phrase,label in [('produits d\'exploitation','Exploitation – produits'),('charges d\'exploitation','Exploitation – charges'),('resultat financier','Financier'),('resultat exceptionnel','Exceptionnel')]:
            if s==phrase:return label
    if kind=='tresorerie':
        for phrase,label in [('activite operationnelle','Activité opérationnelle'),('activite d\'investissement','Investissement'),('activite de financement','Financement')]:
            if s==phrase:return label
    return None

def groups(txt,spans):
    if not spans:return []
    char=median([(x1-x0)/max(1,b-a) for a,b,x0,x1 in spans]); gap=max(4*char,5)
    out=[]
    for a,b,x0,x1 in spans:
        if out and x0-out[-1][3]<gap:out[-1]=(out[-1][0],b,out[-1][2],x1)
        else:out.append((a,b,x0,x1))
    return [(txt[a:b],a,x0,x1) for a,b,x0,x1 in out]

def controls(kind,rows):
    def get(label,section=None):
        r=[r for r in rows if norm(r['label']).strip(' :') in label and (section is None or r['section']==section)]
        return r[0] if len(r)==1 else None
    out=[]
    if kind=='bilan':
        a=get({'total actif','total general actif','total general'},'Actif');b=get({'total passif','total general passif','total general'},'Passif')
        for col,lab in [('n','N'),('n1','N-1')]:
            if a and b and a[col]!='' and b[col]!='':out.append({'label':'Actif – passif '+lab,'difference':str(Decimal(a[col])-Decimal(b[col]))})
        for r in rows:
            if all(r[c]!='' for c in ('brut','amort','n')):
                diff=Decimal(r['brut'])-Decimal(r['amort'])-Decimal(r['n'])
                if diff:out.append({'label':'Brut – amortissements – net : '+r['label'],'difference':str(diff)})
    elif kind=='resultat':
        a=get({'total produits','total des produits'});b=get({'total charges','total des charges'});r=get({'resultat net','benefice ou perte','resultat de l\'exercice'})
        for col,lab in [('n','N'),('n1','N-1')]:
            if a and b and r and all(x[col]!='' for x in (a,b,r)):out.append({'label':'Produits – charges – résultat '+lab,'difference':str(Decimal(a[col])-Decimal(b[col])-Decimal(r[col]))})
    else:
        a=get({'tresorerie initiale','tresorerie d\'ouverture','tresorerie au debut de l\'exercice'});b=get({'tresorerie finale','tresorerie de cloture','tresorerie a la fin de l\'exercice'});v=get({'variation de tresorerie','variation nette de tresorerie'})
        for col,lab in [('n','N'),('n1','N-1')]:
            if a and b and v and all(x[col]!='' for x in (a,b,v)):out.append({'label':'Trésorerie initiale + variation – finale '+lab,'difference':str(Decimal(a[col])+Decimal(v[col])-Decimal(b[col]))})
    return out

def extract_accounting(data,kind,year,unit):
    pages=read_pages(data,accounting=True); rows=[];issues=[]; section='Non précisée'
    for p in pages:
        anchors=None; count=0
        for txt,spans in p['lines']:
            sec=section_for(txt,kind)
            if sec:section=sec;anchors=None;continue
            hdr=header(txt,spans,year)
            if hdr:anchors=hdr;continue
            if not anchors:continue
            chunks=groups(txt,spans)
            if not chunks:continue
            if parse_amount(chunks[0][0]) is not None:continue
            amounts={c:'' for c in COLS};flags=[];used=[]
            for val,a,x0,x1 in chunks[1:]:
                n=parse_amount(val)
                if n is None:
                    if re.search(r'\d',val):flags.append('Valeur potentiellement non lue : '+val)
                    continue
                center=(x0+x1)/2
                d=sorted((abs(center-x),c) for c,x in anchors.items()); sep=min(abs(x-y) for i,x in enumerate(anchors.values()) for j,y in enumerate(anchors.values()) if i!=j)
                if d[0][0]>sep*.65 or d[1][0]-d[0][0]<sep*.15:
                    flags.append('Montant non attribué : '+val);continue
                col=d[0][1]
                if amounts[col]!='':flags.append('Plusieurs valeurs dans une colonne : '+val);continue
                amounts[col]=n;used.append(a)
            if not used and not flags:continue
            label=txt[:min(used)].strip() if used else chunks[0][0]
            if len(chunks)>1:label=chunks[0][0] # sources conservées pour correction
            if p['method']=='OCR':flags.append('OCR : contrôler la transcription')
            flags.append('Vérifier libellé, colonnes, unité et exercice')
            if section=='Non précisée' and kind=='bilan':flags.append('Préciser Actif ou Passif')
            rows.append(dict(section=section,label=label,page=p['number'],method=p['method'],raw=txt,confirmed=False,flags=flags,**amounts));count+=1
        if not count:issues.append(f'Page {p["number"]} : aucune ligne identifiée avec les en-têtes de colonnes compatibles ; consulter le texte source et saisir manuellement.')
    return dict(kind=kind,year=year,unit=unit,rows=rows,issues=issues,checks=controls(kind,rows),pages=[dict(number=p['number'],method=p['method'],text='\n'.join(t for t,_ in p['lines'])) for p in pages])
