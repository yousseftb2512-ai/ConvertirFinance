"""BankExtract : moteur local, heuristique, aucune transmission réseau."""
from __future__ import annotations
import io, re, unicodedata
from datetime import date
from decimal import Decimal, InvalidOperation
from statistics import median
import pdfplumber
import pypdfium2 as pdfium
from PIL import Image, ImageOps
import pytesseract

MAX_PAGES=25
MAX_PIXELS=24_000_000
Image.MAX_IMAGE_PIXELS=MAX_PIXELS
DATE=r'\d{1,2}[./-]\d{1,2}(?:[./-](?:\d{4}|\d{2}))?'
START=re.compile(rf'^\s*({DATE})(?!\d)\s+(?:({DATE})(?!\d)\s+)?(.+)$')
MONEY=re.compile(r'(?<![\w/.,])(?:[+−-]\s*)?(?:\d{1,3}(?:[ .\u00a0\u202f]\d{3})+|\d+)[,.]\d{2}(?:\s*(?:€|EUR|[CD]\b|[+−-]))?(?![\w/.,])', re.I)
BALANCE=re.compile(r'\b(solde\s+(?:precedent|initial|anterieur|de depart|au debut|nouveau|final|de cloture)|(?:ancien|nouveau)\s+solde)\b')
SKIP=re.compile(r'^(?:total\b|sous.total\b|report\b|solde\b|nouveau solde\b|ancien solde\b|page\s+\d|iban\b|bic\b|releve\b)')
BANKS=['La Banque Postale','BNP Paribas','Crédit Agricole','Société Générale','Crédit Mutuel','Caisse d’Épargne','Banque Populaire','LCL','BoursoBank','Boursorama','Fortuneo','Hello bank!','CIC','Revolut','N26']

def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',s.lower().replace('’',"'")) if not unicodedata.combining(c))

def amount(s):
    s=s.replace('−','-').replace('€',''); s=re.sub(r'EUR','',s,flags=re.I).strip()
    negative=s.startswith('-') or s.endswith('-') or s.upper().endswith('D')
    s=re.sub(r'[+\-CD\s\u00a0\u202f]','',s,flags=re.I)
    if ',' in s: s=s.replace('.','').replace(',','.')
    v=Decimal(s); return -abs(v) if negative else v

def explicit_side(s):
    s=s.strip().upper().replace('−','-').replace('€','').replace('EUR','').strip()
    if s.startswith('-') or s.endswith(('-', 'D')): return 'debit'
    if s.startswith('+') or s.endswith(('+','C')): return 'credit'
    return None

def parse_date(s, year=None, period_end=None):
    parts=re.split(r'[./-]',s); d,m=map(int,parts[:2]); inferred=len(parts)==2
    if not inferred: y=int(parts[2]); y=y+2000 if y<100 else y
    elif year: y=year
    else: return None,True
    if inferred and period_end and (m,d)>(period_end.month,period_end.day): y-=1
    try: return date(y,m,d).isoformat(), inferred
    except ValueError: return None,inferred

def lines_from_words(words):
    # Reconstitue les lignes visuelles, indépendamment des blocs PDF.
    groups=[]
    for w in sorted(words,key=lambda t:((t[1]+t[3])/2,t[0])):
        cy=(w[1]+w[3])/2; h=max(1,w[3]-w[1]); tol=max(2,min(8,h*.45))
        if groups and abs(cy-groups[-1][0])<=tol:
            groups[-1][1].append(w)
            groups[-1][0]=median([(x[1]+x[3])/2 for x in groups[-1][1]])
        else: groups.append([cy,[w]])
    result=[]
    for _,ws in groups:
        ws.sort(key=lambda w:w[0]); txt=''; spans=[]
        for w in ws:
            if txt: txt+=' '
            a=len(txt); txt+=str(w[4]); spans.append((a,len(txt),w[0],w[2]))
        result.append((txt,spans))
    return result

def ocr_words(im):
    if im.width*im.height>MAX_PIXELS: raise ValueError('Image trop grande (24 mégapixels maximum).')
    im=ImageOps.exif_transpose(im).convert('RGB')
    # Agrandit les petites images sans dépasser le plafond.
    if im.width<1500:
        scale=min(2,1500/im.width,(MAX_PIXELS/(im.width*im.height))**.5)
        if scale>1: im=im.resize((int(im.width*scale),int(im.height*scale)))
    data=pytesseract.image_to_data(im,lang='fra+eng',config='--psm 6',output_type=pytesseract.Output.DICT,timeout=35)
    words=[]
    for i,t in enumerate(data['text']):
        if t.strip():
            x,y,w,h=[data[k][i] for k in ('left','top','width','height')]
            words.append((x,y,x+w,y+h,t.strip()))
    return words

