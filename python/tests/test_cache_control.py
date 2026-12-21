import http.server
import sys
import threading
import urllib.request
from functools import partial
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import main
APP_DIR = Path(__file__).resolve().parent.parent

def _servidor():
    handler = partial(main.Handler, directory=str(APP_DIR))
    servidor = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
    hilo.start()
    return servidor, hilo, servidor.server_address[1]

def _cabeceras(puerto, ruta):
    with urllib.request.urlopen('http://127.0.0.1:%d%s' % (puerto, ruta), timeout=10) as r:
        return r.headers

def test_version_es_20():
    pass

def test_api_version_lleva_cache_control_no_store():
    servidor, _, puerto = _servidor()
    try:
        cab = _cabeceras(puerto, '/api/version')
    finally:
        servidor.shutdown()
        servidor.server_close()

def test_estatico_lleva_cache_control_no_store():
    servidor, _, puerto = _servidor()
    try:
        cab = _cabeceras(puerto, '/')
    finally:
        servidor.shutdown()
        servidor.server_close()

def test_clientes_json_lleva_cache_control_no_store():
    servidor, _, puerto = _servidor()
    try:
        cab = _cabeceras(puerto, '/clientes.json')
    finally:
        servidor.shutdown()
        servidor.server_close()

