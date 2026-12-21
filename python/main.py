import base64
import estudio
import functools
import hashlib
import http.server
import io
import json
import os
import re
import shutil
import socketserver
import ssl
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import uuid
import zipfile
from urllib.parse import parse_qs, urlsplit
PORT = int(os.environ.get('FICHAS_PORT', '5000'))
ROOT = os.path.dirname(os.path.abspath(__file__))
MAX_JSON = 5242880
_CACHE_BASE = os.environ.get('ANDROID_PRIVATE') or os.path.join(tempfile.gettempdir(), 'fichas-lumos-cache')
CACHE_FILE = os.path.join(_CACHE_BASE, 'clientes.json')
EMBEDDED_FILE = os.path.join(ROOT, 'clientes.json')
DRIVE_CONFIG = os.path.join(_CACHE_BASE, 'drive.json')
FOTOS_DIR = os.path.join(_CACHE_BASE, 'fotos')
MAX_FOTO = 2097152
MAX_FOTOS_CLIENTE = 10
EXT_FOTO = {'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp'}
TIPO_FOTO = {'jpg': 'image/jpeg', 'jpeg': 'image/jpeg', 'png': 'image/png', 'webp': 'image/webp'}
META_FILE = os.path.join(_CACHE_BASE, 'meta.json')
PLANOS_DIR = os.path.join(_CACHE_BASE, 'planos')
PLANOS_FUENTE = os.path.join(ROOT, 'planos')
MAX_PLANO = 2097152
MAX_PLANOS_CLIENTE = 10
TIPOS_PLANO = ('electrico', 'montaje', 'otro')
MAX_RESPALDO = 52428800
VERSION = '21'
VERSION_MANIFIESTO_FILE_ID = '1T5n3JTKO_cZegYSDssRLoKFClZ1mfVdL'
VERSION_ESTABLE_FILE_ID = '1m76iBCHmZMhpesBdLAnV3Xzfn5lZ0vx-'
CAMBIOS = [{'version': '21', 'fecha': '2026-12-21', 'cambios': ['Importación y exportación de la base de clientes mediante JSON externo, con confirmación y protección de cambios pendientes.', 'La copia ZIP de fotos y planos se restaura por separado después de importar la base.', 'Se retiró la actualización modular de esquemas, que ya no se utiliza.']}, {'version': '20', 'fecha': '2026-12-03', 'cambios': ['Estudio energético: en la ficha de cada cliente se estima lo que consume su casa (recibo mensual y lista de equipos) y se dimensionan la batería y el inversor.']}, {'version': '19', 'fecha': '2026-11-26', 'cambios': ['Si no hay internet al guardar, el cambio queda en cola y se sube solo cuando vuelve la conexión (nunca se pierde).', 'Actualizar desde Drive ya no pisa una edición sin subir: avisa y pide subirla primero.', 'Botón «Actualizar app»: descarga la versión nueva desde Drive y abre el instalador, sin gestor de descargas.', 'La pantalla de subir a Drive ya deja pegar también el ID del archivo (además de la URL y la clave).', 'Las entradas de trabajos con fecha ya no se pierden al editar (no más «[object Object]»).']}, {'version': '18', 'fecha': '2026-11-25', 'cambios': ['Se pueden editar las fichas de los clientes en la app y los cambios se guardan en Drive.']}, {'version': '17', 'fecha': '2026-11-23', 'cambios': ['Todas las respuestas del servidor llevan Cache-Control: no-store para evitar contenido obsoleto en el navegador.']}, {'version': '16', 'fecha': '2026-11-20', 'cambios': ['Se eliminó la sección de análisis estadístico de la ficha.', 'La app muestra su versión y los cambios de cada versión (Acerca de).', 'Actualizar esquemas en bloque: un botón actualiza todos los esquemas a la vez, desde un archivo local o desde Drive, con un ZIP que trae solo lo nuevo o modificado.', 'Barra de progreso al cargar archivos de Drive.']}, {'version': '15', 'fecha': '2026-11-20', 'cambios': ['Botón de Drive arreglado: la descarga ya no falla por el certificado (certifi).']}, {'version': '14', 'fecha': '2026-11-09', 'cambios': ['Copia de seguridad local: guardar y cargar las fotos, los planos y sus asociaciones en un archivo ZIP.']}, {'version': '13', 'fecha': '2026-11-07', 'cambios': ['Planos: imágenes de láminas por cliente, con título y tipo.']}]

def guardar_datos(obj):
    os.makedirs(_CACHE_BASE, exist_ok=True)
    tmp = CACHE_FILE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False)
    os.replace(tmp, CACHE_FILE)

def _norm_nombre(s):
    return ' '.join(str(s or '').strip().lower().split())

def leer_meta():
    try:
        with open(META_FILE, 'r', encoding='utf-8') as f:
            m = json.load(f)
        if isinstance(m, dict) and isinstance(m.get('clientes'), dict):
            return m
    except Exception:
        return {'clientes': {}}
    return {'clientes': {}}

def guardar_meta(meta):
    os.makedirs(_CACHE_BASE, exist_ok=True)
    tmp = META_FILE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False)
    os.replace(tmp, META_FILE)

def _meta_entrada(meta, cid, nombre):
    ent = meta['clientes'].get(cid)
    if not isinstance(ent, dict):
        ent = {'nombre': nombre, 'fotos': [], 'planos': []}
        meta['clientes'][cid] = ent
    if nombre:
        n = _norm_nombre(nombre)
        for otro_id in list(meta['clientes']):
            if otro_id == cid:
                continue
            otro = meta['clientes'][otro_id]
            if not isinstance(otro, dict):
                continue
            if not n:
                continue
            if not _norm_nombre(otro.get('nombre')) == n:
                continue
            for f in otro.get('fotos') or []:
                if isinstance(f, str) and f not in ent.setdefault('fotos', []):
                    ent['fotos'].append(f)
            for p in otro.get('planos') or []:
                if isinstance(p, dict) and p.get('archivo'):
                    if p['archivo'] not in {q.get('archivo') for q in ent.setdefault('planos', []) if isinstance(q, dict)}:
                        ent['planos'].append(dict(p))
            del meta['clientes'][otro_id]
            continue
    ent['nombre'] = nombre
    ent.setdefault('fotos', [])
    ent.setdefault('planos', [])
    return ent

def _meta_cliente(meta, cid, nombre):
    ent = meta.get('clientes', {}).get(cid)
    if isinstance(ent, dict):
        return ent
    if nombre:
        n = _norm_nombre(nombre)
        if n:
            for e in meta.get('clientes', {}).values():
                if not isinstance(e, dict):
                    continue
                if not _norm_nombre(e.get('nombre')) == n:
                    continue
                return e

def meta_agregar_foto(cid, nombre, archivo):
    meta = leer_meta()
    ent = _meta_entrada(meta, cid, nombre)
    if archivo not in ent['fotos']:
        ent['fotos'].append(archivo)
    guardar_meta(meta)

def meta_quitar_foto(cid, archivo):
    meta = leer_meta()
    ent = meta.get('clientes', {}).get(cid)
    if isinstance(ent, dict):
        if archivo in (ent.get('fotos') or []):
            ent['fotos'].remove(archivo)
            guardar_meta(meta)

def meta_agregar_plano(cid, nombre, plano):
    meta = leer_meta()
    ent = _meta_entrada(meta, cid, nombre)
    if plano.get('archivo') not in {p.get('archivo') for p in ent['planos'] if isinstance(p, dict)}:
        ent['planos'].append(dict(plano))
    guardar_meta(meta)

def meta_quitar_plano(cid, archivo):
    meta = leer_meta()
    ent = meta.get('clientes', {}).get(cid)
    if isinstance(ent, dict):
        antes = len(ent.get('planos') or [])
        ent['planos'] = [p for p in ent.get('planos') or [] if not (isinstance(p, dict) and p.get('archivo') == archivo)]
        if len(ent['planos']) != antes:
            guardar_meta(meta)

