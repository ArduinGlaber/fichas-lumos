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


## Actualización: auditoría del run 7

- Run: [50827924290](https://github.com/ArduinGlaber/fichas-lumos/actions/runs/50827924290), completado con éxito.
- Corrección importante respecto a la auditoría del run 6: el artefacto del run 7 sí conserva los 18 bytecodes originales en `bytecode/reconstruccion/recovery/bytecode/`, además de los 18 desensamblados.
- Inventario de aplicación: `main.pyc` (106557 bytes), `estudio.pyc` (11498 bytes) y `sitecustomize.pyc` (400 bytes), junto con 15 bytecodes de pruebas.
- Los 18 bytecodes tienen cabecera mágica `2b0e0d0a`, correspondiente a Python 3.14. El log de `main.py` confirma: `WARNING: decompilation incomplete (Python 3.14)`.
- El desensamblado de `Handler._reintentar` confirma la respuesta final de cinco claves y la expresión `'drive_error': None if ok else motivo`. La reparación local de ese método coincide con el bytecode.
- Al ejecutar la prueba focalizada sobre una copia local con esa reparación: 8 aprobadas y 2 fallidas. Los fallos observados fueron la ausencia de una petición registrada al relay falso y un HTTP 500 en `/clientes.json`. No se atribuyen todavía a `_reintentar`; deben rastrearse en los flujos originales de persistencia y relay.
- El fuente reparado sigue siendo una copia local: no se ha incorporado al repositorio ni a `main`. El bytecode del artefacto permanece intacto.

## Alcance y próximos pasos

El usuario confirmó que la actualización modular por deltas fue abandonada y que `generar_delta_esquemas` puede quedar fuera del alcance funcional. Por tanto, `test_generar_delta.py` debe identificarse como obsoleto y aislarse de la validación vigente, sin borrar la evidencia ni reconstruir el módulo.

1. Reconstruir las partes dañadas de `main.py` comparando cada bloque con su desensamblado, priorizando persistencia, edición de clientes, reintento de Drive y descarga.
2. Aislar las pruebas de actualización modular obsoletas sin eliminarlas.
3. Validar comportamiento con pruebas independientes cuando la fuente de tests descompilada esté incompleta.
4. No generar ni publicar APK hasta superar las validaciones funcionales.


## Hallazgo adicional: `_descargar_bloques`

La comparación de `main.py` con el objeto de código `_descargar_bloques` en el desensamblado demuestra otra pérdida semántica de pycdc:

- El bytecode abre la respuesta HTTP con un bloque `with`, obtiene `Content-Length` (aceptando ausencia o valor no numérico), y guarda el total en `_PROGRESO`.
- Lee repetidamente bloques de tamaño `_TAMANO_BLOQUE`, acumula el número de bytes, aborta si supera `max_bytes`, agrega cada bloque a `partes` y actualiza `_PROGRESO['recibidos']`.
- Al terminar, ejecuta `b''.join(partes)`, marca `_PROGRESO['hecho'] = True` y devuelve el contenido binario.
- La fuente descompilada no devuelve ese contenido, contiene bloques `pass` donde el bytecode demuestra operaciones reales y marca el progreso como terminado demasiado pronto. Por tanto, no es apta para descargar JSON, APK ni otros archivos.

Este método debe reconstruirse directamente desde el desensamblado y probarse con respuestas HTTP simuladas, incluyendo Content-Length ausente/incorrecto, límite excedido, error HTTP y respuesta vacía. Se añade a la lista de funciones críticas junto con `_reintentar`.


## Hallazgo adicional: pruebas descompiladas también están dañadas

Se reconstruyó localmente `_descargar_bloques` a partir del desensamblado. La prueba `tests/test_descargar_progreso.py` pasa: 6/6.

La ejecución conjunta con `tests/test_descargar_json.py` produjo 5 fallos, pero la inspección de la propia fuente descompilada mostró que esos tests están corruptos: tras capturar una excepción esperada con `except ValueError: pass`, ejecutan incondicionalmente `raise AssertionError(...) `. Por tanto, no constituyen evidencia válida de que `descargar_json` esté fallando; sus bytecodes originales deben ser usados para recuperar las aserciones reales antes de confiar en esa suite.

La reconstrucción local de `_descargar_bloques` respeta el flujo observado en el bytecode: mantiene abierto el response context durante la lectura, convierte Content-Length con fallback a None, actualiza progreso por bloque, impone `max_bytes`, une y devuelve los bytes, convierte HTTPError a ValueError y marca `hecho` en finally. No se ha subido aún como reemplazo de `main.py`.

**Siguiente paso técnico:** reconstruir los tests de descarga desde sus bytecodes y crear pruebas independientes nuevas para el método reparado; después continuar con las funciones de persistencia/edición de clientes. Los fallos de tests generados por pycdc se etiquetarán como inconclusos hasta recuperar su lógica original.


## Validación local posterior: descarga y recuperación de tests

Se trabajó sobre una copia extraída del artefacto del run 7; no se modificó el bytecode ni el código de la rama.

- Se reconstruyó localmente `_descargar_bloques` a partir del flujo del bytecode: el contexto de respuesta permanece abierto durante todas las lecturas; se procesa Content-Length con fallback; se acumulan bloques; se aplica el límite; se actualiza el progreso; se devuelve `b''.join(partes)`; HTTPError se transforma en ValueError; y el indicador `hecho` se establece en `finally`.
- El desensamblado de los cinco tests negativos de `test_descargar_json.py` confirma que el `AssertionError` solo se ejecuta si `descargar_json` no lanza ValueError. pycdc perdió el salto de la cláusula `else` y dejó el AssertionError incondicional. Se restauró esa estructura únicamente en la copia local.
- Resultado combinado: `pytest -q tests/test_descargar_progreso.py tests/test_descargar_json.py` => **14 passed**, en 0.16 s.
- Se mantiene una advertencia independiente en `main.py` por la corrupción de `Handler._reintentar`; por ello, esta validación focalizada no certifica el módulo completo.
- Las pruebas de SSL/contexto descompiladas tienen algunas aserciones que pycdc omitió; los 14 resultados son una validación focalizada útil, pero no equivalen a recuperar íntegramente todos los asserts del bytecode.

Archivos reparados solo en la copia local:
- `source/reconstruccion/recovery/bytecode/main.py`
- `source/reconstruccion/recovery/bytecode/tests/test_descargar_json.py`

Siguiente prioridad: reconstruir las aserciones omitidas de los tests de SSL y pasar a `test_editar_cliente.py` y los flujos de persistencia, manteniendo las mismas reglas de evidencia. No se ha incorporado ningún cambio de código a `main`.


## Corrección de interpretación: pruebas de edición

Al inspeccionar directamente el bytecode del run 7, se comprobó que las funciones de `tests/test_editar_cliente.pyc` ejecutan peticiones y preparan datos, pero no contienen instrucciones de aserción. Por tanto, una ejecución «passed» de ese archivo solo acredita que el flujo no lanzó una excepción; no verifica códigos HTTP, contenido JSON ni persistencia. No se debe tratar como prueba funcional.

El mismo criterio obliga a matizar el resultado anterior de 14 pruebas de descarga: esos tests también deben considerarse pruebas de humo cuando no contienen aserciones en el bytecode. El número de casos ejecutados no equivale a cobertura de comportamiento.

## Hallazgos del run 7: edición y validación de clientes

El desensamblado de `Handler._editar_cliente` permite identificar dos errores concretos de la salida de pycdc:

1. Para `pendientes` y `trabajos`, el bytecode acepta una lista cuyos elementos sean texto o diccionarios; rechaza los demás tipos; convierte cada elemento mediante `_texto_linea` y elimina resultados vacíos. La fuente descompilada contiene un `return` incondicional que rechazaría incluso listas válidas.
2. La lógica de campos editables, estados, prioridad y pares de `instalado`/`documentos` se conserva en el bytecode y puede reconstruirse con alta confianza.

También se detectó un defecto equivalente en `validar_datos`: el bytecode solo rechaza `fotos` cuando no es una lista o cuando contiene elementos que no son cadenas. La fuente de pycdc dejó el `raise ValueError` incondicional dentro del bloque, por lo que rechazaría cualquier cliente que incluya el campo `fotos`, incluso con una lista válida.

Se corrigieron ambos bloques únicamente en la copia de trabajo extraída en `/mnt/data/lumos-run7/source/`. Aún no se han sometido a una batería independiente de integración ni se han enviado a GitHub. El repositorio y la rama principal permanecen sin cambios por esta fase.


## Validación independiente local: edición y fotos

Tras reconstruir los dos bloques anteriores en la copia local:

- `validar_datos`: 3 comprobaciones directas de fotos (lista válida, elemento no textual y valor que no es lista) dieron los resultados esperados.
- `Handler._editar_cliente`: 4 comprobaciones directas (edición con texto y diccionario de fecha, lista con elemento inválido, intento de cambiar ID y campo desconocido) dieron los códigos/resultados esperados.
- `main.py` pasa `py_compile`, pero aún emite el aviso de `_reintentar` que sigue pendiente de reparación en esta copia.

Estos son tests independientes nuevos y focalizados, no la suite descompilada. No prueban todavía persistencia real en disco, el contrato completo de Drive ni la interfaz Android. El cambio permanece local y no se ha publicado como código de aplicación.


## Nueva funcionalidad solicitada: crear clientes

El usuario pidió añadir la creación de nuevos clientes a la app. Se confirmó en el desensamblado de `Handler.do_POST` que no existe actualmente una ruta de alta individual; sí existe la edición por `/clientes/{id}/editar` y una ruta `/actualizar` que reemplaza el conjunto completo, por lo que no es seguro reutilizar esta última para crear una ficha.

Se añadió `reconstruction/NEW_CLIENT_FEATURE.md` con el contrato y los criterios de aceptación de la nueva función.

### Prototipo local del endpoint

En la copia local de `main.py` se implementó un prototipo de `POST /clientes/nuevo`:
- exige nombre no vacío y rechaza un ID enviado por el cliente;
- genera un UUID en el servidor;
- inicializa la ficha con valores compatibles con el esquema existente;
- valida estado, prioridad, trabajos, pendientes, pares de documentos/instalación y estudio energético;
- añade la ficha al conjunto existente sin reemplazar otras;
- guarda localmente bajo el bloqueo y luego intenta sincronizar con Drive;
- si Drive falla, conserva la ficha y marca la sincronización pendiente.

Pruebas independientes locales del prototipo: 4 escenarios aprobados (alta con preservación de cliente previo y cola offline; nombre vacío; ID suministrado por cliente; estado inválido). Esto todavía no valida concurrencia real, reinicio, persistencia de fotos/planos ni integración visual. La advertencia conocida de `_reintentar` sigue en el archivo base reconstruido.

**No se ha subido el prototipo como código de aplicación.** El repositorio solo contiene workflow y documentación; el artefacto del run 7 no incluye los archivos HTML/JS/CSS de la interfaz. Para completar la función de extremo a extremo hace falta recuperar el paquete de aplicación completo o los archivos reales del frontend. La implementación del endpoint queda como prototipo local, no como versión distribuible.
