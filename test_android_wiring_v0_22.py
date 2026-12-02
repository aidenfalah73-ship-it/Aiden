from pathlib import Path
root=Path(__file__).parent
main=(root/'android/app/src/main/java/iq/aiden/app/MainActivity.kt').read_text(encoding='utf-8')
api=(root/'android/app/src/main/java/iq/aiden/app/auth/WiringApi.kt').read_text(encoding='utf-8')
backend=(root/'backend/app/main.py').read_text(encoding='utf-8')
checks={
 'Wiring menu opens dedicated screen':'"WIRING" -> WiringLookupScreen' in main,
 'Screen calls wiring API':'WiringApi()' in main and 'api.lookup(token' in main,
 'API targets wiring lookup endpoint':'/v1/wiring/lookup' in api,
 'API enforces HTTPS through central URI validator':'ApiConfig.baseUrl()' in api and 'uri.scheme.equals("https", ignoreCase = true)' in (root / 'android/app/src/main/java/iq/aiden/app/auth/ApiConfig.kt').read_text(),
 'API sends bearer token':'Authorization", "Bearer $token' in api,
 'Backend route requires authentication':'@app.post("/v1/wiring/lookup")' in backend and 'authorize(authorization, request)' in backend[backend.index('@app.post("/v1/wiring/lookup")'):backend.index('@app.get("/v1/admin/dtc/review-queue")')],
 'Backend requires unique approved vehicle':'vehicle_not_uniquely_resolved' in backend[backend.index('@app.post("/v1/wiring/lookup")'):backend.index('@app.get("/v1/admin/dtc/review-queue")')],
 'Only approved diagrams exposed':"d.review_state='approved'" in backend,
 'Only approved pinouts exposed':'v_published_connector_pinouts' in backend,
 'Diagram source metadata displayed':'source_title' in api and 'diagram.sourceTitle' in main,
 'Pin source metadata displayed':'pin.sourceTitle' in main,
 'Safety note warns against blind pin/color assumptions':'لا تعتمد لون السلك أو رقم الطرف وحده' in backend,
 'Android release metadata is current':'versionCode = 39' in (root/'android/app/build.gradle.kts').read_text() and 'versionName = "0.39.0"' in (root/'android/app/build.gradle.kts').read_text(),
}
for label,ok in checks.items(): print(('PASS' if ok else 'FAIL')+' — '+label)
print(f'{sum(checks.values())}/{len(checks)} checks passed')
raise SystemExit(0 if all(checks.values()) else 1)
