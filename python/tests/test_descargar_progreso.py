import sys
import urllib.error
from pathlib import Path
from unittest.mock import MagicMock, patch
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import main
URL = 'https://drive.google.com/uc?export=download&id=abc123'

def _respuesta_por_bloques(cuerpo: bytes, total=None):
    respuesta = MagicMock()
    respuesta.__enter__.return_value = respuesta
    respuesta.__exit__.return_value = False
    pos = {'i': 0}
    def leer(n=-1):
        if n is None or n < 0:
            trozo = cuerpo[pos['i']:]
            pos['i'] = len(cuerpo)
            return trozo
        trozo = cuerpo[pos['i']:pos['i'] + n]
        pos['i'] += len(trozo)
        return trozo

    respuesta.read.side_effect = leer
    respuesta.headers = {'Content-Length': str(total if total is not None else len(cuerpo))}
    return respuesta

def _opener_con_respuesta(respuesta):
    opener = MagicMock()
    opener.open.return_value = respuesta
    return opener

def test_descargar_actualiza_progreso_por_bloques():
    cuerpo = b'0123456789ABCDEF'
    respuesta = _respuesta_por_bloques(cuerpo, total=16)
    with patch('urllib.request.build_opener', return_value=_opener_con_respuesta(respuesta)):
        datos = main._descargar(URL, 1024, etiqueta='Descargando…')

def test_descargar_sin_content_length_total_none():
    cuerpo = b'0123456789'
    respuesta = _respuesta_por_bloques(cuerpo, total=None)
    respuesta.headers = {}
    with patch('urllib.request.build_opener', return_value=_opener_con_respuesta(respuesta)):
        datos = main._descargar(URL, 1024)

def test_descargar_mas_grande_que_el_tope_falla():
    cuerpo = b'0123456789ABCDEF'
    respuesta = _respuesta_por_bloques(cuerpo, total=16)
    with patch('urllib.request.build_opener', return_value=_opener_con_respuesta(respuesta)):
        with __import__('pytest').raises(ValueError, match='demasiado grande'):
            main._descargar(URL, 10)

def test_descargar_error_http_marca_hecho():
    opener = MagicMock()
    opener.open.side_effect = urllib.error.HTTPError(URL, 404, 'Not Found', {}, None)
    with patch('urllib.request.build_opener', return_value=opener):
        with __import__('pytest').raises(ValueError, match='404'):
            main._descargar(URL, 1024)

def test_descargar_archivo_devuelve_bytes():
    cuerpo = b'PK\x03\x04\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
    respuesta = _respuesta_por_bloques(cuerpo, total=len(cuerpo))
    with patch('urllib.request.build_opener', return_value=_opener_con_respuesta(respuesta)):
        datos = main.descargar_archivo(URL, 1024)

def test_descargar_segunda_descarga_simultanea_se_rechaza():
    import pytest
    main._DESCARGA_LOCK.acquire()
    try:
        try:
            with pytest.raises(ValueError, match='ya hay una descarga en curso'):
                main._descargar(URL, 1024)
        finally:
            pass
    finally:
        main._DESCARGA_LOCK.release()
        cuerpo = b'0123456789'
        respuesta = _respuesta_por_bloques(cuerpo, total=len(cuerpo))
        with patch('urllib.request.build_opener', return_value=_opener_con_respuesta(respuesta)):
            pass

