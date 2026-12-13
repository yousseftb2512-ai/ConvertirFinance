# Vérifications V3

Commande : `python -m pytest -q` — 10 tests réussis.

- Relevé fictif PDF natif, PDF scanné et PNG : 8 transactions, 1 103,60 € de débits, 3 000 € de crédits, rapprochement exact. Les tests historiques couvrent aussi les dates, les sens ambigus, les exports, les protections et les comptes professionnels.
- Bilan PDF fictif : 7 postes, dont actif net 130 000 € et passif 130 000 € pour N, 115 000 € pour N-1. Conservation des colonnes brut et amortissements et des valeurs manquantes.
- Compte de résultat PDF fictif : 8 postes, résultat net 25 000 € (N) et 15 000 € (N-1).
- Tableau de flux PDF fictif : 6 postes, flux négatifs conservés, rapprochement 15 000 € + 5 000 € = 20 000 € (N), 12 000 € + 3 000 € = 15 000 € (N-1).
- Compte de résultat scanné PNG : 8 postes reconnus, contrôles exacts, validation manuelle exigée.
- API CSV : export refusé avant validation, contrôle de l'actif/passif, protection des champs textuels contre les formules, conservation des signes, quota commun.
- Vérification syntaxique JavaScript : `node --check static/accounting.js` réussie.
- Test graphique local : accès au serveur interdit par Chromium (`ERR_BLOCKED_BY_ADMINISTRATOR`). Le parcours complet dans un navigateur n'a donc pas été confirmé. Docker non testé dans cet environnement.

Corpus exclusivement synthétique ; aucun taux de précision généralisable, aucun audit indépendant de sécurité ou de conformité.
