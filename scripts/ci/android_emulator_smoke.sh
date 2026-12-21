#!/usr/bin/env bash
# Smoke test real de la APK reconstruida dentro del Android Emulator de GitHub Actions.
set -Eeuo pipefail

APK="${1:?Uso: android_emulator_smoke.sh <apk>}"
PACKAGE="org.arudinglaber.fichaslumos"
OUT="${LUMOS_EMULATOR_EVIDENCE:-/tmp/lumos-android-emulator}"
mkdir -p "$OUT"
exec > >(tee "$OUT/smoke.log") 2>&1

echo "=== Fichas LUMOS Android emulator smoke test ==="
test -s "$APK"
adb wait-for-device

{
  echo "release=$(adb shell getprop ro.build.version.release | tr -d '\r')"
  echo "sdk=$(adb shell getprop ro.build.version.sdk | tr -d '\r')"
  echo "abi=$(adb shell getprop ro.product.cpu.abi | tr -d '\r')"
  echo "abi_list=$(adb shell getprop ro.product.cpu.abilist | tr -d '\r')"
  echo "manufacturer=$(adb shell getprop ro.product.manufacturer | tr -d '\r')"
  echo "model=$(adb shell getprop ro.product.model | tr -d '\r')"
  echo "ram=$(adb shell cat /proc/meminfo | head -n 1 | tr -d '\r')"
  echo "screen=$(adb shell wm size | tr -d '\r')"
  echo "density=$(adb shell wm density | tr -d '\r')"
} | tee "$OUT/emulator-device.txt"

SDK="$(adb shell getprop ro.build.version.sdk | tr -d '\r')"
if [[ "$SDK" != "35" ]]; then
  echo "Se esperaba API 35 para el perfil de traducción ARM; se obtuvo API $SDK." >&2
  exit 10
fi

# La APK reconstruida contiene el runtime Python 3.14 ARM64. La prueba de
# instalación/arranque valida la traducción ABI del emulador; no basta con
# que Package Manager acepte el APK.
unzip -Z1 "$APK" | sort > "$OUT/apk-entries.txt"
grep -q '^lib/arm64-v8a/libpython3\.14\.so$' "$OUT/apk-entries.txt" || {
  echo "La APK no contiene libpython3.14.so para ARM64." >&2
  exit 11
}
grep -E '^lib/[^/]+/libpython3\.14\.so$' "$OUT/apk-entries.txt" | tee "$OUT/python-native-abis.txt"

BT="${ANDROID_HOME:-/usr/local/lib/android/sdk}/build-tools/35.0.0"
"$BT/aapt" dump badging "$APK" > "$OUT/apk-badging.txt"
grep -E "^(package:|sdkVersion:|targetSdkVersion:|native-code:)" "$OUT/apk-badging.txt" || true

echo "=== Instalación limpia ==="
adb install "$APK"

echo "=== Primer arranque ==="
adb logcat -c
adb shell monkey -p "$PACKAGE" -c android.intent.category.LAUNCHER 1

wait_for_process() {
  local attempt pid
  for attempt in $(seq 1 60); do
    pid="$(adb shell pidof "$PACKAGE" 2>/dev/null | tr -d '\r' || true)"
    if [[ -n "$pid" ]]; then
      echo "$pid"
      return 0
    fi
    sleep 2
  done
  return 1
}

PID="$(wait_for_process)" || {
  adb logcat -d -v threadtime > "$OUT/logcat.txt" || true
  echo "La aplicación no mantuvo un proceso activo después del lanzamiento." >&2
  exit 12
}
echo "Proceso inicial: $PID"
sleep 20
PID_AFTER="$(adb shell pidof "$PACKAGE" 2>/dev/null | tr -d '\r' || true)"
if [[ -z "$PID_AFTER" ]]; then
  adb logcat -d -v threadtime > "$OUT/logcat.txt" || true
  echo "La aplicación se cerró durante la ventana de observación." >&2
  exit 13
fi

adb shell dumpsys activity activities > "$OUT/activities.txt"
adb logcat -d -v threadtime > "$OUT/logcat.txt"
adb exec-out screencap -p > "$OUT/launch-screen.png"
test -s "$OUT/launch-screen.png"

if grep -E "FATAL EXCEPTION|Fatal signal [0-9]+|ANR in $PACKAGE|Process: $PACKAGE, PID:" "$OUT/logcat.txt"; then
  echo "Se detectó un fallo fatal/ANR en logcat." >&2
  exit 14
fi

echo "=== Reinicio de proceso ==="
adb shell am force-stop "$PACKAGE"
adb shell monkey -p "$PACKAGE" -c android.intent.category.LAUNCHER 1
PID_RESTART="$(wait_for_process)" || {
  adb logcat -d -v threadtime > "$OUT/logcat-after-restart.txt" || true
  echo "La aplicación no pudo volver a arrancar después de force-stop." >&2
  exit 15
}
sleep 5
adb logcat -d -v threadtime > "$OUT/logcat-after-restart.txt"
if grep -E "FATAL EXCEPTION|Fatal signal [0-9]+|ANR in $PACKAGE|Process: $PACKAGE, PID:" "$OUT/logcat-after-restart.txt"; then
  echo "Se detectó un fallo fatal/ANR después del reinicio." >&2
  exit 16
fi

echo "PASS: instalación, arranque, proceso estable, captura y reinicio."
echo "PID inicial: $PID"
echo "PID tras reinicio: $PID_RESTART"
