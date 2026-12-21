# Fichas LUMOS — estado de recuperación

Fecha: 2026-12-21  
Rama: `recovery/preserve-bytecode`

## Resultado de esta iteración

- Recuperados `main.py`, `estudio.py` y el frontend `index.html` como candidato local.
- Corregidos manualmente bloques dañados por la descompilación: reintento de sincronización, descarga HTTP por bloques, filtrado de metadatos de planos y respuestas de error/limpieza al subir fotos y planos.
- Añadido `POST /clientes/nuevo`: genera ID en servidor, valida campos, conserva fichas existentes, guarda localmente y registra pendiente si Drive falla.
- Añadido el formulario «Nuevo cliente»; tras guardar abre la ficha creada y muestra el estado de sincronización.
- Protegida la operación completa de edición bajo `_BLOQUEO` para evitar sobrescritura por operaciones concurrentes.
- Conservado el bytecode original en el paquete de trabajo; el candidato no se declara equivalente al original al 100%.

## Pruebas

- 63 pruebas de estudio energético: pasan.
- 24 pruebas de alta y edición: pasan.
- 2 pruebas estáticas de frontend: pasan; `node --check` pasa.
- 3 pruebas de limpieza/metadata de fotos y planos: pasan.
- 3 smoke checks independientes de descarga por bloques: pasan.
- Conjunto focal combinado: **92 pruebas pasan**.
- Se ejecutaron también módulos recuperados de regresión. Algunos completan sus aserciones pero no terminan limpiamente por hilos HTTP activos en fixtures descompilados. No se declara la suite completa aprobada.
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
