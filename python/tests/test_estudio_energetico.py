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
import estudio
import main
APP_DIR = Path(__file__).resolve().parent.parent

def test_tarifa_tiene_18_tramos():
    pass

def test_tarifa_primer_y_ultimo_tramo():
    pass

def test_tarifa_tramos_intermedios():
    pass

def test_dinero_cero_es_cero_kwh():
    pass

def test_dinero_33_cup_son_100_kwh():
    pass

def test_dinero_865_cup_son_150_kwh():
    pass

def test_dinero_158_cup_son_200_kwh():
    pass

def test_dinero_281_cup_son_250_kwh():
    pass

def test_dinero_tramo_parcial():
    pass

def test_dinero_57911_cup_son_5000_kwh():
    pass

def test_dinero_mas_alla_de_5000_kwh_a_20_cup():
    pass

def test_dinero_negativo_rechazado():
    with pytest.raises(ValueError):
        estudio.dinero_a_kwh(-10)

def test_dinero_no_numerico_rechazado():
    with pytest.raises(ValueError):
        estudio.dinero_a_kwh('mucho')

def test_equipos_son_47():
    pass

def test_equipos_w_por_defecto():
    w = dict(estudio.EQUIPOS)

ESTUDIO_EJEMPLO = {'monto_cup': 158.0, 'equipos': [{'nombre': 'Refrigerador', 'w': 150, 'horas': 24, 'simultaneo': True}, {'nombre': 'Ventilador', 'w': 60, 'horas': 8, 'simultaneo': True}, {'nombre': 'Lámpara LED', 'w': 10, 'horas': 5, 'simultaneo': False}]}

def test_resumen_kwh_recibo():
    r = estudio.resumen_estudio(ESTUDIO_EJEMPLO)

def test_resumen_energia_por_equipo():
    r = estudio.resumen_estudio(ESTUDIO_EJEMPLO)
    wh = {e['nombre']: e['wh'] for e in r['equipos']}

def test_resumen_totales_y_bateria():
    r = estudio.resumen_estudio(ESTUDIO_EJEMPLO)

def test_resumen_potencia_maxima_solo_simultaneos():
    r = estudio.resumen_estudio(ESTUDIO_EJEMPLO)

def test_resumen_sin_equipos_da_cero():
    r = estudio.resumen_estudio({'monto_cup': 33, 'equipos': []})

def test_resumen_sin_monto():
    r = estudio.resumen_estudio({'equipos': []})

def test_normalizar_estudio_valido():
    e = estudio.normalizar_estudio(ESTUDIO_EJEMPLO)

ESTUDIO_RESPALDO = {'monto_cup': 158.0, 'equipos': [{'nombre': 'Refrigerador', 'w': 150, 'horas': 24, 'simultaneo': True, 'respaldo': True}, {'nombre': 'Ventilador', 'w': 50, 'horas': 8, 'simultaneo': True, 'respaldo': False}, {'nombre': 'Lámpara LED', 'w': 9, 'horas': 5, 'simultaneo': False, 'respaldo': True}]}

def test_normalizar_estudio_respaldo_por_defecto_true():
    e = estudio.normalizar_estudio(ESTUDIO_EJEMPLO)

def test_normalizar_estudio_respaldo_falso_se_guarda():
    e = estudio.normalizar_estudio(ESTUDIO_RESPALDO)

def test_normalizar_estudio_respaldo_acepta_texto():
    e = estudio.normalizar_estudio({'monto_cup': 0, 'equipos': [{'nombre': 'Ventilador', 'w': 50, 'horas': 8, 'simultaneo': True, 'respaldo': 'no'}]})

def test_resumen_equipo_sin_respaldo_no_suma():
    r = estudio.resumen_estudio(ESTUDIO_RESPALDO)

def test_resumen_equipo_con_respaldo_no_simultaneo_suma_energia_no_potencia():
    r = estudio.resumen_estudio(ESTUDIO_RESPALDO)
    wh = {e['nombre']: e['wh'] for e in r['equipos']}

