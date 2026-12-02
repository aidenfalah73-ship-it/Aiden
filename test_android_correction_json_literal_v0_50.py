from pathlib import Path

root = Path(__file__).parent
main = (root / "android/app/src/main/java/iq/aiden/app/MainActivity.kt").read_text()
checks = {
    "JSON literal helper serializes through a JSON array wrapper": 'private fun jsonLiteral(value: Any?): String' in main and 'org.json.JSONArray().put(wrapped).toString()' in main,
    "String target values are emitted as quoted JSON strings": 'oldValue = loadedValues?.opt(option)?.let { jsonLiteral(it) } ?: ""' in main,
    "Initial target values use the same JSON-safe serializer": 'oldValue = jsonLiteral(values.opt(field))' in main,
    "Null database values are represented as JSON null": 'value ?: org.json.JSONObject.NULL' in main,
    "Submission still parses the serialized value as JSON": 'JSONTokener(oldValue.trim()).nextValue()' in main,
}
for label, ok in checks.items():
    print(("PASS" if ok else "FAIL") + " — " + label)
print(f"{sum(checks.values())}/{len(checks)} checks passed")
if not all(checks.values()):
    raise SystemExit(1)
