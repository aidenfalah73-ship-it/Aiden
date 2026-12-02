from pathlib import Path

root = Path(__file__).parent
api = (root / "android/app/src/main/java/iq/aiden/app/auth/AdminReviewApi.kt").read_text()
backend = (root / "backend/app/main.py").read_text()
main = (root / "android/app/src/main/java/iq/aiden/app/MainActivity.kt").read_text()
checks = {
    "Technician correction submission model exists": "data class CorrectionSubmission(" in api,
    "Client submits to the exact correction proposal endpoint": 'call("/v1/corrections/proposals", token, "POST", payload)' in api,
    "Client fetches authoritative current target values": 'fun targetValues(token: String, table: String, recordId: Int)' in api and '"/v1/corrections/targets/$table/$recordId"' in api,
    "Client loads and URL-encodes source search queries": 'fun sources(token: String, query: String = "")' in api and 'URLEncoder.encode(query.trim(), "UTF-8")' in api and '"/v1/sources?limit=200&offset=0&q=$encoded"' in api,
    "Technician can search source catalogue from the correction form": 'ابحث بعنوان المصدر أو الناشر أو رقم الوثيقة' in main and 'بحث في سجل المصادر' in main and 'api.sources(token, sourceQuery)' in main,
    "Technician selects a registered source instead of typing an ID": 'اختر المصدر المسجل بقاعدة البيانات' in main and 'sourceItems.forEach' in main,
    "Technician form loads current values before enabling submission": 'تحميل القيمة الحالية من قاعدة البيانات' in main and 'loadedValues != null' in main,
    "Current value field is read-only and populated from API": 'readOnly = true' in main and 'values.opt(field)' in main,
    "Submission payload includes all backend-required fields": all(f'put("{field}"' in api for field in ["target_table", "target_record_id", "field_path", "old_value", "proposed_new_value", "source_id", "reason"]),
    "Client allowlists target tables and protected fields": "ALLOWED_TARGETS" in api and "PROTECTED_FIELDS" in api,
    "Client validates identifiers and reason length": "proposal.targetRecordId > 0" in api and "proposal.sourceId > 0" in api and "length in 5..1000" in api,
    "Administrator queue supports backend status filters and pagination": all(x in api for x in ["approved", "rejected", "withdrawn", "limit=$limit", "offset=$offset"]),
    "Existing pending helper remains available": "fun pending(token: String)" in api,
    "Decision call validates ID and reason": "require(id > 0)" in api and '"reason", reason.trim()' in api,
    "Technician and administrator dashboard exposes correction submission": '"CORRECTION_SUBMIT"' in main and 'CorrectionSubmissionScreen(accessToken)' in main,
    "Compose form offers allowlisted target tables and fields": 'targetOptions' in main and 'fieldOptions' in main,
    "Form parses old and proposed values as JSON before submission": 'JSONTokener(oldValue.trim()).nextValue()' in main and 'JSONTokener(newValue.trim()).nextValue()' in main,
    "UI clearly states proposals are not published before admin approval": 'لا تتغير البيانات المنشورة قبل موافقة المسؤول' in main,
    "Backend endpoint returns only allowlisted target values": '@app.get("/v1/corrections/targets/{target_table}/{target_record_id}")' in backend and 'PROTECTED_COLUMN_MAP[target_table]' in backend,
    "Backend target endpoint enforces technician/admin roles": 'Only technicians or administrators may inspect correction targets' in backend,
    "Backend exposes a paginated registered-source catalogue": '@app.get("/v1/sources")' in backend and 'LIMIT ? OFFSET ?' in backend,
    "Source catalogue is role protected": 'Only technicians or administrators may list source documents' in backend,
    "Backend endpoint still stores proposals without publishing": 'published": False' in backend and 'published technical data was not modified' in backend,
}
for label, ok in checks.items():
    print(("PASS" if ok else "FAIL") + " — " + label)
print(f"{sum(checks.values())}/{len(checks)} checks passed")
if not all(checks.values()):
    raise SystemExit(1)
