import math
TARIFA = [(100, 0.33), (150, 1.07), (200, 1.43), (250, 2.46), (300, 3.0), (350, 4.0), (400, 5.0), (450, 6.0), (500, 7.0), (600, 9.2), (700, 9.45), (1000, 9.85), (1800, 10.8), (2600, 11.8), (3400, 12.9), (4200, 13.95), (5000, 15.0), (float('inf'), 20.0)]
EQUIPOS = [('Refrigerador', 150), ('Nevera', 190), ('Freezer / congelador', 150), ('Ventilador', 50), ('Ventilador de pie', 90), ('Ventilador de techo', 60), ('Split 1 T', 1160), ('Split 1.5 T', 1680), ('Split 2 T', 2280), ('Aire acondicionado 1 T', 1200), ('Aire acondicionado 1.5 T', 1800), ('Aire acondicionado 2 T', 2450), ('TV LED', 60), ('Televisor', 75), ('Laptop', 80), ('PC', 400), ('Cargador de teléfono', 10), ('Modem', 6), ('Cajita TV Digital', 8), ('Lavadora', 300), ('Olla Arrocera', 700), ('Olla Eléctrica', 1000), ('Olla de presión eléctrica', 800), ('Licuadora', 400), ('Trituradora', 200), ('Cafetera', 550), ('Microwave (microondas)', 600), ('Tostadora', 800), ('Sandwichera', 925), ('Freidora de aire', 1400), ('Cocina de inducción', 1000), ('Hornilla Eléctrica', 700), ('Plancha Eléctrica', 1000), ('Secador de pelo', 1600), ('Bomba de agua', 400), ('Calentador de Agua', 1000), ('Calentador de Agua Ocean', 1350), ('Ducha Eléctrica', 5000), ('Lámpara LED', 9), ('Lámpara De 20', 20), ('Lámpara De 40', 40), ('Bombillo Ahorrador', 18), ('Equipo De Música', 120), ('Radio', 15), ('PlayStation', 130), ('Xbox One', 130), ('Máquina de Cocer', 90)]
DIAS_MES = 30
DESCARGA_MAXIMA = 0.8
VOLTAJES_BATERIA = (24, 48)
PANEL_POTENCIA_W = 585.0
PANEL_BIFACIAL_PCT = 5.0
PANEL_HORAS_SOL = 5.5
PANEL_RENDIMIENTO_PCT = 80.0
PANELES_POR_DEFECTO = {'potencia_w': PANEL_POTENCIA_W, 'bifacial_pct': PANEL_BIFACIAL_PCT, 'horas_sol': PANEL_HORAS_SOL, 'rendimiento_pct': PANEL_RENDIMIENTO_PCT}

def _numero(v, campo):
    if isinstance(v, bool):
        raise ValueError('%s debe ser un número' % campo)
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        try:
            return float(v.strip().replace(',', '.'))
        except ValueError:
            raise ValueError('%s debe ser un número' % campo)
    raise ValueError('%s debe ser un número' % campo)

