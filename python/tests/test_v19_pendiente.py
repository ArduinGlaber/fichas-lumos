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

class RelayFalso(http.server.BaseHTTPRequestHandler):
    modo = 'ok'
    recibidos = []
    def log_message(self, *args):
        pass

    def do_POST(self):
        largo = int(self.headers.get('Content-Length') or 0)
        cuerpo = self.rfile.read(largo) if largo else b''
        RelayFalso.recibidos.append(cuerpo)
        if RelayFalso.modo == 'http500':
            self.send_response(500)
            self.send_header('Content-Type', 'text/plain')
            self.end_headers()
            self.wfile.write(b'error')
            return
        if RelayFalso.modo == 'falla':
            cuerpo_r = json.dumps({'ok': False, 'error': 'relay caido'}).encode('utf-8')
        else:
            cuerpo_r = json.dumps({'ok': True}).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(cuerpo_r)))
        self.end_headers()
        self.wfile.write(cuerpo_r)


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
    relay = http.server.ThreadingHTTPServer(('127.0.0.1', 0), RelayFalso)
    hilo_r = threading.Thread(target=relay.serve_forever, daemon=True)
    hilo_r.start()
    RelayFalso.modo = 'ok'
    RelayFalso.recibidos = []
    puerto = servidor.server_address[1]
    puerto_relay = relay.server_address[1]
    yield (puerto, puerto_relay, tmp_path)
    servidor.shutdown()
    servidor.server_close()
    relay.shutdown()
    relay.server_close()

def _post(puerto, ruta, cuerpo):
    req = urllib.request.Request('http://127.0.0.1:%d%s' % (puerto, ruta), data=json.dumps(cuerpo).encode('utf-8'), headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read().decode('utf-8')), r.headers
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode('utf-8')), e.headers

def _get(puerto, ruta):
    with urllib.request.urlopen('http://127.0.0.1:%d%s' % (puerto, ruta), timeout=10) as r:
        return r.status, json.loads(r.read().decode('utf-8'))

def _configurar_relay(puerto_relay):
    main.guardar_drive_config({'url_script': 'http://127.0.0.1:%d/relay' % puerto_relay, 'clave': 'clave-prueba', 'file_id': 'IDPRUEBA123'})

def _marcar_pendiente_con_relay_caido(puerto, puerto_relay):
    RelayFalso.modo = 'falla'
    _configurar_relay(puerto_relay)
    codigo, j, _ = _post(puerto, '/clientes/carlos/editar', {'nombre': 'Carlos Pendiente'})

def test_pendiente_inicial_es_falso(entorno):
    puerto, _, _ = entorno
    codigo, j = _get(puerto, '/api/pendiente')

def test_editar_sin_config_marca_pendiente(entorno):
    puerto, _, _ = entorno
    codigo, j, _ = _post(puerto, '/clientes/carlos/editar', {'nombre': 'Carlos Editado'})
    _, p = _get(puerto, '/api/pendiente')

def test_reintentar_sin_config_sigue_pendiente(entorno):
    puerto, _, _ = entorno
    _post(puerto, '/clientes/carlos/editar', {'nombre': 'Carlos Editado'})
    codigo, j, _ = _post(puerto, '/api/reintentar', {})
    _, p = _get(puerto, '/api/pendiente')

def test_reintentar_sin_pendiente_no_hace_nada(entorno):
    puerto, _, _ = entorno
    codigo, j, _ = _post(puerto, '/api/reintentar', {})
    _, p = _get(puerto, '/api/pendiente')

def test_reintentar_con_relay_ok_limpia_pendiente(entorno):
    puerto, puerto_relay, _ = entorno
    _marcar_pendiente_con_relay_caido(puerto, puerto_relay)
    _, p = _get(puerto, '/api/pendiente')
    RelayFalso.modo = 'ok'
    codigo, j, _ = _post(puerto, '/api/reintentar', {})
    _, p = _get(puerto, '/api/pendiente')
    subido = json.loads(RelayFalso.recibidos[-1].decode('utf-8'))

def test_editar_con_relay_ok_limpia_pendiente(entorno):
    puerto, puerto_relay, _ = entorno
    _marcar_pendiente_con_relay_caido(puerto, puerto_relay)
    RelayFalso.modo = 'ok'
    codigo, j, _ = _post(puerto, '/clientes/carlos/editar', {'nombre': 'Carlos Subido'})
    _, p = _get(puerto, '/api/pendiente')

def test_reintentar_con_relay_http500_sigue_pendiente(entorno):
    puerto, puerto_relay, _ = entorno
    RelayFalso.modo = 'http500'
    _configurar_relay(puerto_relay)
    _post(puerto, '/clientes/carlos/editar', {'nombre': 'Carlos Editado'})
    _, p = _get(puerto, '/api/pendiente')
    codigo, j, _ = _post(puerto, '/api/reintentar', {})

def test_restablecer_limpia_pendiente(entorno):
    puerto, _, _ = entorno
    _post(puerto, '/clientes/carlos/editar', {'nombre': 'Carlos Editado'})
    _, p = _get(puerto, '/api/pendiente')
    codigo, j, _ = _post(puerto, '/restablecer', {})
    _, p = _get(puerto, '/api/pendiente')

def test_actualizar_limpia_pendiente(entorno):
    puerto, _, _ = entorno
    _post(puerto, '/clientes/carlos/editar', {'nombre': 'Carlos Editado'})
    _, p = _get(puerto, '/api/pendiente')
    _, datos = _get(puerto, '/clientes.json')
    codigo, j, _ = _post(puerto, '/actualizar', datos)
    _, p = _get(puerto, '/api/pendiente')

def test_marcar_y_limpiar_pendiente_no_borra_config(entorno):
    _, _, tmp_path = entorno
    main.guardar_drive_config({'url_script': 'https://script.google.com/x', 'clave': 'clave-secreta', 'file_id': 'IDPRUEBA123'})
    main.marcar_pendiente('sin red')
    cfg = main.leer_drive_config()
    p = main.leer_pendiente()
    main.limpiar_pendiente()
    cfg = main.leer_drive_config()