def normalizar_plano(p):
    if not (isinstance(p, dict) and archivo_valido(p.get('archivo'))):
        return None
    tipo = p.get('tipo') if p.get('tipo') in TIPOS_PLANO else 'otro'
    titulo = str(p.get('titulo') or p['archivo']).strip() or p['archivo']
    return {'archivo': p['archivo'], 'titulo': titulo[:120], 'tipo': tipo, 'incluido': bool(p.get('incluido'))}

def aplicar_meta(obj):
    meta = leer_meta()
    if not meta.get('clientes'):
        return obj
    for c in obj.get('clientes', []):
        m = _meta_cliente(meta, c.get('id'), c.get('nombre'))
        if not m:
            continue
        fotos = [f for f in c.get('fotos') or [] if isinstance(f, str)]
        for f in m.get('fotos') or []:
            if isinstance(f, str) and f not in fotos:
                fotos.append(f)
        c['fotos'] = fotos
        planos = [p for p in (normalizar_plano(p) for p in c.get('planos') or []) if p]
        vistos = {p['archivo'] for p in planos}
        for p in m.get('planos') or []:
            n = normalizar_plano(p)
            if n and n['archivo'] not in vistos:
                planos.append(n)
                vistos.add(n['archivo'])
        c['planos'] = planos
        continue
    return obj

def instalar_planos_incluidos():
    try:
        with open(EMBEDDED_FILE, 'r', encoding='utf-8') as f:
            incluidos = json.loads(f.read())
    except Exception:
        return
    meta = leer_meta()
    cambio = False
    for c in incluidos.get('clientes', []):
        cid = c.get('id')
        if cid:
            if not isinstance(c.get('planos'), list):
                continue
            for p in c['planos']:
                n = normalizar_plano(p)
                if n:
                    if not n.get('incluido'):
                        continue
                    origen = os.path.join(PLANOS_FUENTE, cid, n['archivo'])
                    destino = os.path.join(PLANOS_DIR, cid, n['archivo'])
                    try:
                        if os.path.isfile(origen) and not os.path.isfile(destino):
                            os.makedirs(os.path.dirname(destino), exist_ok=True)
                            shutil.copyfile(origen, destino)
                    except OSError:
                        continue
                    ent = _meta_entrada(meta, cid, c.get('nombre'))
                    if n['archivo'] in {q.get('archivo') for q in ent['planos'] if isinstance(q, dict)}:
                        continue
                    ent['planos'].append(dict(n))
                    cambio = True
                continue
        continue
    if cambio:
        guardar_meta(meta)

def _respaldo_archivos(meta):
    pares = []
    for cid, ent in (meta.get('clientes') or {}).items():
        if isinstance(ent, dict):
            if not id_valido(cid):
                continue
            for f in ent.get('fotos') or []:
                if isinstance(f, str) and archivo_valido(f):
                    real = os.path.join(FOTOS_DIR, cid, f)
                    if os.path.isfile(real):
                        pares.append((f'fotos/{cid!s}/{f!s}', real))
            for p in ent.get('planos') or []:
                if isinstance(p, dict) and archivo_valido(p.get('archivo')):
                    real = os.path.join(PLANOS_DIR, cid, p['archivo'])
                    if os.path.isfile(real):
                        pares.append((f'planos/{cid!s}/{p['archivo']!s}', real))
        continue
    return pares

def crear_respaldo():
    import io
    meta = leer_meta()
    pares = _respaldo_archivos(meta)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('meta.json', json.dumps(meta, ensure_ascii=False))
        for nombre_zip, real in pares:
            z.write(real, nombre_zip)
    datos = buf.getvalue()
    if len(datos) > MAX_RESPALDO:
        raise ValueError('la copia es demasiado grande (max. 50 MB)')
    n_fotos = sum((1 for n, _ in pares if n.startswith('fotos/')))
    n_planos = sum((1 for n, _ in pares if n.startswith('planos/')))
    return datos, {'fotos': n_fotos, 'planos': n_planos, 'clientes': len(meta.get('clientes') or {})}

def _ruta_zip_segura(nombre):
    if not isinstance(nombre, str) or not nombre:
        return None
    partes = nombre.split('/')
    if nombre.startswith('/') or '..' in partes or '' in partes:
        return None
    if nombre == 'meta.json':
        return ('meta', None, None)
    if len(partes) == 3 and partes[0] in ('fotos', 'planos') and id_valido(partes[1]) and archivo_valido(partes[2]):
        return partes[0], partes[1], partes[2]

def restaurar_respaldo(datos):
    import io
    if not datos or len(datos) > MAX_RESPALDO:
        raise ValueError('tamano de copia invalido')
    if datos[:2] != b'PK':
        raise ValueError('eso no es una copia de seguridad (no es un ZIP)')
    try:
        zf = zipfile.ZipFile(io.BytesIO(datos))
    except zipfile.BadZipFile:
        raise ValueError('el ZIP esta danado')
    nombres = zf.namelist()
    if 'meta.json' not in nombres:
        raise ValueError('la copia no trae meta.json')
    try:
        meta = json.loads(zf.read('meta.json').decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        raise ValueError('el meta.json de la copia no es valido')
    if not (isinstance(meta, dict) and isinstance(meta.get('clientes'), dict)):
        raise ValueError('el meta.json de la copia no es valido')
    for cid, ent in meta['clientes'].items():
        if not isinstance(ent, dict):
            raise ValueError('el meta.json de la copia no es valido')
        if 'fotos' in ent:
            if isinstance(ent['fotos'], list):
                if any((not isinstance(f, str) for f in ent['fotos'])):
                    raise ValueError('el meta.json de la copia no es valido')
        if not 'planos' in ent:
            continue
        if not isinstance(ent['planos'], list):
            raise ValueError('el meta.json de la copia no es valido')
        for p in ent['planos']:
            if normalizar_plano(p) is not None:
                continue
            raise ValueError('el meta.json de la copia no es valido')
    archivos = {}
    for nombre in nombres:
        if nombre == 'meta.json':
            continue
        seg = _ruta_zip_segura(nombre)
        if seg is None:
            raise ValueError('la copia trae un nombre no permitido: %s' % nombre)
        tipo, cid, arch = seg
        if zf.getinfo(nombre).file_size > MAX_FOTO:
            raise ValueError('la copia trae un archivo demasiado grande: %s' % nombre)
        try:
            contenido = zf.read(nombre)
        except Exception:
            raise ValueError('no se pudo leer %s de la copia' % nombre)
        ext = arch.rsplit('.', 1)[-1].lower() if '.' in arch else ''
        if ext not in TIPO_FOTO:
            raise ValueError('la copia trae un archivo no admitido: %s' % nombre)
        archivos[tipo, cid, arch] = contenido
    for (tipo, cid, arch), contenido in archivos.items():
        base = FOTOS_DIR if tipo == 'fotos' else PLANOS_DIR
        carpeta = os.path.join(base, cid)
        os.makedirs(carpeta, exist_ok=True)
        tmp = os.path.join(carpeta, arch + '.tmp')
        with open(tmp, 'wb') as f:
            f.write(contenido)
        os.replace(tmp, os.path.join(carpeta, arch))
    guardar_meta(meta)
    n_fotos = sum((1 for t, _, _ in archivos if t == 'fotos'))
    n_planos = sum((1 for t, _, _ in archivos if t == 'planos'))
    return {'fotos': n_fotos, 'planos': n_planos, 'clientes': len(meta['clientes'])}

_BLOQUEO = threading.RLock()

def leer_drive_config():
    try:
        with open(DRIVE_CONFIG, 'r', encoding='utf-8') as f:
            d = json.load(f)
        if isinstance(d, dict):
            return d
    except Exception:
        return {}
    return {}

def guardar_drive_config(cfg):
    with _BLOQUEO:
        os.makedirs(_CACHE_BASE, exist_ok=True)
        tmp = DRIVE_CONFIG + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(cfg, f, ensure_ascii=False)
        os.replace(tmp, DRIVE_CONFIG)

def leer_drive_id():
    return leer_drive_config().get('file_id')

def guardar_drive_id(fid):
    with _BLOQUEO:
        cfg = leer_drive_config()
        cfg['file_id'] = fid
        guardar_drive_config(cfg)

def leer_pendiente():
    cfg = leer_drive_config()
    return {'pendiente': bool(cfg.get('pendiente')), 'desde': cfg.get('pendiente_desde') or '', 'motivo': cfg.get('pendiente_motivo') or ''}

def marcar_pendiente(motivo):
    with _BLOQUEO:
        cfg = leer_drive_config()
        if not cfg.get('pendiente'):
            cfg['pendiente_desde'] = time.strftime('%Y-%m-%d %H:%M')
        cfg['pendiente'] = True
        cfg['pendiente_motivo'] = str(motivo or '')[:120]
        guardar_drive_config(cfg)

def limpiar_pendiente():
    with _BLOQUEO:
        cfg = leer_drive_config()
        if 'pendiente' not in cfg and 'pendiente_desde' not in cfg and 'pendiente_motivo' not in cfg:
            return
        cfg.pop('pendiente', None)
        cfg.pop('pendiente_desde', None)
        cfg.pop('pendiente_motivo', None)
        guardar_drive_config(cfg)

def intentar_reintento_pendiente():
    with _BLOQUEO:
        try:
            obj = leer_datos()
        except Exception as e:
            motivo = 'no se pudieron leer los datos: %s' % e
            marcar_pendiente(motivo)
            return False, motivo
        try:
            contenido = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        except Exception as e:
            motivo = 'error al preparar: ' + str(e)
            marcar_pendiente(motivo)
            return False, motivo
        ok, motivo = subir_a_drive(contenido)
        if ok:
            limpiar_pendiente()
        else:
            marcar_pendiente(motivo)
        return ok, motivo

def subir_a_drive(contenido_bytes):
    cfg = leer_drive_config()
    url_script = cfg.get('url_script') or ''
    clave = cfg.get('clave') or ''
    file_id = cfg.get('file_id') or ''
    if not url_script or not clave or not file_id:
        return (False, 'sin configurar')
    try:
        texto = contenido_bytes.decode('utf-8')
    except Exception:
        return (False, 'contenido no es UTF-8')
    cuerpo = json.dumps({'token': clave, 'file_id': file_id, 'contenido': texto}, ensure_ascii=False).encode('utf-8')
    peticion = urllib.request.Request(url_script, data=cuerpo, method='POST')
    peticion.add_header('Content-Type', 'application/json; charset=utf-8')
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=_contexto_ssl()))
    try:
        with opener.open(peticion, timeout=30) as resp:
            codigo = resp.getcode()
            crudo = resp.read()
    except urllib.error.HTTPError as e:
        return False, 'HTTP ' + str(e.code)
    except Exception as e:
        return False, 'error de red: ' + str(e)
    if codigo != 200:
        return False, 'HTTP ' + str(codigo)
    try:
        r = json.loads(crudo.decode('utf-8'))
    except Exception:
        return (False, 'respuesta no JSON')
    if not (isinstance(r, dict) and r.get('ok')):
        motivo = (r.get('error') if isinstance(r, dict) else None) or 'respuesta no ok'
        return False, str(motivo)[:120]
    return (True, None)

