# Nueva funcionalidad: crear clientes

Estado: implementada como candidata en el paquete de trabajo local; pendiente de prueba interactiva en WebView y validación en dispositivo.

## Implementación candidata

- Backend: `POST /clientes/nuevo`, genera UUID en servidor, valida campos, agrega sin reemplazar fichas existentes, guarda localmente y marca pendiente si Drive falla.
- Interfaz: botón «Nuevo cliente» y formulario inicial con nombre obligatorio, contacto, dirección/zona, canal y resumen.
- Evita dobles envíos y abre la ficha recién creada.
- La edición, el alta y las operaciones de fotos/planos se serializan con `_BLOQUEO` para evitar pérdidas por escrituras concurrentes.

## Validación

- 10 pruebas independientes del endpoint de alta.
- 14 pruebas recuperadas de edición.
- 63 pruebas de estudio energético.
- 2 pruebas estáticas del frontend y `node --check`.
- 3 pruebas de errores/limpieza de fotos y planos y borrado selectivo de metadata.
- 23 pruebas de deltas de esquemas y 2 pruebas de concurrencia Drive/edición.
- 12 altas simultáneas sin pérdida de fichas ni IDs duplicados.
- El conjunto focal combinado pasa 117 pruebas.

## Pendiente antes de producción

1. Prueba interactiva del formulario en Android WebView.
2. Regresión en dispositivo de fotos, planos, edición, Drive y cola offline.
3. Contrastar las secciones dudosas del backend con bytecode CPython 3.14.
4. Reconstruir y firmar APK en un entorno con Apktool, Android SDK/build-tools y CPython 3.14.

No integrar el candidato en `main` hasta completar esas verificaciones.

## Datos de clientes externos para la nueva versión

Decisión de arquitectura: **los datos reales no se empaquetan dentro del APK**. La nueva instalación comienza sin fichas reales y el propietario carga un archivo exportado desde la versión anterior.

### Formatos y flujo que ya existen en el candidato recuperado

- **Base de clientes:** archivo JSON con el objeto de datos de LUMOS (incluye la lista `clientes`). La interfaz ya tiene selector de archivo `.json` y envía su contenido al endpoint `POST /actualizar`.
- **Fotos y planos:** el respaldo ZIP usa `meta.json` más los archivos de `fotos/<id>/...` y `planos/<id>/...`. El endpoint `POST /restaurar-respaldo` restaura esos adjuntos y sus asociaciones.
- El ZIP de fotos/planos no debe confundirse con el JSON de la base. La restauración del ZIP actual actualiza metadata de adjuntos; no sustituye por sí sola el archivo de clientes completo.
- El endpoint heredado `/actualizar` sustituye la base completa. No debe ejecutarse automáticamente al arrancar ni sobre una base que ya tenga cambios locales pendientes.

### Comportamiento requerido en la nueva versión

1. APK y artifacts CI sin `clientes.json`, fotos, planos ni datos reales.
2. En primer inicio, mostrar claramente que faltan datos e invitar a importar el JSON exportado.
3. Importar el JSON conservando IDs y relaciones originales; validar estructura, campos e IDs antes de escribir.
4. Si ya existen fichas, no sobrescribir silenciosamente: mostrar cuántas fichas se van a reemplazar y exigir confirmación explícita. Rechazar la operación si hay cambios locales pendientes de sincronización.
5. Permitir exportar la base actual a un JSON descargable para migración y respaldo.
6. Permitir cargar por separado el ZIP de fotos/planos para recuperar adjuntos. Validar rutas ZIP y límites de tamaño antes de extraer.
7. Tras importar, actualizar la lista en pantalla y verificar recuento de clientes; no borrar ni mezclar registros silenciosamente.

### Pruebas de aceptación pendientes

- Importación de JSON válido desde almacenamiento externo en Android.
- Rechazo de JSON truncado, estructura inválida, IDs duplicados y archivos demasiado grandes.
- Confirmación antes de sustituir una base existente; bloqueo si hay cambios pendientes.
- Exportar e importar y comprobar que se conservan IDs, campos, estados, estudios y asociaciones.
- Restaurar ZIP de fotos/planos después de importar la base y comprobar que los adjuntos vuelven a enlazarse con los clientes correctos.
- Instalación limpia sin datos: la app debe abrir y ofrecer importación, no fallar por ausencia de `clientes.json`.


## Implementación candidata actualizada — 2026-12-21

Se implementó en el conjunto de trabajo local el flujo separado de importación/exportación:

- `GET /exportar-clientes`: descarga la base activa como JSON con nombre fechado y `Content-Disposition: attachment`.
- `POST /importar-clientes`: admite JSON de hasta 5 MB, valida la lista, exige IDs válidos y únicos y conserva los campos e IDs importados.
- Si ya hay clientes, el backend exige la cabecera explícita `X-Confirmar-Reemplazo: true`; el frontend muestra el recuento que será sustituido.
- La importación se rechaza con HTTP 409 si hay cambios locales pendientes de sincronizar.
- El guardado usa el reemplazo atómico existente (`guardar_datos`) bajo `_BLOQUEO`; los errores de validación no modifican la base.
- Se permite importar una lista vacía y el backend arranca con `{"clientes": []}` si no existe archivo embebido.
- La interfaz ofrece botones separados «Importar clientes (JSON)» y «Exportar clientes (JSON)».
- El ZIP de fotos/planos sigue siendo una operación independiente; el texto de la app indica importar primero el JSON y después restaurar el ZIP.

Pruebas nuevas: roundtrip import/export, confirmación obligatoria, IDs conservados, JSON inválido, IDs duplicados, estado sin mutación tras rechazo y bloqueo por sincronización pendiente. Las tres pruebas nuevas pasan. También pasan 44 pruebas focalizadas de alta, edición, frontend, adjuntos, sincronización y concurrencia.

La implementación todavía necesita prueba interactiva en Android WebView y una APK reconstruida. El código actualizado está en el paquete local de trabajo; no se ha incorporado todavía a esta rama porque el entorno de ejecución no dispone de una vía de transferencia de archivos hacia GitHub para esos archivos fuente.


### Protección adicional de adjuntos

Al importar una base nueva, el candidato también reinicia la metadata de fotos/planos y elimina los archivos adjuntos locales antiguos para que no se mezclen con registros nuevos que reutilicen un ID. La operación conserva copias temporales de la base y metadata para revertir el guardado si falla la escritura de cualquiera de los dos archivos. Después se restaura el ZIP de respaldo, que vuelve a asociar los adjuntos mediante los IDs originales.
