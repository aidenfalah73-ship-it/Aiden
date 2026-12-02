# AIDEN v0.85

تحديث Backend لإكمال تتبع الأدلة على مستوى خطوة تشخيص DTC المفردة.

## الجديد
- Migration 018 لتوسيع `technical_evidence_links` وإضافة نوع `dtc_diagnostic_steps` مع الحفاظ على الروابط السابقة وقيود immutability.
- `POST /v1/dtc/lookup` يعرض فقط خطوات التشخيص المرتبطة بدليل مباشر معتمد وفعال.
- إضافة `POST /v1/admin/dtc/diagnostic-steps/{step_id}/evidence-link` لإنشاء ربط إداري موثق، مع فحص اعتماد السجلات ومطابقة المركبة والمصدر وتأكيد الشاصي وإصدار المخطط.
- OpenAPI snapshot محدّث إلى 47 مساراً.

## ترقية قاعدة البيانات
طبّق migrations بالترتيب حتى **018**. تتطلب هذه النسخة migrations 015 و016 و017 و018 الخاصة بسجل أدلة انطباق المركبة وروابط الأدلة. لا تُشغّل Migration 018 قبل 017.

## التحقق
- Backend: 151 passed، و3 subtests passed.
- اختبارات DTC-step evidence الجديدة: 5 passed.
- compileall: PASS.
- SQLite migration chain حتى 018: PASS، دون مخالفات foreign keys.
- OpenAPI: 47 paths، مطابق للتوليد الحالي.

## قيد معروف
رمز الشاصي غير مخزن كحقل معياري في `vehicle_configurations` حالياً؛ لذلك يجب على admin تأكيده يدوياً من صفحة المصدر عند إنشاء الربط، إلى جانب مراجعة إصدار المخطط. لا توجد بيانات سيارات فنية جديدة بهذه النسخة.

## حدود النسخة
لم يُبنَ APK، ولم يُنشر Backend، ولم يُفعّل OpenAI الحي، ولم تُختبر على Windows 7 أو على جهاز Android فعلي.

راجع `ACTUAL_WORK_v0_85_AR.md` و`TEST_RESULTS_v0_85.txt`.
