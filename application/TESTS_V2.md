# Vérification de la V0.2

Résultat : 6 tests pytest passent. Tests JavaScript : `node --check` sur les scripts, aucune erreur de syntaxe.

- Extraction de 8 opérations sur PDF natif, PDF scanné et PNG fictifs : débits 1 103,60 €, crédits 3 000 €, écart de solde 0 €.
- Dates manquantes et changement d'année ; montants ambigus non devinés.
- Export CSV/XLSX ; neutralisation des formules importées ; contrôles sur les lignes non validées.
- Limites de taille et protection des origines/hôtes.
- Parcours commercial API : quota gratuit bloqué (quota réduit à 1 page pour le test), prospect enregistré, création d'une entreprise et de collaborateurs, authentification, partage du quota, limite des sièges, modification de mot de passe, changement de plan, suspension et refus d'accès administrateur pour un membre.

Non validés : test navigateur intégral (accès localhost bloqué par la politique de l'environnement), Docker Desktop, hébergement public, audit de sécurité, régie publicitaire, paiements/factures, relevés réels multibanques, charge concurrente. L'interface est fournie mais les parcours graphiques doivent être vérifiés localement avant un pilote.
