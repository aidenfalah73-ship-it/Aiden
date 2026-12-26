import subprocess, time, re, xml.etree.ElementTree as ET

def adb(*args):
    return subprocess.check_output(["adb", *args], text=True, timeout=35).strip()

def nodes():
    adb("shell", "rm", "-f", "/sdcard/window.xml")
    adb("shell", "uiautomator", "dump", "/sdcard/window.xml")
    return list(ET.fromstring(adb("shell", "cat", "/sdcard/window.xml")).iter("node"))

def tap(node):
    nums = list(map(int, re.findall(r"\d+", node.get("bounds", ""))))
    if len(nums) != 4 or nums[2] <= nums[0] or nums[3] <= nums[1]:
        raise RuntimeError("Invalid bounds")
    adb("shell", "input", "tap", str((nums[0]+nums[2])//2), str((nums[1]+nums[3])//2))
    time.sleep(1)

def find_and_tap(label, timeout=45):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        try:
            for n in nodes():
                if label in n.get("text", "") or label in n.get("content-desc", ""):
                    tap(n)
                    return
        except (subprocess.CalledProcessError, ET.ParseError):
            pass
        # The vehicle form is taller than the emulator viewport; scroll it into view.
        adb("shell", "input", "swipe", "500", "560", "500", "260", "350")
        time.sleep(1)
    raise RuntimeError("UI label not found: " + label)

def choose(field):
    find_and_tap(field + ":")
    title = "اختر " + field
    end = time.monotonic() + 30
    while time.monotonic() < end:
        try:
            ns = nodes()
            idx = next((i for i,n in enumerate(ns) if n.get("text","") == title), None)
            if idx is not None:
                for n in ns[idx+1:]:
                    t = n.get("text","").strip()
                    if t and t not in ("إغلاق", "إلغاء", title):
                        print("Selecting", field, t)
                        tap(n)
                        return t
        except (subprocess.CalledProcessError, ET.ParseError):
            pass
        time.sleep(1)
    raise RuntimeError("No visible choice for " + field)

def select_vehicle():
    for field in ("الشركة", "الموديل", "السنة", "رمز المحرك", "السوق"):
        choose(field)
    find_and_tap("مطابقة السيارة مع قاعدة البيانات")
    time.sleep(3)
    # Check that matching produces a result, not just that the button was tapped.
    end = time.monotonic() + 35
    while time.monotonic() < end:
        try:
            texts = [n.get("text","") for n in nodes()]
            if any("مطابقة معتمدة:" in t or "اختر وحدة التحكم ECU" in t for t in texts):
                print("Vehicle match or ECU selection reached")
                return
            if any("توجد أكثر من مطابقة" in t or "لم يتم العثور على تعريف" in t for t in texts):
                raise RuntimeError("Vehicle match failed: " + str(texts))
        except (subprocess.CalledProcessError, ET.ParseError):
            pass
        time.sleep(1)
    raise RuntimeError("No vehicle match result")

adb("shell", "am", "force-stop", "iq.aiden.app")
adb("shell", "pm", "clear", "iq.aiden.app")
adb("logcat", "-c")
adb("shell", "svc", "wifi", "disable")
adb("shell", "svc", "data", "disable")
adb("shell", "am", "start", "-n", "iq.aiden.app/.MainActivity")
try:
    find_and_tap("استخدام شخصي")
    select_vehicle()
    adb("shell", "input", "keyevent", "4")
    time.sleep(2)
    adb("shell", "input", "keyevent", "4")
    time.sleep(2)
    find_and_tap("استخدام ورشة")
    select_vehicle()
    if not adb("shell", "pidof", "iq.aiden.app"):
        raise RuntimeError("App process stopped")
    print("Offline Personal and Workshop vehicle selection passed")
finally:
    logs = adb("logcat", "-d", "-s", "AndroidRuntime:E")
    print(logs)
    if "FATAL EXCEPTION" in logs:
        raise RuntimeError("Android runtime crash detected")
