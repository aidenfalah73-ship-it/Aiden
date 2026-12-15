#!/usr/bin/env bash
set -euo pipefail

UI_XML="/data/local/tmp/aiden-window.xml"

wait_for_device() {
  for attempt in $(seq 1 180); do
    state="$(adb get-state 2>/dev/null || true)"
    boot="$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)"
    if [[ "$state" == "device" && "$boot" == "1" ]]; then
      return 0
    fi
    adb reconnect offline >/dev/null 2>&1 || true
    sleep 5
  done
  echo "Android emulator did not reach online/boot-complete state."
  return 1
}

dump_ui() {
  timeout 30s adb shell uiautomator dump "$UI_XML" >/dev/null 2>&1
  adb pull "$UI_XML" aiden-window.xml >/dev/null
}

wait_for_text() {
  local needle="$1"
  local attempt
  for attempt in $(seq 1 60); do
    if dump_ui; then
      if grep -Fq "System UI isn't responding" aiden-window.xml; then
        echo "Android System UI ANR dialog detected; choosing Wait and continuing the app smoke test."
        local wait_coords
        wait_coords="$(python3 - aiden-window.xml <<'PY'
import re
import sys
import xml.etree.ElementTree as ET
root = ET.parse(sys.argv[1]).getroot()
for node in root.iter("node"):
    if node.attrib.get("resource-id") == "android:id/aerr_wait":
        m = re.fullmatch(r"\\[(\\d+),(\\d+)\\]\\[(\\d+),(\\d+)\\]", node.attrib.get("bounds", ""))
        if m:
            a,b,c,d = map(int, m.groups())
            print((a+c)//2, (b+d)//2)
            break
else:
    raise SystemExit(1)
PY
)" || return 1
        read -r wait_x wait_y <<< "$wait_coords"
        adb shell input tap "$wait_x" "$wait_y"
        sleep 8
        continue
      fi
      if grep -Fq "$needle" aiden-window.xml; then
        echo "Found UI text: $needle"
        return 0
      fi
    fi
    sleep 2
  done
  echo "Timed out waiting for UI text: $needle"
  if [[ -f aiden-window.xml ]]; then cat aiden-window.xml; fi
  return 1
}

tap_text() {
  local needle="$1"
  dump_ui
  python3 - "$needle" aiden-window.xml <<'PY'
import re
import sys
import xml.etree.ElementTree as ET

needle, path = sys.argv[1], sys.argv[2]
root = ET.parse(path).getroot()
for node in root.iter("node"):
    if node.attrib.get("text") == needle or needle in node.attrib.get("text", ""):
        bounds = node.attrib.get("bounds", "")
        match = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", bounds)
        if match:
            left, top, right, bottom = map(int, match.groups())
            print((left + right) // 2, (top + bottom) // 2)
            raise SystemExit(0)
raise SystemExit(f"Could not find tappable text: {needle}")
PY
  local coords
  coords="$(python3 - "$needle" aiden-window.xml <<'PY'
import re
import sys
import xml.etree.ElementTree as ET
needle, path = sys.argv[1], sys.argv[2]
for node in ET.parse(path).getroot().iter("node"):
    text = node.attrib.get("text", "")
    bounds = node.attrib.get("bounds", "")
    if text == needle or needle in text:
        m = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", bounds)
        if m:
            a,b,c,d = map(int,m.groups())
            print((a+c)//2, (b+d)//2)
            break
else:
    raise SystemExit(1)
PY
)"
  read -r x y <<< "$coords"
  adb shell input tap "$x" "$y"
}

assert_app_alive() {
  adb shell pidof iq.aiden.app >/dev/null
  adb logcat -d -t 8000 > aiden-emulator-logcat.txt
  if grep -E "FATAL EXCEPTION|ANR in iq.aiden.app|Fatal signal.*\(iq\.aiden\.app\)" aiden-emulator-logcat.txt; then
    echo "AIDEN crashed or became unresponsive."
    return 1
  fi
}

collect_evidence() {
  adb logcat -d -t 12000 > aiden-emulator-logcat.txt 2>/dev/null || true
  adb shell screencap -p /sdcard/aiden-emulator.png >/dev/null 2>&1 && adb pull /sdcard/aiden-emulator.png aiden-emulator.png >/dev/null 2>&1 || true
}
trap collect_evidence EXIT

wait_for_device
adb devices -l
timeout 180s adb install -r android/app/build/outputs/apk/debug/app-debug.apk
adb shell am force-stop iq.aiden.app
adb shell monkey -p iq.aiden.app 1
wait_for_text "مرحباً بك في AIDEN"
assert_app_alive

# Exercise Personal Car mode and verify Back returns to the entry choice.
tap_text "استخدام شخصي"
wait_for_text "حدد سيارتك الشخصية"
assert_app_alive
adb shell input keyevent 4
wait_for_text "مرحباً بك في AIDEN"
assert_app_alive

# Exercise Workshop mode and verify Back returns without closing the app.
tap_text "استخدام ورشة"
wait_for_text "حدد السيارة التي تعمل عليها الآن"
assert_app_alive
adb shell input keyevent 4
wait_for_text "مرحباً بك في AIDEN"
assert_app_alive

test -s aiden-emulator.png
test -s aiden-emulator-logcat.txt
echo "AIDEN emulator smoke test passed: launch, Personal Car, Workshop, and Back navigation."
