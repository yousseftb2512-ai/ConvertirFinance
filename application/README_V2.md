# BankExtract 0.2 — Pilote commercial local

Cette version reprend le moteur PDF/OCR et les exports de la V0.1, et ajoute le site vitrine, les quotas, les entreprises et les comptes collaborateurs. Les tarifs sont des hypothèses, pas des paiements actifs.

## Installation

1. Décompresser le ZIP sur votre ordinateur personnel. Installer Docker Desktop.
2. Dans le dossier BankExtract, lancer `docker compose up --build`.
3. Ouvrir http://127.0.0.1:8000/ dans votre navigateur. Pour tester le convertisseur, cliquer sur « Convertir gratuitement » puis « Essayer avec un exemple ».
4. Accéder à http://127.0.0.1:8000/admin. Identifiant : `admin`. Pour lire le mot de passe aléatoire généré au premier démarrage, ouvrir un second terminal dans le dossier et exécuter `docker compose exec bankextract cat /app/data/admin_initial.txt`.
5. Changer ce mot de passe depuis l'administration et supprimer le fichier initial : `docker compose exec bankextract rm /app/data/admin_initial.txt`.
6. Créer une entreprise fictive, choisir son forfait, copier les identifiants générés et les transmettre par un canal sécurisé. Les collaborateurs peuvent modifier leur mot de passe dans le convertisseur.
7. Pour arrêter : Ctrl+C puis `docker compose down`. Le volume conserve les comptes, les quotas et les prospects. `docker compose down -v` détruit ces données.

Sans Docker : suivre les instructions Python et Tesseract de README.md (V0.1). Les lanceurs restent compatibles. Le fichier initial se trouve alors dans `data/admin_initial.txt`. La variable `BANKEXTRACT_ADMIN_PASSWORD` (12 caractères minimum) permet de définir un mot de passe initial au lieu d'en générer un, uniquement sur une base neuve. Le fichier SQLite et les comptes ne sont pas fournis dans le ZIP. Ne pas exposer ce service local à Internet.

## Offres et fonctionnement

- Free : 20 pages par mois UTC et par cookie de navigateur, un document à la fois dans l'interface. Les images valent une page. Le cookie peut être effacé pour contourner le quota : protection anti-abus publique non fournie. Aucun script publicitaire n'est chargé, mais un emplacement est prévu sur la page d'accueil, séparée du traitement des documents.
- Business : 19,90 € HT/mois ou 199 €/an (tarifs proposés), 300 pages partagées, 3 comptes actifs par entreprise.
- Business Plus : 39,90 € HT/mois ou 399 €/an, 1 000 pages partagées, 10 comptes actifs.
- Enterprise : sur devis commercial, limite pilote fixe de 5 000 pages et 100 sièges, à adapter avant contractualisation.
- Les quotas sont comptabilisés avant extraction : un échec de lecture après réservation consomme le quota. Les fichiers rejetés en amont (format, taille, nombre de pages) ne le consomment pas. Chaque mois démarre un nouveau compteur. Les conversions sont limitées à une à la fois globalement dans ce pilote. La restriction Free d'un document par lot est une restriction d'interface : chaque requête API traite un seul fichier.
- L'administrateur crée, suspend et réactive les accès, modifie les forfaits, ajoute/désactive les collaborateurs, consulte les volumes et qualifie les prospects. Les mots de passe ne sont jamais affichés à nouveau. Pas de réinitialisation de mot de passe par e-mail ni de MFA. Les sessions expirent après 30 jours.
- Le formulaire de contact enregistre des demandes dans SQLite ; aucun e-mail n'est envoyé. Le chiffre d'affaires mensuel récurrent est théorique (prix mensuels affichés × licences actives hors Enterprise), pas une comptabilité, ne tient pas compte du paiement annuel, des remises, du recouvrement ou de la TVA. Paiements, factures, renouvellements et échéances sont hors application, gérés manuellement.

## Confidentialité et limites

Le moteur existant reste heuristique. Il est testé sur les PDF et scans fictifs inclus, pas sur un corpus de banques réelles. Les relevés, textes et transactions ne sont pas enregistrés en base ; ils transitent en mémoire côté serveur et navigateur. Les comptes, hashes de mots de passe PBKDF2, sessions hachées, métadonnées de consommation, contacts et compteurs de tentatives sont persistés en SQLite. Le traitement OCR peut utiliser des fichiers temporaires, et l'environnement peut laisser des traces. Pas de chiffrement SQLite au repos ni d'audit indépendant. Aucun service tiers ni régie publicitaire connecté.

Avant mise en ligne publique et traitement de données réelles : isolation des workers, limites de ressources et anti-abus solides, sécurité réseau et TLS, authentification renforcée et récupération de compte, gestion de la révocation et des durées de rétention, confidentialité et contrats RGPD, sécurité des sauvegardes, audit, tests multibanques et validation des licences logicielles. Une publicité externe nécessite une analyse de conformité et des mécanismes de consentement appropriés. Ne jamais transmettre aux régies les relevés ou données de transaction. Le nom BankExtract est provisoire : vérifier disponibilité du domaine et marque.

## Tests et structure

`python -m pip install pytest httpx` puis `python -m pytest -q` (environnement de tests isolé). Le document TESTS_V2.md détaille les vérifications et limites. Le guide README.md explique le moteur, l'installation Python et les exports de la V0.1 ; en cas de divergence le présent guide prévaut.

- app.py, engine.py : API, extraction et exports.
- accounts.py : comptes, quotas, gestion commerciale locale.
- static/home.html : site public et tarifs ; static/index.html : convertisseur ; static/admin.html : administration.
- exemples : PDF et images entièrement fictifs.
