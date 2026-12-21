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
    puerto = servidor.server_address[1]
    yield puerto
    servidor.shutdown()
    servidor.server_close()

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

def test_get_drive_config_devuelve_file_id(entorno):
    puerto = entorno
    main.guardar_drive_config({'url_script': 'https://script.google.com/x', 'clave': 'clave-secreta', 'file_id': 'IDPRUEBA123'})
    codigo, j = _get(puerto, '/api/drive-config')

def test_post_drive_config_guarda_file_id_pelado(entorno):
    puerto = entorno
    main.guardar_drive_config({'url_script': 'https://script.google.com/x', 'clave': 'clave-secreta'})
    codigo, j, _ = _post(puerto, '/api/drive-config', {'file_id': 'IDNUEVO456'})
    _, cfg = _get(puerto, '/api/drive-config')

def test_post_drive_config_extrae_file_id_de_enlace(entorno):
    puerto = entorno
    codigo, j, _ = _post(puerto, '/api/drive-config', {'file_id': 'https://drive.google.com/file/d/IDENLACE789/view?usp=sharing'})
    _, cfg = _get(puerto, '/api/drive-config')

def test_post_drive_config_file_id_basura_rechaza(entorno):
    puerto = entorno
    main.guardar_drive_config({'file_id': 'IDVIEJO111'})
    codigo, j, _ = _post(puerto, '/api/drive-config', {'file_id': 'no es un id!!!'})
    _, cfg = _get(puerto, '/api/drive-config')

def test_post_drive_config_vacio_no_borra_file_id(entorno):
    puerto = entorno
    main.guardar_drive_config({'file_id': 'IDVIEJO111'})
    codigo, j, _ = _post(puerto, '/api/drive-config', {'file_id': ''})
    _, cfg = _get(puerto, '/api/drive-config')

def test_post_drive_config_sin_file_id_no_lo_toca(entorno):
    puerto = entorno
    main.guardar_drive_config({'file_id': 'IDVIEJO111'})
    codigo, j, _ = _post(puerto, '/api/drive-config', {'url_script': 'https://script.google.com/y'})
    _, cfg = _get(puerto, '/api/drive-config')

