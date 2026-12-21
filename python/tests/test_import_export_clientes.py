"""Pruebas aisladas del flujo externo de importación/exportación de clientes."""
import importlib.util
import json
import os
import io
import zipfile
import tempfile
import threading
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def iniciar_servidor(tmp):
    os.environ['ANDROID_PRIVATE'] = str(tmp)
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    spec = importlib.util.spec_from_file_location('lumos_main_import_export', ROOT / 'main.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.PORT = 0
    # En esta prueba se fuerza una instalación limpia; el fixture sintético
    # compartido por las regresiones no forma parte de la APK final.
    # Simula una APK limpia sin clientes.json embebido.
    mod.EMBEDDED_FILE = str(Path(tmp) / 'clientes-no-incluidos.json')
    handler = __import__('functools').partial(mod.Handler, directory=str(ROOT))
    server = mod.Servidor(('127.0.0.1', 0), handler)
    hilo = threading.Thread(target=server.serve_forever, daemon=True)
    hilo.start()
    return mod, server, 'http://127.0.0.1:%d' % server.server_address[1]


def request(url, method='GET', data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=3) as r:
            return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


def test_import_export_roundtrip_and_confirmation():
    with tempfile.TemporaryDirectory() as tmp:
        mod, server, base = iniciar_servidor(tmp)
        try:
            status, _, body = request(base + '/clientes.json')
            assert status == 200 and json.loads(body) == {'clientes': []}
            # Metadata y archivo viejo no deben contaminar la base importada.
            mod.guardar_meta({'clientes': {'oldid': {'nombre': 'Antiguo', 'fotos': ['vieja.jpg'], 'planos': []}}})
            os.makedirs(os.path.join(mod.FOTOS_DIR, 'oldid'), exist_ok=True)
            Path(os.path.join(mod.FOTOS_DIR, 'oldid', 'vieja.jpg')).write_bytes(b'old')
            payload = {'clientes': [{'id': 'cli_001', 'nombre': 'Cliente de prueba', 'estado': 'en curso', 'direccion': 'Zona sintética', 'trabajos': [{'fecha': '2026-01-01', 'texto': 'Prueba'}]}]}
            raw = json.dumps(payload).encode()
            status, _, body = request(base + '/importar-clientes', 'POST', raw, {'Content-Type': 'application/json'})
            assert status == 200, body
            assert json.loads(body)['ids_conservados'] is True
            assert mod.leer_meta() == {'clientes': {}}
            assert not os.path.exists(os.path.join(mod.FOTOS_DIR, 'oldid'))
            status, headers, body = request(base + '/exportar-clientes')
            exported = json.loads(body)
            assert status == 200 and 'attachment;' in headers.get('Content-Disposition', '')
            assert exported['clientes'][0]['id'] == 'cli_001'
            # El ZIP independiente vuelve a asociar adjuntos mediante el mismo ID.
            backup = io.BytesIO()
            with zipfile.ZipFile(backup, 'w', zipfile.ZIP_DEFLATED) as z:
                z.writestr('meta.json', json.dumps({'clientes': {'cli_001': {'nombre': 'Cliente de prueba', 'fotos': ['foto.jpg'], 'planos': []}}}))
                z.writestr('fotos/cli_001/foto.jpg', b'foto-sintetica')
            status, _, body = request(base + '/restaurar-respaldo', 'POST', backup.getvalue(), {'Content-Type': 'application/zip'})
            assert status == 200, body
            restored = json.loads(request(base + '/clientes.json')[2])
            assert restored['clientes'][0]['fotos'] == ['foto.jpg']
            status, _, body = request(base + '/importar-clientes', 'POST', raw, {'Content-Type': 'application/json'})
            assert status == 409 and json.loads(body)['confirmacion_requerida']
            status, _, body = request(base + '/importar-clientes', 'POST', raw, {'Content-Type': 'application/json', 'X-Confirmar-Reemplazo': 'true'})
            assert status == 200
        finally:
            server.shutdown(); server.server_close()


def test_invalid_and_duplicate_import_do_not_mutate():
    with tempfile.TemporaryDirectory() as tmp:
        mod, server, base = iniciar_servidor(tmp)
        try:
            valid = json.dumps({'clientes': [{'id': 'safe1', 'nombre': 'Seguro'}]}).encode()
            assert request(base + '/importar-clientes', 'POST', valid, {})[0] == 200
            before = json.loads(request(base + '/clientes.json')[2])
            duplicate = json.dumps({'clientes': [{'id': 'dup', 'nombre': 'A'}, {'id': 'dup', 'nombre': 'B'}]}).encode()
            status, _, _ = request(base + '/importar-clientes', 'POST', duplicate, {'X-Confirmar-Reemplazo': 'true'})
            assert status == 400
            malformed = b'{bad json'
            assert request(base + '/importar-clientes', 'POST', malformed, {'X-Confirmar-Reemplazo': 'true'})[0] == 400
            after = json.loads(request(base + '/clientes.json')[2])
            assert after == before
        finally:
            server.shutdown(); server.server_close()


def test_pending_sync_blocks_import():
    with tempfile.TemporaryDirectory() as tmp:
        mod, server, base = iniciar_servidor(tmp)
        try:
            mod.marcar_pendiente('test')
            payload = json.dumps({'clientes': [{'id': 'p1', 'nombre': 'Pendiente'}]}).encode()
            status, _, body = request(base + '/importar-clientes', 'POST', payload, {})
            assert status == 409 and json.loads(body)['pendiente'] is True
            assert json.loads(request(base + '/clientes.json')[2]) == {'clientes': []}
        finally:
            server.shutdown(); server.server_close()
