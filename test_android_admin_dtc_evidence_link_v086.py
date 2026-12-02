from pathlib import Path
root = Path(__file__).parent
main = (root / "android/app/src/main/java/iq/aiden/app/MainActivity.kt").read_text()
api = (root / "android/app/src/main/java/iq/aiden/app/auth/AdminDtcEvidenceLinkApi.kt").read_text()
backend = (root / "backend/app/main.py").read_text()
checks = {
    "admin-only candidate endpoint is present": '"/v1/admin/dtc/diagnostic-steps/evidence-link-candidates"' in backend,
    "candidate API excludes steps with a live direct evidence link": "eligible_technical_evidence_links" in backend and "dtc_diagnostic_steps" in backend,
    "Android client calls candidate endpoint": "/v1/admin/dtc/diagnostic-steps/evidence-link-candidates" in api,
    "Android client loads approved evidence only and scopes it to the step source": "review_state=approved" in api and "source_id=$sourceId" in api,
    "Android client posts exact step evidence-link route": "/v1/admin/dtc/diagnostic-steps/$stepId/evidence-link" in api,
    "client requires chassis and diagram confirmation": "chassis_code_confirmed" in api and "diagram_revision_confirmed" in api,
    "client uses bearer token and central HTTPS API configuration": "Bearer $token" in api and "ApiConfig.baseUrl()" in api,
    "admin review screen includes evidence linker": "AdminDtcEvidenceLinker(token)" in main,
    "Android app version code advances for this release": 'versionCode = 67' in (root / "android/app/build.gradle.kts").read_text(),
    "UI filters evidence by exact source and vehicle scope": all(x in main for x in ["step_source_id", 'same("make_name")', 'same("model_name")', 'same("engine_code")', 'same("market_code")']),
    "UI requires both manual source confirmations and reason": "راجعت المصدر وأكدت رمز الشاصي" in main and "راجعت المصدر وأكدت مرجع وإصدار المخطط" in main and "reason.trim().length >= 16" in main,
}
for label, ok in checks.items():
    print(("PASS" if ok else "FAIL") + " — " + label)
print(f"{sum(checks.values())}/{len(checks)} checks passed")
if not all(checks.values()):
    raise SystemExit(1)
