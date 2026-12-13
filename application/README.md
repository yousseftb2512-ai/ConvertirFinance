> **Version 0.2 : commencer par [README_V2.md](README_V2.md).** Le guide ci-dessous documente le moteur historique V0.1.

# BankExtract | MVP 0.1

Application web locale en français qui extrait les mouvements bancaires de PDF textuels, PDF scannés et images JPEG/PNG puis les exporte en CSV ou XLSX. **Cette version n'est pas un service public hébergé, ni un produit audité pour des données clients réelles.**

## Démarrage (recommandé : Docker Desktop)

1. Décompresser le ZIP sur votre ordinateur personnel. Installer Docker Desktop (ou Docker Engine + Compose sous Linux).
2. Ouvrir un terminal dans le dossier `BankExtract`.
3. Exécuter `docker compose up --build` (internet nécessaire au premier build pour télécharger les dépendances).
4. Ouvrir **http://127.0.0.1:8000**. Cliquer sur « Essayer avec un exemple ».
5. Pour arrêter, Ctrl+C dans le terminal, puis `docker compose down`.

Le port est lié à 127.0.0.1, pas à votre réseau local. Le conteneur est prévu en lecture seule, avec un espace temporaire en mémoire. La configuration Docker est fournie mais n'a pas été testée ici ; les tests ont porté sur l'exécution Python native.

## Sans Docker

- Installer Python 3.11 ou 3.12 et Tesseract OCR avec les langues français (`fra`) et anglais (`eng`). Vérifier `tesseract --list-langs` dans le terminal. Sous Windows, installer Tesseract et ajouter son répertoire au PATH. Sur Debian/Ubuntu : `sudo apt install tesseract-ocr tesseract-ocr-fra tesseract-ocr-eng`. Sur macOS avec Homebrew : `brew install tesseract tesseract-lang`.
- Windows : double-cliquer sur `lancer_windows.bat`.
- Mac/Linux : ouvrir le dossier dans le terminal et exécuter `sh lancer_mac_linux.sh`.
- Ouvrir http://127.0.0.1:8000. Le PDF natif ne nécessite pas Tesseract si sa couche de texte est exploitable.

## Parcours utilisateur

1. Importer jusqu'à 20 fichiers par lot (15 Mo par fichier et 25 pages par PDF).
2. Optionnel : saisir une année de secours lorsque le document ne contient aucune année exploitable.
3. Analyser. Les PDF textuels sont lus par coordonnées ; si le texte est insuffisant, le moteur applique un OCR local. Les PDF image et photos utilisent Tesseract.
4. Contrôler les lignes, en particulier les montants indéterminés, les dates déduites et toutes les lignes OCR. Cliquer sur la source pour lire le texte de la page ; comparer avec l'original. Les lignes peuvent être modifiées, supprimées ou ajoutées (pour une saisie manuelle, vérifier l'attribution au fichier ; la première source est utilisée si plusieurs documents sont chargés).
5. Le rapprochement par document compare solde initial + crédits - débits au solde final si ces soldes sont reconnus. Il ne prouve pas l'exhaustivité des opérations. Les doublons potentiels sont signalés, pas supprimés automatiquement.
6. Exporter : CSV UTF-8 avec BOM, séparateur point-virgule et virgule décimale pour Excel français ; XLSX avec dates et montants numériques, filtres, en-têtes figés, onglet Synthèse et formules de totalisation. Le fichier inclut la source, la page, la méthode et l'état de validation. Les exports bloquent les lignes dont le sens ou la date demeure indéterminé. Il est possible d'autoriser explicitement une exportation de lignes non validées mais complètes.
7. « Tout effacer » supprime l'état de la session côté interface. Il n'existe pas de compte utilisateur, de base de données, de stockage persistant ou de télémétrie dans l'application. Les fichiers exportés restent sur votre ordinateur. Tesseract peut créer des fichiers temporaires durant l'OCR ; ils sont normalement supprimés à la fin du traitement. Le système d'exploitation peut conserver des traces, des fichiers temporaires ou des caches en dehors du contrôle de l'application.

## Limites et confidentialité

- Le moteur est heuristique, calibré sur un exemple fictif français. Les noms de banques détectés sont des correspondances textuelles, pas une certification de prise en charge de leurs formats. Pas encore validé sur des relevés authentiques de banques spécifiques.
- La lecture peut omettre des opérations ou mal interpréter certaines mises en page, les libellés multilignes, les dates, les signes et les devises. Le contrôle des soldes peut être indisponible ou trompeur si les soldes sont eux-mêmes mal lus. Les montants sont destinés à des relevés en euros ; traitement multi-devises non garanti. Les PDF avec mot de passe doivent être déverrouillés localement. Photos floues, manuscrits, rotation, tableaux complexes et scans mixtes nécessitent des tests supplémentaires. Ne pas utiliser comme outil de comptabilité sans rapprochement manuel.
- Les limites de taille et de concurrence, l'absence de stockage persistant, le blocage des origines externes et la neutralisation des formules importées réduisent certains risques. Ce n'est pas un audit de sécurité : utiliser exclusivement sur des documents fictifs/anonymisés pendant le pilote ; aucun fichier ne doit provenir de l'employeur.
- Ne pas exposer le serveur sur Internet. Avant commercialisation : isoler le traitement des documents non fiables dans des workers dédiés, limiter CPU/mémoire/débit, établir une authentification robuste, HTTPS et contrôle d'accès multi-tenant, protéger les données et les sauvegardes, définir rétention et suppression, contrats sous-traitants et politique RGPD, audit de sécurité, vérification des licences des dépendances, tests sur corpus réel consentis/anonymisés, procédure de gestion d'incidents. Aucun de ces dispositifs de production n'est fourni dans ce MVP. Pas de module Stripe ni de facturation à ce stade.

## Structure

- `app.py` — API FastAPI, contrôles de requête et exports
- `engine.py` — extraction PDF, OCR, dates, montants, règles et alertes
- `static/` — interface HTML, CSS, JS sans dépendance web externe
- `exemples/` — relevé fictif et variantes scannées
- `tests/` — tests de non-régression

## Tests

Après installation des dépendances : `python -m pip install pytest httpx` puis `python -m pytest -q` dans le dossier projet. Les fixtures sont incluses. Pour régénérer les exemples : `python -m pip install reportlab`, puis `python generate_demo.py`.

Résultat de référence du relevé fictif : 8 opérations, 1 103,60 € de débits, 3 000,00 € de crédits, solde initial 1 250,00 €, solde final 3 146,40 €. Les lignes OCR sont volontairement marquées à vérifier.

## Feuille de route business

- V0.2 : corpus diversifié, extraction par profils de banques, import de plusieurs comptes et rapprochement par compte et devise, score de qualité et visualisation du document côte à côte.
- V0.3 : pilote fermé avec experts-comptables, tests d'exactitude par champ, parcours de correction et export vers logiciels comptables.
- V1 : architecture SaaS sécurisée, conformité, abonnement, facturation, quotas, assistance. Définir les tarifs après mesure des coûts et validation de la disposition à payer. Vérifier le nom commercial et la disponibilité du domaine avant choix définitif.
