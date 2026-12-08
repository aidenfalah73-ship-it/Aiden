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

# Exercise both entry choices, not just process startup. Find visible UI text
# from the Android accessibility hierarchy and tap its on-screen bounds.
tap_visible_text() {
  local target="$1"
  adb shell uiautomator dump /sdcard/aiden-window.xml >/dev/null
  adb pull /sdcard/aiden-window.xml aiden-window.xml >/dev/null
  local point
  point="$(python3 - "$target" <<'PY'
import sys
import xml.etree.ElementTree as ET

target = sys.argv[1]
root = ET.parse("aiden-window.xml").getroot()
for node in root.iter("node"):
    if node.attrib.get("text", "").strip() == target:
        bounds = node.attrib.get("bounds", "")
        nums = [int(x) for x in __import__("re").findall(r"-?\d+", bounds)]
        if len(nums) == 4:
            print((nums[0] + nums[2]) // 2, (nums[1] + nums[3]) // 2)
            raise SystemExit(0)
print("", end="")
raise SystemExit(1)
PY
  )" || {
    echo "Could not find visible UI text: $target"
    exit 1
  }
  adb shell input tap ${point}
}

assert_dashboard() {
  local expected="$1"
  sleep 3
  adb shell pidof iq.aiden.app >/dev/null || {
    echo "AIDEN process exited after selecting a usage mode."
    exit 1
  }
  adb shell uiautomator dump /sdcard/aiden-window.xml >/dev/null
  adb pull /sdcard/aiden-window.xml aiden-window.xml >/dev/null
  grep -F "$expected" aiden-window.xml >/dev/null || {
    echo "Expected dashboard text was not visible after selection: $expected"
    exit 1
  }
  adb logcat -d -t 6000 > aiden-emulator-logcat.txt
  if grep -E "FATAL EXCEPTION|ANR in iq.aiden.app|Fatal signal.*\\(iq\\.aiden\\.app\\)" aiden-emulator-logcat.txt; then
    echo "AIDEN crashed or became unresponsive during dashboard navigation."
    exit 1
  fi
}

adb logcat -c
adb shell am force-stop iq.aiden.app
adb shell monkey -p iq.aiden.app 1
sleep 4
tap_visible_text "استخدام شخصي"
assert_dashboard "حدد سيارتك الشخصية"
adb shell screencap -p /sdcard/aiden-personal.png
adb pull /sdcard/aiden-personal.png aiden-personal.png >/dev/null

adb logcat -c
adb shell am force-stop iq.aiden.app
adb shell monkey -p iq.aiden.app 1
sleep 4
tap_visible_text "استخدام ورشة"
assert_dashboard "حدد السيارة التي تعمل عليها الآن"
adb shell screencap -p /sdcard/aiden-workshop.png
adb pull /sdcard/aiden-workshop.png aiden-workshop.png >/dev/null

test -s aiden-personal.png
test -s aiden-workshop.png
test -s aiden-emulator-logcat.txt
echo "Android emulator dashboard mode smoke tests passed for personal and workshop."
