# Auditoría del APK Fichas LUMOS

Fecha de análisis: 2026-12-21  
Fuente: APK indicado por el propietario y decodificado con Apktool.  
SHA-256 del APK: `98b6076e24a72e27f975d53f1f9b189e809f9599a6c2a196072332b526b43785`

## Arquitectura confirmada

- Paquete Android: `org.arudinglaber.fichaslumos`.
- Aplicación Python/Kivy: la actividad principal es `org.kivy.android.PythonActivity`.
- Runtime empaquetado: Python 3.14 (`libpython3.14.so`), además de `libpybundle.so`, `libmain.so`, OpenSSL, SQLite y otras bibliotecas nativas.
- Interfaz web local: `assets/private.tar` contiene `index.html`, que implementa la interfaz HTML/CSS/JavaScript.
- Código Python compilado: `main.pyc`, `estudio.pyc`, `sitecustomize.pyc` y pruebas `.pyc`.
- Recursos Android: manifiesto, iconos, splash, layout y cadenas XML.
- Se encontraron 15 módulos de pruebas compiladas y recursos adicionales de análisis/versiones.

## Funcionalidad visible en index.html

La interfaz confirma las siguientes áreas:

- Listado de fichas con pestañas «En curso» y «Terminados», búsqueda por nombre o zona.
- Visualización y edición de fichas.
- Estudio energético y cálculos asociados.
- Gestión de fotos y planos.
- Actualización de datos desde Google Drive, configuración de Apps Script y sincronización de cambios.
- Cola offline con estado pendiente y reintento de sincronización.
- Consulta de progreso, versión y actualización de la aplicación.

Rutas de API observadas en la interfaz: `api/actualizar-app`, `api/descargar-apk`, `api/drive`, `api/drive-config`, `api/estado`, `api/pendiente`, `api/progreso`, `api/reintentar`, `api/version` y `api/version-remota`. La lista se debe contrastar con el bytecode del servidor; no implica que todas sean endpoints públicos independientes.

## Hallazgos de seguridad

El APK contiene un archivo interno `private.tar` que incluye datos de clientes y planos/documentos asociados, además del código. Ese archivo no debe publicarse en repositorios ni artefactos públicos. El análisis técnico debe extraer selectivamente el código y los recursos no sensibles, excluyendo datos reales.

El manifiesto declara `debuggable=true`, `allowBackup=true` y `usesCleartextTraffic=true`; también declara permiso de Internet. Estos ajustes merecen revisión antes de cualquier nueva distribución: desactivar depuración en producción, revisar las reglas de backup y evitar tráfico HTTP sin cifrar salvo excepciones justificadas.

## Estrategia de recuperación

1. Mantener el APK original y su hash como evidencia de referencia, en almacenamiento privado.
2. Usar Apktool para recursos, manifiesto y Smali; no esperar que Apktool reconstruya el código Python.
3. Descompilar `main.pyc` y `estudio.pyc` con herramientas compatibles con Python 3.14, y contrastar las partes dudosas con desensamblado de bytecode.
4. Recuperar `index.html` como fuente de la interfaz, revisando sus llamadas a API frente al servidor reconstruido.
5. Ejecutar pruebas de regresión y crear pruebas explícitas para alta de clientes, sincronización, edición, fotos y planos.
6. No integrar datos reales de clientes en el código fuente, los artefactos de CI ni los fixtures de prueba.

## Limitaciones

La decodificación de Apktool fue exitosa, pero no equivale a recuperar el proyecto Android/Kivy original. El bytecode Python puede producir una descompilación incompleta o semánticamente incorrecta. Toda reconstrucción debe verificarse con pruebas de comportamiento. El APK no se modifica en este proceso.