def find_columns(txt, spans):
    n=norm(txt)
    if not (re.search(r'\bdebit(?:s)?\b',n) and re.search(r'\bcredit(?:s)?\b',n)): return None
    if START.match(txt) or len(txt)>180: return None
    if not any(k in n for k in ('date','libelle','operation','montant','debit credit','credit debit')): return None
    found={}
    for a,b,x0,x1 in spans:
        token=norm(txt[a:b]).strip(':()')
        if token in ('debit','debits'): found['debit']=(x0+x1)/2
        if token in ('credit','credits'): found['credit']=(x0+x1)/2
    return found if len(found)==2 and abs(found['debit']-found['credit'])>10 else None

def coordinate_side(match, spans, columns):
    if not columns: return None
    boxes=[(x0,x1) for a,b,x0,x1 in spans if a<match.end() and b>match.start()]
    if not boxes: return None
    center=(min(t[0] for t in boxes)+max(t[1] for t in boxes))/2
    d={k:abs(center-v) for k,v in columns.items()}; first=min(d,key=d.get); sep=abs(columns['debit']-columns['credit'])
    if d[first] <= sep*.65 and abs(d['debit']-d['credit'])>sep*.12: return first
    return None

def metadata(pages, fallback_year):
    alltext='\n'.join(t for p in pages for t,_ in p['lines']); n=norm(alltext)
    bank=next((b for b in BANKS if norm(b) in n), 'Non identifiée')
    end=None
    # Une période de relevé explicitement libellée est prioritaire.
    for line in alltext.splitlines():
        m=re.search(r'(?i)\b(?:du|periode\s+du)\s+('+DATE+r')\s+(?:au|a)\s+('+DATE+r')',norm(line))
        if m:
            v,_=parse_date(m.group(2),fallback_year)
            if v: end=date.fromisoformat(v); break
    years=re.findall(r'\b\d{1,2}[./-]\d{1,2}[./-](20\d{2})\b',alltext)
    year=end.year if end else fallback_year or (int(max(set(years),key=years.count)) if years else None)
    if not end and years and not fallback_year:
        full=[]
        for x in re.findall(r'\b\d{1,2}[./-]\d{1,2}[./-]20\d{2}\b',alltext):
            val,_=parse_date(x)
            if val: full.append(date.fromisoformat(val))
        if full: end=max(full)
    return bank,year,end

