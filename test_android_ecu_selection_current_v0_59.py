from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent
api = (ROOT / "android/app/src/main/java/iq/aiden/app/auth/VehicleApi.kt").read_text(encoding="utf-8")
main = (ROOT / "android/app/src/main/java/iq/aiden/app/MainActivity.kt").read_text(encoding="utf-8")
gradle = (ROOT / "android/app/build.gradle.kts").read_text(encoding="utf-8")
manifest = json.loads((ROOT / "MANIFEST_v0_59.json").read_text(encoding="utf-8"))

checks = {
    "VehicleApi sends selected ECU ID to authoritative resolve endpoint": 'body.put("ecu_id", ecuId)' in api and '"/v1/vehicle/resolve"' in api,
    "VehicleApi parses only positive ECU option IDs": 'if (id <= 0) return@mapNotNull null' in api,
    "VehicleApi exposes part, hardware and software identifiers": all(x in api for x in ("part_number", "hardware_number", "software_number")),
    "Dashboard stores approved ECU choices returned by API": 'ecuOptions = vehicleApi.ecuOptions(result)' in main,
    "Dashboard requires ECU choice when backend requests it": 'result.optBoolean("requires_ecu_choice")' in main and 'اختر وحدة التحكم ECU' in main,
    "ECU selection repeats authoritative vehicle resolution with selected ID": 'resolveSelectedVehicle(ecu.ecuId)' in main,
    "Dashboard handles unknown, pending and mismatched ECU statuses": all(x in main for x in ("ecu_not_found", "ecu_not_approved", "ecu_configuration_mismatch")),
    "Dashboard displays selected ECU in confirmed vehicle identity": 'ECU: $selectedEcuLabel' in main,
    "Android Gradle metadata matches current manifest": 'versionCode = 59' in gradle and 'versionName = "0.59.0"' in gradle and manifest.get("version") == "0.59",
}

for label, ok in checks.items():
    print(f"{'PASS' if ok else 'FAIL'} — {label}")
print(f"{sum(checks.values())}/{len(checks)} checks passed")
if not all(checks.values()):
    raise SystemExit(1)
