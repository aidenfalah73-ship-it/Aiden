from pathlib import Path
root=Path(__file__).parent
api=(root/'android/app/src/main/java/iq/aiden/app/auth/RelayApi.kt').read_text(encoding='utf-8')
backend=(root/'backend/app/main.py').read_text(encoding='utf-8')
gradle=(root/'android/app/build.gradle.kts').read_text(encoding='utf-8')
checks={
 'Android relay API targets relay lookup endpoint':'/v1/relays/lookup' in api,
 'Android relay API enforces HTTPS':'ApiConfig.baseUrl()' in api and 'startsWith("https://"' in (root / 'android/app/src/main/java/iq/aiden/app/auth/ApiConfig.kt').read_text(),
 'Android relay API sends bearer token':'Authorization", "Bearer $token' in api,
 'Android relay API parses source attribution':'source_title' in api and 'source_url' in api,
 'Backend relay lookup route exists':'@app.post("/v1/relays/lookup")' in backend,
 'Backend relay lookup requires authentication':'authorize(authorization, request)' in backend[backend.index('@app.post("/v1/relays/lookup")'):backend.index('@app.post("/v1/corrections/proposals")')],
 'Backend uses approved relay view':'v_published_relay_positions' in backend,
 'Android version bumped':'versionCode = 23' in gradle and 'versionName = "0.23.0"' in gradle,
}
for label,ok in checks.items(): print(('PASS' if ok else 'FAIL')+' — '+label)
print(f'{sum(checks.values())}/{len(checks)} checks passed')
raise SystemExit(0 if all(checks.values()) else 1)
