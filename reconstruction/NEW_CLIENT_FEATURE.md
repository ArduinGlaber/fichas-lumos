# Nueva funcionalidad: crear clientes

Estado: implementada como candidata en el paquete de trabajo local; pendiente de prueba interactiva en WebView y validación en dispositivo.

## Evidencia del estado actual

- El bytecode original de `Handler.do_POST` no contenía una ruta dedicada a crear clientes.
- La ruta `/actualizar` reemplaza el documento completo y no es apropiada para un alta.
- `validar_datos` exige una lista `clientes`, con `id` y `nombre` por ficha; el estado permitido es `terminado` o `en curso`.
- La edición existente sincroniza el documento completo con Drive y deja un pendiente local cuando falla.

## Implementación candidata

### Backend

Se agregó `POST /clientes/nuevo` en el candidato recuperado:

1. Exige un objeto JSON y un nombre no vacío.
2. Rechaza un `id` suministrado por el cliente; el servidor genera un UUID.
3. Valida estado, prioridad, listas, pares de documentos/instalado y estudio energético.
4. Agrega la ficha a la lista existente, sin reemplazar clientes anteriores.
5. Guarda localmente de forma atómica.
6. Intenta sincronizar el documento con Drive; si falla, conserva el alta y marca el pendiente de sincronización.
7. Responde HTTP 201 con la ficha creada y el estado de Drive.

La lectura-modificación-escritura de la edición se protegió con `_BLOQUEO` para evitar que una edición concurrente sobrescriba una nueva ficha.

### Interfaz

Se añadió a `index.html`:

- Botón «Nuevo cliente».
- Formulario inicial con nombre obligatorio, contacto, dirección/zona, canal y resumen.
- Prevención de doble envío.
- Apertura de la ficha recién creada y aviso de sincronización.

## Validación ejecutada

- 10 pruebas independientes del endpoint de alta: pasan.
- 14 pruebas recuperadas de edición: pasan.
- 63 pruebas de estudio energético: pasan.
- 2 comprobaciones estáticas del frontend y `node --check`: pasan.
- Prueba de 12 altas concurrentes: las 12 fichas se conservan y no hay IDs duplicados.
- Conjunto focal combinado de alta, edición, frontend y estudio: 89 pruebas pasan.

Las pruebas recuperadas de pycdc no se consideran automáticamente fiables: algunos cuerpos tienen aserciones perdidas/invertidas y varios fixtures dejan hilos HTTP activos al terminar.

## Pendiente antes de producción

1. Prueba interactiva del formulario en Android WebView.
2. Pruebas en dispositivo de fotos, planos, edición, Drive y cola offline.
3. Contrastar las secciones dudosas del backend con el bytecode CPython 3.14.
4. Reconstruir y firmar APK en un entorno con Apktool, Android SDK/build-tools y CPython 3.14.

No se debe integrar el candidato en `main` hasta completar esas verificaciones.
