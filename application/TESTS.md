# Vérification du MVP

- 5 tests automatisés Python réussis (pytest).
- Les trois formats (PDF natif, PDF image, PNG) du même relevé fictif donnent les 8 opérations attendues et les mêmes totaux. Les lignes OCR sont marquées à vérifier.
- Cas contrôlés : ambiguïté débit/crédit, changement d'année, date sans année, protection contre les formules issues des libellés, refus d'export des lignes invalides, rejet de formats/taille/origine non autorisés.
- Exécution du serveur Python et parcours HTTP réel vérifiés : page d'accueil, script JS, document d'exemple, extraction, CSV et XLSX générés et contrôlés.
- Syntaxe JavaScript vérifiée avec Node.js. Le parcours graphique dans Chromium n'a pas pu être testé : l'environnement bloque les navigations vers le serveur local. Ne pas considérer l'interface comme testée de bout en bout ; à valider sur un ordinateur personnel.
- Scripts de lancement Windows/macOS/Linux et Docker fournis mais non testés sur les OS cibles.
- Les résultats ne constituent pas une mesure statistique de précision sur les relevés de banques réelles ni un audit de sécurité.
