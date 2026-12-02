# دليل ترحيل AIDEN v0.63

1. خذ نسخة احتياطية متحققة من قاعدة SQLite الحالية.
2. تأكد أن migrations حتى 012 مطبقة، وأن جداول الحسابات من Migration 007 موجودة.
3. نفّذ `migrations_013_catalog_withdrawal_feed.sql` مرة واحدة فقط.
4. تحقق من وجود الأعمدة `source_state`, `withdrawn_at`, `withdrawn_by`, `withdrawal_reason` في `source_documents`.
5. تحقق من وجود `catalog_withdrawal_events` وTriggers منع تعديل/حذف الأحداث ومنع إعادة تفعيل المصدر المسحوب.
6. اختبر `/v1/catalog/withdrawals` بحساب مستخدم نشط، ثم اختبر عملية السحب بحساب admin في بيئة staging فقط.
7. لا تفعّل Android polling قبل إكمال معالجة HTTP 409 وحالة فقدان المؤشر، وإضافة اختبار end-to-end على نسخة staging.

**تحذير:** Migration 013 ليس idempotent بسبب `ALTER TABLE`. لا تعِد تشغيله إذا كان الإصدار 13 مسجلاً في `schema_migrations`.
