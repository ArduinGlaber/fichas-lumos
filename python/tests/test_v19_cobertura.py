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

def _hacer_servidor():
    class ServidorFalso(http.server.BaseHTTPRequestHandler):
        contenido = b'{}'
        peticiones = 0
        def log_message(self, *args):
            pass

        def do_GET(self):
            type(self).peticiones += 1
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

def _post_raw(puerto, ruta, crudo):
    req = urllib.request.Request('http://127.0.0.1:%d%s' % (puerto, ruta), data=crudo, headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode('utf-8'))

def _get(puerto, ruta):
    with urllib.request.urlopen('http://127.0.0.1:%d%s' % (puerto, ruta), timeout=15) as r:
        return r.status, json.loads(r.read().decode('utf-8'))

def _zip_con(entradas):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for nombre, contenido in entradas:
            z.writestr(nombre, contenido)
    return buf.getvalue()

def test_limpiar_pendiente_sin_marca_no_escribe(tmp_path, monkeypatch):
    monkeypatch.setattr(main, 'DRIVE_CONFIG', str(tmp_path / 'drive.json'))
    main.limpiar_pendiente()

def test_url_manifiesto_respeta_env(monkeypatch):
    monkeypatch.setenv('FICHAS_MANIFIESTO_URL', 'http://x/y.json')

def test_url_estable_respeta_env(monkeypatch):
    monkeypatch.setenv('FICHAS_ESTABLE_URL', 'http://x/app.zip')

def test_version_mayor_no_numerica():
    pass

def test_extraer_apk_no_zip():
    with pytest.raises(ValueError, match='ZIP'):
        main._extraer_apk_del_zip(b'esto no es un zip')

def test_extraer_apk_ruta_absoluta():
    with pytest.raises(ValueError, match='ninguna APK'):
        main._extraer_apk_del_zip(_zip_con([('/abs.apk', APK_FALSA)]))

def test_extraer_apk_barra_invertida():
    with pytest.raises(ValueError, match='ninguna APK'):
        main._extraer_apk_del_zip(_zip_con([('a\\b.apk', APK_FALSA)]))

def test_extraer_apk_nombre_malo():
    with pytest.raises(ValueError, match='ninguna APK'):
        main._extraer_apk_del_zip(_zip_con([('mal nombre.apk', APK_FALSA)]))

def test_extraer_apk_dos_apk():
    with pytest.raises(ValueError, match='más de una'):
        main._extraer_apk_del_zip(_zip_con([('a.apk', APK_FALSA), ('b.apk', APK_FALSA)]))

def test_extraer_apk_contenido_no_pk():
    with pytest.raises(ValueError, match='no es un paquete'):
        main._extraer_apk_del_zip(_zip_con([('app.apk', b'XXXX')]))

def test_extraer_apk_crc_roto():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_STORED) as z:
        z.writestr('app.apk', APK_FALSA)
    datos = bytearray(buf.getvalue())
    i = datos.find(APK_FALSA)
    datos[i + 10] ^= 255
    with pytest.raises(ValueError, match='no se pudo extraer'):
        main._extraer_apk_del_zip(bytes(datos))

def test_extraer_apk_subdir_ok():
    nombre, contenido = main._extraer_apk_del_zip(_zip_con([('dir/app.apk', APK_FALSA)]))

def test_reintentar_con_datos_ilegibles(entorno, monkeypatch):
    puerto, _ = entorno
    _post(puerto, '/clientes/carlos/editar', {'nombre': 'Carlos Pendiente'})
    monkeypatch.setattr(main, 'leer_datos', (lambda: (_ for _ in ()).throw(OSError('disco roto'))))
    codigo, j, _ = _post(puerto, '/api/reintentar', {})

def test_reintentar_con_datos_no_serializables(entorno, monkeypatch):
    puerto, _ = entorno
    _post(puerto, '/clientes/carlos/editar', {'nombre': 'Carlos Pendiente'})
    monkeypatch.setattr(main, 'leer_datos', (lambda: {'clientes': [{'id': 'x', 'nombre': {1, 2}}]}))
    codigo, j, _ = _post(puerto, '/api/reintentar', {})

def test_editar_con_subida_que_explota(entorno, monkeypatch):
    puerto, _ = entorno
    monkeypatch.setattr(main, 'subir_a_drive', (lambda contenido: (_ for _ in ()).throw(RuntimeError('boom'))))
    codigo, j, _ = _post(puerto, '/clientes/carlos/editar', {'nombre': 'Carlos Editado'})
    _, p = _get(puerto, '/api/pendiente')

def test_drive_config_cuerpo_invalido(entorno):
    puerto, _ = entorno
    codigo, j = _post_raw(puerto, '/api/drive-config', b'{no json')

def test_drive_config_no_dict(entorno):
    puerto, _ = entorno
    codigo, j, _ = _post(puerto, '/api/drive-config', [1, 2])

def test_drive_config_guarda_clave(entorno):
    puerto, _ = entorno
    codigo, j, _ = _post(puerto, '/api/drive-config', {'clave': 'nueva-clave'})
    _, cfg = _get(puerto, '/api/drive-config')

def test_actualizar_app_descarga_falla(entorno, monkeypatch):
    puerto, _ = entorno
    ManifiestoSrv.contenido = json.dumps({'version': '99', 'archivo': 'app.zip', 'bytes': 999, 'fecha': '2026-11-26'}).encode('utf-8')
    monkeypatch.setattr(main, '_url_estable', (lambda: 'http://127.0.0.1:1/no-existe.zip'))
    _, j, _ = _post(puerto, '/api/actualizar-app', {})

def test_actualizar_app_borra_apk_vieja(entorno):
    puerto, tmp_path = entorno
    apk_dir = tmp_path / 'apk'
    apk_dir.mkdir(exist_ok=True)
    (apk_dir / 'vieja.apk').write_bytes(b'PKvieja')
    ManifiestoSrv.contenido = json.dumps({'version': '99', 'archivo': 'app.zip', 'bytes': 999, 'fecha': '2026-11-26'}).encode('utf-8')
    EstableSrv.contenido = _zip_con([('fichas-lumos-v99/fichas-lumos-v99.apk', APK_FALSA)])
    _, j, _ = _post(puerto, '/api/actualizar-app', {})

def test_actualizar_app_sin_poder_guardar(entorno, monkeypatch):
    puerto, tmp_path = entorno
    archivo = tmp_path / 'un-archivo'
    archivo.write_bytes(b'x')
    monkeypatch.setattr(main, '_CACHE_BASE', str(archivo))
    ManifiestoSrv.contenido = json.dumps({'version': '99', 'archivo': 'app.zip', 'bytes': 999, 'fecha': '2026-11-26'}).encode('utf-8')
    EstableSrv.contenido = _zip_con([('fichas-lumos-v99/fichas-lumos-v99.apk', APK_FALSA)])
    _, j, _ = _post(puerto, '/api/actualizar-app', {})

