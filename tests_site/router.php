<?php
// Serveur de test : reproduit les en-têtes et la page 404 définis dans .htaccess.
$root = $_SERVER['DOCUMENT_ROOT'];
$path = rawurldecode(parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH));
if ($path === '/') $path = '/index.html';
$csp = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'";
header('Content-Security-Policy: ' . $csp);
header('X-Content-Type-Options: nosniff');
header('X-Frame-Options: DENY');
header('Referrer-Policy: strict-origin-when-cross-origin');
$file = realpath($root . $path);
$denied = preg_match('#(^|/)\.|\.(md|sh|zip)$#', $path) || $path === '/api/config.php';
if ($file && str_starts_with($file, realpath($root)) && is_file($file) && !$denied) {
    if (str_ends_with($file, '.php')) { chdir(dirname($file)); require $file; return true; }
    $types = ['html'=>'text/html; charset=utf-8','css'=>'text/css','js'=>'application/javascript','svg'=>'image/svg+xml','png'=>'image/png','jpg'=>'image/jpeg','ico'=>'image/x-icon','xml'=>'application/xml','txt'=>'text/plain','webmanifest'=>'application/manifest+json'];
    $ext = pathinfo($file, PATHINFO_EXTENSION);
    header('Content-Type: ' . ($types[$ext] ?? 'application/octet-stream'));
    readfile($file);
    return true;
}
http_response_code(404);
header('Content-Type: text/html; charset=utf-8');
readfile($root . '/404.html');
return true;
