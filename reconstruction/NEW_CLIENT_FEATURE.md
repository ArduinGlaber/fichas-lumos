# Fichas LUMOS — alta y migración de clientes

Estado: candidata local actualizada; pendiente de validación interactiva en Android WebView y de APK reconstruida.

## Alta de clientes

- `POST /clientes/nuevo` genera el ID en el servidor, valida campos, conserva las fichas existentes y registra sincronización pendiente si Drive falla.
- La interfaz incluye el formulario «Nuevo cliente» y abre la ficha creada al guardar.
- Edición, alta, fotos/planos y restauraciones se serializan bajo `_BLOQUEO`.

## Importación y exportación externa

La nueva APK debe distribuirse sin datos reales de clientes. La base se importa desde un archivo JSON externo y las fotos/planos desde un ZIP separado.

- `GET /exportar-clientes`: descarga la base activa como JSON fechado.
- `POST /importar-clientes`: admite JSON de hasta 5 MB, valida la estructura, exige IDs válidos y únicos, y conserva los IDs y campos importados.
- Si ya existen fichas, la interfaz muestra el número que será reemplazado y solicita confirmación; el backend exige `X-Confirmar-Reemplazo: true`.
- La importación se bloquea con HTTP 409 si hay cambios locales pendientes de sincronizar.
- Los errores de validación no modifican la base. El guardado se hace atómicamente bajo `_BLOQUEO`.
- Una instalación sin archivo embebido arranca con `{"clientes": []}`.
- El ZIP de respaldo contiene fotos, planos y asociaciones. Debe restaurarse después de importar el JSON.

## Validaciones ejecutadas

- 3 pruebas nuevas: roundtrip, IDs conservados, confirmación, JSON inválido, IDs duplicados, no mutación tras rechazo y bloqueo por sincronización pendiente.
- 44 pruebas focalizadas de alta, edición, frontend, adjuntos, sincronización y concurrencia.
- 166 pruebas por módulo pasan en el conjunto vigente (sin pruebas de la función delta retirada).
- `node --check` y `py_compile` pasan.

## Funcionalidad retirada

Se eliminó del candidato la actualización modular de esquemas (delta): sección de interfaz, rutas HTTP y motor de aplicación. La práctica demostró que no se utilizaba y el propietario decidió prescindir de ella.

## Pendiente antes de producción

1. Prueba interactiva del formulario e import/export en Android WebView.
2. Regresión en dispositivo de fotos, planos, edición, Drive y cola offline.
3. Contrastar secciones dudosas del backend con bytecode CPython 3.14.
4. Reconstruir y firmar APK con Apktool, Android SDK/build-tools y CPython 3.14.

No se deben incorporar datos reales, `private.tar` original ni fotos/planos privados a GitHub, APK o artifacts públicos.
