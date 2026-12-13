# Convertir Relevé Bancaire — V3 (pilote local)

Projet français de conversion de relevés bancaires et états financiers en CSV. Version fondée sur la V2 BankExtract. Le nom de domaine convertirrelevebancaire.fr est envisagé mais non vérifié, non réservé et non configuré.

## Démarrage rapide
1. Décompresser le ZIP sur un ordinateur personnel.
2. Avec Docker Desktop installé et démarré, ouvrir un terminal dans le dossier BankExtract et lancer `docker compose up --build`.
3. Ouvrir `http://127.0.0.1:8000/`. Pour le relevé bancaire : `/convertir`. Pour les documents comptables : `/comptabilite`. Pour gérer les clients : `/admin`.
4. Essayer les exemples fictifs ; dans l'espace comptable, choisir le type de document et cliquer sur « Essayer un document fictif ». Vérifier chaque ligne, cocher les validations et télécharger le CSV.
5. Pour l'administration, identifiant `admin`, mot de passe initial dans le conteneur : `docker compose exec bankextract cat /app/data/admin_initial.txt`. Le changer puis supprimer le fichier initial. Pour une installation Python, il est dans `data/admin_initial.txt`.
6. Arrêt : Ctrl+C puis `docker compose down`. Le volume conserve les comptes. Ne pas utiliser `down -v` sauf si vous souhaitez effacer ces données.

Alternative : installer Python 3.11/3.12 et Tesseract (fra + eng), puis lancer `lancer_windows.bat` (Windows) ou `sh lancer_mac_linux.sh` (Mac/Linux). Les installations et le téléchargement des dépendances nécessitent Internet la première fois. L'application tourne en local. Ne pas exposer directement ce pilote à Internet.

## Les quatre modules
- Relevé bancaire : PDF/scan/photo vers CSV (Excel toujours disponible), dates, débits, crédits, montants nets et rapprochement du solde.
- Bilan : actif/passif, brut, amortissements, net N et net N-1 si les en-têtes sont reconnus. Contrôle d'égalité des totaux actif/passif et alertes brut-amortissements-net.
- Compte de résultat : postes, montants N et N-1 ; contrôle total produits - total charges - résultat net lorsque les trois libellés sont identifiés et non ambigus.
- Tableau de flux de trésorerie : postes N et N-1 ; contrôle trésorerie initiale + variation - finale si les trois libellés sont reconnus. Ce module interprète « compte de trésorerie » comme un tableau de flux de trésorerie, non comme un budget prévisionnel.

Les documents comptables utilisent un même schéma CSV : type, rubrique, poste, année N/N-1, unité, brut N, amortissements N, montant N, montant N-1, source, page, méthode et validation. Les deux colonnes brut/amortissements restent vides pour les autres états. Encodage UTF-8 avec BOM, point-virgule, virgule décimale. Les montants négatifs sont conservés. Les champs vides sont différents de zéro. Les montants ne sont pas recalculés à partir des autres champs et l'unité n'est pas convertie. Choisir l'exercice et l'unité inscrits sur le document (euros, milliers ou millions). Les lignes identifiées sont modifiables ; des lignes peuvent être ajoutées ou supprimées. Comparer le texte et le document original et valider chaque ligne. Une validation humaine est une attestation de l'utilisateur et non une certification comptable.

Les modèles reconnus sont encore limités : en-têtes visibles sur une seule ligne (exercices N/N-1 ou années explicites ; bilan Brut/Amortissements/Net/N-1), colonnes espacées, un type d'état par fichier, section Actif ou Passif explicitement indiquée pour les bilans. Pas de prise en charge garantie des CERFA/liaisses fiscales, en-têtes complexes, tableaux imbriqués, périodes autres qu'annuelles, colonnes multiples non reconnues ou documents réels. Des lignes peuvent être omises ou mal attribuées. Le texte source est disponible. Si aucun contrôle n'est calculable, ce n'est pas une garantie de conformité. Les contrôles sont indicatifs, et un écart nul ne garantit pas l'exhaustivité. Pas de catégorisation PCG automatique ni de génération de bilan à partir d'un relevé.

## Modèle commercial conservé
Accès gratuit : 20 pages mensuelles par navigateur ; Entreprise : 19,90 € HT/mois, 300 pages partagées, 3 utilisateurs ; Entreprise Plus : 39,90 € HT/mois, 1 000 pages, 10 utilisateurs. Les quotas sont partagés par les quatre modules et consommés à la réservation, même en cas d'échec après réservation. Les documents comptables sont importés individuellement dans la V3, même pour les offres payantes ; le traitement par lot de relevés bancaires reste disponible pour les comptes professionnels. L'espace administrateur et la gestion manuelle des licences restent en place. Publicité non connectée, aucun paiement actif, tarifs indicatifs non contractualisés.

## Sécurité et limites
Application locale ; les documents et les résultats ne sont pas enregistrés dans la base de comptes. OCR local Tesseract, aucun transfert à un service tiers. Ne pas utiliser de données réelles avant audit, durcissement réseau, anti-abus, validation de la gestion des fichiers temporaires, authentification renforcée et conformité RGPD. Le quota gratuit par cookie peut être contourné. En production, il faut un hébergement sécurisé, limiter les ressources par utilisateur, renforcer les quotas, valider des formats réels et organiser les obligations RGPD. La publicité est prévue seulement sur les pages publiques. Les fichiers de test sont entièrement fictifs.

## Tests
`python -m pip install pytest httpx` puis `python -m pytest -q`. Dix tests automatisés passent : six tests historiques et quatre nouveaux tests. Le navigateur Chromium de l'environnement a refusé l'accès au serveur local (`ERR_BLOCKED_BY_ADMINISTRATOR`) ; test graphique de bout en bout non validé. Voir TESTS_V3.md. Les guides V1/V2 restent fournis pour référence historique ; le guide V3 prévaut.