def test_resumen_equipo_simultaneo_sin_respaldo_no_suma_nada():
    r = estudio.resumen_estudio(ESTUDIO_RESPALDO)
    wh = {e['nombre']: e['wh'] for e in r['equipos']}

def test_resumen_sin_respaldo_en_ninguno_da_cero():
    r = estudio.resumen_estudio({'monto_cup': 33, 'equipos': [{'nombre': 'Ventilador', 'w': 50, 'horas': 8, 'simultaneo': True, 'respaldo': False}]})

def test_resumen_potencia_ideal_suma_todos_los_simultaneos():
    r = estudio.resumen_estudio(ESTUDIO_RESPALDO)

def test_resumen_potencia_ideal_simultaneo_sin_respaldo():
    r = estudio.resumen_estudio({'monto_cup': 0, 'equipos': [{'nombre': 'Ventilador', 'w': 50, 'horas': 8, 'simultaneo': True, 'respaldo': False}]})

def test_resumen_potencia_sin_simultaneos_ambas_cero():
    r = estudio.resumen_estudio({'monto_cup': 0, 'equipos': [{'nombre': 'Lámpara LED', 'w': 9, 'horas': 5, 'simultaneo': False, 'respaldo': True}, {'nombre': 'Ventilador', 'w': 50, 'horas': 8, 'simultaneo': False, 'respaldo': False}]})

def test_resumen_potencia_ideal_con_respaldo_en_ambas():
    r = estudio.resumen_estudio(ESTUDIO_EJEMPLO)

def test_resumen_dos_escenarios_energia_y_bateria():
    r = estudio.resumen_estudio(ESTUDIO_RESPALDO)

def test_resumen_caso_ideal_sin_respaldo_en_ninguno():
    r = estudio.resumen_estudio({'monto_cup': 0, 'equipos': [{'nombre': 'Ventilador', 'w': 50, 'horas': 8, 'simultaneo': True, 'respaldo': False}]})

def test_resumen_sin_equipos_ambos_escenarios_cero():
    r = estudio.resumen_estudio({'monto_cup': 33, 'equipos': []})

def test_energia_panel_dia_valores_por_defecto():
    pass

def test_energia_panel_dia_sin_bifacial():
    pass

def test_energia_panel_dia_rendimiento():
    pass

def test_energia_panel_dia_parametros_personalizados():
    pass

def test_cantidad_paneles_redondeo_hacia_arriba():
    pass

def test_cantidad_paneles_efecto_bifacial():
    pass

def test_normalizar_estudio_paneles_por_defecto():
    e = estudio.normalizar_estudio(ESTUDIO_EJEMPLO)

def test_normalizar_estudio_paneles_personalizados():
    e = estudio.normalizar_estudio({'monto_cup': 0, 'equipos': [], 'paneles': {'potencia_w': 500, 'bifacial_pct': 10, 'horas_sol': 4, 'rendimiento_pct': 90}})

def test_normalizar_estudio_paneles_rechaza_fuera_de_rango():
    for malos in {'potencia_w': 0}, {'potencia_w': -100}, {'bifacial_pct': -1}, {'bifacial_pct': 101}, {'horas_sol': 0}, {'horas_sol': 25}, {'rendimiento_pct': 0}, {'rendimiento_pct': 101}, {'rendimiento_pct': -5}:
        with pytest.raises(ValueError):
            estudio.normalizar_estudio({'monto_cup': 0, 'equipos': [], 'paneles': malos})

def test_resumen_paneles_ambos_casos():
    r = estudio.resumen_estudio(ESTUDIO_RESPALDO)

def test_resumen_paneles_difieren_entre_casos():
    r = estudio.resumen_estudio({'monto_cup': 0, 'equipos': [{'nombre': 'Ducha Eléctrica', 'w': 5000, 'horas': 1.2, 'simultaneo': True, 'respaldo': False}, {'nombre': 'Refrigerador', 'w': 150, 'horas': 20, 'simultaneo': True, 'respaldo': True}]})

def test_resumen_paneles_sin_consumo_cero():
    r = estudio.resumen_estudio({'monto_cup': 0, 'equipos': []})

