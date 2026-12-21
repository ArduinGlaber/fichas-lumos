# Nueva funcionalidad: crear clientes

Estado: implementada como candidata en el paquete de trabajo local; pendiente de prueba interactiva en WebView y validación en dispositivo.

## Implementación candidata

- Backend: `POST /clientes/nuevo`, genera UUID en servidor, valida campos, agrega sin reemplazar fichas existentes, guarda localmente y marca pendiente si Drive falla.
- Interfaz: botón «Nuevo cliente» y formulario inicial con nombre obligatorio, contacto, dirección/zona, canal y resumen.
- Evita dobles envíos y abre la ficha recién creada.
- La edición completa se protege con `_BLOQUEO` para evitar que una edición concurrente sobrescriba un alta.

## Validación

- 10 pruebas independientes del endpoint de alta.
- 14 pruebas recuperadas de edición.
- 63 pruebas de estudio energético.
- 2 pruebas estáticas del frontend y `node --check`.
- 3 pruebas adicionales de errores/limpieza de fotos y planos y borrado selectivo de metadata.
- 12 altas simultáneas sin pérdida de fichas ni IDs duplicados.
- El conjunto focal combinado pasa 92 pruebas.

## Pendiente antes de producción

1. Prueba interactiva del formulario en Android WebView.
2. Regresión en dispositivo de fotos, planos, edición, Drive y cola offline.
3. Contrastar las secciones dudosas del backend con bytecode CPython 3.14.
4. Reconstruir y firmar APK en un entorno con Apktool, Android SDK/build-tools y CPython 3.14.

No integrar el candidato en `main` hasta completar esas verificaciones.
