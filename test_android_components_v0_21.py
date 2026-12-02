from pathlib import Path
root=Path(__file__).parent
main=(root/'android/app/src/main/java/iq/aiden/app/MainActivity.kt').read_text(encoding='utf-8')
api=(root/'android/app/src/main/java/iq/aiden/app/auth/ComponentApi.kt').read_text(encoding='utf-8')
backend=(root/'backend/app/main.py').read_text(encoding='utf-8')
checks={
 'Sensor section opens dedicated lookup screen':'"SENSORS" -> ComponentLookupScreen' in main,
 'Lookup uses authenticated component API':'ComponentApi()' in main and 'api.lookup(token' in main,
 'Component API targets exact backend endpoint':'/v1/components/lookup' in api,
 'Component API enforces HTTPS through central URI validator':'ApiConfig.baseUrl()' in api and 'uri.scheme.equals("https", ignoreCase = true)' in (root / 'android/app/src/main/java/iq/aiden/app/auth/ApiConfig.kt').read_text(),
 'Component API sends bearer token':'Authorization","Bearer $token' in api,
 'Backend authenticates request':'@app.post("/v1/components/lookup")' in backend and 'authorize(authorization, request)' in backend[backend.index('@app.post("/v1/components/lookup")'):backend.index('@app.get("/v1/admin/dtc/review-queue")')],
 'Backend requires uniquely matched vehicle':'vehicle_not_uniquely_resolved' in backend[backend.index('@app.post("/v1/components/lookup")'):backend.index('@app.get("/v1/admin/dtc/review-queue")')],
 'Only published fitments and tests are queried':'v_published_component_fitments' in backend and 'v_published_component_tests' in backend,
 'Fitment source metadata is returned':'fitment_source_title' in backend,
 'Test source metadata is returned':'test_source_title' in backend,
 'Android parses expanded fitment provenance':'fitment_source_type' in api and 'fitment_source_accessed_at' in api,
 'Android parses expanded test provenance':'test_source_type' in api and 'test_source_accessed_at' in api,
 'UI distinguishes no approved data from no sensor':'no_approved_component_data' in main,
 'UI displays safety note and no invented tests':'data.safety' in main and 'لا توجد خطوات فحص منشورة ومعتمدة' in main,
}
for label,ok in checks.items(): print(('PASS' if ok else 'FAIL')+' — '+label)
print(f'{sum(checks.values())}/{len(checks)} checks passed')
raise SystemExit(0 if all(checks.values()) else 1)
