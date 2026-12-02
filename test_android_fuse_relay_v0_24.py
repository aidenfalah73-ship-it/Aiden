from pathlib import Path
root=Path(__file__).parent
main=(root/'android/app/src/main/java/iq/aiden/app/MainActivity.kt').read_text(encoding='utf-8')
api=(root/'android/app/src/main/java/iq/aiden/app/auth/FuseApi.kt').read_text(encoding='utf-8')
relay=(root/'android/app/src/main/java/iq/aiden/app/auth/RelayApi.kt').read_text(encoding='utf-8')
backend=(root/'backend/app/main.py').read_text(encoding='utf-8')
gradle=(root/'android/app/build.gradle.kts').read_text(encoding='utf-8')
checks={
 'Fuse API calls approved fuse lookup endpoint':'/v1/fuses/lookup' in api,
 'Fuse API enforces HTTPS':'ApiConfig.baseUrl()' in api and 'startsWith("https://"' in (root / 'android/app/src/main/java/iq/aiden/app/auth/ApiConfig.kt').read_text(),
 'Fuse API sends bearer authentication':'Authorization", "Bearer $token' in api,
 'Fuse API parses amperage and source fields':'amperage_a' in api and 'source_title' in api and 'publisher' in api,
 'Backend fuse route exists':'@app.post("/v1/fuses/lookup")' in backend,
 'Backend fuse lookup authenticates requests':'authorize(authorization, request)' in backend[backend.index('@app.post("/v1/fuses/lookup")'):backend.index('@app.post("/v1/relays/lookup")')],
 'Android fuse/relay screen is reachable from dashboard':'"FUSES" -> FuseRelayLookupScreen' in main,
 'Android screen switches between fuses and relays':'FilterChip(selected = tab == "fuses"' in main and 'FilterChip(selected = tab == "relays"' in main,
 'Android screen renders source attribution':'f.sourceUrl' in main and 'r.sourceUrl' in main,
 'Relay API remains connected':'/v1/relays/lookup' in relay,
 'Android version bumped to v0.25':'versionCode = 25' in gradle and 'versionName = "0.25.0"' in gradle,
}
for label,ok in checks.items(): print(('PASS' if ok else 'FAIL')+' — '+label)
print(f'{sum(checks.values())}/{len(checks)} checks passed')
raise SystemExit(0 if all(checks.values()) else 1)
