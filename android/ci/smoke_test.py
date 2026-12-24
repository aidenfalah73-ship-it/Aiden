import subprocess, time, re, xml.etree.ElementTree as ET

def adb(*args):
    return subprocess.check_output(["adb", *args], text=True).strip()

def tap_text(label, timeout=25):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        try:
            adb("shell","uiautomator","dump","/sdcard/window.xml")
            xml=adb("shell","cat","/sdcard/window.xml")
            root=ET.fromstring(xml)
            for node in root.iter("node"):
                if label in node.get("text","") or label in node.get("content-desc",""):
                    bounds=node.get("bounds","")
                    nums=list(map(int,re.findall(r"\d+",bounds)))
                    if len(nums)==4:
                        x=(nums[0]+nums[2])//2; y=(nums[1]+nums[3])//2
                        adb("shell","input","tap",str(x),str(y))
                        time.sleep(3)
                        return
        except (subprocess.CalledProcessError, ET.ParseError):
            pass
        time.sleep(1)
    raise RuntimeError("UI label not found: "+label)

adb("shell","am","force-stop","iq.aiden.app")
adb("logcat","-c")
adb("shell","am","start","-n","iq.aiden.app/.MainActivity")
try:
    tap_text("استخدام شخصي")
    tap_text("حدد سيارتك الشخصية")
    adb("shell","input","keyevent","4")
    time.sleep(2)
    tap_text("استخدام ورشة")
    tap_text("حدد السيارة التي تعمل عليها الآن")
    if not adb("shell","pidof","iq.aiden.app"):
        raise RuntimeError("App process stopped")
finally:
    print(adb("logcat","-d","-s","AndroidRuntime:E"))
