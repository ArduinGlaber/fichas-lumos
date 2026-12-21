# Fichas LUMOS — estado de recuperación

Fecha: 2026-12-21  
Rama: `recovery/preserve-bytecode`

## Resultado de esta iteración

- Recuperados `main.py`, `estudio.py` y el frontend `index.html` como candidato local.
- Corregidos manualmente bloques dañados por la descompilación: reintento de sincronización, descarga HTTP por bloques, filtrado de metadata de planos y respuestas de error/limpieza al subir fotos y planos.
- Añadido `POST /clientes/nuevo`: genera ID en servidor, valida campos, conserva fichas existentes, guarda localmente y registra pendiente si Drive falla.
- Añadido el formulario «Nuevo cliente»; tras guardar abre la ficha creada y muestra el estado de sincronización.
- Protegidas bajo `_BLOQUEO` la edición, el alta, la subida/eliminación de fotos y planos, la sustitución de datos, la restauración de respaldos y la aplicación de deltas para evitar pérdidas por escrituras concurrentes.
- Conservado el bytecode original en el paquete de trabajo; el candidato no se declara equivalente al original al 100%.

## Pruebas

- 63 pruebas de estudio energético: pasan.
- 10 pruebas independientes de alta y 14 de edición: pasan.
- 2 pruebas estáticas de frontend: pasan; `node --check` pasa.
- 3 pruebas de limpieza/metadata de fotos y planos: pasan.
- 23 pruebas de deltas de esquemas y 2 pruebas de concurrencia Drive/edición: pasan.
- 3 smoke checks independientes de descarga por bloques: pasan.
- Conjunto focal combinado: **117 pruebas pasan**.
- Se ejecutaron además módulos recuperados de actualización, cobertura, configuración Drive, guardia y cola pendiente. Algunos imprimen resultados aprobados pero no terminan limpiamente por hilos HTTP activos en fixtures descompilados. No se declara la suite completa aprobada.
- No se usa como evidencia `test_descargar_json.py` (aserciones recuperadas defectuosas) ni `test_generar_delta.py` (depende de un módulo ausente).

## Android

- Existe una base Apktool saneada con manifest, recursos, Smali y bibliotecas nativas; no contiene `private.tar`, `clientes.json` ni planos.
- No se generó APK: faltan Apktool, Android SDK/build-tools (`aapt`, `zipalign`, `apksigner`) y CPython 3.14 en el entorno.
- No se modificó el manifiesto ni se probó instalación en dispositivo.

## Seguridad

No incorporar el antiguo `private.tar` ni datos reales a GitHub, fixtures o artefactos. El artefacto antiguo de GitHub Actions y el APK original compartido anteriormente deben tratarse como expuestos hasta que el propietario confirme que restringió/eliminó los enlaces y artefactos correspondientes.

## Pendiente

1. Contrastar secciones dudosas del backend con bytecode Python 3.14.
2. Probar la interfaz en Android WebView.
3. Recuperar el empaquetado Python/Kivy y generar un `private.tar` saneado.
4. Recompilar/firmar APK y probar instalación, fotos, planos, Drive, cola offline, actualización y restauración.


## Preparación de compilación (2026-12-21)

- Se añadió `.github/workflows/verificar-entorno-android.yml` para ejecutar manualmente una comprobación real de Apktool, zipalign y apksigner.
- El workflow descarga el APK original únicamente dentro del runner efímero, verifica el runtime Python 3.14 y recompila/alinea/firma una copia de prueba.
- Por seguridad, no publica APK ni artifacts: el APK original contiene `private.tar` con información privada. Los archivos temporales y la clave efímera se eliminan al finalizar.
- Esta comprobación valida la cadena Android de recompilación; **no** genera todavía la APK reconstruida con el código recuperado. Falta integrar el conjunto de fuentes candidatas y reconstruir el paquete privado saneado compatible con el cargador original.
- La firma de prueba es desechable. La futura APK de prueba tendrá una clave nueva de distribución, que se guardará en GitHub Actions Secrets y no en el repositorio.

## Pipeline Android sin auditorías repetidas (2026-12-21)

- El workflow anterior se sustituyó: ya no descarga el APK original, no vuelve a descompilarlo ni repite la detección de Python 3.14.
- Ahora consume los artifacts ya generados: base Android saneada del run `50842241589` y fuentes de recuperación del run `50827924290`.
- Comprueba que la base no contiene `private.tar` ni `clientes.json`.
- El pipeline se detiene deliberadamente si falta `python/private.tar` reconstruido. No reutiliza el TAR original ni fabrica uno incompleto.
- **Estado real:** todavía no compila ni publica APK. El repositorio no contiene aún el paquete privado reconstruido; también falta consolidar las fuentes candidatas corregidas y el frontend dentro de una entrada reproducible del build.
- La base Android saneada es un artifact temporal con vencimiento; debe incorporarse a un almacenamiento de build duradero antes de depender de ella a largo plazo.
- Se mantiene la rama `recovery/preserve-bytecode`; `main` no se modifica.