def extraer_drive_id(texto):
    t = (texto or '').strip()
    m = re.search('/d/([A-Za-z0-9_-]+)', t)
    if m:
        return m.group(1)
    m = re.search('[?&]id=([A-Za-z0-9_-]+)', t)
    if m:
        return m.group(1)
    if re.fullmatch('[A-Za-z0-9_-]{10,}', t):
        return t

def normalizar_drive_url(texto):
    t = (texto or '').strip()
    if not (t.startswith('http://') or t.startswith('https://')):
        fid = extraer_drive_id(t)
        if fid:
            return 'https://drive.google.com/uc?export=download&id=' + fid
        return
    host = urlsplit(t).hostname or ''
    if host.endswith('drive.google.com') or host.endswith('docs.google.com'):
        fid = extraer_drive_id(t)
        if fid:
            return 'https://drive.google.com/uc?export=download&id=' + fid
        return
    return t

def _contexto_ssl():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()

_PROGRESO = {'etiqueta': '', 'recibidos': 0, 'total': None, 'hecho': True}
_DESCARGA_LOCK = threading.Lock()
_TAMANO_BLOQUE = 65536

def _descargar(url, max_bytes, etiqueta='Descargando…'):
    if not _DESCARGA_LOCK.acquire(blocking=False):
        raise ValueError('ya hay una descarga en curso; espera a que termine y vuelve a intentarlo')
    try:
        return _descargar_bloques(url, max_bytes, etiqueta)
    finally:
        _DESCARGA_LOCK.release()

