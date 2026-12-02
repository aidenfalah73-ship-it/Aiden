from pathlib import Path
root=Path(__file__).parent
main=(root/'android/app/src/main/java/iq/aiden/app/MainActivity.kt').read_text()
api=(root/'android/app/src/main/java/iq/aiden/app/auth/AdminDtcReviewApi.kt').read_text()
checks={
 'Android API exposes approve operation':'fun approve(token: String, type: String, recordId: Int, reason: String)' in api,
 'Android API exposes reject operation':'fun reject(token: String, type: String, recordId: Int, reason: String)' in api,
 'Decision requests use HTTPS and bearer authentication':'ApiConfig.baseUrl()' in api and 'startsWith("https://"' in (root / 'android/app/src/main/java/iq/aiden/app/auth/ApiConfig.kt').read_text() and 'Authorization", "Bearer $token"' in api,
 'Decision requests POST JSON reason':'requestMethod = "POST"' in api and 'JSONObject().put("reason", reason.trim())' in api,
 'Reason length follows backend minimum':'reason.trim().length >= 8' in api,
 'Review UI has approve and reject actions':'decisionAction = "approve"' in main and 'decisionAction = "reject"' in main,
 'Decision confirmation requires reason':'decisionReason.trim().length >= 8' in main,
 'Approval and rejection call matching API methods':'api.approve(token, type, id, reason)' in main and 'api.reject(token, type, id, reason)' in main,
 'UI refreshes queue after successful decision':'notice = if (result.optString("status") == "approved")' in main and 'refresh()' in main,
 'Decision UI remains inside admin DTC review screen':'private fun AdminDtcReviewQueue(token: String)' in main,
}
for label,ok in checks.items(): print(('PASS' if ok else 'FAIL')+' — '+label)
print(f'{sum(checks.values())}/{len(checks)} checks passed')
if not all(checks.values()): raise SystemExit(1)
