#!/usr/bin/env bash
set -Eeuo pipefail

APK="${1:?Uso: android-emulator-smoke.sh /ruta/app.apk}"
PACKAGE="org.arudinglaber.fichaslumos"
EVIDENCE="${RUNNER_TEMP:-/tmp}/lumos-emulator-evidence"
ANDROID_HOME="${ANDROID_HOME:-/usr/local/lib/android/sdk}"
mkdir -p "$EVIDENCE"

# macOS no incluye GNU timeout; Perl aporta alarm() sin instalar paquetes.
if ! command -v timeout >/dev/null 2>&1; then
  timeout() {
    local duration="$1"
    shift
    duration="${duration%s}"
    perl -e 'my $seconds = shift; alarm($seconds); exec @ARGV or die $!;' "$duration" "$@"
  }
fi

capture_diagnostics() {
  set +e
  timeout 15s adb devices -l > "$EVIDENCE/adb-devices.txt" 2>&1
  timeout 15s adb shell getprop > "$EVIDENCE/getprop.txt" 2>&1
  timeout 15s adb shell wm size > "$EVIDENCE/screen-size.txt" 2>&1
  timeout 15s adb shell wm density > "$EVIDENCE/screen-density.txt" 2>&1
  timeout 15s adb shell dumpsys meminfo "$PACKAGE" > "$EVIDENCE/meminfo.txt" 2>&1
  timeout 15s adb shell dumpsys activity activities > "$EVIDENCE/activities.txt" 2>&1
  timeout 30s adb logcat -d -v threadtime > "$EVIDENCE/logcat.txt" 2>&1
  timeout 20s adb exec-out screencap -p > "$EVIDENCE/screenshot.png" 2>/dev/null
  set -e
}
trap capture_diagnostics EXIT

test -s "$APK"
AAPT=""
for candidate in "$ANDROID_HOME"/build-tools/*/aapt; do
  if [[ -x "$candidate" ]]; then AAPT="$candidate"; fi
done
test -n "$AAPT" || { echo "::error::No se encontró aapt en el Android SDK."; exit 1; }

"$AAPT" dump badging "$APK" > "$EVIDENCE/apk-badging.txt"
MIN_SDK="$(sed -n "s/^sdkVersion:'\([0-9][0-9]*\)'.*/\1/p" "$EVIDENCE/apk-badging.txt" | head -n1)"
if [[ -z "$MIN_SDK" || "$MIN_SDK" -gt 30 ]]; then
  echo "::error::La APK no declara un minSdk compatible con Android 11 (API 30): ${MIN_SDK:-desconocido}."
  exit 1
fi
grep -F "native-code: 'arm64-v8a'" "$EVIDENCE/apk-badging.txt" >/dev/null || {
  echo "::error::No se encontró la ABI ARM64 esperada en la APK."
  exit 1
}

timeout 90s adb wait-for-device
BOOT_COMPLETED="$(timeout 30s adb shell getprop sys.boot_completed | tr -d '\r')"
if [[ "$BOOT_COMPLETED" != "1" ]]; then
  echo "::error::El emulador no completó el arranque de Android."
  exit 1
fi

# Aproximación de la pantalla FHD+ del Redmi 10; no emula MIUI ni sustituye
# una prueba física en el dispositivo real.
timeout 20s adb shell wm size 1080x2400
timeout 20s adb shell wm density 440
timeout 20s adb shell settings put global window_animation_scale 0
timeout 20s adb shell settings put global transition_animation_scale 0
timeout 20s adb shell settings put global animator_duration_scale 0

timeout 180s adb install --no-streaming "$APK"
timeout 30s adb shell pm path "$PACKAGE" | grep -q '^package:'

# Iniciar por el launcher y comprobar que el proceso permanece vivo.
timeout 30s adb shell monkey -p "$PACKAGE" -c android.intent.category.LAUNCHER 1
for attempt in $(seq 1 45); do
  if timeout 10s adb shell pidof "$PACKAGE" | tr -d '\r' | grep -q '[0-9]'; then
    break
  fi
  sleep 2
done
PID="$(timeout 10s adb shell pidof "$PACKAGE" | tr -d '\r' | xargs || true)"
if [[ -z "$PID" ]]; then
  echo "::error::La aplicación no mantuvo un proceso activo tras el arranque."
  exit 1
fi

sleep 20
PID_AFTER="$(timeout 10s adb shell pidof "$PACKAGE" | tr -d '\r' | xargs || true)"
if [[ -z "$PID_AFTER" ]]; then
  echo "::error::La aplicación se cerró durante la observación inicial."
  exit 1
fi

timeout 20s adb shell dumpsys activity activities | grep -F "$PACKAGE" > "$EVIDENCE/foreground-activity.txt" || true
{
  echo "package=$PACKAGE"
  echo "pid_initial=$PID"
  echo "pid_after_observation=$PID_AFTER"
  echo "emulator_api=$(timeout 10s adb shell getprop ro.build.version.sdk | tr -d '\r')"
  echo "emulator_release=$(timeout 10s adb shell getprop ro.build.version.release | tr -d '\r')"
  echo "supported_abis=$(timeout 10s adb shell getprop ro.product.cpu.abilist | tr -d '\r')"
  echo "result=PASS"
} | tee "$EVIDENCE/summary.txt"

echo "Smoke test Android superado. Evidencias: $EVIDENCE"
