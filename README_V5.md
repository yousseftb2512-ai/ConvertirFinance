# ConvertirFinance V5 — catalogue et confidentialité

## Où ouvrir le site ?
- Dans un navigateur : `public/index.html` (ou `apercu_statique/index.html`).
- Le fichier `index.html` à la racine redirige vers la démonstration. Les pages en ligne ne requièrent pas de serveur Python.
- Les outils OCR et la gestion commerciale sont dans `application/`. Ils ne sont PAS connectés à la démo statique.

## Nouvelle interface
- Les cinq familles d'outils, inspirées par les besoins présentés dans les captures, sont désormais toutes visibles dans le catalogue.
- Un outil qui n'a pas été implémenté est étiqueté `Bientôt` et n'a pas d'action trompeuse.
- Le grand bloc « Confidentialité et sécurité » distingue ce qui est vrai de la démo et ce qui constitue un objectif pour la production.
- Nouvelles pages : `confidentialite.html`, `conditions.html` et `blog.html`.

## Mise en ligne de la démo sur Render
1. Importer le **contenu** du dossier ConvertirFinance dans un dépôt GitHub.
2. Créer un site statique sur Render connecté à ce dépôt.
3. Indiquer `public` comme dossier de publication. Aucun build n'est nécessaire.
4. Tester les liens et la compatibilité mobile avant de communiquer l'URL.
5. Ne jamais activer les traitements de fichiers bancaires réels sans audits de sécurité, validation juridique et vérification de la localisation d'hébergement.

## Sécurité et obligations
Les textes de confidentialité sont des éléments de communication préliminaires, **pas** une certification de sécurité, de suppression exhaustive ou d'hébergement en France. L'objectif d'un hébergement en France nécessite le choix d'un datacenter français (le seul fait d'utiliser Render n'est pas une preuve). Voir `SPECIFICATIONS_SECURITE_V5.md`.

## Tests exécutés
- 10 tests automatisés existants de l'API V3 : réussis.
- Vérification syntaxique JavaScript et Python : réussie.
- Vérification des liens relatifs de la démo statique : aucune cible manquante.
- Contrôle HTML structurel : 44 cartes d'outils, 5 groupes tous visibles.
- Test de navigation via Chromium : bloqué par la politique du navigateur de l'environnement, non validé.
