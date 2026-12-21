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

class DriveFalso(http.server.BaseHTTPRequestHandler):
    contenido = b'{}'
    peticiones = 0
    def log_message(self, *args):
        pass

    def do_GET(self):
        DriveFalso.peticiones += 1
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(DriveFalso.contenido)))
        self.end_headers()
        self.wfile.write(DriveFalso.contenido)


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
    drive = http.server.ThreadingHTTPServer(('127.0.0.1', 0), DriveFalso)
    hilo_d = threading.Thread(target=drive.serve_forever, daemon=True)
    hilo_d.start()
    DriveFalso.peticiones = 0
    puerto = servidor.server_address[1]
    puerto_drive = drive.server_address[1]
    yield (puerto, puerto_drive)
    servidor.shutdown()
    servidor.server_close()
    drive.shutdown()
    drive.server_close()

def _post(puerto, ruta, cuerpo):
    req = urllib.request.Request('http://127.0.0.1:%d%s' % (puerto, ruta), data=json.dumps(cuerpo).encode('utf-8'), headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read().decode('utf-8')), r.headers
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode('utf-8')), e.headers

def _get(puerto, ruta):
    with urllib.request.urlopen('http://127.0.0.1:%d%s' % (puerto, ruta), timeout=15) as r:
        return r.status, json.loads(r.read().decode('utf-8'))

def _marcar_pendiente(puerto):
    codigo, j, _ = _post(puerto, '/clientes/carlos/editar', {'nombre': 'Carlos Pendiente'})
    _, p = _get(puerto, '/api/pendiente')

def _url_drive_falso(puerto_drive):
    return 'http://127.0.0.1:%d/d/FAKEID/clientes.json' % puerto_drive

def test_actualizar_drive_bloqueado_con_pendiente(entorno):
    puerto, puerto_drive = entorno
    _, datos = _get(puerto, '/clientes.json')
    DriveFalso.contenido = json.dumps(datos).encode('utf-8')
    _marcar_pendiente(puerto)
    codigo, j, _ = _post(puerto, '/actualizar-drive', {'url': _url_drive_falso(puerto_drive)})
    _, datos2 = _get(puerto, '/clientes.json')
    nombres = [c['nombre'] for c in datos2['clientes']]

def test_actualizar_drive_sin_pendiente_descarga(entorno):
    puerto, puerto_drive = entorno
    _, datos = _get(puerto, '/clientes.json')
    DriveFalso.contenido = json.dumps(datos).encode('utf-8')
    codigo, j, _ = _post(puerto, '/actualizar-drive', {'url': _url_drive_falso(puerto_drive)})

def test_actualizar_drive_sin_pendiente_sin_enlace_sigue_400(entorno):
    puerto, _ = entorno
    codigo, j, _ = _post(puerto, '/actualizar-drive', {'url': ''})

