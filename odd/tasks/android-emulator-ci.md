# Tarea ODD: laboratorio Android automatizado para Fichas LUMOS

## Objetivo
Añadir una puerta de emulación Android a GitHub Actions antes de publicar APK de prueba, tomando como referencia física el Xiaomi Redmi 10 (21061119DG): Android 11/API 30, 4 GB RAM, almacenamiento de 64 GB con aprox. 11,1 GB libres y runtime ARM64.

## Alcance
- Explorar primero arquitectura y flujo de construcción con Graphify.
- Determinar ABI nativos y limitaciones de runners/emuladores.
- Instalar y arrancar la APK exacta del build en Android Emulator.
- Capturar logs, pantalla y metadatos del dispositivo virtual.
- Bloquear la publicación de APK de prueba si falla la emulación.
- Mantener validación física final en Redmi 10.

## Fuera de alcance
- No modificar ni integrar `main`.
- No usar claves de producción.
- No introducir datos reales de clientes, fotos o planos en CI.
- No afirmar equivalencia total con MIUI ni una tasa de fiabilidad del 98% sin métricas.

## Explore — Graphify
- Graphify oficial `graphifyy==0.9.132`, ejecutado sin API keys mediante extracción AST `--code-only`.
- Grafo generado: 533 nodos, 1.143 relaciones, 18 comunidades.
- No se detectaron ciclos de importación.
- Hubs principales: `resumen_estudio()`, `main()`, `normalizar_estudio()`, `Handler`, `_post()`, `leer_datos()`, `guardar_drive_config()`, `guardar_datos()`.
- El grafo muestra el flujo de alta, edición, importación, adjuntos y persistencia pasando por `Handler`, `leer_datos()`, `guardar_datos()` y `guardar_meta()`.
- Se guardan `graphify-out/graph.json` y `graphify-out/GRAPH_REPORT.md` en la rama recovery.
- El informe advierte que las comunidades no tienen etiquetas semánticas porque se ejecutó `--no-label`; se priorizó una exploración reproducible y sin llamadas a modelos.

## Decisión de emulación
La APK incluye `libpython3.14.so` ARM64. Los runners ARM64 públicos de GitHub no ofrecen actualmente una ruta suficientemente fiable para ejecutar Android Emulator ARM64. Se prepara un emulador x86_64 API 35 con traducción ARM, como prueba experimental de instalación y arranque. Esta prueba no equivale a Android 11/API 30 ni a MIUI. La validación de sistema operativo final se conserva en el Redmi físico.

## Implementación
- [x] Rama de trabajo separada de `main`; se trabaja en `recovery/preserve-bytecode`.
- [x] Registrar alcance y criterios antes de implementar.
- [x] Generar y consultar Graphify.
- [x] Añadir script de smoke test: instalación limpia, ABI ARM64, primer arranque, proceso estable, logcat, captura de pantalla y reinicio.
- [x] Añadir emulador API 35/x86_64 con 4 GB RAM virtuales, 4 cores, pantalla y logs de evidencia.
- [x] Colocar emulación antes de publicar APK de prueba: si falla, el artefacto APK no se publica.
- [ ] Ejecutar Actions y confirmar que la traducción ARM funciona con esta APK.
- [ ] Revisar evidencias y ajustar el perfil.
- [ ] Actualizar Graphify después del cambio estructural.
- [ ] Validar APK en el Redmi 10 Android 11 / MIUI 12.5.9.
- [ ] Medir tasa de detección de defectos y falsos positivos antes de definir una cobertura porcentual.

## Criterios de aceptación
- La APK exacta del commit se instala y arranca en un emulador compatible.
- Se comprueba proceso vivo después de una ventana de observación y tras reinicio.
- No aparecen fallos fatales ni ANR en logcat.
- Se conservan logs, captura, ABI y metadatos del emulador.
- Los tests usan únicamente datos sintéticos.
- Un fallo de emulación impide publicar el artefacto APK de prueba.
- El informe distingue emulación API 35 de validación física Android 11.
