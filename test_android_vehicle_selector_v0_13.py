from pathlib import Path

ROOT = Path(__file__).parent
main = (ROOT / "android/app/src/main/java/iq/aiden/app/MainActivity.kt").read_text()
api = (ROOT / "android/app/src/main/java/iq/aiden/app/auth/VehicleApi.kt").read_text()
auth = (ROOT / "android/app/src/main/java/iq/aiden/app/auth/AuthApi.kt").read_text()
checks = {
    "Android calls vehicle options endpoint": '"/v1/vehicle/options"' in api,
    "Android calls authoritative vehicle resolve endpoint": '"/v1/vehicle/resolve"' in api,
    "Bearer access token is sent": 'Authorization", "Bearer $token"' in api,
    "Vehicle selection is server-backed": 'vehicleApi.options(accessToken' in main,
    "Technical access requires authoritative resolved status": '"resolved" -> {' in main and 'vehicleConfirmed = true' in main,
    "ECU-specific access requires selection when requested by backend": 'result.optBoolean("requires_ecu_choice")' in main and 'resolveSelectedVehicle(ecu.ecuId)' in main,
    "Ambiguous match is rejected": '"ambiguous" -> vehicleError' in main,
    "Trim is required when multiple trims exist": 'options.trims.size > 1 && trim.isBlank()' in main,
    "Login exposes access token to session state": 'response.getString("access_token")' in auth,
    "No OpenAI secret embedded in Android source": 'OPENAI_API_KEY' not in main + api + auth,
}
for label, ok in checks.items():
    print(f"{'PASS' if ok else 'FAIL'}: {label}")
assert all(checks.values())
print(f"{len(checks)}/{len(checks)} static integration checks passed")
