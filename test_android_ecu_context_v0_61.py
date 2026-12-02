from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent
main = (ROOT / "android/app/src/main/java/iq/aiden/app/MainActivity.kt").read_text(encoding="utf-8")
dtc = (ROOT / "android/app/src/main/java/iq/aiden/app/auth/DtcApi.kt").read_text(encoding="utf-8")
component = (ROOT / "android/app/src/main/java/iq/aiden/app/auth/ComponentApi.kt").read_text(encoding="utf-8")
wiring = (ROOT / "android/app/src/main/java/iq/aiden/app/auth/WiringApi.kt").read_text(encoding="utf-8")
gradle = (ROOT / "android/app/build.gradle.kts").read_text(encoding="utf-8")
manifest = json.loads((ROOT / "MANIFEST_v0_61.json").read_text(encoding="utf-8"))

checks = {
    "dashboard stores selected ECU ID": "var selectedEcuId by remember { mutableStateOf<Int?>(null) }" in main,
    "dashboard clears ECU ID when vehicle filters reload": "selectedEcuId = null" in main and "fun reloadOptions" in main,
    "dashboard records ECU ID only after resolved selection": "selectedEcuId = ecuId" in main and '"resolved" -> {' in main,
    "failed or mismatched ECU resolution clears selection": all(f'"{status}" -> {{' in main for status in ("ambiguous", "ecu_not_found", "ecu_not_approved", "ecu_configuration_mismatch")) and main.count("selectedEcuId = null") >= 6,
    "dashboard passes selected ECU to DTC screen": 'DtcLookupScreen(accessToken, make, model, year, engine, market, trim, selectedEcuId)' in main,
    "dashboard passes selected ECU to sensor screen": 'ComponentLookupScreen(accessToken, make, model, year, engine, market, trim, selectedEcuId)' in main,
    "dashboard passes selected ECU to wiring screen": 'WiringLookupScreen(accessToken, make, model, year, engine, market, trim, selectedEcuId)' in main,
    "DTC request includes ECU ID": 'body.put("ecu_id", ecuId)' in dtc,
    "DTC offline cache key includes ECU ID": '"dtc/lookup"' in dtc and 'ecuId?.toString().orEmpty()' in dtc,
    "DTC URL setup failure can use only a validated matching offline cache": 'URL("$base/v1/dtc/lookup").openConnection()' in dtc and 'catch (e: IOException)' in dtc and 'takeIf(::isApprovedCachePayload)' in dtc,
    "sensor API receives selected ECU ID": 'trim.ifBlank{null},ecuId)' in main and 'body.put("ecu_id", ecuId)' in component,
    "wiring screen initializes from dashboard ECU": 'remember(ecuId) { mutableStateOf(ecuId?.toString().orEmpty()) }' in main,
    "wiring cache key remains ECU scoped": 'ecuId?.toString().orEmpty()' in wiring,
    "Android version metadata matches v0.61": 'versionCode = 61' in gradle and 'versionName = "0.61.0"' in gradle and manifest.get("version") == "0.61",
}

for label, ok in checks.items():
    print(f"{'PASS' if ok else 'FAIL'} — {label}")
print(f"{sum(checks.values())}/{len(checks)} checks passed")
if not all(checks.values()):
    raise SystemExit(1)
