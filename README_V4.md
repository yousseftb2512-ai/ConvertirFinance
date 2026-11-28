# ConvertirFinance V4 — Audit concurrentiel et extension du catalogue

Projet basé sur le prototype V3 et la maquette visuelle ConvertirFinance.

## Nouveautés

- Page d’accueil entièrement actualisée (navigation, catalogue à 5 onglets, tarifs, FAQ, contenus SEO, état des fonctions).
- Convertisseurs historiques conservés : relevé bancaire PDF/image → CSV ou XLSX ; bilan, résultat et trésorerie → CSV.
- Route `/outils-csv` : fusion de 2 à 10 CSV et export CSV/JSON, comparaison de 2 CSV par clé et export des différences. Traitement client uniquement. Limite 2 Mo par fichier.
- Route `/calculatrices` : BFR, fonds de roulement, trésorerie nette, autonomie de trésorerie, taux de marge et marge opérationnelle. Traitement client uniquement.
- Route `/guides` : trois guides en français sur relevés bancaires, bilans et CSV. Formulaire B2B `/lead` conservé depuis la V3.
- Route `/factures` : générateur simple de factures et devis de démonstration, calcul HT/TVA/TTC, export CSV et impression en PDF via le navigateur. Non conforme par défaut aux exigences légales d'une facture française.
- Fonctionnalités futures affichées « Bientôt » et non présentées comme existantes : scanner de factures et tickets, PDF → Excel générique, export QBO/OFX, fusion XLSX, cartes de visite, valorisation, frais Stripe/PayPal.

## Démarrage du moteur complet

```bash
cd application
pip install -r requirements.txt
python app.py
```

Puis ouvrir http://127.0.0.1:8000. Les outils nouveaux utilisent les routes ci-dessus. Les documents réels ne doivent pas être traités avant audit de sécurité et tests de fiabilité.

## Tests

```bash
cd application
PYTHONPATH=. python -m pytest -q
```

10 tests existants réussis sur le moteur et la gestion des comptes. En complément, vérifier manuellement ou via navigateur les interfaces V4 et les outils CSV.

## Publication

Le backend V3 est configuré comme application locale (filtre Host localhost). Ne pas modifier et déployer publiquement sans revue de sécurité, prise en charge des domaines autorisés et configuration de persistance du stockage et des comptes. Aucun paiement ou publicité n'est activé.

## Concurrence

L'architecture du catalogue s'inspire de catégories fonctionnelles observées sur https://bankgpt.io/fr/ai-tools en novembre 2026, avec identité, textes et code originaux.
