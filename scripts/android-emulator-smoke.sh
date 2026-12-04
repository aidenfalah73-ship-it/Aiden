#!/usr/bin/env bash
set -euo pipefail
APP_ID="iq.aiden.app"
mkdir -p build/aiden-smoke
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
if [[ "$state" != "device" || "$boot" != "1" ]]; then echo "Android emulator did not boot."; exit 1; fi
dump_ui() {
  timeout 30s adb shell uiautomator dump /sdcard/aiden-window.xml >/dev/null 2>&1 || true
  adb pull /sdcard/aiden-window.xml build/aiden-smoke/window.xml >/dev/null 2>&1 || true
}
tap_text() {
  python3 - "$1" build/aiden-smoke/window.xml <<'PY'
import sys, re, xml.etree.ElementTree as ET
try: root=ET.parse(sys.argv[2]).getroot()
except Exception: raise SystemExit(2)
for n in root.iter("node"):
    if n.attrib.get("text","").strip()==sys.argv[1] or n.attrib.get("content-desc","").strip()==sys.argv[1]:
        b=list(map(int,re.findall(r"\d+",n.attrib.get("bounds",""))))
        if len(b)==4: print((b[0]+b[2])//2,(b[1]+b[3])//2); raise SystemExit(0)
raise SystemExit(1)
PY
}
tap_required() {
  local point
  dump_ui
  if ! point="$(tap_text "$1")"; then echo "Missing UI control: $1"; cat build/aiden-smoke/window.xml || true; return 1; fi
  adb shell input tap $point
}
launch_app() {
  adb shell am force-stop "$APP_ID"
  adb shell monkey -p "$APP_ID" 1
  sleep 10
  adb shell pidof "$APP_ID" >/dev/null
}
timeout 120s adb install -r android/app/build/outputs/apk/debug/app-debug.apk
adb shell settings put system font_scale 1.0
adb shell settings put global window_animation_scale 0
adb shell settings put global transition_animation_scale 0
adb shell settings put global animator_duration_scale 0
launch_app
dump_ui
if grep -Eq "System UI isn.t responding|Process system isn.t responding" build/aiden-smoke/window.xml 2>/dev/null; then
  point="$(tap_text "Wait" || true)"; if [[ -n "$point" ]]; then adb shell input tap $point; sleep 8; fi
fi
tap_required "استخدام شخصي"
sleep 6
dump_ui
grep -q "حدد سيارتك الشخصية" build/aiden-smoke/window.xml
grep -q "الشركة: اختر" build/aiden-smoke/window.xml
adb shell pidof "$APP_ID" >/dev/null
adb shell screencap -p /sdcard/aiden-personal.png
adb pull /sdcard/aiden-personal.png aiden-personal.png >/dev/null
launch_app
dump_ui
if grep -Eq "System UI isn.t responding|Process system isn.t responding" build/aiden-smoke/window.xml 2>/dev/null; then
  point="$(tap_text "Wait" || true)"; if [[ -n "$point" ]]; then adb shell input tap $point; sleep 8; fi
fi
tap_required "استخدام ورشة"
sleep 6
dump_ui
grep -q "حدد السيارة التي تعمل عليها الآن" build/aiden-smoke/window.xml
grep -q "الشركة: اختر" build/aiden-smoke/window.xml
adb shell pidof "$APP_ID" >/dev/null
adb shell screencap -p /sdcard/aiden-workshop.png
adb pull /sdcard/aiden-workshop.png aiden-workshop.png >/dev/null
adb logcat -d -t 10000 > aiden-emulator-logcat.txt
if grep -E "FATAL EXCEPTION|ANR in iq.aiden.app|Fatal signal.*\\(iq\\.aiden\\.app\\)" aiden-emulator-logcat.txt; then
  echo "AIDEN crashed during vehicle-picker test."; exit 1
fi
test -s aiden-personal.png
test -s aiden-workshop.png
test -s aiden-emulator-logcat.txt
echo "PASS: Personal and Workshop opened the vehicle picker."
