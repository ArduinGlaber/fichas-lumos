import json
import ssl
import sys
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import MagicMock, patch
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import main
URL = 'https://drive.google.com/uc?export=download&id=abc123'

def _opener_con_respuesta(cuerpo: bytes):
    respuesta = MagicMock()
    respuesta.__enter__.return_value = respuesta
    respuesta.__exit__.return_value = False
    respuesta.read.side_effect = [cuerpo, b'']
    respuesta.headers = {'Content-Length': str(len(cuerpo))}
    opener = MagicMock()
    opener.open.return_value = respuesta
    return opener

def _opener_que_falla(exc):
    opener = MagicMock()
    opener.open.side_effect = exc
    return opener

def test_descargar_json_usa_contexto_ssl_con_ca():
    opener = _opener_con_respuesta(b'{"clientes": []}')
    with patch.object(urllib.request, 'build_opener', return_value=opener):
        with patch.object(urllib.request, 'HTTPSHandler') as mock_handler_cls:
            mock_handler_cls.return_value = MagicMock()
            resultado = main.descargar_json(URL)
            _, kwargs = mock_handler_cls.call_args
            ctx = kwargs.get('context')

def test_contexto_ssl_carga_bundle():
    ctx = main._contexto_ssl()

def test_contexto_ssl_sin_certifi_usa_contexto_por_defecto():
    with patch.dict(sys.modules, {'certifi': None}):
        ctx = main._contexto_ssl()

def test_descargar_json_rechaza_zip():
    opener = _opener_con_respuesta(b'PK\x03\x04xxxxxxxxxx')
    with patch.object(urllib.request, 'build_opener', return_value=opener):
        try:
            main.descargar_json(URL)
        except ValueError as e:
            pass
        raise AssertionError('no rechazó el ZIP')

def test_descargar_json_error_http():
    err = urllib.error.HTTPError(URL, 404, 'Not Found', {}, None)
    opener = _opener_que_falla(err)
    with patch.object(urllib.request, 'build_opener', return_value=opener):
        try:
            main.descargar_json(URL)
        except ValueError as e:
            pass
        raise AssertionError('no reportó el 404')

def test_descargar_json_pagina_web():
    opener = _opener_con_respuesta(b'<html><body>Drive</body></html>')
    with patch.object(urllib.request, 'build_opener', return_value=opener):
        try:
            main.descargar_json(URL)
        except ValueError as e:
            pass
        raise AssertionError('no rechazó la página web')

def test_descargar_json_json_invalido():
    opener = _opener_con_respuesta(b'esto no es json')
    with patch.object(urllib.request, 'build_opener', return_value=opener):
        try:
            main.descargar_json(URL)
        except ValueError as e:
            pass
        raise AssertionError('no rechazó el contenido no JSON')

def test_descargar_json_demasiado_grande():
    opener = _opener_con_respuesta(b'x' * (main.MAX_JSON + 1))
    with patch.object(urllib.request, 'build_opener', return_value=opener):
        try:
            main.descargar_json(URL)
        except ValueError as e:
            pass
        raise AssertionError('no rechazó el archivo grande')