def _booleano(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return v != 0
    if isinstance(v, str):
        return v.strip().lower() in ('si', 'sí', 'true', '1', 'verdadero')
    return bool(v)

def dinero_a_kwh(monto):
    if monto is None:
        return 0.0
    monto = _numero(monto, 'monto')
    if monto < 0:
        raise ValueError('el monto no puede ser negativo')
    if monto == 0:
        return 0.0
    kwh = 0.0
    anterior = 0.0
    restante = monto
    for hasta, precio in TARIFA:
        ancho = hasta - anterior
        costo_tramo = ancho * precio
        if restante >= costo_tramo:
            kwh += ancho
            restante -= costo_tramo
        else:
            kwh += restante / precio
            restante = 0.0
            return kwh
        anterior = hasta
    return kwh

def energia_equipo(w, horas):
    return float(w) * float(horas)

def energia_panel_dia(potencia_w, bifacial_pct, horas_sol, rendimiento_pct=PANEL_RENDIMIENTO_PCT):
    return float(potencia_w) * (1.0 + float(bifacial_pct) / 100.0) * float(horas_sol) * float(rendimiento_pct) / 100.0

def cantidad_paneles(energia_total_wh_dia, potencia_w, bifacial_pct, horas_sol, rendimiento_pct=PANEL_RENDIMIENTO_PCT):
    total = float(energia_total_wh_dia)
    if total <= 0:
        return 0
    por_panel = energia_panel_dia(potencia_w, bifacial_pct, horas_sol, rendimiento_pct)
    if por_panel <= 0:
        raise ValueError('un panel debe producir energía')
    return math.ceil(total / por_panel)

def normalizar_estudio(datos):
    if datos is None:
        return {'monto_cup': 0.0, 'equipos': [], 'paneles': dict(PANELES_POR_DEFECTO)}
    if not isinstance(datos, dict):
        raise ValueError('el estudio debe ser un objeto')
    monto = _numero(datos.get('monto_cup', 0.0), 'monto')
    if monto < 0:
        raise ValueError('el monto no puede ser negativo')
    equipos_raw = datos.get('equipos', [])
    if not isinstance(equipos_raw, list):
        raise ValueError('los equipos deben ser una lista')
    equipos = []
    for e in equipos_raw:
        if not isinstance(e, dict):
            raise ValueError('cada equipo debe ser un objeto')
        nombre = str(e.get('nombre') or '').strip()
        if not nombre:
            raise ValueError('cada equipo necesita un nombre')
        w = _numero(e.get('w', 0), 'W del equipo')
        if w <= 0:
            raise ValueError('el W del equipo debe ser mayor que 0')
        horas = _numero(e.get('horas', 0), 'horas del equipo')
        if horas < 0 or horas > 24:
            raise ValueError('las horas del equipo deben estar entre 0 y 24')
        equipos.append({'nombre': nombre, 'w': w, 'horas': horas, 'simultaneo': _booleano(e.get('simultaneo', False)), 'respaldo': _booleano(e.get('respaldo', True))})
        continue
    paneles_raw = datos.get('paneles', {})
    if paneles_raw is None:
        paneles_raw = {}
    if not isinstance(paneles_raw, dict):
        raise ValueError('los paneles deben ser un objeto')
    potencia = _numero(paneles_raw.get('potencia_w', PANEL_POTENCIA_W), 'potencia del panel')
    if potencia <= 0:
        raise ValueError('la potencia del panel debe ser mayor que 0')
    bifacial = _numero(paneles_raw.get('bifacial_pct', PANEL_BIFACIAL_PCT), 'coeficiente bifacial')
    if bifacial < 0 or bifacial > 100:
        raise ValueError('el coeficiente bifacial debe estar entre 0 y 100')
    horas_sol = _numero(paneles_raw.get('horas_sol', PANEL_HORAS_SOL), 'horas de sol')
    if horas_sol <= 0 or horas_sol > 24:
        raise ValueError('las horas de sol deben estar entre 0 y 24')
    rendimiento = _numero(paneles_raw.get('rendimiento_pct', PANEL_RENDIMIENTO_PCT), 'factor de rendimiento')
    if rendimiento <= 0 or rendimiento > 100:
        raise ValueError('el factor de rendimiento debe estar entre 0 y 100')
    return {'monto_cup': monto, 'equipos': equipos, 'paneles': {'potencia_w': potencia, 'bifacial_pct': bifacial, 'horas_sol': horas_sol, 'rendimiento_pct': rendimiento}}

def validar_estudio(datos):
    return normalizar_estudio(datos)

def resumen_estudio(estudio_raw):
    est = normalizar_estudio(estudio_raw)
    equipos = []
    total_wh_ideal = 0.0
    total_wh = 0.0
    potencia_ideal = 0.0
    potencia_respaldo = 0.0
    for e in est['equipos']:
        wh = energia_equipo(e['w'], e['horas'])
        total_wh_ideal += wh
        if e['simultaneo']:
            potencia_ideal += e['w']
            if e['respaldo']:
                potencia_respaldo += e['w']
        if e['respaldo']:
            total_wh += wh
        equipos.append(dict(e, wh=wh))
    bateria_wh_ideal = total_wh_ideal / DESCARGA_MAXIMA if total_wh_ideal else 0.0
    bateria_wh = total_wh / DESCARGA_MAXIMA if total_wh else 0.0
    paneles = est['paneles']
    energia_panel = energia_panel_dia(paneles['potencia_w'], paneles['bifacial_pct'], paneles['horas_sol'], paneles['rendimiento_pct'])
    return {'kwh_recibo': dinero_a_kwh(est['monto_cup']), 'equipos': equipos, 'paneles': dict(paneles), 'energia_panel_wh_dia': energia_panel, 'paneles_ideal': cantidad_paneles(total_wh_ideal, paneles['potencia_w'], paneles['bifacial_pct'], paneles['horas_sol'], paneles['rendimiento_pct']), 'paneles_respaldo': cantidad_paneles(total_wh, paneles['potencia_w'], paneles['bifacial_pct'], paneles['horas_sol'], paneles['rendimiento_pct']), 'energia_ideal_wh_dia': total_wh_ideal, 'energia_ideal_kwh_mes': total_wh_ideal * DIAS_MES / 1000.0, 'bateria_ideal_wh': bateria_wh_ideal, 'bateria_ideal_ah_24v': bateria_wh_ideal / 24.0 if bateria_wh_ideal else 0.0, 'bateria_ideal_ah_48v': bateria_wh_ideal / 48.0 if bateria_wh_ideal else 0.0, 'energia_total_wh_dia': total_wh, 'energia_total_kwh_mes': total_wh * DIAS_MES / 1000.0, 'bateria_wh': bateria_wh, 'bateria_ah_24v': bateria_wh / 24.0 if bateria_wh else 0.0, 'bateria_ah_48v': bateria_wh / 48.0 if bateria_wh else 0.0, 'potencia_max_w': potencia_respaldo, 'potencia_max_ideal_w': potencia_ideal, 'potencia_max_respaldo_w': potencia_respaldo}

