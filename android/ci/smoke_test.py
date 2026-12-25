import subprocess, time, re, xml.etree.ElementTree as ET

def adb(*args):
    return subprocess.check_output(["adb", *args], text=True, timeout=35).strip()

def tap_text(label, timeout=40):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        try:
            adb("shell", "uiautomator", "dump", "/sdcard/window.xml")
            root = ET.fromstring(adb("shell", "cat", "/sdcard/window.xml"))
            for node in root.iter("node"):
                if label in node.get("text", "") or label in node.get("content-desc", ""):
                    nums = list(map(int, re.findall(r"\d+", node.get("bounds", ""))))
                    if len(nums) == 4 and nums[2] > nums[0] and nums[3] > nums[1]:
                        adb("shell", "input", "tap", str((nums[0]+nums[2])//2), str((nums[1]+nums[3])//2))
                        time.sleep(2)
                        return
        except (subprocess.CalledProcessError, ET.ParseError):
            pass
        time.sleep(1)
    raise RuntimeError("UI label not found: " + label)

adb("shell", "am", "force-stop", "iq.aiden.app")
adb("shell", "pm", "clear", "iq.aiden.app")
adb("logcat", "-c")
adb("shell", "svc", "wifi", "disable")
adb("shell", "svc", "data", "disable")
adb("shell", "am", "start", "-n", "iq.aiden.app/.MainActivity")
try:
    tap_text("استخدام شخصي")
    tap_text("الشركة:")
    adb("shell", "input", "keyevent", "4")
    time.sleep(2)
    adb("shell", "input", "keyevent", "4")
    time.sleep(2)
    tap_text("استخدام ورشة")
    tap_text("الشركة:")
    if not adb("shell", "pidof", "iq.aiden.app"):
        raise RuntimeError("App process stopped")
    print("Offline Personal and Workshop make picker navigation passed")
finally:
    logs = adb("logcat", "-d", "-s", "AndroidRuntime:E")
    print(logs)
    if "FATAL EXCEPTION" in logs:
        raise RuntimeError("Android runtime crash detected")
