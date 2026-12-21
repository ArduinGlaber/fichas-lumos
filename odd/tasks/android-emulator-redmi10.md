# Laboratorio Android automatizado — Redmi 10

## Objetivo
Incorporar una puerta de emulación Android en GitHub Actions después de construir la APK y antes de publicarla como artifact de prueba. La referencia física es Xiaomi Redmi 10 (21061119DG): Android 11/API 30, 4 GB RAM, pantalla 1080×2400, ABI ARM64.

## Alcance
- Mantener intacta `main`; trabajar en `feature/android-emulator-redmi10`.
- Inspeccionar el workflow de reconstrucción y la composición ABI de la APK.
- Ejecutar un smoke test de instalación y arranque en Android Emulator.
- Configurar perfil AVD con recursos modestos y geometría de pantalla aproximada.
- Guardar logcat, información del dispositivo, estado del paquete y captura de pantalla como evidencia incluso cuando falle.
- Publicar la APK de prueba únicamente si el smoke test pasa.
- Documentar claramente qué cubre el emulador y qué requiere validación física MIUI/Redmi.

## Decisión técnica y limitaciones
La APK reconstruida contiene bibliotecas nativas `arm64-v8a` (confirmado por el workflow de reconstrucción). Los runners Linux estándar de Actions son x86_64. La emulación ARM acelerada no está disponible en runners hospedados ARM64 porque no exponen KVM. Se usará Android Emulator API 35 / x86_64, que dispone de traducción ABI ARM para ejecutar aplicaciones ARM-only; esto prueba arranque en Android moderno, pero NO equivale a Android 11/API 30. La compatibilidad Android 11 se comprobará por separado mediante manifest/minSdk y deberá confirmarse físicamente en el Redmi 10.

## Explore — evidencia
- Rama base: `recovery/preserve-bytecode`, commit `5bb2c1b8e153174829512af5f931889b65ddae67`.
- Workflow principal: `.github/workflows/sincronizar-v21.yml`; construye y firma APK de prueba con clave efímera.
- Paquete Android: `org.arudinglaber.fichaslumos`; bibliotecas nativas ARM64.
- No existe carpeta `odd/` ni `graphify-out/` en la rama inspeccionada y Graphify no está disponible como skill/herramienta ejecutable en esta sesión. No se afirmará que se generó un grafo. Se hizo inspección directa de workflows y estructura como fallback; incorporar Graphify real cuando esté disponible.
- `main` es la rama por defecto y no se modificará.

## Tareas
- [ ] Añadir script reproducible de smoke test Android con evidencias.
- [ ] Integrar emulador como puerta obligatoria antes de publicar APK.
- [ ] Validar YAML y sintaxis del script.
- [ ] Ejecutar workflow y revisar resultado real del emulador.
- [ ] Ajustar o revertir si el runner/ABI translation no funciona.
- [ ] Actualizar documentación de estado con resultados medidos.

## Criterios de aceptación
1. APK se instala en el AVD.
2. La actividad de la app inicia y el proceso permanece vivo tras el periodo de observación.
3. Se captura screenshot y logcat; los artefactos de diagnóstico se conservan aunque falle el job.
4. Si el smoke test falla, no se publica el artifact APK como candidato probado.
5. No se publican datos reales ni claves de producción.
6. No se presenta API 35 como equivalente a Android 11 ni el smoke test como prueba funcional completa.

## Evidencia / siguiente paso
Pendiente de implementar y ejecutar. No declarar el laboratorio validado hasta obtener un run exitoso.
