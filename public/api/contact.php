<?php
declare(strict_types=1);
/*
 * ConvertirFinance — réception du formulaire de contact, côté serveur.
 * GET  ?jeton=1 : délivre un jeton signé (preuve que la page a été chargée, anti-robot).
 * POST (JSON)  : valide, filtre le spam, limite le débit, puis envoie un e-mail. Rien n'est stocké.
 */

header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');
header('Referrer-Policy: no-referrer');

function reponse(int $code, array $data): never {
    http_response_code($code);
    echo json_encode($data, JSON_UNESCAPED_UNICODE);
    exit;
}

$config = require __DIR__ . '/config.php';

// Dossier privé hors de public_html (ex. /home/compte/convertirfinance-data) ; repli sur le dossier temporaire.
function dossier_prive(): string {
    $candidats = [dirname(__DIR__, 2) . '/convertirfinance-data', sys_get_temp_dir() . '/convertirfinance-data'];
    foreach ($candidats as $d) {
        if ((is_dir($d) || @mkdir($d, 0700, true)) && is_writable($d)) return $d;
    }
    reponse(503, ['erreur' => 'Le formulaire est momentanément indisponible.']);
}
$prive = dossier_prive();

function secret(string $prive): string {
    $f = $prive . '/secret.key';
    if (!is_file($f)) {
        file_put_contents($f, bin2hex(random_bytes(32)), LOCK_EX);
        @chmod($f, 0600);
    }
    return trim((string) file_get_contents($f));
}
$secret = secret($prive);

// Les appels venant d'un autre site sont refusés.
$host = $_SERVER['HTTP_HOST'] ?? '';
$origin = $_SERVER['HTTP_ORIGIN'] ?? '';
if ($origin !== '' && parse_url($origin, PHP_URL_HOST) . (parse_url($origin, PHP_URL_PORT) ? ':' . parse_url($origin, PHP_URL_PORT) : '') !== $host) {
    reponse(403, ['erreur' => 'Origine non autorisée.']);
}

$methode = $_SERVER['REQUEST_METHOD'] ?? 'GET';

if ($methode === 'GET') {
    if (!isset($_GET['jeton'])) reponse(404, ['erreur' => 'Ressource inconnue.']);
    $t = (string) time();
    $n = bin2hex(random_bytes(8));
    reponse(200, ['jeton' => $t . '.' . $n . '.' . hash_hmac('sha256', $t . '.' . $n, $secret)]);
}
if ($methode !== 'POST') {
    header('Allow: GET, POST');
    reponse(405, ['erreur' => 'Méthode non autorisée.']);
}
if (stripos($_SERVER['CONTENT_TYPE'] ?? '', 'application/json') !== 0) {
    reponse(415, ['erreur' => 'Format de requête non accepté.']);
}
$brut = file_get_contents('php://input', false, null, 0, 8192);
$d = json_decode((string) $brut, true);
if (!is_array($d)) reponse(400, ['erreur' => 'Requête invalide.']);

// --- Anti-spam 1 : champ piège invisible pour les humains.
if (trim((string) ($d['site_web'] ?? '')) !== '') reponse(200, ['ok' => true]);

// --- Anti-spam 2 : jeton signé, ni trop récent (robot) ni trop ancien.
$parts = explode('.', (string) ($d['jeton'] ?? ''));
if (count($parts) !== 3 || !hash_equals(hash_hmac('sha256', $parts[0] . '.' . $parts[1], $secret), $parts[2])) {
    reponse(400, ['erreur' => 'Session expirée : rechargez la page et réessayez.']);
}
$age = time() - (int) $parts[0];
if ($age < 3) reponse(429, ['erreur' => 'Envoi trop rapide : patientez quelques secondes.']);
if ($age > 7200) reponse(400, ['erreur' => 'Session expirée : rechargez la page et réessayez.']);

