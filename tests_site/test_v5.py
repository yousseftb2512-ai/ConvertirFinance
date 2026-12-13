"""Tests navigateur du site ConvertirFinance prêt pour o2switch (Playwright + serveur PHP reproduisant .htaccess)."""
import json, os, re, shutil, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

SRC = Path(sys.argv[1]); OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
SITE = Path('/home/claude/site_test')
shutil.rmtree(SITE, ignore_errors=True); shutil.copytree(SRC, SITE)
# Configuration de test du formulaire (le fichier livré reste vide).
(SITE / 'api/config.php').write_text("<?php return ['destinataire'=>'test@example.com','expediteur'=>'site@example.com','nom_site'=>'ConvertirFinance','max_par_heure'=>3];")
MAIL = Path('/tmp/cf_mail.log'); MAIL.unlink(missing_ok=True)
shutil.rmtree('/tmp/convertirfinance-data', ignore_errors=True); shutil.rmtree('/home/claude/convertirfinance-data', ignore_errors=True)
PORT = 8790; BASE = f'http://127.0.0.1:{PORT}'
env = dict(os.environ, CF_MAIL_LOG=str(MAIL))
srv = subprocess.Popen(['php', '-S', f'127.0.0.1:{PORT}', '-t', str(SITE), '' + str(Path(__file__).parent / 'router.php') + ''], env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
R = []
def check(name, ok, detail=''):
    R.append({'test': name, 'ok': bool(ok), 'detail': str(detail)[:400]})

CONTRAST = open(Path(__file__).parent / 'contrast.js').read()
pages = sorted(p.name for p in SITE.glob('*.html'))
try:
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])

        # ---- 1. Chaque page, 4 largeurs d'écran, CSP active
        for label, w, h, mobile in [('320', 320, 640, True), ('390', 390, 844, True), ('768', 768, 1024, True), ('1366', 1366, 850, False)]:
            ctx = br.new_context(viewport={'width': w, 'height': h}, is_mobile=mobile, has_touch=mobile)
            ctx.add_init_script("localStorage.setItem('cf-consent', JSON.stringify({choice:'refused',at:Date.now()}))")
            for name in pages:
                pg = ctx.new_page(); errs, bad, ext = [], [], set()
                pg.on('console', lambda m, e=errs: m.type in ('error', 'warning') and 'Content Security Policy' in m.text and e.append(m.text) or (m.type == 'error' and e.append(m.text)))
                pg.on('pageerror', lambda x, e=errs: e.append(str(x)))
                pg.on('response', lambda r, b=bad: r.status >= 400 and not r.url.endswith('/404.html') and b.append(f'{r.status} {r.url}'))
                pg.on('request', lambda r, x=ext: not r.url.startswith(BASE) and not r.url.startswith(('data:', 'blob:')) and x.add(r.url))
                resp = pg.goto(f'{BASE}/{name}', wait_until='networkidle')
                expected = 404 if name == '404.html' else 200
                check(f'[{label}px] {name} : chargement', resp.status in (200, expected), resp.status)
                errs = [e for e in errs if not (name == '404.html' and '404' in e)]
                check(f'[{label}px] {name} : aucune erreur JS ni blocage CSP', not errs, '; '.join(errs))
                check(f'[{label}px] {name} : aucune ressource manquante', not bad, '; '.join(bad))
                over = pg.evaluate('document.documentElement.scrollWidth - window.innerWidth')
                check(f'[{label}px] {name} : pas de débordement horizontal', over <= 1, f'{over}px')
                check(f'[{label}px] {name} : aucun appel à un site tiers', not ext, ext)
                if label in ('390', '1366') and name in ('index.html', 'demo-convertisseur.html', 'confidentialite.html', '404.html', 'factures.html'):
                    pg.screenshot(path=str(OUT / f'{label}_{name[:-5]}.png'), full_page=(label == '1366' and name != 'index.html'))
                if label == '1366':
                    bad_c = pg.evaluate(CONTRAST)
                    check(f'Contraste WCAG AA : {name}', not bad_c, [f"{x['text']} ({x['ratio']}/{x['need']})" for x in bad_c][:8])
                    t0 = time.time(); pg.reload(wait_until='load'); dt = time.time() - t0
                    weight = pg.evaluate("performance.getEntriesByType('resource').reduce((s,r)=>s+(r.encodedBodySize||r.transferSize||0),0)+(performance.getEntriesByType('navigation')[0].encodedBodySize||0)")
                    check(f'Vitesse : {name} < 1 s et < 500 Ko', dt < 1 and weight < 500_000, f'{dt*1000:.0f} ms, {weight/1024:.0f} Ko')
                pg.close()
            ctx.close()

        ctx = br.new_context(viewport={'width': 1366, 'height': 850}, accept_downloads=True)
        pg = ctx.new_page()

        # ---- 2. Référencement et contenus
        titles, descs = {}, {}
        for name in pages:
            pg.goto(f'{BASE}/{name}')
            m = pg.evaluate("""() => ({t: document.title, d: document.querySelector('meta[name=description]')?.content || '',
              c: document.querySelector('link[rel=canonical]')?.href || '', r: document.querySelector('meta[name=robots]')?.content || '',
              og: document.querySelector('meta[property="og:image"]')?.content || '', ico: !!document.querySelector('link[rel=icon]'),
              h1: document.querySelectorAll('h1').length, lang: document.documentElement.lang,
              noalt: [...document.querySelectorAll('img')].filter(i => !i.hasAttribute('alt')).length,
              svgnolabel: [...document.querySelectorAll('svg')].filter(s => !s.closest('[aria-hidden=true]') && s.getAttribute('aria-hidden') !== 'true' && !s.getAttribute('aria-label') && !s.getAttribute('role') && !s.querySelector('title') && !s.classList.contains('sprite')).length,
              ctas: [...document.querySelectorAll('a.button.primary,a.btn:not(.secondary),.nav-cta')].filter(e => e.offsetParent && e.type !== 'submit' && !e.closest('form') && !e.closest('#outils')).map(e => e.textContent.trim())})""")
            titles[name] = m['t']; descs[name] = m['d']
            check(f'Meta : {name} titre 30–70 car. et description 50–170 car.', 30 <= len(m['t']) <= 70 and 50 <= len(m['d']) <= 170, f"{len(m['t'])} / {len(m['d'])}")
            if name != '404.html':
                check(f'Meta : {name} canonique + indexable', m['c'].startswith('https://convertirfinance.fr') and m['r'].startswith('index'), m['c'] + ' ' + m['r'])
            check(f'Meta : {name} image réseaux + favicon + lang=fr', m['og'].endswith('og-image.jpg') and m['ico'] and m['lang'] == 'fr')
            check(f'Structure : {name} un seul titre h1', m['h1'] == 1, m['h1'])
            check(f'Images : {name} toutes avec texte alternatif', m['noalt'] == 0 and m['svgnolabel'] == 0, f"{m['noalt']} img, {m['svgnolabel']} svg")
            ctas = set(m['ctas'])
            check(f'CTA unique : {name}', len(ctas) <= 1 or ctas <= {'Essayer la démo', 'Tester un exemple'}, ctas)
        check('Meta : titres tous différents', len(set(titles.values())) == len(titles))
        check('Meta : descriptions toutes différentes', len(set(descs.values())) == len(descs))

        # ---- 3. Liens internes et fichiers techniques
        broken = []
        for name in pages:
            pg.goto(f'{BASE}/{name}')
            for h in pg.eval_on_selector_all('a[href]', "els => els.map(e => e.getAttribute('href'))"):
                if h.startswith(('http', 'mailto:', 'tel:')) or h == '#': continue
                path, _, frag = h.split('?')[0].partition('#')
                target = path.replace('./', '/').lstrip('/') or name
                if path and not (SITE / target).exists(): broken.append(f'{name} -> {h}'); continue
                if frag:
                    p2 = ctx.new_page(); p2.goto(f'{BASE}/{target}')
                    if p2.locator(f"[id='{frag}']").count() == 0: broken.append(f'{name} -> {h} (ancre)')
                    p2.close()
        check('Liens internes : aucun lien cassé', not broken, broken)
        sm = pg.request.get(f'{BASE}/sitemap.xml').text()
        locs = re.findall(r'<loc>https://convertirfinance.fr(/[^<]*)</loc>', sm)
        missing = [l for l in locs if not (SITE / (l.lstrip('/') or 'index.html')).exists()]
        check('Sitemap : toutes les URL existent', locs and not missing, missing)
        check('robots.txt : présent avec le sitemap', 'Sitemap: https://convertirfinance.fr/sitemap.xml' in pg.request.get(f'{BASE}/robots.txt').text())
        r404 = pg.goto(f'{BASE}/dossier/page-qui-nexiste-pas')
        check('Page 404 : statut 404 + page personnalisée + styles chargés en profondeur', r404.status == 404 and 'Cette page n’existe pas' in pg.content() and pg.evaluate("getComputedStyle(document.querySelector('.site-header')).position") == 'sticky')
        pg.screenshot(path=str(OUT / '1366_404_profond.png'))
        check('Sécurité : config.php inaccessible', pg.request.get(f'{BASE}/api/config.php').status == 404)
        check('Sécurité : README.md non servi', pg.request.get(f'{BASE}/README.md').status == 404)
        hdr = pg.request.get(f'{BASE}/index.html').headers
        check('Sécurité : en-têtes CSP et anti-iframe', "script-src 'self'" in hdr.get('content-security-policy', '') and hdr.get('x-frame-options') == 'DENY')

        # ---- 4. Bannière cookies et mesure d'audience
        for choice in ('Refuser', 'Accepter'):
            c2 = br.new_context(viewport={'width': 1366, 'height': 850}); p2 = c2.new_page(); stats = []
            p2.route('**/stats/matomo.js', lambda r: (stats.append(r.request.url), r.fulfill(status=200, content_type='application/javascript', body='/* test */')))
            p2.goto(f'{BASE}/index.html', wait_until='networkidle')
            visible = p2.locator('.consent').is_visible()
            if choice == 'Refuser': p2.screenshot(path=str(OUT / '1366_banniere_cookies.png'))
            check(f'Cookies : bannière affichée à la 1re visite', visible)
            check(f'Cookies : aucun traceur avant le choix ({choice})', not stats)
            b1 = p2.locator('.consent button', has_text='Refuser').bounding_box(); b2 = p2.locator('.consent button', has_text='Accepter').bounding_box()
            check('Cookies : « Refuser » aussi visible que « Accepter »', abs(b1['width'] - b2['width']) < 2 and abs(b1['height'] - b2['height']) < 2)
            p2.click(f'.consent button:has-text("{choice}")'); p2.wait_for_timeout(300)
            check(f'Cookies : {choice} -> traceur {"chargé" if choice == "Accepter" else "jamais chargé"}', bool(stats) == (choice == 'Accepter'), stats)
            p2.reload(wait_until='networkidle')
            check(f'Cookies : choix « {choice} » mémorisé', not p2.locator('.consent').is_visible())
            p2.click('[data-open-consent]'); check('Cookies : « Gérer les cookies » rouvre la bannière', p2.locator('.consent').is_visible())
            c2.close()

        # ---- 5. Menu mobile
        cm = br.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
        cm.add_init_script("localStorage.setItem('cf-consent', JSON.stringify({choice:'refused',at:Date.now()}))")
        m = cm.new_page(); m.goto(f'{BASE}/index.html')
        check('Mobile : menu fermé au départ, CTA visible', not m.locator('#menu-principal').is_visible() and m.locator('.nav-cta').is_visible())
        m.click('.nav-toggle'); m.wait_for_timeout(250)
        check('Mobile : le bouton Menu ouvre les 8 liens', m.locator('#menu-principal a:visible').count() == 8 and m.get_attribute('.nav-toggle', 'aria-expanded') == 'true')
        m.screenshot(path=str(OUT / '390_menu_ouvert.png'))
        m.keyboard.press('Escape'); check('Mobile : Échap referme le menu', not m.locator('#menu-principal').is_visible())
        cm.close()

        # ---- 6. Formulaire de contact
        cf = br.new_context(viewport={'width': 1366, 'height': 850})
        cf.add_init_script("localStorage.setItem('cf-consent', JSON.stringify({choice:'refused',at:Date.now()}))")
        f = cf.new_page(); f.goto(f'{BASE}/index.html#contact', wait_until='networkidle')
        f.click('#lead-form button[type=submit]'); f.wait_for_timeout(200)
        errs = f.eval_on_selector_all('.field-error', 'els => els.map(e => e.textContent).filter(Boolean)')
        check('Formulaire : champs vides refusés avec messages clairs', len(errs) == 4, errs)
        f.fill('#lead-name', 'Jeanne Test'); f.fill('#lead-company', 'Société fictive'); f.fill('#lead-email', 'pas-un-email')
        f.click('#lead-form button[type=submit]')
        check('Formulaire : e-mail invalide signalé', 'adresse e-mail valide' in f.text_content('#lead-email-error'))
        f.fill('#lead-email', 'jeanne@example.com'); f.check('#lead-consent'); f.fill('#lead-message', 'Bonjour, 200 relevés par mois.')
        f.click('#lead-form button[type=submit]'); f.wait_for_timeout(600)
        st = f.text_content('#lead-status')
        check('Anti-spam : envoi en moins de 3 s refusé', 'trop rapide' in st, st)
        f.screenshot(path=str(OUT / '1366_formulaire_erreur.png'), clip={'x': 0, 'y': 0, 'width': 1366, 'height': 850})
        f.wait_for_timeout(3200); f.click('#lead-form button[type=submit]'); f.wait_for_timeout(800)
        st = f.text_content('#lead-status')
        check('Formulaire : envoi valide accepté', 'Demande envoyée' in st, st)
        check('Formulaire : e-mail reçu avec Reply-To', MAIL.exists() and 'Reply-To: jeanne@example.com' in MAIL.read_text() and 'Société fictive' in MAIL.read_text())
        f.locator('#lead-status').scroll_into_view_if_needed(); f.screenshot(path=str(OUT / '1366_formulaire_ok.png'))
        api = f'{BASE}/api/contact.php'
        tok = f.request.get(api + '?jeton=1').json()['jeton']; time.sleep(3.2)
        body = {'nom': 'Robot', 'entreprise': 'Spam', 'email': 'a@b.fr', 'message': '', 'consentement': True, 'jeton': tok}
        before = MAIL.read_text() if MAIL.exists() else ''
        r = f.request.post(api, data=json.dumps({**body, 'site_web': 'http://spam'}), headers={'Content-Type': 'application/json'})
        check('Anti-spam : champ piège rempli -> rien envoyé', r.status == 200 and (MAIL.read_text() if MAIL.exists() else '') == before)
        r = f.request.post(api, data=json.dumps({**body, 'jeton': tok[:-2] + 'xx'}), headers={'Content-Type': 'application/json'})
        check('Anti-spam : jeton falsifié refusé', r.status == 400)
        r = f.request.post(api, data=json.dumps({k: v for k, v in body.items() if k != 'jeton'}), headers={'Content-Type': 'application/json'})
        check('Anti-spam : sans jeton refusé', r.status == 400)
        r = f.request.post(api, data=json.dumps({**body, 'message': 'http://a http://b http://c'}), headers={'Content-Type': 'application/json'})
        check('Anti-spam : message rempli de liens refusé', r.status == 422)
        r = f.request.post(api, data=json.dumps({**body, 'email': 'x@y.fr\r\nBcc: v@z.fr'}), headers={'Content-Type': 'application/json'})
        check('Sécurité : injection d’en-tête e-mail refusée', r.status in (422, 429))
        r = f.request.post(api, data=json.dumps(body), headers={'Content-Type': 'application/json', 'Origin': 'https://site-pirate.example'})
        check('Sécurité : appel depuis un autre site refusé', r.status == 403)
        r = f.request.post(api, form={'nom': 'x'})
        check('Sécurité : format non JSON refusé', r.status == 415)
        codes = [f.request.post(api, data=json.dumps(body), headers={'Content-Type': 'application/json'}).status for _ in range(4)]
        check('Anti-spam : limite d’envois par heure', 429 in codes, codes)
        cf.close()

        # ---- 7. Outils (non-régression)
        pg.goto(f'{BASE}/calculatrices.html')
        for k, v in {'stocks': 50000, 'creances': 30000, 'dettes': 20000, 'capitaux': 100000, 'immo': 70000}.items(): pg.fill(f'#{k}', str(v))
        check('Outils : calculatrice BFR = 60 000 €', pg.text_content('#bfrOut').replace(' ', ' ').startswith('60 000'))
        pg.goto(f'{BASE}/factures.html'); pg.locator('#lines input').nth(1).fill('3'); pg.locator('#lines input').nth(2).fill('150')
        check('Outils : facture 3 × 150 € = 450 € HT', '450,00' in pg.text_content('#invoicePreview'))
        pg.goto(f'{BASE}/demo-convertisseur.html'); pg.click('.module[data-key=bilan]')
        check('Outils : démo convertisseur, changement de document', 'Bilan' in pg.text_content('#docTitle'))
        with pg.expect_download() as d: pg.click('#download')
        check('Outils : démo, téléchargement CSV', Path(d.value.path()).read_bytes().startswith(b'\xef\xbb\xbf'))
        br.close()
finally:
    srv.terminate()

(OUT / 'resultats.json').write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding='utf-8')
ok = sum(r['ok'] for r in R); print(f'{ok}/{len(R)} réussis')
for r in R:
    if not r['ok']: print('ÉCHEC:', r['test'], '|', r['detail'])
