# AIDEN v0.86

نسخة تستكمل ربط إدارة أدلة خطوات تشخيص DTC بواجهة Android.

## أبرز ما في النسخة

- قائمة إدارية بالخطوات المعتمدة التي لا تملك دليلاً مباشراً فعالاً.
- فلترة أدلة الانطباق المعتمدة على مصدر الخطوة نفسه.
- شاشة Android لاختيار الخطوة والدليل، مع مطابقة الشركة والموديل والسنة والمحرك والسوق.
- تأكيد يدوي إلزامي من المسؤول لرمز الشاصي ومرجع/إصدار المخطط، وسبب ربط موثق.
- يبقى Backend المرجع النهائي للتحقق وتسجيل الرابط في سجل التدقيق.

## إصدارات المكونات

- Backend API: `0.20.0`
- Android: `versionCode 67`, `versionName 0.67.0`
- Database migrations: حتى `018`، ولا توجد migration جديدة في v0.86.
- OpenAPI: 48 paths.

## الاختبارات

- Backend: 155 passed, 3 subtests passed.
- Android admin-link static checks: 11/11.
- Python compileall: passed.
- OpenAPI regeneration: matched.
- SQLite migrations through 018: passed; foreign-key violations: 0.
- Kotlin client syntax/type check with local dependency stubs: passed.

## تشغيل Android

لم يُبنَ APK في هذه النسخة. يحتاج البناء إلى إعداد Android SDK وGradle متوافقين، ثم ضبط `AIDEN_API_BASE_URL` على عنوان HTTPS حقيقي عند البناء. لا تستخدم عنواناً تجريبياً أو تخزن أسرار الخادم داخل التطبيق.

## تنبيه البيانات

لا تحتوي هذه النسخة على إضافة أو تعديل لقيم سيارات فنية. اختبارات الربط تستخدم بيانات اصطناعية مخصصة للاختبار وليست معلومات صيانة قابلة للنشر.
