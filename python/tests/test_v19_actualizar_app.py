import http.server
import io
import json
import sys
import threading
import urllib.error
import urllib.request
import zipfile
from functools import partial
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import main
APP_DIR = Path(__file__).resolve().parent.parent
APK_FALSA = b'PK\x03\x04contenido-falso-apkcontenido-falso-apkcontenido-falso-apkcontenido-falso-apkcontenido-falso-apkcontenido-falso-apkcontenido-falso-apkcontenido-falso-apkcontenido-falso-apkcontenido-falso-apk'

def _zip_con_apk(nombre_apk='fichas-lumos-v99/fichas-lumos-v99.apk'):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('fichas-lumos-v99/LEEME.txt', 'leeme')
        z.writestr(nombre_apk, APK_FALSA)
    return buf.getvalue()

def _hacer_servidor():
    class ServidorFalso(http.server.BaseHTTPRequestHandler):
        contenido = b'{}'
        peticiones = 0
        def log_message(self, *args):
            pass

        def do_GET(self):
            type(self).peticiones += 1
            if self.path == '/no-existe':
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b'no encontrado')
                return
            self.send_response(200)
            self.send_header('Content-Type', 'application/octet-stream')
            self.send_header('Content-Length', str(len(type(self).contenido)))
            self.end_headers()
            self.wfile.write(type(self).contenido)


    return ServidorFalso

ManifiestoSrv = _hacer_servidor()
EstableSrv = _hacer_servidor()

@pytest.fixture
def entorno(tmp_path, monkeypatch):
    cache = tmp_path / 'clientes.json'
    config = tmp_path / 'drive.json'
    monkeypatch.setattr(main, 'CACHE_FILE', str(cache))
    monkeypatch.setattr(main, 'DRIVE_CONFIG', str(config))
    monkeypatch.setattr(main, '_CACHE_BASE', str(tmp_path))
    handler = partial(main.Handler, directory=str(APP_DIR))
    servidor = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
    hilo.start()
    mani = http.server.ThreadingHTTPServer(('127.0.0.1', 0), ManifiestoSrv)
    hilo_m = threading.Thread(target=mani.serve_forever, daemon=True)
    hilo_m.start()
    estable = http.server.ThreadingHTTPServer(('127.0.0.1', 0), EstableSrv)
    hilo_e = threading.Thread(target=estable.serve_forever, daemon=True)
    hilo_e.start()
    ManifiestoSrv.peticiones = 0
    EstableSrv.peticiones = 0
    puerto = servidor.server_address[1]
    puerto_mani = mani.server_address[1]
    puerto_estable = estable.server_address[1]
    monkeypatch.setattr(main, '_url_manifiesto', (lambda: 'http://127.0.0.1:%d/d/FAKEVER/version.json' % puerto_mani))
    monkeypatch.setattr(main, '_url_estable', (lambda: 'http://127.0.0.1:%d/d/FAKEEST/app.zip' % puerto_estable))
    yield (puerto, tmp_path)
    servidor.shutdown()
    servidor.server_close()
    mani.shutdown()
    mani.server_close()
    estable.shutdown()
    estable.server_close()

def _post(puerto, ruta, cuerpo):
    req = urllib.request.Request('http://127.0.0.1:%d%s' % (puerto, ruta), data=json.dumps(cuerpo).encode('utf-8'), headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read().decode('utf-8')), r.headers
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode('utf-8')), e.headers

def _get(puerto, ruta):
    req = urllib.request.Request('http://127.0.0.1:%d%s' % (puerto, ruta))
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, r.read(), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers

def _servir_manifiesto(version):
    ManifiestoSrv.contenido = json.dumps({'version': version, 'archivo': 'app.zip', 'bytes': 999, 'fecha': '2026-11-26'}).encode('utf-8')

def _servir_zip(datos):
    EstableSrv.contenido = datos

def test_sin_nueva_no_descarga(entorno):
    puerto, _ = entorno
    _servir_manifiesto(main.VERSION)
    EstableSrv.peticiones = 0
    codigo, j, _ = _post(puerto, '/api/actualizar-app', {})

def test_con_nueva_prepara_apk(entorno):
    puerto, tmp_path = entorno
    _servir_manifiesto('99')
    _servir_zip(_zip_con_apk())
    EstableSrv.peticiones = 0
    codigo, j, _ = _post(puerto, '/api/actualizar-app', {})
    apk = tmp_path / 'apk' / 'fichas-lumos-v99.apk'

def test_con_pendiente_409_sin_descargar(entorno):
    puerto, _ = entorno
    _post(puerto, '/clientes/carlos/editar', {'nombre': 'Carlos Pendiente'})
    _servir_manifiesto('99')
    _servir_zip(_zip_con_apk())
    EstableSrv.peticiones = 0
    codigo, j, _ = _post(puerto, '/api/actualizar-app', {})

def test_manifiesto_inaccesible(entorno, monkeypatch):
    puerto, _ = entorno
    monkeypatch.setattr(main, '_url_manifiesto', (lambda: 'http://127.0.0.1:1/no-existe'))
    codigo, j, _ = _post(puerto, '/api/actualizar-app', {})

def test_zip_sin_apk_rechaza(entorno):
    puerto, _ = entorno
    _servir_manifiesto('99')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        z.writestr('LEEME.txt', 'sin apk')
    _servir_zip(buf.getvalue())
    _, j, _ = _post(puerto, '/api/actualizar-app', {})

def test_respuesta_no_zip_rechaza(entorno):
    puerto, _ = entorno
    _servir_manifiesto('99')
    _servir_zip(b'esto no es un zip')
    _, j, _ = _post(puerto, '/api/actualizar-app', {})

def test_zip_con_ruta_escape_rechaza(entorno):
    puerto, _ = entorno
    _servir_manifiesto('99')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        z.writestr('../evil.apk', APK_FALSA)
    _servir_zip(buf.getvalue())
    _, j, _ = _post(puerto, '/api/actualizar-app', {})

def test_descargar_apk_fallback(entorno):
    puerto, tmp_path = entorno
    _servir_manifiesto('99')
    _servir_zip(_zip_con_apk())
    _, j, _ = _post(puerto, '/api/actualizar-app', {})
    codigo, cuerpo, cab = _get(puerto, '/api/descargar-apk?archivo=fichas-lumos-v99.apk')
    codigo, _, _ = _get(puerto, '/api/descargar-apk?archivo=../evil.apk')
    codigo, _, _ = _get(puerto, '/api/descargar-apk?archivo=no-existe.apk')

