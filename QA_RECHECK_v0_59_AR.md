# إعادة التحقق الفني — AIDEN v0.59

التاريخ: 2026-11-23
الجهة: AIDEN Project – Iraq

## اختبارات أعيد تشغيلها في هذه الجلسة

- Backend regression (`backend/tests`): **97 passed, 3 subtests passed**.
- Repair-case API: **7 passed**.
- Repair-case history: **6 passed**.
- Android repair-case integration static checks: **5 passed**.
- Android repair-report static checks: **2 passed**.
- Repair-case cross-module integration: **4 passed**.
- Repair-case workflow: **9 passed**.
- Migration 010: **5 passed**.
- Migration 011: **8 passed**.
- Python `compileall backend`: **passed**.
- ZIP archive integrity: **passed** (`ZipFile.testzip()` returned no corrupt member).

مجموع اختبارات الإصلاح والترحيلات المركزة: **46 passed**، بالإضافة إلى اختبارات Backend أعلاه.

## ملاحظات وفشل معروف في مجموعة الاختبارات القديمة

تشغيل `pytest` على كامل جذر المشروع لا يكتمل بنجاح حالياً؛ توجد ملفات اختبار تاريخية ثابتة الإصدار ما زالت تشترط بيانات Android قديمة (مثل 0.35.0 أو 0.43.0) بينما المشروع الحالي 0.59.0. فشل هذه المطابقات لا يعني فشل وظائف ECU أو cache نفسها، لكنه يمنع اعتبار مجموعة الاختبارات الجذرية كلها خضراء. لم أغيّر هذه الاختبارات التاريخية لإخفاء المشكلة.

اختبار ECU selection القديم: **8/9** فحوص ثابتة نجحت، والفحص الوحيد الفاشل هو شرط رقم الإصدار القديم 0.43.0.

## ما لم يتم تنفيذه

- Gradle/Kotlin compile أو Android APK build: غير منفذ؛ لا يوجد أمر `gradle` ولا Android SDK مضبوط في بيئة التنفيذ، ولا يوجد `ANDROID_HOME`.
- تثبيت أو اختبار على جهاز Android فعلي: غير منفذ.
- نشر Backend أو تطبيق migrations على قاعدة إنتاجية: غير منفذ.
- لا توجد مراجعة بشرية جديدة لمصادر بيانات السيارات أو اعتماد سجلات فنية معلقة.

هذا التقرير يوثق إعادة التحقق فقط، ولا يدّعي إنجاز بناء APK أو اختبار جهاز أو نشر إنتاجي.

## تحديث أدوات التحقق

- أضيف `pytest.ini` بحيث يشغّل `python -m pytest -q` مجموعة Backend المدعومة مباشرة دون جمع سكربتات static التاريخية التي تنهي العملية أثناء الاستيراد.
- بعد إضافة الإعداد: `python -m pytest -q` أعطى **97 passed, 3 subtests passed**.
- أضيف فحص ECU محدث مرتبط بالـmanifest الحالي: `test_android_ecu_selection_current_v0_59.py`، والنتيجة **9/9 passed**.
- فحص ECU التاريخي v0.54 لم يُعدّل؛ بقي محفوظاً لأن توقعه لرقم 0.43.0 خاص بذلك الإصدار القديم.
- هذا تحديث QA وتوثيق، وليس تغييراً وظيفياً أو دليلاً على بناء Android.
