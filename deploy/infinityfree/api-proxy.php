<?php
// Same-origin bridge for the private Render API. Never accept a caller-supplied host.
$path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
$method = $_SERVER['REQUEST_METHOD'];
if (!preg_match('~^/api/([a-zA-Z0-9_/-]+)$~D', $path, $match)
    || !in_array($method, ['GET','HEAD','POST','PUT','DELETE'], true)) {
    http_response_code(404); exit;
}
$query = http_build_query($_GET);
$curl = curl_init('https://rag-slcm-3az8.onrender.com/' . $match[1] . ($query ? '?' . $query : ''));
$headers = [];
foreach (['HTTP_X_REQUESTED_WITH'=>'X-Requested-With','HTTP_X_USER_ID'=>'X-User-ID','HTTP_RANGE'=>'Range'] as $key=>$name) {
    if (isset($_SERVER[$key]) && !preg_match('/[\r\n]/', $_SERVER[$key])) $headers[] = $name . ': ' . $_SERVER[$key];
}
if (isset($_COOKIE['rag_session']) && preg_match('/^[a-zA-Z0-9_-]{20,128}$/D', $_COOKIE['rag_session'])) {
    $headers[] = 'Cookie: rag_session=' . $_COOKIE['rag_session'];
}
$type = $_SERVER['CONTENT_TYPE'] ?? '';
if ($method === 'POST' && stripos($type, 'multipart/form-data') === 0) {
    $file = $_FILES['file'] ?? null;
    if (!$file || $file['error'] !== UPLOAD_ERR_OK || !is_uploaded_file($file['tmp_name'])) {
        http_response_code(413);header('Content-Type: application/json');echo '{"detail":"File exceeds the hosting upload limit or was not received."}';exit;
    }
    curl_setopt($curl, CURLOPT_POSTFIELDS, ['file'=>new CURLFile($file['tmp_name'], 'application/octet-stream', basename($file['name']))]);
} elseif (in_array($method,['POST','PUT'], true)) {
    if ($type && !preg_match('/[\r\n]/',$type)) $headers[] = 'Content-Type: ' . $type;
    curl_setopt($curl, CURLOPT_POSTFIELDS, file_get_contents('php://input'));
}
curl_setopt_array($curl, [
    CURLOPT_CUSTOMREQUEST=>$method, CURLOPT_HTTPHEADER=>$headers, CURLOPT_CONNECTTIMEOUT=>15,
    CURLOPT_TIMEOUT=>150, CURLOPT_RETURNTRANSFER=>false,
    CURLOPT_HEADERFUNCTION=>function($curl,$line) {
        if (preg_match('~^HTTP/\S+ (\d+)~', $line,$m)) http_response_code((int)$m[1]);
        elseif (preg_match('/^(Content-Type|Content-Range|Accept-Ranges|Cache-Control|X-Content-Type-Options):/i',$line)
            || stripos($line,'Set-Cookie: rag_session=')===0) header(trim($line),false);
        return strlen($line);
    },
]);
if (!curl_exec($curl) && !headers_sent()) {http_response_code(502);header('Content-Type: application/json');echo '{"detail":"Study service unavailable. Try again shortly."}';}
curl_close($curl);
