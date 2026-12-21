# Auditoría inicial de recuperación

Fecha: 2026-12-21  
Repositorio: `ArduinGlaber/fichas-lumos`  
Artefacto examinado: `fichas-lumos-recuperacion` (run 50824033879)

## Inventario confirmado

- El ZIP contiene 18 fuentes Python y 18 desensamblados.
- Las fuentes son 3 módulos de aplicación (`main.py`, `estudio.py`, `sitecustomize.py`) y 15 módulos de pruebas.
- El artefacto original NO contiene los `.pyc` originales; solo las salidas de pycdc y sus logs.
- El log de `main.py` dice: `WARNING: decompilation incomplete (Python 3.14)`.
- El informe automático dice «Errores: 0», pero eso solo cuenta fallos de proceso/archivos vacíos; no detecta descompilación semánticamente incompleta.

## Hallazgos concretos

1. `main.py` contiene una reconstrucción corrupta en `Handler._reintentar`: `return None({None: None, ...})`. El archivo compila, pero Python emite un `SyntaxWarning` porque intenta llamar a `None`.
2. El bytecode desensamblado de ese método sí conserva la estructura del diccionario de respuesta. La expresión final recuperable es `'drive_error': None if ok else motivo`. Se puede reconstruir el método con alta confianza, pero debe validarse contra el comportamiento de la aplicación.
3. `tests/test_generar_delta.py` importa `generar_delta_esquemas`, pero ese módulo no aparece entre los 18 bytecodes recuperados. Pytest se detiene durante la colección por ese módulo ausente.
4. Los 18 archivos Python pasan la compilación sintáctica, pero eso no acredita fidelidad del código recuperado.

## Validación ejecutada

- `python -m pytest -q` no llega a ejecutar la suite completa: falla la colección por `ModuleNotFoundError: generar_delta_esquemas`.
- Tras aplicar localmente la reconstrucción indicada de `Handler._reintentar`, `tests/test_v19_pendiente.py` dio 8 aprobadas y 2 fallidas. Las dos fallas observadas fueron:
  - `test_reintentar_con_relay_ok_limpia_pendiente`: no se registró petición en el relay falso.
  - `test_actualizar_limpia_pendiente`: la ruta `/clientes.json` devolvió HTTP 500.
- La ejecución de la suite restante excedió el límite de tiempo disponible; no se considera una validación completa.

## Corrección del método `Handler._reintentar`

El bytecode respalda esta forma para la respuesta final:

```python
    def _reintentar(self):
        if not leer_pendiente()['pendiente']:
            return self._json({
                'ok': True,
                'pendiente': False,
                'desde': '',
                'motivo': '',
                'drive_error': None,
            })
        ok, motivo = intentar_reintento_pendiente()
        p = leer_pendiente()
        return self._json({
            'ok': bool(ok),
            'pendiente': p['pendiente'],
            'desde': p['desde'],
            'motivo': p['motivo'],
            'drive_error': None if ok else motivo,
        })
```

## Próxima extracción requerida

El workflow se ha ajustado en la rama `recovery/preserve-bytecode` para incluir los `.pyc` originales dentro de `recovery-output/bytecode/` en el siguiente artefacto. Esto permitirá volver a descompilar con otra herramienta y recuperar módulos que falten sin depender de la primera salida de pycdc.

No se debe etiquetar la app como reconstruida ni distribuir un APK hasta recuperar los módulos faltantes y superar las pruebas relevantes.