// --- Anti-spam 3 : limite d'envois par adresse IP (IP hachée, conservée une heure).
$ipHash = hash_hmac('sha256', $_SERVER['REMOTE_ADDR'] ?? 'inconnue', $secret);
$limiteFichier = $prive . '/limites.json';
$fh = fopen($limiteFichier, 'c+');
if ($fh === false) reponse(503, ['erreur' => 'Le formulaire est momentanément indisponible.']);
flock($fh, LOCK_EX);
$limites = json_decode((string) stream_get_contents($fh), true) ?: [];
$maintenant = time();
foreach ($limites as $k => $horodatages) {
    $limites[$k] = array_values(array_filter((array) $horodatages, fn($x) => $maintenant - (int) $x < 3600));
    if (!$limites[$k]) unset($limites[$k]);
}
if (count($limites[$ipHash] ?? []) >= (int) ($config['max_par_heure'] ?? 5)) {
    flock($fh, LOCK_UN); fclose($fh);
    reponse(429, ['erreur' => 'Trop de demandes envoyées. Réessayez dans une heure.']);
}

// --- Validation des champs.
function texte($v, int $max): string {
    $v = is_string($v) ? $v : '';
    $v = preg_replace('/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/u', '', $v) ?? '';
    $v = trim($v);
    return mb_strlen($v) > $max ? '' : $v;
}
$nom = str_replace(["\r", "\n"], ' ', texte($d['nom'] ?? '', 120));
$entreprise = str_replace(["\r", "\n"], ' ', texte($d['entreprise'] ?? '', 150));
$email = texte($d['email'] ?? '', 160);
$message = texte($d['message'] ?? '', 1000);
$erreurs = [];
if (mb_strlen($nom) < 2) $erreurs[] = 'nom';
if (mb_strlen($entreprise) < 2) $erreurs[] = 'entreprise';
if (!filter_var($email, FILTER_VALIDATE_EMAIL)) $erreurs[] = 'e-mail';
if (mb_strlen((string) ($d['message'] ?? '')) > 1000) $erreurs[] = 'message';
if (($d['consentement'] ?? false) !== true) $erreurs[] = 'consentement';
if ($erreurs) {
    flock($fh, LOCK_UN); fclose($fh);
    reponse(422, ['erreur' => 'Vérifiez les champs suivants : ' . implode(', ', $erreurs) . '.']);
}
// --- Anti-spam 4 : messages bourrés de liens.
if (preg_match_all('~https?://|www\.~i', $message . ' ' . $nom . ' ' . $entreprise) > 2) {
    flock($fh, LOCK_UN); fclose($fh);
    reponse(422, ['erreur' => 'Votre message contient trop de liens.']);
}

$limites[$ipHash][] = $maintenant;
ftruncate($fh, 0); rewind($fh);
fwrite($fh, json_encode($limites));
flock($fh, LOCK_UN); fclose($fh);

// --- Envoi.
$dest = (string) ($config['destinataire'] ?? '');
$exp = (string) ($config['expediteur'] ?? '');
if (!filter_var($dest, FILTER_VALIDATE_EMAIL) || !filter_var($exp, FILTER_VALIDATE_EMAIL)) {
    reponse(503, ['erreur' => 'Le formulaire n’est pas encore activé. Revenez bientôt.']);
}
$sujet = '=?UTF-8?B?' . base64_encode('[' . $config['nom_site'] . '] Demande de ' . $entreprise) . '?=';
$corps = "Nouvelle demande depuis le site\n\n"
    . "Nom : $nom\nEntreprise : $entreprise\nE-mail : $email\n\nMessage :\n"
    . ($message !== '' ? $message : '(aucun)') . "\n\nReçu le " . date('d/m/Y à H:i') . "\n";
$entetes = implode("\r\n", [
    'From: ' . $config['nom_site'] . ' <' . $exp . '>',
    'Reply-To: ' . $email,
    'MIME-Version: 1.0',
    'Content-Type: text/plain; charset=UTF-8',
    'Content-Transfer-Encoding: 8bit',
]);

$journalTest = getenv('CF_MAIL_LOG');
$envoye = $journalTest
    ? (bool) file_put_contents($journalTest, $sujet . "\n" . $entetes . "\n\n" . $corps, FILE_APPEND)
    : mail($dest, $sujet, $corps, $entetes, '-f' . $exp);

if (!$envoye) reponse(502, ['erreur' => 'L’envoi a échoué. Réessayez plus tard.']);
reponse(200, ['ok' => true]);
