# AIDEN Project – Iraq | v0.55

## حماية اتساق ربط ECU
تضيف هذه النسخة Migration 010 لفرض أن أي سجل فني مرتبط بوحدة ECU محددة يشير إلى ECU تابع لنفس تكوين المركبة المسجل في ذلك السجل. تشمل الحماية سجلات DTC ومواقع المكونات/الحساسات ومخططات الأسلاك، وتعمل عند الإدخال والتعديل مباشرة داخل SQLite.

السجلات العامة التي لا تحدد ECU (`ecu_id = NULL`) لا تتأثر.

## تطبيق الترحيل
بعد أخذ نسخة احتياطية من قاعدة البيانات، طبّق الملف التالي مرة واحدة:

```bash
sqlite3 aiden_reference.sqlite < migrations_010_ecu_configuration_integrity.sql
```

تحقق من تسجيل الترحيل:

```sql
SELECT version, name FROM schema_migrations WHERE version = 10;
```

## التحقق والقيود
راجع `ACTUAL_WORK_v0_55_AR.md` و`TEST_RESULTS_v0_55.txt`. لم يتم بناء APK أو اختبار تطبيق Android على جهاز فعلي في هذه النسخة.
