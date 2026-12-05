#!/usr/bin/env bash
set -euo pipefail
APP_ID="iq.aiden.app"
mkdir -p build/aiden-smoke

# Always preserve diagnostics, including when a UI assertion fails.
collect_evidence() {
  local status=$?
  adb logcat -d -t 16000 > aiden-emulator-logcat.txt 2>/dev/null || true
  timeout 20s adb shell uiautomator dump /sdcard/aiden-final-window.xml >/dev/null 2>&1 || true
  adb pull /sdcard/aiden-final-window.xml aiden-final-window.xml >/dev/null 2>&1 || true
  cp build/aiden-smoke/window.xml aiden-debug-window.xml 2>/dev/null || true
  adb shell screencap -p /sdcard/aiden-final-screen.png >/dev/null 2>&1 || true
  adb pull /sdcard/aiden-final-screen.png aiden-final-screen.png >/dev/null 2>&1 || true
  echo "AIDEN emulator smoke test exit status: $status"
  return "$status"
}
trap collect_evidence EXIT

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
  local result=0
  rm -f build/aiden-smoke/window.xml
  adb shell rm -f /sdcard/aiden-window.xml >/dev/null 2>&1 || true
  timeout 15s adb shell uiautomator dump --compressed /sdcard/aiden-window.xml >/dev/null 2>&1 || result=$?
  adb pull /sdcard/aiden-window.xml build/aiden-smoke/window.xml >/dev/null 2>&1 || true
  if [[ ! -s build/aiden-smoke/window.xml ]]; then
    echo "UI hierarchy unavailable (uiautomator exit=$result)."
    return 1
  fi
}
tap_text() {
  python3 - "$1" build/aiden-smoke/window.xml <<'PY'
import sys, re, xml.etree.ElementTree as ET
try: root=ET.parse(sys.argv[2]).getroot()
except Exception: raise SystemExit(2)
nodes=list(root.iter("node"))
for n in nodes:
    if n.attrib.get("text","").strip()==sys.argv[1] or n.attrib.get("content-desc","").strip()==sys.argv[1]:
        target=n
        for parent in nodes:
            if parent is n: break
            if n in list(parent.iter("node")) and parent.attrib.get("clickable")=="true":
                target=parent
        b=list(map(int,re.findall(r"\d+",target.attrib.get("bounds",""))))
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
wait_for_text() {
  local expected="$1" attempt
  for attempt in $(seq 1 60); do
    recover_system_anr || return 1
    if ! dump_ui; then
      echo "Could not read UI while waiting for: $expected (attempt $attempt)"
      sleep 2
      continue
    fi
    if tap_text "$expected" >/dev/null 2>&1; then
      echo "UI ready: $expected (attempt $attempt)"
      return 0
    fi
    if ! adb shell pidof "$APP_ID" >/dev/null 2>&1; then
      echo "AIDEN process exited while waiting for: $expected"
      return 1
    fi
    sleep 3
  done
  echo "Timed out waiting for UI text: $expected"
  cat build/aiden-smoke/window.xml || true
  return 1
}

# This repository currently has no approved vehicle records. The picker must
# therefore show the explicit empty-state notice rather than an enabled make
# selector. Keep the dashboard at the top: swiping upward would hide the picker.
assert_vehicle_empty_state() {
  local attempt
  for attempt in $(seq 1 5); do
    if dump_ui && grep -q "لا توجد حالياً سيارات معتمدة" build/aiden-smoke/window.xml; then
      echo "UI ready: approved-vehicle empty state (attempt $attempt)"
      return 0
    fi
    # Return toward the top of the scroll view so the vehicle card is visible.
    adb shell input swipe 360 350 360 1000 400
    sleep 2
  done
  echo "Missing approved-vehicle empty-state notice at dashboard top."
  cat build/aiden-smoke/window.xml || true
  return 1
}
launch_app() {
  local attempt
  adb shell am force-stop "$APP_ID"
  adb shell monkey -p "$APP_ID" 1
  # `monkey` returns after sending the launch intent, before Android has
  # necessarily created the app process. Avoid a racy immediate pidof check.
  for attempt in $(seq 1 30); do
    if adb shell pidof "$APP_ID" >/dev/null 2>&1; then
      echo "AIDEN process started (attempt $attempt)."
      return 0
    fi
    sleep 1
  done
  echo "AIDEN process did not start within 30 seconds after launch intent."
  return 1
}

echo "Installing AIDEN APK (up to 300 seconds; emulator startup can leave ADB temporarily slow)."
timeout 300s adb install -r android/app/build/outputs/apk/debug/app-debug.apk
echo "AIDEN APK installation completed."
adb shell settings put system font_scale 1.0
adb shell settings put global window_animation_scale 0
adb shell settings put global transition_animation_scale 0
adb shell settings put global animator_duration_scale 0

# A failed UIAutomator dump during slow emulator startup is transient, not a
# reason to terminate the whole smoke test under bash's errexit setting.
recover_system_anr() {
  local attempt point
  for attempt in $(seq 1 4); do
    if ! dump_ui; then
      echo "System UI hierarchy not ready during ANR check (attempt $attempt/4); retrying."
      sleep 3
      continue
    fi
    if ! grep -Eq "System UI isn.t responding|Process system isn.t responding" build/aiden-smoke/window.xml 2>/dev/null; then
      return 0
    fi
    echo "System ANR dialog detected; requesting Wait (attempt $attempt/4)."
    point="$(tap_text "Wait" || true)"
    if [[ -n "$point" ]]; then adb shell input tap $point; fi
    sleep 6
  done

  if ! dump_ui; then
    echo "UI hierarchy still unavailable; defer to the normal screen wait/retry loop."
    return 0
  fi
  if grep -Eq "System UI isn.t responding|Process system isn.t responding" build/aiden-smoke/window.xml 2>/dev/null; then
    echo "System UI stayed blocked; requesting its restart so the AIDEN test can continue."
    point="$(tap_text "Close app" || true)"
    if [[ -n "$point" ]]; then
      adb shell input tap $point
      sleep 12
    fi
  fi

  for attempt in $(seq 1 6); do
    if ! dump_ui; then
      echo "UI hierarchy unavailable during System UI recovery (attempt $attempt/6); retrying."
      sleep 3
      continue
    fi
    if ! grep -Eq "System UI isn.t responding|Process system isn.t responding" build/aiden-smoke/window.xml 2>/dev/null; then
      echo "System UI recovered; continuing AIDEN UI checks."
      return 0
    fi
    sleep 5
  done

  if ! dump_ui; then
    echo "Could not confirm System UI recovery; normal UI wait will collect further evidence."
    return 0
  fi
  echo "Android System UI remained unresponsive after wait and restart recovery."
  cat build/aiden-smoke/window.xml || true
  return 1
}

launch_app
echo "AIDEN launch intent sent; waiting for usage chooser."
wait_for_text "استخدام شخصي"
tap_required "استخدام شخصي"
echo "Personal mode tap sent; waiting for vehicle picker."
wait_for_text "حدد سيارتك الشخصية"
assert_vehicle_empty_state
adb shell pidof "$APP_ID" >/dev/null
adb shell screencap -p /sdcard/aiden-personal.png
adb pull /sdcard/aiden-personal.png aiden-personal.png >/dev/null

# Android Back from the personal vehicle picker must return to the usage chooser, not exit AIDEN.
adb shell input keyevent 4
wait_for_text "استخدام ورشة"
adb shell pidof "$APP_ID" >/dev/null

tap_required "استخدام ورشة"
echo "Workshop mode tap sent; waiting for vehicle picker."
wait_for_text "حدد السيارة التي تعمل عليها الآن"
assert_vehicle_empty_state
adb shell pidof "$APP_ID" >/dev/null
adb shell screencap -p /sdcard/aiden-workshop.png
adb pull /sdcard/aiden-workshop.png aiden-workshop.png >/dev/null

# Android Back from the workshop picker must also return to the chooser.
adb shell input keyevent 4
wait_for_text "استخدام شخصي"
adb shell pidof "$APP_ID" >/dev/null

adb logcat -d -t 14000 > aiden-emulator-logcat.txt
if grep -E "FATAL EXCEPTION|ANR in iq.aiden.app|Fatal signal.*\\(iq\\.aiden\\.app\\)" aiden-emulator-logcat.txt; then
  echo "AIDEN crashed during vehicle-picker test."; exit 1
fi
test -s aiden-personal.png
test -s aiden-workshop.png
test -s aiden-emulator-logcat.txt
echo "PASS: Personal and Workshop opened the vehicle picker."
