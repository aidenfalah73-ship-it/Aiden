#!/usr/bin/env bash
set -euo pipefail

for attempt in $(seq 1 90); do
  state="$(adb get-state 2>/dev/null || true)"
  boot="$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)"
  if [[ "$state" == "device" && "$boot" == "1" ]]; then
    break
  fi
  adb reconnect offline >/dev/null 2>&1 || true
  sleep 5
done

adb devices -l
state="$(adb get-state 2>/dev/null || true)"
boot="$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)"
if [[ "$state" != "device" || "$boot" != "1" ]]; then
  echo "Android emulator did not reach the online, boot-complete state."
  exit 1
fi

timeout 120s adb install -r android/app/build/outputs/apk/debug/app-debug.apk
adb shell am force-stop iq.aiden.app
adb shell monkey -p iq.aiden.app 1
sleep 12
adb shell pidof iq.aiden.app
adb logcat -d -t 6000 > aiden-emulator-logcat.txt
if grep -E "FATAL EXCEPTION|ANR in iq.aiden.app|Fatal signal.*\\(iq\\.aiden\\.app\\)" aiden-emulator-logcat.txt; then
  echo "AIDEN crashed or became unresponsive during emulator startup."
  exit 1
fi
adb shell screencap -p /sdcard/aiden-emulator.png
adb pull /sdcard/aiden-emulator.png aiden-emulator.png
test -s aiden-emulator.png
test -s aiden-emulator-logcat.txt