def extract_rows(pages, fallback_year=None):
    bank,year,end=metadata(pages,fallback_year); rows=[]; issues=[]; balances={}; pending=None
    for p in pages:
        col=None; count=0; pending=None
        for txt,spans in p['lines']:
            n=norm(txt); cols=find_columns(txt,spans)
            if cols: col=cols; pending=None; continue
            bal=BALANCE.search(n)
            if bal:
                ms=list(MONEY.finditer(txt))
                if ms:
                    kind='opening' if any(k in bal.group() for k in ('precedent','initial','anterieur','depart','debut','ancien')) else 'closing'
                    m=ms[-1]; v=amount(m.group()); side=explicit_side(m.group()) or coordinate_side(m,spans,col)
                    if 'debiteur' in n or side=='debit': v=-abs(v)
                    elif 'crediteur' in n or side=='credit': v=abs(v)
                    # Les soldes non signés et sans qualification sont signalés.
                    elif side is None: issues.append(f'Page {p["number"]} : signe du solde {"initial" if kind=="opening" else "final"} non explicite ; supposé positif, à vérifier.')
                    if kind=='opening': balances.setdefault(kind,str(v))
                    else: balances[kind]=str(v)
                pending=None; continue
            if SKIP.match(n): pending=None; continue
            m=START.match(txt)
            if m:
                pending=None; raw_date,raw_value,rest=m.groups(); off=m.start(3)
                allm=[x for x in MONEY.finditer(txt) if x.start()>=off]; flags=[]
                # Priorité aux montants situés dans les colonnes débit/crédit.
                located=[(x,coordinate_side(x,spans,col)) for x in allm]
                located=[(x,s) for x,s in located if s]
                if not allm:
                    issues.append(f'Page {p["number"]} : ligne datée sans montant — {txt[:220]}'); continue
                if located:
                    if len(located)>1: flags.append('Plusieurs montants en colonnes : vérifier le montant retenu')
                    chosen,side=located[-1]
                else:
                    chosen=allm[-1]; side=None
                    if len(allm)>1: flags.append('Plusieurs montants : vérifier le dernier montant retenu')
                    if chosen.end()<len(txt.rstrip()): flags.append('Texte après le montant : vérifier la ligne')
                sign=explicit_side(chosen.group())
                if sign and side and sign!=side: flags.append('Signe incompatible avec la colonne'); side=None
                elif sign: side=sign
                if not side: flags.append('Sens débit/crédit indéterminé')
                label=txt[off:chosen.start()].strip(' -|'); label=re.sub(r'\s{2,}',' ',label)
                if not label: label='(libellé manquant)'; flags.append('Libellé manquant')
                dt,inferred=parse_date(raw_date,year,end)
                vd,vi=(parse_date(raw_value,year,end) if raw_value else (None,False))
                if not dt: flags.append('Date invalide ou année manquante')
                if raw_value and not vd: flags.append('Date de valeur invalide ou incomplète')
                if inferred or vi: flags.append('Année déduite : vérifier')
                if p['method']=='OCR': flags.append('OCR : contrôler la transcription')
                try: val=str(abs(amount(chosen.group())))
                except InvalidOperation: issues.append(f'Page {p["number"]} : montant illisible — {txt[:220]}'); continue
                rows.append({'date':dt or '', 'value_date':vd or '', 'label':label, 'debit':val if side=='debit' else '', 'credit':val if side=='credit' else '', 'unknown':val if not side else '', 'page':p['number'], 'method':p['method'], 'raw':txt, 'flags':flags, 'confirmed':not flags})
                count+=1; pending=rows[-1]; continue
            # Pas de fusion spéculative des lignes de continuation : elles restent consultables dans le texte source.
            if pending and txt.strip() and not re.search(r'\b(?:date|operation|libelle|montant|debit|credit|solde|iban|bic|releve|www)\b',n):
                if len(txt)<130 and not MONEY.search(txt):
                    pending['flags'].append('Suite possible du libellé : consulter le texte source') if 'Suite possible du libellé : consulter le texte source' not in pending['flags'] else None
                    pending['confirmed']=False; pending=None
        if count==0: issues.append(f'Page {p["number"]} : aucune transaction reconnue ; vérifier la page source.')
    return {'bank':bank,'rows':rows,'issues':issues,'balances':balances,'pages':[{'number':p['number'],'method':p['method'],'text':'\n'.join(t for t,_ in p['lines'])} for p in pages], 'year':year}

def read_pages(data, accounting=False):
    pages=[]
    if data.startswith(b'%PDF-'):
        try:
            with pdfplumber.open(io.BytesIO(data)) as doc:
                if not 1<=len(doc.pages)<=MAX_PAGES: raise ValueError(f'Le PDF doit contenir de 1 à {MAX_PAGES} pages.')
                for i,page in enumerate(doc.pages):
                    words=[(w['x0'],w['top'],w['x1'],w['bottom'],w['text']) for w in page.extract_words()]
                    lines=lines_from_words(words); method='PDF texte'
                    has_transactions=any(START.match(t) and MONEY.search(t) for t,_ in lines)
                    if len(words)<20 or (not accounting and not has_transactions):
                        with pdfium.PdfDocument(data) as renderer:
                            pg=renderer[i]
                            try:
                                width,height=pg.get_size(); scale=min(3,(MAX_PIXELS/max(1,width*height))**.5*.97)
                                bitmap=pg.render(scale=scale)
                                try: im=bitmap.to_pil().copy()
                                finally: bitmap.close()
                            finally: pg.close()
                        lines=lines_from_words(ocr_words(im)); method='OCR'
                    pages.append({'number':i+1,'method':method,'lines':lines})
                    page.close()
        except Exception as e:
            if 'password' in str(e).lower() or 'password' in type(e).__name__.lower():
                raise ValueError('PDF protégé par mot de passe : déverrouillez-le localement avant import.') from e
            raise
    else:
        with Image.open(io.BytesIO(data)) as im:
            if im.format not in ('JPEG','PNG'): raise ValueError('Formats acceptés : PDF, JPG et PNG.')
            pages.append({'number':1,'method':'OCR','lines':lines_from_words(ocr_words(im))})
    return pages

def extract_document(data, fallback_year=None):
    return extract_rows(read_pages(data),fallback_year)
