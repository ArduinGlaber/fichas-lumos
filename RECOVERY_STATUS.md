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
