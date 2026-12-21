# Fichas LUMOS — estado de recuperación

Fecha: 2026-12-21  
Rama prevista: `recovery/preserve-bytecode`  
Versión candidata: 21

## Estado del código candidato

- Recuperados `main.py`, `estudio.py` y `index.html` desde el trabajo de descompilación.
- Se mantienen las correcciones manuales de descarga por bloques, reintento de sincronización, alta, edición y manejo de adjuntos.
- `POST /clientes/nuevo` y formulario «Nuevo cliente» implementados.
- `GET /exportar-clientes` y `POST /importar-clientes` implementados para migración mediante JSON externo.
- Importación valida estructura, tamaño (5 MB), IDs válidos/únicos, requiere confirmación si ya hay fichas y se bloquea si hay cambios pendientes de sincronizar.
- La instalación puede arrancar sin `clientes.json` embebido y ofrece base vacía.
- Fotos y planos continúan en un ZIP separado; debe cargarse después del JSON.
- Se retiró del candidato la actualización modular de esquemas (UI, rutas y motor delta), por decisión del propietario.
- Se conserva el bytecode original en `python/original-bytecode/`; `python/recovered/` conserva la salida recuperada sin sustituirla por el candidato corregido.

## Pruebas

- 63 pruebas de estudio energético.
- 10 pruebas de alta, 14 de edición, 2 de frontend, 3 de adjuntos y 2 de concurrencia.
- 3 pruebas nuevas de import/export.
- 166 pruebas pasan ejecutando los módulos por separado. La ejecución monolítica puede exceder el tiempo límite porque algunos fixtures recuperados dejan hilos HTTP activos.
- `main.py` y `estudio.py` pasan `py_compile`; JavaScript pasa `node --check`.
- No se declara validación interactiva en navegador/WebView ni en dispositivo.

## Android

- Se conserva una base Apktool saneada con manifest, recursos, Smali y bibliotecas nativas.
- No se ha generado APK. Este entorno no tiene Apktool, Android SDK/build-tools ni CPython 3.14.
- La base saneada no incluye `private.tar` original ni datos reales.
- La compilación futura debe crear un `private.tar` limpio con bytecode CPython 3.14. No se debe empaquetar ningún `clientes.json`: `leer_datos()` crea una base vacía si no existe archivo embebido.

## Seguridad

No incorporar el antiguo `private.tar` ni datos reales a GitHub, fixtures o artifacts. El artifact antiguo de GitHub Actions y el APK original compartido anteriormente deben tratarse como expuestos hasta que el propietario confirme que restringió/eliminó los enlaces y artifacts correspondientes.

## Pendiente

1. Contrastar secciones dudosas del backend con bytecode Python 3.14.
2. Probar interfaz e import/export en Android WebView.
3. Reconstruir el paquete Python/Kivy saneado compatible con el cargador original.
4. Ejecutar el workflow de reconstrucción, descargar la APK de prueba e instalarla; probar fotos, planos, Drive, cola offline, exportación, importación y restauración.
5. Sincronizar el paquete v21 a `recovery/preserve-bytecode` y hacer push para iniciar el workflow; los commits documentales ya están en la rama recovery, pero el código candidato sigue en el paquete de trabajo local.

`main` permanece intacta.


## Preparación del empaquetado CPython 3.14 (2026-12-21)

- Se analizó el cargador Android recuperado: `AssetExtract` abre `assets/private.tar` mediante `GZIPInputStream` y extrae las entradas bajo el directorio privado de la app; el punto de entrada que busca `PythonActivity` es `main.pyc`.
- Se incluyó `python/sitecustomize.py` como fuente independiente para compilar.
- Se añadió `scripts/build_private_tar.py`: compila `main.py`, `estudio.py` y `sitecustomize.py` con CPython 3.14, incorpora `certifi` en `_applibs` y genera un TAR gzip con `main.pyc` y `estudio.pyc` en la raíz de `files/app`, como exige `PythonActivity.getEntryPoint()`. Rechaza bases y adjuntos de clientes.
- Se añadió `.github/workflows/reconstruir-apk-v21.yml`: corre regresiones focalizadas, genera el TAR limpio, descarga la base Android saneada, compila con Apktool, alinea y firma una APK de prueba con una clave efímera. El artifact se conserva 7 días.
- El workflow está preparado en el paquete, pero aún no se ha ejecutado: los fuentes candidatos no están incorporados a la rama GitHub. El entorno de esta sesión no tiene resolución de red para hacer `git push`; el script `sync-v21-to-repo.sh` ahora incluye todas las pruebas focalizadas, `sitecustomize.py`, workflow y empaquetador para que el commit local active el pipeline.
- Se retiró del paquete el duplicado sintético `python/recovered/clientes.json` y los `__pycache__` generados durante inspecciones. El único fixture sintético conservado es `python/tests/fixtures/clientes.json`.
