# AIDEN Project – Iraq | v0.57

## نطاق هذا التحديث
هذا تحديث اختبارات سلامة ECU فقط؛ لا يضيف مركبات أو بيانات فنية ولا يغير سلوك التطبيق.

## ترحيلات سلامة ECU
بعد أخذ نسخة احتياطية من قاعدة البيانات، طبّق الترحيلين بالترتيب مرة واحدة:

```bash
sqlite3 aiden_reference.sqlite < migrations_010_ecu_configuration_integrity.sql
sqlite3 aiden_reference.sqlite < migrations_011_prevent_ecu_reassignment.sql
```

تحقق من التسجيل:

```sql
SELECT version, name FROM schema_migrations WHERE version IN (10, 11) ORDER BY version;
```

Migration 010 تمنع ربط DTC أو component/sensor fitment أو wiring diagram بوحدة ECU من تكوين مركبة آخر. Migration 011 تمنع نقل ECU إلى تكوين آخر عندما توجد سجلات فنية مرتبطة بها. السجلات العامة ذات `ecu_id = NULL` لا تتأثر.

## الاختبارات
- Migration 010 و011: 13 اختباراً ناجحاً.
- Backend: 97 passed، و3 subtests passed.
- Python compileall: ناجح.
- لم يتم بناء APK أو إجراء اختبار Android على جهاز فعلي.

راجع `ACTUAL_WORK_v0_57_AR.md` و`MANIFEST_v0_57.json` للتفاصيل.
