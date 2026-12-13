#!/usr/bin/env bash
set -euo pipefail

# Preserve diagnostic evidence on both pass and failure (including emulator/UI ANRs).
collect_emulator_evidence() {
  local result=$?
  if adb get-state >/dev/null 2>&1; then
    adb logcat -d -t 12000 > aiden-emulator-logcat.txt 2>&1 || true
    adb shell screencap -p /sdcard/aiden-emulator.png >/dev/null 2>&1 || true
    adb pull /sdcard/aiden-emulator.png aiden-emulator.png >/dev/null 2>&1 || true
  else
    printf 'ADB device unavailable while collecting smoke-test evidence.\n' > aiden-emulator-logcat.txt
  fi
  if [[ $result -ne 0 ]]; then
    echo "Android smoke test failed; diagnostic logcat/screenshot collection was attempted." >&2
  fi
  return "$result"
}
trap collect_emulator_evidence EXIT

for attempt in $(seq 1 90); do
  state="$(adb get-state 2>/dev/null || true)"
  boot="$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)"
  if [[ "$state" == "device" && "$boot" == "1" ]]; then break; fi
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

dump_ui() {
  adb shell uiautomator dump /sdcard/aiden-window.xml >/dev/null 2>&1
  adb shell cat /sdcard/aiden-window.xml | tr -d '\r'
}

wait_for_text() {
  local needle="$1" xml=""
  for attempt in $(seq 1 30); do
    xml="$(dump_ui)"
    if [[ "$xml" == *"$needle"* ]]; then printf '%s' "$xml"; return 0; fi
    sleep 2
  done
  echo "Timed out waiting for UI text: $needle" >&2
  printf '%s\n' "$xml" >&2
  return 1
}

tap_text() {
  local needle="$1" xml bounds
  xml="$(dump_ui)"
  bounds="$(python3 -c '
import re, sys, xml.etree.ElementTree as ET
needle = sys.argv[1]
root = ET.fromstring(sys.stdin.read())
for node in root.iter("node"):
    label = node.attrib.get("text", "") + " " + node.attrib.get("content-desc", "")
    if needle in label:
        match = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", node.attrib.get("bounds", ""))
        if match:
            x1, y1, x2, y2 = map(int, match.groups())
            print((x1 + x2) // 2, (y1 + y2) // 2)
            raise SystemExit(0)
raise SystemExit(2)
' "$needle" <<<"$xml")" || {
    echo "Could not locate tappable UI text: $needle" >&2
    return 1
  }
  read -r x y <<<"$bounds"
  adb shell input tap "$x" "$y"
  sleep 3
}

timeout 120s adb install -r android/app/build/outputs/apk/debug/app-debug.apk
adb shell am force-stop iq.aiden.app
adb shell monkey -p iq.aiden.app 1

wait_for_text "اختر طريقة الاستخدام"
tap_text "استخدام شخصي"
wait_for_text "حدد سيارتك الشخصية"
wait_for_text "الشركة:"
adb shell pidof iq.aiden.app >/dev/null

adb shell input keyevent 4
wait_for_text "اختر طريقة الاستخدام"
tap_text "استخدام ورشة"
wait_for_text "حدد السيارة التي تعمل عليها الآن"
wait_for_text "الشركة:"
adb shell pidof iq.aiden.app >/dev/null

adb shell input keyevent 4
wait_for_text "اختر طريقة الاستخدام"
adb shell pidof iq.aiden.app >/dev/null

if grep -E "FATAL EXCEPTION|ANR in iq.aiden.app|Fatal signal.*\\(iq\\.aiden\\.app\\)" aiden-emulator-logcat.txt; then
  echo "AIDEN crashed or became unresponsive during the mode/selector smoke test."
  exit 1
fi
test -s aiden-emulator.png
test -s aiden-emulator-logcat.txt
