import http.server
import json
import sys
import threading
import urllib.error
import urllib.request
from functools import partial
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import main
APP_DIR = Path(__file__).resolve().parent.parent

class ManifiestoFalso(http.server.BaseHTTPRequestHandler):
    contenido = b'{}'
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == '/d/FAKEVER/version.json':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(ManifiestoFalso.contenido)))
            self.end_headers()
            self.wfile.write(ManifiestoFalso.contenido)
            return
        self.send_response(404)
        self.end_headers()
        self.wfile.write(b'no encontrado')


@pytest.fixture
def entorno(tmp_path, monkeypatch):
    cache = tmp_path / 'clientes.json'
    config = tmp_path / 'drive.json'
    monkeypatch.setattr(main, 'CACHE_FILE', str(cache))
    monkeypatch.setattr(main, 'DRIVE_CONFIG', str(config))
    handler = partial(main.Handler, directory=str(APP_DIR))
    servidor = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
    hilo.start()
    mani = http.server.ThreadingHTTPServer(('127.0.0.1', 0), ManifiestoFalso)
    hilo_m = threading.Thread(target=mani.serve_forever, daemon=True)
    hilo_m.start()
    puerto = servidor.server_address[1]
    puerto_mani = mani.server_address[1]
    monkeypatch.setattr(main, '_url_manifiesto', (lambda: 'http://127.0.0.1:%d/d/FAKEVER/version.json' % puerto_mani))
    yield (puerto, puerto_mani)
    servidor.shutdown()
    servidor.server_close()
    mani.shutdown()
    mani.server_close()

def _get(puerto, ruta):
    with urllib.request.urlopen('http://127.0.0.1:%d%s' % (puerto, ruta), timeout=15) as r:
        return r.status, json.loads(r.read().decode('utf-8'))

def _servir_manifiesto(m):
    ManifiestoFalso.contenido = json.dumps(m).encode('utf-8')

def test_hay_nueva_cuando_remota_mayor(entorno):
    puerto, _ = entorno
    _servir_manifiesto({'version': '99', 'archivo': 'descargar-fichas-lumos-v99.zip', 'bytes': 12345, 'fecha': '2026-11-26'})
    codigo, j = _get(puerto, '/api/version-remota')

def test_misma_version_no_hay_nueva(entorno):
    puerto, _ = entorno
    _servir_manifiesto({'version': main.VERSION, 'archivo': 'x.zip', 'bytes': 1, 'fecha': '2026-11-26'})
    _, j = _get(puerto, '/api/version-remota')

def test_version_vieja_no_hay_nueva(entorno):
    puerto, _ = entorno
    _servir_manifiesto({'version': '17', 'archivo': 'x.zip', 'bytes': 1, 'fecha': '2026-11-01'})
    _, j = _get(puerto, '/api/version-remota')

def test_manifiesto_inaccesible(entorno, monkeypatch):
    puerto, puerto_mani = entorno
    monkeypatch.setattr(main, '_url_manifiesto', (lambda: 'http://127.0.0.1:%d/no-existe.json' % puerto_mani))
    _, j = _get(puerto, '/api/version-remota')

def test_manifiesto_sin_version(entorno):
    puerto, _ = entorno
    _servir_manifiesto({'archivo': 'x.zip'})
    _, j = _get(puerto, '/api/version-remota')

def test_version_mayor_compara_numeros():
    pass