- Primera ejecución del nuevo flujo: [run 50855995887](https://github.com/ArduinGlaber/fichas-lumos/actions/runs/50855995887). Descargó correctamente ambos artifacts y verificó la base Android saneada; se detuvo en la barrera prevista al no existir `python/private.tar` reconstruido. No descargó ni descompiló el APK original.

## Migración de datos de clientes (decisión del propietario)

- La nueva versión se distribuirá sin datos reales. La base de clientes se cargará desde un archivo externo exportado por una versión anterior.
- El candidato recuperado ya contiene selector de JSON y envío a `POST /actualizar` para cargar la base completa.
- También existe respaldo ZIP separado con `meta.json` y adjuntos `fotos/<id>/` y `planos/<id>/`; su restauración no sustituye por sí sola la base JSON completa.
- La nueva instalación debe arrancar sin datos y ofrecer importar el JSON. Se requiere además exportación explícita de la base actual.
- La importación no debe sobrescribir silenciosamente una base existente ni ejecutarse si hay cambios locales pendientes; debe validar IDs/estructura y pedir confirmación.
- Se documentó el flujo y las pruebas de aceptación en `reconstruction/NEW_CLIENT_FEATURE.md`.
- Los datos reales permanecerán fuera del repositorio, del APK y de los artifacts públicos. El usuario los cargará desde archivos externos en el dispositivo.


## Iteración 2026-12-21 — import/export y simplificación

- Candidato local actualizado a versión 21.
- Se añadieron `GET /exportar-clientes` y `POST /importar-clientes` con JSON externo de hasta 5 MB, IDs válidos y únicos, confirmación explícita de reemplazo y bloqueo si hay sincronización pendiente.
- El frontend ahora distingue «Importar clientes (JSON)» de «Exportar clientes (JSON)». El ZIP de fotos y planos continúa separado y se restaura después del JSON.
- `leer_datos()` tolera una instalación sin `clientes.json` embebido y devuelve una base vacía.
- Se retiró del candidato la actualización modular de esquemas (UI, rutas y motor delta), según la decisión del propietario de prescindir de esa función.
- JavaScript pasa `node --check`; `main.py` y `estudio.py` pasan `py_compile`.
- Pruebas por archivo: 166 aprobadas en los módulos vigentes, incluidas 3 nuevas de import/export y 63 de estudio energético. Las suites de prueba se ejecutan por módulo porque algunos fixtures recuperados dejan hilos HTTP activos y una ejecución monolítica excede el tiempo límite.
- No se ha reconstruido APK ni se ha probado en dispositivo. En este entorno no están disponibles Apktool, Android SDK/build-tools ni CPython 3.14.
- Los cambios fuente completos permanecen en el paquete de trabajo local; este commit actualiza documentación solamente. No se modifica `main`.


- Prueba adicional de migración: confirma que importar JSON elimina metadata/adjuntos locales antiguos y que restaurar después el ZIP vuelve a asociar archivos mediante el ID original. Las 3 pruebas de import/export pasan.
- Paquete local actualizado: `lumos-recovery-working-set-v21.zip`, SHA-256 `8822bd403623e5a6458d30ea01da7dc1f4d199c122dae592fb7d354a4063b272`. El paquete no contiene el `private.tar` original ni datos reales.

- El paquete v21 ya no incluye `python/clientes.json` en el directorio de ejecución: la app inicia vacía. El fixture sintético quedó en `python/tests/fixtures/` y `conftest.py` lo instala solo durante pytest y lo retira al terminar.

- Paquete de trabajo ampliado con el workflow `.github/workflows/reconstruir-apk-v21.yml`, el empaquetador CPython 3.14 `scripts/build_private_tar.py` y `python/sitecustomize.py`. El TAR coloca `main.pyc` directamente en la raíz de `files/app`, que es donde el cargador busca el punto de entrada.
- Regresiones focalizadas ejecutadas individualmente: **166 aprobadas**. Se excluyó deliberadamente `test_descargar_json.py`, que conserva aserciones defectuosas del proceso de descompilación.
- Paquete actualizado: `lumos-recovery-working-set-v21.zip`, SHA-256 `4df1063c51adf2ed894bb16e4e7a52afacee123f4f1e350048af8dcfa268a2fe`. Solo conserva el fixture sintético de `python/tests/fixtures/clientes.json`; no incluye bases reales, adjuntos ni `private.tar` original.
- La integración de fuentes en GitHub sigue siendo el bloqueo externo: no hay conectividad de red desde este entorno para hacer push. El script incluido sincroniza todos los tests, fuentes y workflow en la rama recovery, y deja explícito el comando de push.

- Paquete local v21 consolidado: `lumos-recovery-working-set-v21.zip`, SHA-256 `fb94663f6dcc4581507c95db4edf2dc648344e140450b1f0f966852c036b2fdb`. Incluye fuentes, pruebas focalizadas, workflow de reconstrucción y script de empaquetado. No incluye `private.tar`, datos reales, fotos ni planos.
