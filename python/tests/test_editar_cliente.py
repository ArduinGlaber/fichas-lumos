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

def test_version_es_20():
    pass

def test_editar_nombre_y_contacto_ok(entorno):
    puerto, _ = entorno
    codigo, j, _ = _post(puerto, '/clientes/carlos/editar', {'nombre': 'Carlos Prueba', 'contacto': '+53 5 0000000'})
    _, datos = _get(puerto, '/clientes.json')
    carlos = [c for c in datos['clientes'] if c['id'] == 'carlos'][0]
    n_incluidos = len(json.loads((APP_DIR / 'clientes.json').read_text(encoding='utf-8'))['clientes'])

def test_editar_estado_invalido(entorno):
    puerto, _ = entorno
    codigo, j, _ = _post(puerto, '/clientes/carlos/editar', {'estado': 'pendiente'})

def test_editar_id_inexistente(entorno):
    puerto, _ = entorno
    codigo, j, _ = _post(puerto, '/clientes/no-existe/editar', {'nombre': 'X'})

def test_editar_intento_cambiar_id(entorno):
    puerto, _ = entorno
    codigo, j, _ = _post(puerto, '/clientes/carlos/editar', {'id': 'otro-id'})

def test_editar_campo_desconocido(entorno):
    puerto, _ = entorno
    codigo, j, _ = _post(puerto, '/clientes/carlos/editar', {'inventado': 'x'})

def test_editar_nombre_vacio_rechazado(entorno):
    puerto, _ = entorno
    codigo, j, _ = _post(puerto, '/clientes/carlos/editar', {'nombre': ''})

def test_editar_listas_y_pares(entorno):
    puerto, _ = entorno
    codigo, j, _ = _post(puerto, '/clientes/carlos/editar', {'pendientes': ['llamar el lunes', 'medir el techo'], 'trabajos': ['Visita 2026-11-25'], 'instalado': [['Inversor', 'SUMRY 4000W'], ['Paneles', '2 x 455 W']], 'documentos': [['Esquema', 'https://ejemplo.cu/esquema.pdf']]})

def test_editar_prioridad_vacia_la_quita(entorno):
    puerto, _ = entorno
    codigo, j, _ = _post(puerto, '/clientes/carlos/editar', {'prioridad': 2})
    codigo, j, _ = _post(puerto, '/clientes/carlos/editar', {'prioridad': ''})

def test_editar_respuesta_lleva_cache_control_no_store(entorno):
    puerto, _ = entorno
    _, _, cab = _post(puerto, '/clientes/carlos/editar', {'nombre': 'Carlos Prueba'})

class _ScriptFalso(http.server.BaseHTTPRequestHandler):
    ultimo = None
    def do_POST(self):
        largo = int(self.headers.get('Content-Length', '0'))
        _ScriptFalso.ultimo = json.loads(self.rfile.read(largo).decode('utf-8'))
        cuerpo = json.dumps({'ok': True, 'respaldo': 'clientes-20261125-180000.json'}).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def log_message(self, *a):
        pass


def _servidor_script():
    servidor = http.server.ThreadingHTTPServer(('127.0.0.1', 0), _ScriptFalso)
    hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
    hilo.start()
    return servidor, servidor.server_address[1]

def test_subida_drive_ok_con_script_local(entorno):
    puerto, _ = entorno
    script, puerto_script = _servidor_script()
    try:
        _ScriptFalso.ultimo = None
        codigo, j, _ = _post(puerto, '/api/drive-config', {'url_script': 'http://127.0.0.1:%d/subir' % puerto_script, 'clave': 'clave-prueba'})
        main.guardar_drive_id('ID_PRUEBA')
        codigo, j, _ = _post(puerto, '/clientes/carlos/editar', {'nombre': 'Carlos Drive'})
        recibido = _ScriptFalso.ultimo
        contenido = json.loads(recibido['contenido'])
    finally:
        script.shutdown()
        script.server_close()
    try:
        carlos = [c for c in contenido['clientes'] if c['id'] == 'carlos'][0]
    finally:
        script.shutdown()
        script.server_close()

def test_subida_drive_falla_no_rompe_la_edicion(entorno):
    puerto, _ = entorno
    codigo, j, _ = _post(puerto, '/api/drive-config', {'url_script': 'http://127.0.0.1:1/subir', 'clave': 'clave-prueba'})
    main.guardar_drive_id('ID_PRUEBA')
    codigo, j, _ = _post(puerto, '/clientes/carlos/editar', {'nombre': 'Carlos Sin Red'})
    _, datos = _get(puerto, '/clientes.json')
    carlos = [c for c in datos['clientes'] if c['id'] == 'carlos'][0]

def test_drive_config_no_devuelve_la_clave(entorno):
    puerto, _ = entorno
    _post(puerto, '/api/drive-config', {'url_script': 'https://script.google.com/x/exec', 'clave': 'secreto'})
    codigo, j = _get(puerto, '/api/drive-config')

def test_guardar_drive_id_no_borra_la_config_del_script(entorno):
    puerto, _ = entorno
    _post(puerto, '/api/drive-config', {'url_script': 'https://script.google.com/x/exec', 'clave': 'secreto'})
    main.guardar_drive_id('ID_NUEVO')
    cfg = main.leer_drive_config()

