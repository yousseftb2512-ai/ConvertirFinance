# Tests navigateur du site public

Prérequis : PHP 8.1+, Python 3, Playwright et Google Chrome.

```bash
python3 tests_site/test_v5.py public /tmp/resultats-site
```

Le script lance un serveur PHP qui reproduit les en-têtes de `public/.htaccess`, puis vérifie : chargement sans erreur ni blocage CSP sur 4 largeurs d'écran, contraste WCAG AA, poids et vitesse des pages, balises meta, liens, sitemap, page 404, bannière de cookies, menu mobile, formulaire et anti-spam, et les outils. Les captures sont enregistrées dans le dossier de sortie.
