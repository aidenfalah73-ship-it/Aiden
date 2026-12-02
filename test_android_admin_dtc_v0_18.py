from pathlib import Path
root = Path(__file__).parent
main = (root / 'android/app/src/main/java/iq/aiden/app/MainActivity.kt').read_text()
api = (root / 'android/app/src/main/java/iq/aiden/app/auth/AdminDtcReviewApi.kt').read_text()
checks = {
    'Admin DTC review UI is integrated': 'AdminDtcReviewQueue(token)' in main,
    'Queue supports catalog, fitment and step filters': all(x in main for x in ['"catalog" to "تعريف"', '"fitment" to "انطباق"', '"step" to "خطوات"']),
    'Code filter is normalized and bounded': 'take(16)' in main and 'uppercase()' in main,
    'Pending records open detail view': 'api.detail(token, type, recordId)' in main,
    'Detail view renders source and vehicle/ECU fields dynamically': 'full.keys()' in main,
    'UI explicitly states review queue is read-only': 'للقراءة فقط' in main,
    'Client calls exact backend queue endpoint': '/v1/admin/dtc/review-queue?entity_type=' in api,
    'Client calls exact backend detail endpoint': '/v1/admin/dtc/review-queue/$type/$recordId' in api,
    'Client restricts entity types': 'setOf("all", "catalog", "fitment", "step")' in api,
    'Client enforces HTTPS and bearer token': 'ApiConfig.baseUrl()' in api and 'uri.scheme.equals("https", ignoreCase = true)' in (root / 'android/app/src/main/java/iq/aiden/app/auth/ApiConfig.kt').read_text() and 'Bearer $token' in api,
}
for label, ok in checks.items(): print(('PASS' if ok else 'FAIL') + ' — ' + label)
print(f'{sum(checks.values())}/{len(checks)} checks passed')
if not all(checks.values()): raise SystemExit(1)
