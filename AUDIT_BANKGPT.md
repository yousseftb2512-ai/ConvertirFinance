# Audit fonctionnel — BankGPT / ConvertirFinance

Sources publiques consultées en novembre 2026 :

- https://bankgpt.io/fr/ai-bank-statement-converter
- https://bankgpt.io/fr/ai-tools
- https://bankgpt.io/fr/pricing

## Fonctionnalités observées chez BankGPT

- Convertisseur bancaire acceptant PDF/images, lots jusqu'à 20 fichiers/ZIP, prévisualisation, extraction assistée par IA, export CSV/QBO/OFX/JSON/Excel.
- Bibliothèque de cinq catégories : convertisseurs de fichiers ; générateurs de factures/reçus/devis ; scanners/OCR ; outils de tableur (fusion, comparaison, rapprochement) ; calculatrices financières.
- Contenu éditorial : tutoriels, explications des usages, questions fréquentes ; accès rapide aux offres.
- Les performances, certifications et affirmations commerciales de ce concurrent n'ont pas été vérifiées de manière indépendante.

## Comparaison avec notre V3

**Déjà présent :** relevés bancaires PDF/image, OCR, contrôles de solde, export CSV/XLSX, bilan, compte de résultat, tableau de trésorerie, gestion de quotas et administration.

**Développé dans notre V4 :**

1. Menu et catalogue avec les cinq catégories fonctionnelles, plus guides, FAQ et offres.
2. Fusion locale de CSV, export CSV/JSON, comparaison de CSV par clé.
3. Trois calculatrices financières (BFR/FRNG/TN, autonomie de trésorerie, marge).
4. Générateur simple de facture et devis avec TVA et export CSV / impression PDF navigateur, **à usage de démonstration**.
5. JSON pour le convertisseur bancaire API existant.
6. Formulaire de prise de contact B2B conservé et relié à l'API `/lead` dans l'application locale.

**Prévu, non développé :** OCR facture et ticket, facture PDF vers Excel, conversion générique PDF/image/TXT vers Excel, PDF vers Markdown, scanner cartes, fusion XLSX, analyse Excel, calcul de valorisation, CAC/CLV, frais Stripe/PayPal, export bancaire QBO/OFX, import ZIP multipages à grand volume, factures conformes en France.

## Priorisation proposée

1. **Qualité et sécurité des quatre convertisseurs** sur corpus fictif représentatif de banques françaises, contrôles documentés, traitement des erreurs.
2. **Import en lots sécurisé** et fichiers XLSX/JSON/QBO/OFX quand les schémas de sortie seront testés.
3. **Factures PDF vers CSV/Excel** et tickets justificatifs, avec rapprochement bancaire, pertinents pour les cabinets comptables.
4. **Outils CSV et facturation** et calculatrices enrichies selon retours utilisateurs.
5. **Abonnements** 19,90/39,90 € HT, puis SEO / publicités uniquement sur pages non sensibles.

Le site ConvertirFinance utilise un design, des textes et du code originaux ; aucune capture ni contenu intégral de BankGPT n'a été réutilisé.
