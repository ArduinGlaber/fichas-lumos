# Auditoría del APK Fichas LUMOS

Fecha de análisis: 2026-12-21  
Fuente: APK indicado por el propietario y decodificado con Apktool.  
SHA-256 del APK: `98b6076e24a72e27f975d53f1f9b189e809f9599a6c2a196072332b526b43785`

## Arquitectura confirmada

- Paquete Android: `org.arudinglaber.fichaslumos`.
- Aplicación Python/Kivy: actividad principal `org.kivy.android.PythonActivity`.
- Runtime empaquetado: Python 3.14 (`libpython3.14.so`), además de `libpybundle.so`, `libmain.so`, OpenSSL, SQLite y otras bibliotecas nativas.
- Interfaz web local: `assets/private.tar` contiene el HTML/CSS/JavaScript.
- Código Python compilado: `main.pyc`, `estudio.pyc`, `sitecustomize.pyc` y pruebas `.pyc`.
- Recursos Android: manifiesto, iconos, splash, layout y cadenas XML.

## Funcionalidad visible

- Listado de fichas con pestañas «En curso» y «Terminados», búsqueda por nombre o zona.
- Visualización y edición de fichas.
- Estudio energético y cálculos asociados.
- Gestión de fotos y planos.
- Actualización desde Google Drive, configuración de Apps Script y sincronización de cambios.
- Cola offline con estado pendiente y reintento.
- Consulta de progreso, versión y actualización de la aplicación.

## Hallazgos de seguridad

El APK contiene un archivo interno `private.tar` con datos de clientes y planos/documentos, además del código. No debe publicarse en repositorios ni artefactos públicos. El análisis debe extraer selectivamente código y recursos no sensibles.

El manifiesto declara `debuggable=true`, `allowBackup=true` y `usesCleartextTraffic=true`. Deben revisarse antes de distribuir una nueva versión. No se cambiaron todavía porque la app usa un servidor HTTP local/WebView y hay que probar la compatibilidad.

## Base Android saneada

Se conservó en el paquete de trabajo una copia saneada de la salida Apktool con manifest, recursos, Smali y bibliotecas nativas. Se verificó que no contiene `private.tar`, `clientes.json` ni carpetas de planos. Esta base permite continuar el trabajo sin arrastrar los datos privados del APK.

## Estado de reconstrucción

- `main.py`, `estudio.py` y `index.html` están recuperados como candidato local.
- Se corrigieron manualmente dos bloques dañados por la descompilación en el backend: reintento de sincronización y descarga HTTP por bloques.
- Se añadió un endpoint candidato de alta de clientes y su formulario.
- La base Android está saneada, pero no se generó APK.

No se pudo compilar aquí: no están instalados Apktool, Android SDK/build-tools (`aapt`, `zipalign`, `apksigner`) ni CPython 3.14 para compilar bytecode compatible. Tampoco se ha probado en dispositivo.

## Estrategia

1. Contrastar las partes dudosas de Python con el bytecode CPython 3.14 original.
2. Validar la interfaz y el backend en Android WebView.
3. Construir el paquete Python/Kivy saneado, sin datos reales.
4. Recompilar, alinear y firmar APK en un entorno Android.
5. Probar instalación, fotos, planos, Drive, cola offline, actualización y restauración.
6. Mantener los datos reales fuera del código y de los artefactos CI.
