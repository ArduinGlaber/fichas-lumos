# Tarea ODD: laboratorio Android automatizado para Fichas LUMOS

## Objetivo
Añadir una puerta de emulación Android a GitHub Actions antes de publicar APK de prueba, tomando como referencia física el Xiaomi Redmi 10 (21061119DG): Android 11/API 30, 4 GB RAM, pantalla FHD+ y ABI ARM64.

## Alcance
- Explorar primero la arquitectura y el flujo de construcción con Graphify.
- Determinar los ABI nativos reales de la APK y las limitaciones de los runners/emuladores disponibles.
- Añadir una etapa automatizada de instalación, arranque, comprobación de proceso, logs y evidencias.
- Ejecutar pruebas funcionales automatizables sin datos reales.
- Bloquear la publicación de APK de prueba si falla una comprobación obligatoria.
- Mantener la validación física final en el Redmi 10.

## Fuera de alcance
- No modificar `main` ni integrarla.
- No cambiar la firma de producción ni usar claves privadas reales.
- No introducir datos reales de clientes, fotos o planos en CI.
- No afirmar equivalencia total con MIUI ni una tasa de fiabilidad del 98% sin métricas.

## Incertidumbres a resolver en Explore
1. ¿Qué ABI contiene realmente la base APK y qué ABI necesita el runtime CPython 3.14?
2. ¿Puede el runner público x86_64 ejecutar la APK ARM64 mediante traducción ABI en la imagen Android disponible?
3. ¿Qué versión de Android del emulador permite esa ejecución y qué diferencias quedan frente a Android 11/API 30?
4. ¿Qué pruebas de UI Kivy/WebView pueden automatizarse de forma estable y cuáles requieren el Redmi físico?

## Criterios de aceptación
- El grafo Graphify está generado/actualizado y consultado antes de cambios de implementación.
- La APK exacta del commit se instala y arranca en un emulador compatible.
- Se comprueba que el proceso sigue vivo tras el arranque y no hay crash fatal en logcat.
- Se conservan como artefactos logs, captura de pantalla, ABI detectados y metadatos del emulador.
- Las pruebas no usan datos privados.
- Un fallo de emulación impide publicar el artefacto de prueba.
- El informe distingue claramente pruebas de emulación y validación física pendiente.

## Estado
- [x] Crear rama de trabajo independiente.
- [x] Registrar alcance y criterios antes de implementar.
- [ ] Generar y consultar Graphify.
- [ ] Resolver compatibilidad ABI/emulador.
- [ ] Implementar laboratorio y pruebas.
- [ ] Ejecutar Actions y revisar evidencias.
- [ ] Actualizar Graphify tras cambios estructurales.
- [ ] Cerrar con estado, hashes y limitaciones.
