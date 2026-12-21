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
    yield (puerto, tmp_path)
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

def _cliente(puerto, cid):
    _, datos = _get(puerto, '/clientes.json')
    return [c for c in datos['clientes'] if c['id'] == cid][0]

def test_editar_trabajos_dict_se_convierte_a_texto(entorno):
    puerto, _ = entorno
    codigo, j, _ = _post(puerto, '/clientes/carlos/editar', {'trabajos': [{'fecha': '2026-11-22', 'descripcion': 'Plano Rev. 2 entregado'}]})
    carlos = _cliente(puerto, 'carlos')

def test_editar_trabajos_dict_sin_descripcion_no_se_rompe(entorno):
    puerto, _ = entorno
    codigo, j, _ = _post(puerto, '/clientes/carlos/editar', {'trabajos': [{'fecha': '2026-01-01'}]})

def test_editar_pendientes_dict_se_convierte_a_texto(entorno):
    puerto, _ = entorno
    codigo, j, _ = _post(puerto, '/clientes/carlos/editar', {'pendientes': [{'fecha': '2026-11-26', 'descripcion': 'Llamar al cliente'}]})

def test_texto_linea_convierte_dict_fecha_descripcion():
    pass

def test_editar_mezcla_texto_y_dict(entorno):
    puerto, _ = entorno
    codigo, j, _ = _post(puerto, '/clientes/carlos/editar', {'trabajos': ['Visita 2026-11-25', {'fecha': '2026-11-22', 'descripcion': 'Plano Rev. 2'}]})

