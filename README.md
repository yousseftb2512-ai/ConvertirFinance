# ConvertirFinance

Projet SaaS français de conversion de documents financiers (relevés bancaires, bilans, comptes de résultat, tableaux de flux de trésorerie) vers CSV et Excel, avec des outils complémentaires : outils CSV, calculatrices financières, générateur de devis/factures de démonstration.

> **Statut : démonstration (V5).** Le projet n'est pas prêt à recevoir des documents bancaires ou comptables réels. Voir « Limites » ci-dessous.

## Organisation du dépôt

| Dossier / fichier | Contenu |
|---|---|
| `application/` | Serveur FastAPI : extraction PDF/OCR (`engine.py`), module comptable (`accounting.py`), comptes et quotas (`accounts.py`), routes (`app.py`), pages statiques, tests. |
| `public/` | Démo statique publiée sur Render (catalogue de 44 outils en 5 catégories, outils côté navigateur). |
| `apercu_statique/` | Copie de la démo statique, à ouvrir localement (`index.html`). |
| `design/` | Maquettes et captures de référence. |
| `index.html` | Redirige vers la démonstration. |
| `render.yaml` | Déploiement Render de la **seule** démo statique (`public/`). |
| `AGENTS.md` | Consignes pour les agents de code (priorités, règles, première mission). |
| `SPECIFICATIONS_SECURITE_V5.md` | Exigences techniques de sécurité. |
| `AUDIT_BANKGPT.md` | Analyse comparative et feuille de route. |
| `README_V4.md`, `README_V5.md` | Notes de version. |

## Ouvrir la démo statique

Ouvrir `public/index.html` dans un navigateur. Aucun serveur n'est nécessaire.

## Lancer l'application complète

Prérequis : Python 3.11 ou 3.12, et Tesseract OCR avec les langues `fra` et `eng` pour les documents scannés.

```bash
cd application
pip install -r requirements.txt
python app.py
```

Puis ouvrir http://127.0.0.1:8000. Une configuration Docker est aussi fournie (`docker compose up --build` dans `application/`). Détails : `application/README_V3.md`.

## Tests

```bash
cd application
PYTHONPATH=. python -m pytest -q
```

## Format d'export

CSV UTF-8 avec BOM, séparateur point-virgule, virgule décimale (compatible Excel français), ainsi qu'un export XLSX.

## Limites

- OCR imparfait ; tous les modèles de relevés bancaires ne sont pas testés.
- Conformité RGPD non validée ; aucun hébergement en France ni suppression exhaustive des données n'est garanti.
- Abonnements, paiements et publicité non opérationnels.
- Le générateur de factures est une maquette sans toutes les mentions légales obligatoires.
- Les parcours dans le navigateur n'ont pas encore été testés automatiquement.

Ne jamais activer le traitement de fichiers bancaires réels sans audit de sécurité, validation juridique et vérification de la localisation de l'hébergement.