def test_normalizar_estudio_vacio_da_defectos():
    e = estudio.normalizar_estudio({})
    e = estudio.normalizar_estudio(None)

def test_normalizar_estudio_convierte_numeros_como_texto():
    e = estudio.normalizar_estudio({'monto_cup': '86,5', 'equipos': [{'nombre': 'Ventilador', 'w': '60', 'horas': '8', 'simultaneo': 'si'}]})

def test_normalizar_estudio_rechaza_monto_negativo():
    with pytest.raises(ValueError):
        estudio.normalizar_estudio({'monto_cup': -5, 'equipos': []})

def test_normalizar_estudio_rechaza_w_no_positivo():
    with pytest.raises(ValueError):
        estudio.normalizar_estudio({'monto_cup': 0, 'equipos': [{'nombre': 'Ventilador', 'w': 0, 'horas': 8, 'simultaneo': True}]})

def test_normalizar_estudio_rechaza_horas_fuera_de_rango():
    with pytest.raises(ValueError):
        estudio.normalizar_estudio({'monto_cup': 0, 'equipos': [{'nombre': 'Ventilador', 'w': 60, 'horas': 25, 'simultaneo': True}]})
    with pytest.raises(ValueError):
        estudio.normalizar_estudio({'monto_cup': 0, 'equipos': [{'nombre': 'Ventilador', 'w': 60, 'horas': -1, 'simultaneo': True}]})

def test_normalizar_estudio_rechaza_equipos_no_lista():
    with pytest.raises(ValueError):
        estudio.normalizar_estudio({'monto_cup': 0, 'equipos': 'ventilador'})

def test_normalizar_estudio_rechaza_equipo_sin_nombre():
    with pytest.raises(ValueError):
        estudio.normalizar_estudio({'monto_cup': 0, 'equipos': [{'nombre': '  ', 'w': 60, 'horas': 8, 'simultaneo': True}]})

def test_normalizar_estudio_rechaza_no_dict():
    with pytest.raises(ValueError):
        estudio.normalizar_estudio('no es un estudio')

def test_normalizar_estudio_descarta_claves_desconocidas():
    e = estudio.normalizar_estudio({'monto_cup': 33, 'equipos': [], 'inventado': 1})

def test_validar_datos_acepta_estudio_valido():
    obj = {'clientes': [{'id': 'x', 'nombre': 'X', 'estudio_energetico': ESTUDIO_EJEMPLO}]}

def test_validar_datos_rechaza_estudio_invalido():
    obj = {'clientes': [{'id': 'x', 'nombre': 'X', 'estudio_energetico': {'monto_cup': -5, 'equipos': []}}]}
    with pytest.raises(ValueError):
        main.validar_datos(obj)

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
            return r.status, json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode('utf-8'))

def _get(puerto, ruta):
    with urllib.request.urlopen('http://127.0.0.1:%d%s' % (puerto, ruta), timeout=10) as r:
        return r.status, json.loads(r.read().decode('utf-8'))

def test_editar_estudio_ok_y_persiste(entorno):
    puerto, _ = entorno
    codigo, j = _post(puerto, '/clientes/carlos/editar', {'estudio_energetico': ESTUDIO_EJEMPLO})
    _, datos = _get(puerto, '/clientes.json')
    carlos = [c for c in datos['clientes'] if c['id'] == 'carlos'][0]

def test_editar_estudio_invalido_400(entorno):
    puerto, _ = entorno
    codigo, j = _post(puerto, '/clientes/carlos/editar', {'estudio_energetico': {'monto_cup': -5, 'equipos': []}})
    codigo, j = _post(puerto, '/clientes/carlos/editar', {'estudio_energetico': 'no es un estudio'})

def test_editar_estudio_vacio_lo_guarda_vacio(entorno):
    puerto, _ = entorno
    codigo, j = _post(puerto, '/clientes/carlos/editar', {'estudio_energetico': {}})

def test_editar_estudio_sin_romper_otros_campos(entorno):
    puerto, _ = entorno
    codigo, j = _post(puerto, '/clientes/carlos/editar', {'estudio_energetico': ESTUDIO_EJEMPLO, 'nombre': 'Carlos Prueba'})

