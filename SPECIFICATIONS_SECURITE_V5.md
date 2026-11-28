# ConvertirFinance V5 — exigences à valider avant production

## Statut
Le site est une démonstration. Ne jamais présenter la suppression, l'absence de stockage ou l'hébergement français comme des garanties déjà vérifiées.

## Critères de livraison obligatoires
1. Identifier et documenter tous les endroits où le PDF brut, les images intermédiaires et les textes OCR peuvent être écrits (fichiers temporaires, logs, mémoire, exceptions, sauvegardes).
2. Garantir la suppression déterministe après conversion, y compris sur échec / timeout ; tester par instrumentation sur documents fictifs.
3. Contrôler les éventuelles traces des fournisseurs OCR, proxy, hébergeur, CDN, observabilité et back-ups.
4. Héberger le traitement dans un centre de données réellement situé en France et obtenir une confirmation contractuelle de localisation ; Render Frankfurt ne convient pas à une affirmation « serveurs en France ».
5. Forcer HTTPS, appliquer des quotas, des limites de taille, isoler les clients, auditer les dépendances, documenter les vulnérabilités et tests d'intrusion.
6. Séparer données temporaires de conversion, informations de comptes et obligations de facturation. Une suppression de documents ne signifie pas suppression immédiate de toutes les données client.
7. Rédiger les mentions légales et la politique RGPD complète, identifier prestataires et bases légales, définir les durées de conservation, gérer les droits des personnes.
8. Vérifier les exports CSV contre l'injection de formule et toutes les nouvelles routes contre les injections.
9. Ne pas activer de publicité ni de traceurs dans la zone d'import.
10. Exiger une vérification de bout en bout avant d'afficher des garanties finales.

## Nouveautés catalogue V5
Toutes les sections inspirées des besoins fonctionnels présentés par l'utilisateur sont visibles sans onglets cachés. Les futurs outils sont indiqués « Bientôt » ; aucune promesse de disponibilité trompeuse.
