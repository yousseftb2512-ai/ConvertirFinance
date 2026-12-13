<?php
// Configuration du formulaire de contact. Ce fichier n'est pas accessible depuis le navigateur (voir api/.htaccess).
// À COMPLÉTER sur o2switch avant la mise en ligne :
//  - destinataire : l'adresse qui reçoit les demandes ;
//  - expediteur   : une adresse de VOTRE domaine créée dans cPanel (ex. contact@convertirfinance.fr),
//                   sinon les e-mails risquent d'être classés en spam.
return [
    'destinataire' => '',
    'expediteur'   => '',
    'nom_site'     => 'ConvertirFinance',
    'max_par_heure'=> 5,
];
