from pathlib import Path

ROOT = Path(__file__).resolve().parent
main = (ROOT / "android/app/src/main/java/iq/aiden/app/MainActivity.kt").read_text(encoding="utf-8")
api = (ROOT / "android/app/src/main/java/iq/aiden/app/auth/DtcApi.kt").read_text(encoding="utf-8")
backend = (ROOT / "backend/app/main.py").read_text(encoding="utf-8")
checks = {
    "DTC module opens dedicated lookup screen": '"DTC" -> DtcLookupScreen(' in main,
    "DTC screen sends normalized code to API": 'api.lookup(token, make, model, year, engine, market, trim.ifBlank { null }, normalized)' in main,
    "DTC input validates OBD code shape": 'Regex("[PBCU][0-9A-F]{4}")' in main,
    "Results show source and confidence": 'record.sourceTitle' in main and 'record.fitmentConfidence' in main,
    "Approved diagnostic steps displayed": 'record.steps.forEach' in main and 'step.expected' in main,
    "No unverified diagnostic steps are invented": 'لا توجد خطوات فحص منشورة ومعتمدة' in main,
    "DTC client enforces HTTPS and bearer token": 'ApiConfig.baseUrl()' in api and 'startsWith("https://"' in (ROOT / 'android/app/src/main/java/iq/aiden/app/auth/ApiConfig.kt').read_text() and 'Authorization", "Bearer $token"' in api,
    "DTC API returns approved steps only": "st.review_state='approved'" in backend,
    "DTC API keeps component-failure disclaimer": 'component_failure_proven": False' in backend,
}
for name, ok in checks.items():
    print(("PASS" if ok else "FAIL") + " — " + name)
if not all(checks.values()):
    raise SystemExit(1)
print(f"{len(checks)}/{len(checks)} checks passed")
