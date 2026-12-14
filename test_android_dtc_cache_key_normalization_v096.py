from pathlib import Path

ROOT = Path(__file__).resolve().parent
api = (ROOT / "android/app/src/main/java/iq/aiden/app/auth/DtcApi.kt").read_text(encoding="utf-8")

checks = {
    "request and offline cache use the same normalized DTC code": 'val normalizedCode = code.trim().uppercase()' in api and '"code", code.trim().uppercase()' in api and 'trim.orEmpty(), normalizedCode, ecuId?.toString().orEmpty()' in api,
    "offline cache key remains scoped to exact vehicle configuration": '"dtc/lookup", make, model, year, engine, market, trim.orEmpty(), normalizedCode' in api,
    "offline cache key remains scoped to selected ECU": 'normalizedCode, ecuId?.toString().orEmpty()' in api,
    "only approved positive matches are stored": 'if (isApprovedCachePayload(raw)) cache.put(key, raw)' in api,
    "offline reads still validate cached payload": 'cache.get(key)?.takeIf(::isApprovedCachePayload)' in api,
}
for label, ok in checks.items():
    print(f"{'PASS' if ok else 'FAIL'} — {label}")
print(f"{sum(checks.values())}/{len(checks)} checks passed")
if not all(checks.values()):
    raise SystemExit(1)
