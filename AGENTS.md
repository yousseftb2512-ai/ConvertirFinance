# Instructions pour Codex — ConvertirFinance

## Produit et priorités
- Marché initial : France. Identité : ConvertirFinance, bleu marine, vert émeraude, blanc. Domaine cible : convertirfinance.fr.
- Export principal CSV UTF-8 BOM, séparateur point-virgule, virgule décimale ; préserver signes, dates et valeurs manquantes. Conserver l'export Excel existant lorsqu'il est disponible.
- Quatre modules : relevé bancaire, bilan comptable, compte de résultat, tableau de flux de trésorerie. Préserver les exercices N/N-1 et contrôles cohérents. Ne jamais inventer de montants ni affirmer une compatibilité universelle.
- Offres cibles : gratuit 20 pages/mois, publicité uniquement sur pages publiques ; Entreprise 19,90 € HT/mois, 300 pages, 3 utilisateurs ; Entreprise Plus 39,90 € HT/mois, 1 000 pages, 10 utilisateurs. Gestion manuelle des clients par le fondateur ; paiement automatisé à étudier ultérieurement.

## V4 — ajouts déjà présents
- Page d’accueil connectée et catalogue en cinq catégories : convertisseurs, factures/devis/reçus, scanners/OCR, tableurs CSV/Excel et calculatrices.
- Routes `/outils-csv`, `/calculatrices`, `/factures`, `/guides`, et export JSON dans l’API bancaire.
- Générateur facture/devis **de démonstration**, non destiné à la facturation légalement conforme. Outils CSV/financiers entièrement côté client.
- Fonctionnalités à venir explicitement distinguées des fonctionnalités disponibles. Consulter `AUDIT_BANKGPT.md` et `README_V4.md`.

## Première mission
1. Lire `application/README_V3.md`, `application/TESTS_V3.md` et inspecter l'architecture et les dépendances. Exécuter les tests et signaler toute erreur.
2. Maintenir la nouvelle page d’accueil V4, homogénéiser le design des pages `/convertir`, `/comptabilite` et `/admin` avec le design V4, renforcer les liens et pages SEO de chacun des quatre convertisseurs, vérifier la navigation mobile et les nouvelles pages par des tests dans le navigateur.
3. Renforcer la validation des fichiers, limites de taille/pages/temps et ressources OCR, protection anti-abus, authentification, sessions, CSRF, isolation des organisations et quotas, gestion des secrets et des fichiers temporaires. Éviter les journaux de données financières et les traceurs sur le convertisseur. Tester les exports contre l'injection de formules CSV.
4. Ajouter des tests de non-régression et de bout en bout sur corpus fictif, tester les erreurs et afficher les limites et lignes ambiguës. Documenter les commandes et résultats réels.
5. Préparer un déploiement Render de démonstration avec données fictives uniquement, sans exposer le moteur d'import ni les fonctions d'administration au public avant validation de sécurité. Ne pas engager de frais, acheter de domaine ni activer des paiements ou de la publicité sans validation du propriétaire.

## Règles
- Aucun fichier bancaire ou comptable réel, aucune donnée d'employeur, aucun secret dans les commits, tests ou journaux.
- Ne pas prétendre à une conformité RGPD, à une certification ou à un audit non réalisé.
- Ne pas modifier les prix ou quotas sans demande. Signaler les hypothèses et les limites.
- Procéder par étapes, conserver les tests existants, fournir un compte rendu de chaque changement et ne déployer qu'après revue et autorisation appropriées.

## Mise à jour V5 — confidentialité et honnêteté produit
- Conserver le catalogue de 44 fiches d’outils, toutes visibles sur la page d'accueil.
- Respecter les badges « Disponible » / « Bientôt » ; ne pas présenter un outil non implémenté comme utilisable.
- Conserver le grand bloc de confiance, la transparence sur le statut de la démo et les 3 pages Confidentialité / Conditions / Blog.
- Ne JAMAIS affirmer que les fichiers sont tous effacés ni que les serveurs sont basés en France avant mise en place, vérification technique et documentation vérifiable. Voir `SPECIFICATIONS_SECURITE_V5.md`.
- Déployer d'abord uniquement le site statique `public/` ; ne pas exposer les imports de documents réels pendant la phase pilote.
