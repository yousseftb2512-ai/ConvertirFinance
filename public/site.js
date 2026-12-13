'use strict';
/* ConvertirFinance V5 — navigation mobile, consentement aux cookies, mesure d'audience, formulaire de contact. */
(function () {
  // Mesure d'audience Matomo auto-hébergée sur o2switch (dossier /stats/). Laisser url vide pour la désactiver.
  const ANALYTICS = { url: '/stats/', siteId: '1' };
  const CONSENT_KEY = 'cf-consent';
  const CONSENT_DAYS = 182; // le choix est redemandé au bout de 6 mois

  /* ---------- Menu mobile ---------- */
  const toggle = document.querySelector('.nav-toggle');
  const menu = document.getElementById('menu-principal');
  if (toggle && menu) {
    const close = () => { toggle.setAttribute('aria-expanded', 'false'); menu.classList.remove('is-open'); };
    toggle.addEventListener('click', () => {
      const open = toggle.getAttribute('aria-expanded') !== 'true';
      toggle.setAttribute('aria-expanded', String(open));
      menu.classList.toggle('is-open', open);
      if (open) { const first = menu.querySelector('a'); if (first) first.focus(); }
    });
    menu.addEventListener('click', e => { if (e.target.closest('a')) close(); });
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && menu.classList.contains('is-open')) { close(); toggle.focus(); } });
  }

  /* ---------- Consentement ---------- */
  function readConsent() {
    try {
      const v = JSON.parse(localStorage.getItem(CONSENT_KEY) || 'null');
      if (!v || !v.choice || Date.now() - v.at > CONSENT_DAYS * 864e5) return null;
      return v.choice;
    } catch (e) { return null; }
  }
  function saveConsent(choice) {
    try { localStorage.setItem(CONSENT_KEY, JSON.stringify({ choice, at: Date.now() })); } catch (e) { /* stockage indisponible : le choix vaut pour la page */ }
  }
  function clearAnalyticsCookies() {
    document.cookie.split(';').map(c => c.split('=')[0].trim()).filter(n => /^_pk_|^mtm_/.test(n)).forEach(n => {
      document.cookie = n + '=; Max-Age=0; path=/';
      document.cookie = n + '=; Max-Age=0; path=/; domain=' + location.hostname.replace(/^www\./, '');
    });
  }
  let analyticsLoaded = false;
  function loadAnalytics() {
    if (analyticsLoaded || !ANALYTICS.url) return;
    analyticsLoaded = true;
    const _paq = window._paq = window._paq || [];
    _paq.push(['disableBrowserFeatureDetection']);
    _paq.push(['trackPageView'], ['enableLinkTracking']);
    _paq.push(['setTrackerUrl', ANALYTICS.url + 'matomo.php'], ['setSiteId', ANALYTICS.siteId]);
    const s = document.createElement('script');
    s.async = true; s.src = ANALYTICS.url + 'matomo.js';
    document.head.append(s);
  }

  function buildBanner() {
    const box = document.createElement('section');
    box.className = 'consent'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'false');
    box.setAttribute('aria-labelledby', 'consent-title'); box.hidden = true;
    const h = document.createElement('h2'); h.id = 'consent-title'; h.textContent = 'Mesure d’audience';
    const p = document.createElement('p');
    p.append('Avec votre accord, nous mesurons la fréquentation du site avec Matomo, hébergé chez notre hébergeur en France. Aucune publicité, aucune revente. Vous pouvez changer d’avis à tout moment depuis le pied de page. ');
    const more = document.createElement('a'); more.href = './confidentialite.html#cookies'; more.textContent = 'En savoir plus';
    p.append(more);
    const actions = document.createElement('div'); actions.className = 'consent-actions';
    const refuse = document.createElement('button'); refuse.type = 'button'; refuse.textContent = 'Refuser'; refuse.dataset.choice = 'refused';
    const accept = document.createElement('button'); accept.type = 'button'; accept.textContent = 'Accepter'; accept.dataset.choice = 'accepted';
    actions.append(refuse, accept);
    box.append(h, p, actions);
    actions.addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return;
      saveConsent(b.dataset.choice);
      if (b.dataset.choice === 'accepted') loadAnalytics(); else clearAnalyticsCookies();
      box.hidden = true;
    });
    document.body.append(box);
    return box;
  }
  if (ANALYTICS.url) {
    const banner = buildBanner();
    const choice = readConsent();
    if (choice === 'accepted') loadAnalytics();
    else if (!choice) banner.hidden = false;
    document.querySelectorAll('[data-open-consent]').forEach(b => b.addEventListener('click', () => { banner.hidden = false; banner.querySelector('button').focus(); }));
  } else {
    document.querySelectorAll('[data-open-consent]').forEach(b => { b.hidden = true; });
  }

  /* ---------- Formulaire de contact (validé ici puis côté serveur) ---------- */
  const form = document.getElementById('lead-form');
  if (!form) return;
  const status = document.getElementById('lead-status');
  const rules = {
    'lead-name': v => v.length < 2 ? 'Indiquez votre nom (2 caractères minimum).' : '',
    'lead-company': v => v.length < 2 ? 'Indiquez le nom de votre entreprise.' : '',
    'lead-email': v => !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v) ? 'Saisissez une adresse e-mail valide, par exemple prenom@entreprise.fr.' : '',
    'lead-message': v => v.length > 1000 ? 'Votre message dépasse 1 000 caractères.' : '',
    'lead-consent': (v, el) => !el.checked ? 'Cochez cette case pour que nous puissions vous répondre.' : ''
  };
  function check(el) {
    const rule = rules[el.id]; if (!rule) return true;
    const msg = rule(el.value.trim(), el);
    const out = document.getElementById(el.id + '-error');
    el.setAttribute('aria-invalid', msg ? 'true' : 'false');
    if (out) out.textContent = msg;
    return !msg;
  }
  Object.keys(rules).forEach(id => {
    const el = document.getElementById(id); if (!el) return;
    el.addEventListener('blur', () => { if (el.value || el.type === 'checkbox') check(el); });
    el.addEventListener('input', () => { if (el.getAttribute('aria-invalid') === 'true') check(el); });
  });
  let token = null;
  async function getToken() {
    if (token) return token;
    const r = await fetch('./api/contact.php?jeton=1', { headers: { Accept: 'application/json' }, credentials: 'same-origin' });
    if (!r.ok) throw new Error('Le formulaire est momentanément indisponible. Réessayez dans quelques minutes.');
    token = (await r.json()).jeton; return token;
  }
  form.addEventListener('focusin', () => { getToken().catch(() => {}); }, { once: true });
  form.addEventListener('submit', async e => {
    e.preventDefault();
    status.textContent = ''; status.className = 'form-note';
    const fields = Object.keys(rules).map(id => document.getElementById(id)).filter(Boolean);
    const invalid = fields.filter(el => !check(el));
    if (invalid.length) { invalid[0].focus(); status.textContent = 'Corrigez les champs signalés.'; status.classList.add('error'); return; }
    const button = form.querySelector('button[type=submit]');
    button.disabled = true;
    try {
      const body = {
        nom: form.elements.name.value.trim(), entreprise: form.elements.company.value.trim(),
        email: form.elements.email.value.trim(), message: form.elements.message.value.trim(),
        consentement: form.elements.consent.checked, site_web: form.elements.website.value,
        jeton: await getToken()
      };
      const r = await fetch('./api/contact.php', { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify(body), credentials: 'same-origin' });
      const data = await r.json().catch(() => ({}));
      if (!r.ok) { if (r.status === 400) token = null; throw new Error(data.erreur || 'Votre demande n’a pas été envoyée. Réessayez plus tard.'); }
      form.reset(); fields.forEach(el => el.removeAttribute('aria-invalid'));
      status.textContent = 'Demande envoyée. Nous vous répondrons par e-mail.'; status.classList.add('success');
    } catch (err) {
      status.textContent = err.message; status.classList.add('error');
    } finally { button.disabled = false; }
  });
})();
