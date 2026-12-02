# تقرير العمل الفعلي — AIDEN v0.66
التاريخ: 2026-11-28

## الإنجاز
عالج الإصدار نافذة فقدان استجابة HTTP بعد تدوير Refresh Token:
- Migration 014 تضيف جدول استعادة مستقل بمفتاح للرمز السابق ومفتاح idempotency.
- Backend يخزن استجابة التدوير مشفرة باستخدام AES-256-GCM، بمفتاح مشتق من AIDEN_JWT_SECRET.
- الاستعادة مسموحة لمدة 24 ساعة فقط عند تطابق Refresh Token القديم ومفتاح idempotency نفسه.
- Android AuthApi يولد مفتاحاً ثابتاً من SHA-256 للرمز الحالي، كي تستخدم محاولات WorkManager المفتاح نفسه.
- تغيير المفتاح أو غيابه لا يسمح باستعادة الاستجابة، وتبقى سياسة كشف إعادة استخدام الرمز مفعلة.
- تمت زيادة Android versionCode إلى 66 وversionName إلى 0.66.0.

## الاختبارات الفعلية
- `pytest -q`: 108 passed, 3 subtests passed.
- `pytest -q backend/tests/test_auth.py`: 9 passed.
- `pytest -q test_android_withdrawal_workmanager_v0_65.py`: 7 passed، ويتضمن فحص تجميع Kotlin الفعلي للملفات المحددة باستخدام kotlinc وstubs.
- سلسلة قاعدة البيانات من schema الأساسي وجميع migrations 002–014: PASS؛ تم التحقق من وجود جدول auth_refresh_recovery.
- Python py_compile لملفات backend/app وbackend/tests: PASS.
- تحديث OpenAPI snapshot: PASS.

## الملفات المضافة/المعدلة
- `migrations_014_refresh_retry_recovery.sql`
- `backend/app/main.py`
- `backend/requirements.txt` (إضافة cryptography)
- `backend/tests/test_auth.py`
- جميع fixtures في `backend/tests/` لتطبيق Migration 014
- `android/app/src/main/java/iq/aiden/app/auth/AuthApi.kt`
- `android/app/build.gradle.kts`
- `backend/openapi.json`
- `PROJECT_STATUS.md`
- `README_v0_66_AR.md`
- `test_android_withdrawal_workmanager_v0_65.py`

## حدود التحقق والعوائق
- لم يتم بناء APK عبر Gradle؛ لا يتوفر Gradle Wrapper/Android SDK مهيأ.
- تجميع Kotlin المعزول لا يعادل بناء Android كامل.
- لم يتم نشر Backend أو تطبيق Migration 014 على خادم حي.
- لم يتم اختبار HTTPS حقيقي أو محاكاة انقطاع الاستجابة عبر شبكة حية.
- لم تُعدّل أي قيم فنية للسيارات أو DTC أو الفيوزات أو الحساسات أو المخططات.

## الخطوة التالية
تطبيق Migration 014 على staging بعد نسخة احتياطية، ثم اختبار سيناريو نجاح تدوير الرمز مع إسقاط الاستجابة الأولى وإعادة المحاولة بنفس المفتاح. بعد ذلك إعداد Android SDK/Gradle لإنتاج APK واختباره على جهاز فعلي.