def _descargar_bloques(url, max_bytes, etiqueta):
    global _PROGRESO
    _PROGRESO = {'etiqueta': etiqueta, 'recibidos': 0, 'total': None, 'hecho': False}
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=_contexto_ssl()))
    req = urllib.request.Request(url, headers={'User-Agent': 'Fichas-LUMOS/1.0'})
    partes = []
    recibidos = 0
    try:
        try:
            with opener.open(req, timeout=60) as r:
                try:
                    total = int(r.headers.get('Content-Length') or 0) or None
                except (ValueError, TypeError):
                    total = None
                _PROGRESO['total'] = total
                while True:
                    trozo = r.read(_TAMANO_BLOQUE)
                    if not trozo:
                        break
                    recibidos += len(trozo)
                    if recibidos > max_bytes:
                        raise ValueError('el archivo es demasiado grande (max. %d MB)' % (max_bytes // 1048576))
                    partes.append(trozo)
                    _PROGRESO['recibidos'] = recibidos
        except urllib.error.HTTPError as e:
            raise ValueError("Drive devolvió %s: revisa que el enlace esté compartido como 'cualquier persona con el enlace'" % e.code)
        return b''.join(partes)
    finally:
        _PROGRESO['hecho'] = True

def descargar_archivo(url, max_bytes):
    return _descargar(url, max_bytes, etiqueta='Descargando archivo…')

def descargar_json(url):
    cuerpo = _descargar(url, MAX_JSON + 1, etiqueta='Descargando de Drive…')
    if len(cuerpo) > MAX_JSON:
        raise ValueError('el archivo es demasiado grande (max. 5 MB)')
    if cuerpo[:2] == b'PK':
        raise ValueError('eso es un archivo ZIP, no un clientes.json: el enlace para actualizar debe ser el del archivo clientes.json, no el del ZIP de la app')
    if cuerpo[:1] == b'<':
        raise ValueError("Drive devolvió una página web, no el archivo: revisa que el enlace esté compartido como 'cualquier persona con el enlace'")
    try:
        return json.loads(cuerpo.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        raise ValueError('el archivo descargado no es un JSON válido')

def _url_manifiesto():
    return os.environ.get('FICHAS_MANIFIESTO_URL') or 'https://drive.google.com/uc?export=download&id=' + VERSION_MANIFIESTO_FILE_ID

def _url_estable():
    return os.environ.get('FICHAS_ESTABLE_URL') or 'https://drive.google.com/uc?export=download&id=' + VERSION_ESTABLE_FILE_ID

_APK_NOMBRE = re.compile('[A-Za-z0-9._-]+\\.apk')

def _extraer_apk_del_zip(datos):
    try:
        zf = zipfile.ZipFile(io.BytesIO(datos))
    except zipfile.BadZipFile:
        raise ValueError('el archivo descargado no es un ZIP válido')
    candidatos = []
    for info in zf.infolist():
        nombre = info.filename
        if not nombre.endswith('/'):
            if not nombre.lower().endswith('.apk'):
                continue
            if not nombre.startswith('/'):
                if '\\' in nombre:
                    continue
                partes = nombre.split('/')
                if any((p in ('', '.', '..') for p in partes[:-1])):
                    continue
                base = partes[-1]
                if _APK_NOMBRE.fullmatch(base):
                    if '..' in base:
                        continue
                    candidatos.append((base, info))
        continue
    if not candidatos:
        raise ValueError('el ZIP no trae ninguna APK')
    if len(candidatos) > 1:
        raise ValueError('el ZIP trae más de una APK')
    nombre, info = candidatos[0]
    try:
        contenido = zf.read(info)
    except (KeyError, zipfile.BadZipFile, OSError) as e:
        raise ValueError('no se pudo extraer la APK del ZIP: %s' % e)
    if contenido[:2] != b'PK':
        raise ValueError('la APK extraída no es un paquete válido')
    return nombre, contenido

def _version_mayor(a, b):
    try:
        return int(a) > int(b)
    except (TypeError, ValueError):
        return str(a) > str(b)

def leer_version_remota():
    try:
        m = descargar_json(_url_manifiesto())
    except Exception as e:
        return None, 'no se pudo leer el manifiesto: %s' % e
    if not (isinstance(m, dict) and m.get('version')):
        return (None, 'el manifiesto no trae versión')
    return m, None

def _texto_linea(v):
    if isinstance(v, str):
        return v
    if isinstance(v, dict):
        fecha = v.get('fecha')
        descripcion = v.get('descripcion')
        if fecha and descripcion:
            return f'{fecha!s}: {descripcion!s}'
        if fecha:
            return str(fecha)
        if descripcion:
            return str(descripcion)
        return str(v)
    if v is None:
        return ''
    return str(v)

def id_valido(v):
    return isinstance(v, str) and re.fullmatch('[A-Za-z0-9_-]{1,64}', v) is not None

def archivo_valido(v):
    return isinstance(v, str) and re.fullmatch('[A-Za-z0-9_.-]{1,80}', v) is not None and '/' not in v and '\\' not in v and '..' not in v

def datos_activos_path():
    if os.path.exists(CACHE_FILE):
        return CACHE_FILE
    return EMBEDDED_FILE

def leer_datos():
    ruta = datos_activos_path()
    if not os.path.exists(ruta):
        return {'clientes': []}
    with open(ruta, 'rb') as f:
        obj = json.loads(f.read().decode('utf-8'))
    if not isinstance(obj, dict) or not isinstance(obj.get('clientes'), list):
        raise ValueError("clientes.json debe contener una lista 'clientes'")
    return aplicar_meta(obj)

def estado():
    if os.path.exists(CACHE_FILE):
        mtime = os.path.getmtime(CACHE_FILE)
        fuente = 'actualizado'
        actualizado = time.strftime('%Y-%m-%d %H:%M', time.localtime(mtime))
    else:
        fuente = 'incluido'
        actualizado = None
    try:
        n = len(leer_datos().get('clientes', []))
    except Exception:
        n = 0
    return {'fuente': fuente, 'actualizado': actualizado, 'clientes': n}

def validar_datos(obj):
    if not (isinstance(obj, dict) and isinstance(obj.get('clientes'), list)):
        raise ValueError("el archivo debe ser un objeto con una lista 'clientes'")
    ids = []
    for c in obj['clientes']:
        if not isinstance(c, dict) or not id_valido(c.get('id')):
            raise ValueError('cada cliente necesita un ID valido')
        ids.append(c['id'])
    if len(ids) != len(set(ids)):
        raise ValueError('hay IDs de clientes duplicados')
    for c in obj['clientes']:
        if not (isinstance(c, dict) and c.get('nombre')):
            raise ValueError("cada cliente necesita 'id' y 'nombre'")
        if 'estado' in c and c['estado'] not in ('terminado', 'en curso'):
            raise ValueError("el estado de '%s' debe ser 'terminado' o 'en curso'" % c.get('id'))
        c.setdefault('estado', 'en curso')
        if 'fotos' in c:
            if not isinstance(c['fotos'], list) or any(not isinstance(f, str) for f in c['fotos']):
                raise ValueError("las 'fotos' de '%s' deben ser una lista de nombres" % c.get('id'))
        if 'planos' in c:
            if not isinstance(c['planos'], list):
                raise ValueError("los 'planos' de '%s' deben ser una lista" % c.get('id'))
            for p in c['planos']:
                if normalizar_plano(p) is not None:
                    continue
                raise ValueError("un plano de '%s' no es válido" % c.get('id'))
        if not 'estudio_energetico' in c:
            continue
        try:
            c['estudio_energetico'] = estudio.validar_estudio(c['estudio_energetico'])
        except ValueError as e:
            raise ValueError(f"el estudio de '{c.get('id')!s}' no es válido: {e!s}")
        continue
    return obj

class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def _json(self, obj, codigo=200):
        cuerpo = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(codigo)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        ruta = urlsplit(self.path).path
        if ruta == '/exportar-clientes':
            try:
                obj = leer_datos()
                cuerpo = json.dumps(obj, ensure_ascii=False, indent=2).encode('utf-8')
            except Exception as e:
                return self._json({'error': 'no se pudo preparar la exportacion: %s' % e}, 500)
            nombre = time.strftime('fichas-lumos-clientes-%Y%m%d-%H%M.json')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Disposition', 'attachment; filename=\"%s\"' % nombre)
            self.send_header('Content-Length', str(len(cuerpo)))
            self.end_headers()
            self.wfile.write(cuerpo)
            return
        if ruta == '/clientes.json':
            try:
                obj = leer_datos()
            except OSError as e:
                return self._json({'error': 'no se pudo leer clientes.json: %s' % e}, 500)
            except (ValueError, UnicodeDecodeError) as e:
                return self._json({'error': 'clientes.json invalido: %s' % e}, 500)
            self._json(obj)
            return
        if ruta == '/api/estado':
            try:
                self._json(estado())
            except Exception as e:
                self._json({'error': str(e)}, 500)
            return
        if ruta == '/api/drive':
            self._json({'file_id': leer_drive_id()})
            return
        if ruta == '/api/drive-config':
            cfg = leer_drive_config()
            self._json({'url_script': cfg.get('url_script') or '', 'tiene_clave': bool(cfg.get('clave')), 'file_id': cfg.get('file_id') or ''})
            return
        if ruta == '/api/pendiente':
            self._json(leer_pendiente())
            return
        if ruta == '/api/version-remota':
            self._version_remota()
            return
        if ruta == '/api/descargar-apk':
            self._descargar_apk()
            return
        if ruta == '/api/version':
            self._json({'version': VERSION, 'cambios': CAMBIOS})
            return
        if ruta == '/api/progreso':
            self._json(dict(_PROGRESO))
            return
        if ruta == '/respaldo':
            try:
                datos, info = crear_respaldo()
            except (ValueError, OSError) as e:
                return self._json({'error': 'no se pudo crear la copia: %s' % e}, 500)
            nombre = 'fichas-lumos-respaldo-%s.zip' % time.strftime('%Y%m%d-%H%M')
            self.send_response(200)
            self.send_header('Content-Type', 'application/zip')
            self.send_header('Content-Disposition', 'attachment; filename="%s"' % nombre)
            self.send_header('Content-Length', str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)
            return
        if ruta.startswith('/fotos/'):
            partes = [p for p in ruta.split('/') if p]
            if len(partes) == 3 and id_valido(partes[1]) and archivo_valido(partes[2]):
                fpath = os.path.join(FOTOS_DIR, partes[1], partes[2])
                ext = partes[2].rsplit('.', 1)[-1].lower() if '.' in partes[2] else ''
                if ext in TIPO_FOTO and os.path.isfile(fpath):
                    try:
                        with open(fpath, 'rb') as f:
                            cuerpo = f.read()
                    except OSError:
                        return self._json({'error': 'no se pudo leer la foto'}, 500)
                    self.send_response(200)
                    self.send_header('Content-Type', TIPO_FOTO[ext])
                    self.send_header('Content-Length', str(len(cuerpo)))
                    self.end_headers()
                    self.wfile.write(cuerpo)
                    return
            return self._json({'error': 'foto no encontrada'}, 404)
        if ruta.startswith('/planos/'):
            partes = [p for p in ruta.split('/') if p]
            if len(partes) == 3 and id_valido(partes[1]) and archivo_valido(partes[2]):
                fpath = os.path.join(PLANOS_DIR, partes[1], partes[2])
                ext = partes[2].rsplit('.', 1)[-1].lower() if '.' in partes[2] else ''
                if ext in TIPO_FOTO and os.path.isfile(fpath):
                    try:
                        with open(fpath, 'rb') as f:
                            cuerpo = f.read()
                    except OSError:
                        return self._json({'error': 'no se pudo leer el plano'}, 500)
                    self.send_response(200)
                    self.send_header('Content-Type', TIPO_FOTO[ext])
                    self.send_header('Content-Length', str(len(cuerpo)))
                    self.end_headers()
                    self.wfile.write(cuerpo)
                    return
            return self._json({'error': 'plano no encontrado'}, 404)
        super().do_GET()

    def do_POST(self):
        ruta = urlsplit(self.path).path
        if ruta.startswith('/planos/'):
            partes = [p for p in ruta.split('/') if p]
            if len(partes) == 2 and id_valido(partes[1]):
                return self._planos_agregar(partes[1])
            if len(partes) == 3 and partes[2] == 'quitar' and id_valido(partes[1]):
                return self._planos_quitar(partes[1])
            return self._json({'error': 'ruta desconocida'}, 404)
        if ruta.startswith('/fotos/'):
            partes = [p for p in ruta.split('/') if p]
            if len(partes) == 2 and id_valido(partes[1]):
                return self._fotos_agregar(partes[1])
            if len(partes) == 3 and partes[2] == 'quitar' and id_valido(partes[1]):
                return self._fotos_quitar(partes[1])
            return self._json({'error': 'ruta desconocida'}, 404)
        if ruta == '/importar-clientes':
            return self._importar_clientes()
        if ruta == '/restaurar-respaldo':
            return self._restaurar_respaldo()
        if ruta == '/clientes/nuevo':
            return self._crear_cliente()
        if ruta.startswith('/clientes/') and ruta.endswith('/editar'):
            cid = ruta[len('/clientes/'):-len('/editar')].strip('/')
            if not id_valido(cid):
                return self._json({'error': 'id invalido'}, 400)
            return self._editar_cliente(cid)
        if ruta == '/api/drive-config':
            return self._drive_config()
        if ruta == '/api/reintentar':
            return self._reintentar()
        if ruta == '/api/actualizar-app':
            return self._actualizar_app()
        if ruta not in ('/actualizar', '/restablecer', '/actualizar-drive', '/olvidar-drive'):
            return self._json({'error': 'ruta desconocida'}, 404)
        if ruta == '/restablecer':
            with _BLOQUEO:
                try:
                    if os.path.exists(CACHE_FILE):
                        os.remove(CACHE_FILE)
                except OSError as e:
                    return self._json({'error': str(e)}, 500)
                limpiar_pendiente()
            return self._json({'ok': True, 'fuente': 'incluido'})
        if ruta == '/olvidar-drive':
            with _BLOQUEO:
                try:
                    if os.path.exists(DRIVE_CONFIG):
                        os.remove(DRIVE_CONFIG)
                except OSError as e:
                    return self._json({'error': str(e)}, 500)
            return self._json({'ok': True})
        if ruta == '/actualizar-drive':
            return self._actualizar_drive()
        try:
            largo = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            return self._json({'error': 'Content-Length invalido'}, 400)
        if largo <= 0 or largo > MAX_JSON:
            return self._json({'error': 'tamano de archivo invalido'}, 400)
        try:
            obj = validar_datos(json.loads(self.rfile.read(largo).decode('utf-8')))
        except (ValueError, UnicodeDecodeError) as e:
            return self._json({'error': 'archivo invalido: %s' % e}, 400)
        with _BLOQUEO:
            try:
                guardar_datos(obj)
            except OSError as e:
                return self._json({'error': 'no se pudo guardar: %s' % e}, 500)
            limpiar_pendiente()
        self._json({'ok': True, 'clientes': len(obj['clientes'])})

    def _crear_cliente(self):
        datos, err = self._leer_cuerpo_json()
        if err:
            return self._json({'ok': False, 'error': err}, 400)
        if not isinstance(datos, dict):
            return self._json({'ok': False, 'error': 'JSON invalido'}, 400)
        if 'id' in datos:
            return self._json({'ok': False, 'error': 'el id lo genera el servidor'}, 400)
        nombre = datos.get('nombre')
        if not isinstance(nombre, str) or not nombre.strip():
            return self._json({'ok': False, 'error': 'nombre obligatorio'}, 400)
        editables = {'canal', 'alerta', 'estado', 'nombre', 'resumen', 'circuito', 'contacto', 'trabajos', 'direccion', 'instalado', 'prioridad', 'documentos', 'pendientes', 'primer_contacto', 'estudio_energetico'}
        desconocidos = set(datos) - editables
        if desconocidos:
            return self._json({'ok': False, 'error': 'campo desconocido: ' + str(sorted(desconocidos)[0])}, 400)
        cliente = {
            'id': uuid.uuid4().hex,
            'nombre': nombre.strip(),
            'estado': 'en curso',
            'canal': '', 'alerta': '', 'resumen': '', 'circuito': '',
            'contacto': '', 'direccion': '', 'primer_contacto': '',
            'trabajos': [], 'pendientes': [], 'instalado': [], 'documentos': [], 'fotos': [],
        }
        # Reutiliza las mismas reglas de normalización que la edición.
        for campo in ('nombre', 'contacto', 'direccion', 'canal', 'circuito', 'primer_contacto', 'resumen', 'alerta'):
            if campo in datos:
                valor = datos[campo]
                cliente[campo] = '' if valor is None else (valor if isinstance(valor, str) else str(valor))
        cliente['nombre'] = cliente['nombre'].strip()
        if not cliente['nombre']:
            return self._json({'ok': False, 'error': 'nombre obligatorio'}, 400)
        if 'estado' in datos:
            if datos['estado'] not in ('terminado', 'en curso'):
                return self._json({'ok': False, 'error': 'estado invalido'}, 400)
            cliente['estado'] = datos['estado']
        if 'prioridad' in datos:
            try:
                cliente['prioridad'] = int(datos['prioridad'])
            except (TypeError, ValueError):
                return self._json({'ok': False, 'error': 'prioridad invalida'}, 400)
        for campo in ('pendientes', 'trabajos'):
            if campo in datos:
                valor = datos[campo]
                if not isinstance(valor, list) or not all(isinstance(x, (str, dict)) for x in valor):
                    return self._json({'ok': False, 'error': campo + ' debe ser lista de textos'}, 400)
                cliente[campo] = [t for t in (_texto_linea(x) for x in valor) if t]
        for campo in ('instalado', 'documentos'):
            if campo in datos:
                valor = datos[campo]
                if not isinstance(valor, list) or any(not (isinstance(x, (list, tuple)) and len(x) == 2 and isinstance(x[0], str) and isinstance(x[1], str)) for x in valor):
                    return self._json({'ok': False, 'error': campo + ' debe ser lista de pares [titulo, texto]'}, 400)
                cliente[campo] = [[x[0], x[1]] for x in valor]
        if 'estudio_energetico' in datos:
            try:
                cliente['estudio_energetico'] = estudio.normalizar_estudio(datos['estudio_energetico'])
            except ValueError as e:
                return self._json({'ok': False, 'error': 'estudio invalido: %s' % e}, 400)
        with _BLOQUEO:
            try:
                obj = leer_datos()
            except Exception as e:
                return self._json({'ok': False, 'error': 'no se pudieron leer los datos: %s' % e}, 500)
            clientes = obj.get('clientes')
            if not isinstance(clientes, list):
                return self._json({'ok': False, 'error': 'estructura de clientes invalida'}, 500)
            ids = {str(c.get('id')) for c in clientes if isinstance(c, dict)}
            while cliente['id'] in ids:
                cliente['id'] = uuid.uuid4().hex
            obj['clientes'] = clientes + [cliente]
            try:
                validar_datos(obj)
                guardar_datos(obj)
            except ValueError as e:
                return self._json({'ok': False, 'error': str(e)}, 400)
            except OSError as e:
                return self._json({'ok': False, 'error': 'no se pudo guardar: %s' % e}, 500)
            drive_ok = False
            drive_error = None
            try:
                contenido = json.dumps(obj, ensure_ascii=False).encode('utf-8')
                drive_ok, motivo = subir_a_drive(contenido)
                if not drive_ok:
                    drive_error = motivo
            except Exception as e:
                drive_error = 'error al subir: ' + str(e)
            if drive_ok:
                limpiar_pendiente()
            else:
                marcar_pendiente(drive_error)
        return self._json({'ok': True, 'cliente': cliente, 'drive': bool(drive_ok), 'drive_error': drive_error}, 201)

    def _editar_cliente(self, cid):
        datos, err = self._leer_cuerpo_json()
        if err:
            return self._json({'ok': False, 'error': err}, 400)
        if not isinstance(datos, dict):
            return self._json({'ok': False, 'error': 'JSON invalido'}, 400)
        with _BLOQUEO:
            try:
                obj = leer_datos()
            except Exception as e:
                return self._json({'ok': False, 'error': 'no se pudieron leer los datos: %s' % e}, 500)
            clientes = obj.get('clientes', [])
            idx = None
            for i, c in enumerate(clientes):
                if not str(c.get('id', '')) == str(cid):
                    continue
                idx = i
                break
            if idx is None:
                return self._json({'ok': False, 'error': 'cliente no encontrado'}, 404)
            editables = {'canal', 'alerta', 'estado', 'nombre', 'resumen', 'circuito', 'contacto', 'trabajos', 'direccion', 'instalado', 'prioridad', 'documentos', 'pendientes', 'primer_contacto', 'estudio_energetico'}
            for k in datos.keys():
                if k == 'id':
                    return self._json({'ok': False, 'error': 'no se puede cambiar el id'}, 400)
                if k in editables:
                    continue
                return self._json({'ok': False, 'error': 'campo desconocido: ' + str(k)}, 400)
            cliente = dict(clientes[idx])
            def _texto(v):
                if v is None:
                    return ''
                if isinstance(v, str):
                    return v
                return str(v)

            for campo in ('nombre', 'contacto', 'direccion', 'canal', 'circuito', 'primer_contacto', 'resumen', 'alerta'):
                if campo in datos:
                    cliente[campo] = _texto(datos[campo])
            if 'estado' in datos:
                if datos['estado'] not in ('terminado', 'en curso'):
                    return self._json({'ok': False, 'error': 'estado invalido'}, 400)
                cliente['estado'] = datos['estado']
            if 'prioridad' in datos:
                p = datos['prioridad']
                if p is None or p == '':
                    cliente.pop('prioridad', None)
                else:
                    try:
                        cliente['prioridad'] = int(p)
                    except (TypeError, ValueError):
                        return self._json({'ok': False, 'error': 'prioridad invalida'}, 400)
            for campo in ('pendientes', 'trabajos'):
                if campo in datos:
                    v = datos[campo]
                    if not isinstance(v, list) or not all(isinstance(x, (str, dict)) for x in v):
                        return self._json({'ok': False, 'error': campo + ' debe ser lista de textos'}, 400)
                    cliente[campo] = [t for t in (_texto_linea(x) for x in v) if t]
            for campo in ('instalado', 'documentos'):
                if campo in datos:
                    v = datos[campo]
                    if not isinstance(v, list):
                        return self._json({'ok': False, 'error': campo + ' debe ser lista de pares'}, 400)
                    for par in v:
                        if isinstance(par, (list, tuple)) and len(par) == 2 and isinstance(par[0], str):
                            if isinstance(par[1], str):
                                continue
                        return self._json({'ok': False, 'error': campo + ' debe ser lista de pares [titulo, texto]'}, 400)
                    cliente[campo] = [[p[0], p[1]] for p in v]
            if 'estudio_energetico' in datos:
                try:
                    cliente['estudio_energetico'] = estudio.normalizar_estudio(datos['estudio_energetico'])
                except ValueError as e:
                    return self._json({'ok': False, 'error': 'estudio invalido: %s' % e}, 400)
            clientes[idx] = cliente
            obj['clientes'] = clientes
            try:
                validar_datos(obj)
            except ValueError as e:
                return self._json({'ok': False, 'error': str(e)}, 400)
            with _BLOQUEO:
                try:
                    guardar_datos(obj)
                except OSError as e:
                    return self._json({'ok': False, 'error': 'no se pudo guardar: %s' % e}, 500)
                drive_ok = False
                drive_error = None
                try:
                    contenido = json.dumps(obj, ensure_ascii=False).encode('utf-8')
                    drive_ok, motivo = subir_a_drive(contenido)
                    if not drive_ok:
                        drive_error = motivo
                except Exception as e:
                    drive_ok = False
                    drive_error = 'error al subir: ' + str(e)
                if drive_ok:
                    limpiar_pendiente()
                else:
                    marcar_pendiente(drive_error)
            return self._json({'ok': True, 'cliente': cliente, 'drive': bool(drive_ok), 'drive_error': drive_error})

    def _drive_config(self):
        datos, err = self._leer_cuerpo_json()
        if err:
            return self._json({'ok': False, 'error': err}, 400)
        if not isinstance(datos, dict):
            return self._json({'ok': False, 'error': 'JSON invalido'}, 400)
        with _BLOQUEO:
            cfg = leer_drive_config()
            if 'url_script' in datos:
                cfg['url_script'] = str(datos['url_script']).strip()
            if 'clave' in datos and str(datos['clave']).strip():
                cfg['clave'] = str(datos['clave']).strip()
            if 'file_id' in datos:
                fid_txt = str(datos['file_id'])
                if fid_txt.strip():
                    fid = extraer_drive_id(fid_txt)
                    if not fid:
                        return self._json({'ok': False, 'error': 'ID de Drive no reconocido: pega el enlace de compartir o el ID del archivo'}, 400)
                    cfg['file_id'] = fid
            guardar_drive_config(cfg)
        return self._json({'ok': True})

    def _version_remota(self):
        m, err = leer_version_remota()
        if m is None:
            return self._json({'ok': False, 'actual': VERSION, 'remota': None, 'archivo': None, 'bytes': None, 'fecha': None, 'hay_nueva': False, 'error': err})
        remota = str(m.get('version'))
        return self._json({'ok': True, 'actual': VERSION, 'remota': remota, 'archivo': m.get('archivo') or '', 'bytes': m.get('bytes'), 'fecha': m.get('fecha') or '', 'hay_nueva': _version_mayor(remota, VERSION), 'error': None})

    def _actualizar_app(self):
        if leer_pendiente()['pendiente']:
            return self._json({'ok': False, 'pendiente': True, 'error': 'hay cambios locales sin subir'}, 409)
        m, err = leer_version_remota()
        if m is None:
            return self._json({'ok': False, 'error': err})
        remota = str(m.get('version'))
        if not _version_mayor(remota, VERSION):
            return self._json({'ok': True, 'hay_nueva': False, 'actual': VERSION, 'remota': remota})
        try:
            datos = descargar_archivo(_url_estable(), MAX_RESPALDO)
        except Exception as e:
            return self._json({'ok': False, 'error': 'no se pudo descargar la versión nueva: %s' % e})
        if datos[:2] != b'PK':
            return self._json({'ok': False, 'error': 'el archivo descargado no es un ZIP válido'})
        try:
            nombre, contenido = _extraer_apk_del_zip(datos)
        except ValueError as e:
            return self._json({'ok': False, 'error': str(e)})
        apk_dir = os.path.join(_CACHE_BASE, 'apk')
        try:
            os.makedirs(apk_dir, exist_ok=True)
            for f in os.listdir(apk_dir):
                if f != nombre and f.endswith('.apk'):
                    try:
                        os.remove(os.path.join(apk_dir, f))
                    except OSError:
                        continue
        except OSError as e:
            return self._json({'ok': False, 'error': 'no se pudo guardar la APK: %s' % e})
        with open(os.path.join(apk_dir, nombre), 'wb') as fh:
            fh.write(contenido)
        try:
            pass
        except OSError as e:
            return self._json({'ok': False, 'error': 'no se pudo guardar la APK: %s' % e})
        return self._json({'ok': True, 'hay_nueva': True, 'apk': nombre, 'version': remota, 'bytes': len(contenido)})

    def _descargar_apk(self):
        q = parse_qs(urlsplit(self.path).query)
        nombre = (q.get('archivo') or [''])[0]
        if not _APK_NOMBRE.fullmatch(nombre or '') or '..' in nombre:
            return self._json({'error': 'nombre de APK no válido'}, 400)
        ruta = os.path.join(_CACHE_BASE, 'apk', nombre)
        if not os.path.isfile(ruta):
            return self._json({'error': 'APK no preparada: toca Actualizar primero'}, 404)
        try:
            with open(ruta, 'rb') as fh:
                cuerpo = fh.read()
        except OSError as e:
            return self._json({'error': 'no se pudo leer la APK: %s' % e}, 500)
        self.send_response(200)
        self.send_header('Content-Type', 'application/vnd.android.package-archive')
        self.send_header('Content-Disposition', 'attachment; filename="%s"' % nombre)
        self.send_header('Content-Length', str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def _reintentar(self):
        if not leer_pendiente()['pendiente']:
            return self._json({'ok': True, 'pendiente': False, 'desde': '', 'motivo': '', 'drive_error': None})
        ok, motivo = intentar_reintento_pendiente()
        p = leer_pendiente()
        return self._json({
            'ok': bool(ok),
            'pendiente': p['pendiente'],
            'desde': p['desde'],
            'motivo': p['motivo'],
            'drive_error': None if ok else motivo,
        })

    def _fotos_agregar(self, cid):
        try:
            largo = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            return self._json({'error': 'Content-Length invalido'}, 400)
        if largo <= 0 or largo > MAX_JSON:
            return self._json({'error': 'tamano invalido'}, 400)
        try:
            datos = json.loads(self.rfile.read(largo).decode('utf-8'))
        except (ValueError, UnicodeDecodeError):
            return self._json({'error': 'cuerpo JSON invalido'}, 400)
        lista = datos.get('fotos') if isinstance(datos, dict) else None
        if not isinstance(lista, list) or not lista:
            return self._json({'error': "falta la lista 'fotos'"}, 400)
        with _BLOQUEO:
            try:
                obj = leer_datos()
            except Exception as e:
                return self._json({'error': 'no se pudieron leer los datos: %s' % e}, 500)
            cliente = None
            for c in obj.get('clientes', []):
                if not c.get('id') == cid:
                    continue
                cliente = c
                break
            if cliente is None:
                return self._json({'error': 'cliente no encontrado'}, 404)
            fotos = cliente.setdefault('fotos', [])
            if not isinstance(fotos, list):
                fotos = cliente['fotos'] = []
            if len(fotos) + len(lista) > MAX_FOTOS_CLIENTE:
                return self._json({'error': 'maximo %d fotos por cliente' % MAX_FOTOS_CLIENTE}, 400)
            carpeta = os.path.join(FOTOS_DIR, cid)
            guardadas = []
            try:
                os.makedirs(carpeta, exist_ok=True)
                for i, f in enumerate(lista):
                    datos_url = f.get('datos') if isinstance(f, dict) else None
                    if not isinstance(datos_url, str) or ',' not in datos_url:
                        raise ValueError('foto sin datos')
                    cabecera, b64 = datos_url.split(',', 1)
                    m = re.match('data:(image/(?:jpeg|png|webp));base64', cabecera)
                    if not m:
                        raise ValueError('formato de foto no admitido (solo JPEG, PNG o WebP)')
                    binario = base64.b64decode(b64, validate=True)
                    if len(binario) > MAX_FOTO or not binario:
                        raise ValueError('foto demasiado grande (max. 2 MB)')
                    nombre = '%d_%d.%s' % (int(time.time() * 1000), i, EXT_FOTO[m.group(1)])
                    with open(os.path.join(carpeta, nombre), 'wb') as out:
                        out.write(binario)
                    guardadas.append(nombre)
                    fotos.append(nombre)
                    continue
                guardar_datos(obj)
                for n in guardadas:
                    meta_agregar_foto(cid, cliente.get('nombre') or '', n)
            except (ValueError, base64.binascii.Error) as e:
                for n in guardadas:
                    try:
                        os.remove(os.path.join(carpeta, n))
                    except OSError:
                        continue
                return self._json({'error': 'foto invalida: %s' % e}, 400)
            except OSError as e:
                return self._json({'error': 'no se pudo guardar: %s' % e}, 500)
            self._json({'ok': True, 'fotos': fotos})

    def _fotos_quitar(self, cid):
        datos, err = self._leer_cuerpo_json()
        if err:
            return self._json({'error': err}, 400)
        archivo = (datos or {}).get('archivo') or ''
        if not archivo_valido(archivo):
            return self._json({'error': 'nombre de foto invalido'}, 400)
        with _BLOQUEO:
            try:
                obj = leer_datos()
            except Exception as e:
                return self._json({'error': 'no se pudieron leer los datos: %s' % e}, 500)
            for c in obj.get('clientes', []):
                if not c.get('id') == cid:
                    continue
                fotos = c.get('fotos') or []
                if archivo in fotos:
                    fotos.remove(archivo)
                try:
                    os.remove(os.path.join(FOTOS_DIR, cid, archivo))
                except OSError:
                    pass
                guardar_datos(obj)
                meta_quitar_foto(cid, archivo)
                return self._json({'ok': True, 'fotos': fotos})
            return self._json({'error': 'cliente no encontrado'}, 404)

    def _planos_agregar(self, cid):
        try:
            largo = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            return self._json({'error': 'Content-Length invalido'}, 400)
        if largo <= 0 or largo > MAX_JSON:
            return self._json({'error': 'tamano invalido'}, 400)
        try:
            datos = json.loads(self.rfile.read(largo).decode('utf-8'))
        except (ValueError, UnicodeDecodeError):
            return self._json({'error': 'cuerpo JSON invalido'}, 400)
        lista = datos.get('planos') if isinstance(datos, dict) else None
        if not isinstance(lista, list) or not lista:
            return self._json({'error': "falta la lista 'planos'"}, 400)
        with _BLOQUEO:
            try:
                obj = leer_datos()
            except Exception as e:
                return self._json({'error': 'no se pudieron leer los datos: %s' % e}, 500)
            cliente = None
            for c in obj.get('clientes', []):
                if not c.get('id') == cid:
                    continue
                cliente = c
                break
            if cliente is None:
                return self._json({'error': 'cliente no encontrado'}, 404)
            planos = cliente.setdefault('planos', [])
            if not isinstance(planos, list):
                planos = cliente['planos'] = []
            if len(planos) + len(lista) > MAX_PLANOS_CLIENTE:
                return self._json({'error': 'maximo %d planos por cliente' % MAX_PLANOS_CLIENTE}, 400)
            carpeta = os.path.join(PLANOS_DIR, cid)
            guardados = []
            try:
                os.makedirs(carpeta, exist_ok=True)
                for i, f in enumerate(lista):
                    if not isinstance(f, dict):
                        raise ValueError('plano invalido')
                    datos_url = f.get('datos')
                    if not isinstance(datos_url, str) or ',' not in datos_url:
                        raise ValueError('plano sin datos')
                    cabecera, b64 = datos_url.split(',', 1)
                    m = re.match('data:(image/(?:jpeg|png|webp));base64', cabecera)
                    if not m:
                        raise ValueError('formato de plano no admitido (solo JPEG, PNG o WebP)')
                    binario = base64.b64decode(b64, validate=True)
                    if len(binario) > MAX_PLANO or not binario:
                        raise ValueError('plano demasiado grande (max. 2 MB)')
                    tipo = f.get('tipo') if f.get('tipo') in TIPOS_PLANO else 'otro'
                    titulo = str(f.get('titulo') or '').strip()
                    if not titulo:
                        base = str(f.get('nombre') or 'plano')
                        titulo = base.rsplit('.', 1)[0].replace('_', ' ').replace('-', ' ').strip() or 'Plano'
                    titulo = titulo[:120]
                    nombre = '%d_%d.%s' % (int(time.time() * 1000), i, EXT_FOTO[m.group(1)])
                    with open(os.path.join(carpeta, nombre), 'wb') as out:
                        out.write(binario)
                    plano = {'archivo': nombre, 'titulo': titulo, 'tipo': tipo, 'incluido': False}
                    guardados.append(plano)
                    planos.append(plano)
                    continue
                guardar_datos(obj)
                for p in guardados:
                    meta_agregar_plano(cid, cliente.get('nombre') or '', p)
            except (ValueError, base64.binascii.Error) as e:
                for p in guardados:
                    try:
                        os.remove(os.path.join(carpeta, p['archivo']))
                    except OSError:
                        continue
                return self._json({'error': 'plano invalido: %s' % e}, 400)
            except OSError as e:
                return self._json({'error': 'no se pudo guardar: %s' % e}, 500)
            self._json({'ok': True, 'planos': planos})

    def _planos_quitar(self, cid):
        datos, err = self._leer_cuerpo_json()
        if err:
            return self._json({'error': err}, 400)
        archivo = (datos or {}).get('archivo') or ''
        if not archivo_valido(archivo):
            return self._json({'error': 'nombre de plano invalido'}, 400)
        with _BLOQUEO:
            try:
                obj = leer_datos()
            except Exception as e:
                return self._json({'error': 'no se pudieron leer los datos: %s' % e}, 500)
            for c in obj.get('clientes', []):
                if not c.get('id') == cid:
                    continue
                planos = c.get('planos') or []
                objetivo = None
                for p in planos:
                    if not isinstance(p, dict):
                        continue
                    if not p.get('archivo') == archivo:
                        continue
                    objetivo = p
                    break
                if objetivo is None:
                    return self._json({'error': 'plano no encontrado'}, 404)
                if objetivo.get('incluido'):
                    return self._json({'error': 'los planos incluidos no se quitan desde la app'}, 400)
                planos.remove(objetivo)
                try:
                    os.remove(os.path.join(PLANOS_DIR, cid, archivo))
                except OSError:
                    pass
                guardar_datos(obj)
                meta_quitar_plano(cid, archivo)
                return self._json({'ok': True, 'planos': planos})
            return self._json({'error': 'cliente no encontrado'}, 404)

    def _importar_clientes(self):
        try:
            largo = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            return self._json({'ok': False, 'error': 'Content-Length invalido'}, 400)
        if largo <= 0 or largo > MAX_JSON:
            return self._json({'ok': False, 'error': 'tamano de archivo invalido (maximo 5 MB)'}, 400)
        try:
            obj = json.loads(self.rfile.read(largo).decode('utf-8'))
            if not isinstance(obj, dict) or not isinstance(obj.get('clientes'), list):
                raise ValueError("el archivo debe contener un objeto con la lista 'clientes'")
            ids = []
            for cliente in obj['clientes']:
                if not isinstance(cliente, dict) or not id_valido(cliente.get('id')):
                    raise ValueError("cada cliente debe tener un ID valido")
                ids.append(cliente['id'])
            if len(ids) != len(set(ids)):
                raise ValueError('hay IDs de clientes duplicados')
            obj = validar_datos(obj)
        except (ValueError, UnicodeDecodeError, TypeError) as e:
            return self._json({'ok': False, 'error': 'archivo invalido: %s' % e}, 400)
        with _BLOQUEO:
            if leer_pendiente()['pendiente']:
                return self._json({'ok': False, 'pendiente': True, 'error': 'hay cambios locales pendientes de sincronizar; súbelos antes de importar'}, 409)
            try:
                actuales = leer_datos().get('clientes', [])
            except Exception as e:
                return self._json({'ok': False, 'error': 'no se pudo verificar la base actual: %s' % e}, 500)
            confirmar = self.headers.get('X-Confirmar-Reemplazo', '').lower() == 'true'
            if actuales and not confirmar:
                return self._json({'ok': False, 'confirmacion_requerida': True, 'clientes_actuales': len(actuales), 'clientes_importados': len(obj['clientes']), 'error': 'la importacion reemplazara la base actual; se requiere confirmacion explicita'}, 409)
            try:
                # Guardar el JSON y reiniciar la metadata anterior como una sola
                # operación lógica: así no se mezclan adjuntos de otra base.
                previos = {}
                for ruta_archivo in (CACHE_FILE, META_FILE):
                    try:
                        with open(ruta_archivo, 'rb') as f:
                            previos[ruta_archivo] = f.read()
                    except FileNotFoundError:
                        previos[ruta_archivo] = None
                try:
                    guardar_datos(obj)
                    guardar_meta({'clientes': {}})
                except OSError:
                    for ruta_archivo, contenido in previos.items():
                        if contenido is None:
                            try:
                                os.remove(ruta_archivo)
                            except FileNotFoundError:
                                pass
                        else:
                            temporal = ruta_archivo + '.rollback.tmp'
                            with open(temporal, 'wb') as f:
                                f.write(contenido)
                            os.replace(temporal, ruta_archivo)
                    raise
                # Los adjuntos físicos anteriores ya no pertenecen a la nueva
                # base. El ZIP externo se restaurará después de importar JSON.
                shutil.rmtree(FOTOS_DIR, ignore_errors=True)
                shutil.rmtree(PLANOS_DIR, ignore_errors=True)
            except OSError as e:
                return self._json({'ok': False, 'error': 'no se pudo guardar: %s' % e}, 500)
        return self._json({'ok': True, 'clientes': len(obj['clientes']), 'ids_conservados': True})

    def _leer_cuerpo_json(self):
        try:
            largo = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            return (None, 'Content-Length invalido')
        if largo <= 0 or largo > 65536:
            return (None, 'cuerpo invalido')
        try:
            return json.loads(self.rfile.read(largo).decode('utf-8')), None
        except (ValueError, UnicodeDecodeError):
            return (None, 'cuerpo JSON invalido')

    def _actualizar_drive(self):
        if leer_pendiente()['pendiente']:
            return self._json({'ok': False, 'pendiente': True, 'error': 'hay cambios locales sin subir'}, 409)
        datos, err = self._leer_cuerpo_json()
        if err:
            return self._json({'error': err}, 400)
        datos = datos or {}
        file_id = str(datos.get('file_id') or '').strip()
        if file_id:
            url = 'https://drive.google.com/uc?export=download&id=' + file_id
            fid = file_id
        else:
            texto = str(datos.get('url') or '').strip()
            if not texto:
                return self._json({'error': 'falta el enlace de Drive'}, 400)
            url = normalizar_drive_url(texto)
            if not url:
                return self._json({'error': 'enlace no reconocido: pega el enlace de Drive o el ID del archivo'}, 400)
            fid = extraer_drive_id(texto)
        try:
            obj = descargar_json(url)
        except (ValueError, UnicodeDecodeError, urllib.error.URLError, OSError) as e:
            return self._json({'error': 'no se pudo descargar de Drive: %s (revisa que el enlace sea publico y el archivo un JSON)' % e}, 400)
        try:
            obj = validar_datos(obj)
        except ValueError as e:
            return self._json({'error': 'el archivo descargado no es valido: %s' % e}, 400)
        with _BLOQUEO:
            if leer_pendiente()['pendiente']:
                return self._json({'ok': False, 'pendiente': True, 'error': 'hay cambios locales sin subir'}, 409)
            try:
                guardar_datos(obj)
            except OSError as e:
                return self._json({'error': 'no se pudo guardar: %s' % e}, 500)
        if datos.get('recordar') and fid:
            try:
                guardar_drive_id(fid)
            except OSError:
                pass
        self._json({'ok': True, 'clientes': len(obj['clientes'])})

    def _restaurar_respaldo(self):
        try:
            largo = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            return self._json({'error': 'Content-Length invalido'}, 400)
        if largo <= 0 or largo > MAX_RESPALDO:
            return self._json({'error': 'tamano de copia invalido'}, 400)
        try:
            with _BLOQUEO:
                info = restaurar_respaldo(self.rfile.read(largo))
        except ValueError as e:
            return self._json({'error': 'copia invalida: %s' % e}, 400)
        except OSError as e:
            return self._json({'error': 'no se pudo restaurar: %s' % e}, 500)
        self._json({'ok': True, 'fotos': info['fotos'], 'planos': info['planos'], 'clientes': info['clientes']})



def main():
    instalar_planos_incluidos()
    handler = functools.partial(Handler, directory=ROOT)
    with Servidor(('127.0.0.1', PORT), handler) as httpd:
        sys.stdout.write('Fichas LUMOS sirviendo en http://127.0.0.1:%d/\n' % PORT)
        sys.stdout.flush()
        try:
            httpd.serve_forever()
            return
        except KeyboardInterrupt:
            pass

class Servidor(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

if __name__ == '__main__':
    main()
# WARNING: Decompyle incomplete
