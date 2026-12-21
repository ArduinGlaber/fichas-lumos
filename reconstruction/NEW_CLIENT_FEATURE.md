# Nueva funcionalidad: crear clientes

Estado: especificación técnica preparada; implementación pendiente de recuperar e integrar el frontend.

## Evidencia del estado actual

- El bytecode recuperado de `Handler.do_POST` contiene una ruta para `/clientes/{id}/editar`, pero no una ruta dedicada a crear clientes.
- La ruta `/actualizar` recibe y reemplaza el conjunto completo de datos; no debe reutilizarse desde el formulario de alta porque puede sobrescribir fichas.
- `validar_datos` exige que el documento tenga una lista `clientes` y que cada cliente tenga `id` y `nombre`. El estado permitido es `terminado` o `en curso`, con valor predeterminado `en curso`.
- La edición guarda primero el JSON local y después intenta sincronizar el documento completo con Drive; si falla, llama a `marcar_pendiente`. La creación debe respetar el mismo contrato para que las altas no se pierdan sin conexión.
- El repositorio Git actual contiene el workflow y documentación de recuperación, no el HTML/JS de la interfaz. El artefacto del run 7 conserva bytecodes Python y desensamblados, pero no el frontend. Por tanto, todavía no se puede integrar ni verificar el botón/formulario visual.

## Contrato propuesto

### Endpoint

`POST /clientes/nuevo`

Cuerpo: objeto JSON con al menos `nombre`. Campos opcionales iniciales:

- `contacto`, `direccion`, `canal`, `circuito`, `primer_contacto`, `resumen`, `alerta`
- `estado` (solo `en curso` o `terminado`)
- `prioridad` (entero o vacío)
- `trabajos`, `pendientes` (listas)
- `instalado`, `documentos` (listas de pares [título, texto])
- `fotos` (lista de nombres, inicialmente vacía)
- `estudio_energetico` (normalizado por el módulo `estudio`)

No aceptar un `id` enviado por el cliente: el servidor lo genera para evitar colisiones y manipulación.

### Reglas de creación

1. Leer los datos actuales dentro de `_BLOQUEO` para evitar carreras con ediciones/otras altas.
2. Validar que `nombre` sea texto no vacío tras quitar espacios.
3. Generar un ID con fuente aleatoria criptográficamente segura o UUID; comprobar `id_valido` y que no exista en la lista. Reintentar si hay colisión.
4. Construir una ficha con esquema compatible con las actuales: `id`, `nombre`, `estado='en curso'`, listas vacías para `trabajos`, `pendientes`, `instalado`, `documentos` y `fotos`; completar los demás campos de texto con cadena vacía. No inventar valores de negocio.
5. Aplicar los campos opcionales mediante las mismas reglas de validación que `_editar_cliente`; validar el documento completo con `validar_datos`.
6. Añadir la ficha sin reemplazar ninguna existente y guardar atómicamente con `guardar_datos`.
7. Intentar subir el documento completo a Drive. Si falla, conservar el alta local y registrar `marcar_pendiente(motivo)`; si funciona, limpiar el indicador pendiente.
8. Responder con `ok`, el objeto `cliente`, el estado `drive` y `drive_error`, siguiendo el contrato de edición.
9. Si falla la validación o el guardado local, no informar éxito ni dejar una ficha parcial.

### Respuestas HTTP sugeridas

- `201`: alta guardada (también cuando Drive falla pero queda pendiente local).
- `400`: JSON, nombre, estado o campos inválidos.
- `409`: conflicto de nombre, solo si se decide impedir duplicados por nombre. No activar esta regla sin confirmar que los nombres deben ser únicos.
- `500`: no se pudieron leer o guardar los datos localmente.

## Interfaz prevista

- Acción visible «Nuevo cliente» en la pantalla/listado de clientes.
- Formulario inicial corto: nombre obligatorio; contacto, teléfono/dirección y resumen opcionales.
- Guardar y cancelar claramente separados.
- Tras guardar: abrir la ficha recién creada y mostrar si quedó sincronizada o pendiente de Drive.
- Evitar duplicar peticiones si el usuario pulsa Guardar varias veces.
- No borrar ni reemplazar la lista de clientes al crear.

Los campos más avanzados (trabajos, documentos, planos, fotos y estudio energético) pueden completarse después desde la ficha mediante los controles existentes.

## Pruebas de aceptación obligatorias

1. Alta válida crea un ID único y una ficha con valores predeterminados.
2. Alta no modifica ni elimina otras fichas.
3. Nombre vacío, JSON inválido, estado inválido y tipos de campo incorrectos se rechazan.
4. Un ID enviado desde el cliente se ignora o rechaza; nunca se permite elegirlo.
5. Error de Drive conserva la ficha local y marca pendiente.
6. Reintento posterior sincroniza el conjunto y limpia pendiente.
7. Dos altas concurrentes no generan IDs duplicados ni pierden una ficha.
8. Reiniciar el servidor conserva el nuevo cliente.
9. La interfaz muestra la ficha nueva sin requerir recargar manualmente toda la app.

## Próximos pasos

1. Recuperar/obtener los archivos reales de interfaz (HTML/JS/CSS) y el paquete de aplicación completo.
2. Reconstruir y probar el endpoint con pruebas independientes de servidor y almacenamiento.
3. Integrar el formulario en el frontend recuperado.
4. Ejecutar pruebas de regresión de edición, fotos, planos, sincronización y actualización antes de generar un APK.
