# Mise en ligne de ConvertirFinance sur o2switch

Le site à publier est le contenu du dossier `public/` (pages statiques + un petit script PHP pour le formulaire).

## 1. Avant l'envoi : à compléter

| Fichier | À remplir |
|---|---|
| `public/mentions-legales.html` | Éditeur (nom ou raison sociale, statut, adresse, SIREN), directeur de la publication, e-mail |
| `public/confidentialite.html`, `public/conditions.html` | Nom de l'éditeur et e-mail de contact (repérés par `[À compléter]`) |
| `public/api/config.php` | `destinataire` (qui reçoit les demandes) et `expediteur` (adresse de votre domaine créée dans cPanel) |

Si le domaine n'est pas `convertirfinance.fr`, remplacez-le dans : toutes les pages (`canonical`, `og:url`, `og:image`), `sitemap.xml` et `robots.txt`.

## 2. Envoi

1. cPanel > Gestionnaire de fichiers > `public_html`.
2. Envoyer `convertirfinance-public.zip`, puis clic droit > Extraire.
3. Vérifier que les fichiers cachés `.htaccess` et `api/.htaccess` sont bien présents (Paramètres > « Afficher les fichiers cachés »).

## 3. HTTPS

cPanel > « Let's Encrypt SSL » (ou « SSL/TLS Status ») : générer le certificat pour le domaine et `www`. Le `.htaccess` redirige ensuite tout le trafic vers `https://` sans `www`.

## 4. Mesure d'audience (Matomo)

1. cPanel > Softaculous > Matomo : installer dans le dossier `stats` (adresse `https://convertirfinance.fr/stats/`).
2. Dans Matomo : Administration > Vie privée > Anonymiser les données : masquer 2 octets de l'adresse IP ; conserver les données brutes 25 mois au plus.
3. Si l'identifiant du site n'est pas `1`, le changer en tête de `public/site.js` (`ANALYTICS.siteId`).

Le traceur ne se charge qu'après un clic sur « Accepter » dans la bannière. Pour désactiver totalement la mesure d'audience, mettre `url: ''` dans `site.js` : la bannière disparaît.

## 5. Contrôles après mise en ligne

- `http://convertirfinance.fr` redirige vers `https://convertirfinance.fr/`.
- Une adresse inventée (`/test-404`) affiche la page 404 personnalisée.
- `https://convertirfinance.fr/api/config.php` est refusé.
- Le formulaire de contact envoie bien un e-mail.
- Tester les en-têtes sur https://securityheaders.com et la page sur https://pagespeed.web.dev.
- Déclarer `sitemap.xml` dans Google Search Console.

Le dossier privé `~/convertirfinance-data` (hors `public_html`) est créé automatiquement par le formulaire : il contient la clé anti-spam et les compteurs d'envois (une heure).
