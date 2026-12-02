# AIDEN v0.31 — تخزين نتائج DTC للعمل دون إنترنت

## ما أُضيف
- قاعدة SQLite محلية مستقلة باسم `aiden_offline.db` داخل التطبيق.
- تخزين استجابة البحث الناجحة فقط بعد استلامها من API.
- مفتاح التخزين مبني على الشركة والموديل والسنة ورمز المحرك والسوق والفئة وكود العطل؛ لذلك لا تُخلط نتيجة سيارة مع سيارة أخرى.
- عند فشل الاتصال الشبكي بسبب `IOException`، يحاول التطبيق استرجاع نتيجة البحث المطابقة المحفوظة محلياً.
- تمييز النتيجة المحفوظة عبر `offline=true` وإظهار تنبيه للمستخدم بأنها نتيجة سابقة وليست تحديثاً مباشراً.
- لا يتم تخزين أخطاء HTTP أو اختراع نتيجة عند عدم وجود سجل محفوظ.

## حدود مهمة
- هذا التخزين المؤقت لا ينشئ قاعدة بيانات DTC كاملة ولا يتيح أول بحث دون إنترنت؛ يجب أن يكون البحث قد نجح مرة واحدة أثناء الاتصال.
- النتائج المخزنة تخص نفس مواصفات المركبة والكود، لكنها قد تصبح قديمة؛ لذلك يعرض التطبيق تحذيراً واضحاً.
- لم تُضف بيانات فنية جديدة ولم تتغير قواعد اعتماد المصادر.
- لم يتم بناء APK أو التحقق من ترجمة Kotlin/Gradle أو اختبار التطبيق على هاتف فعلي؛ لا يوجد Gradle executable أو Gradle wrapper في بيئة التنفيذ الحالية.

## الملفات
- `android/app/src/main/java/iq/aiden/app/auth/DtcOfflineCache.kt`
- `android/app/src/main/java/iq/aiden/app/auth/DtcApi.kt`
- `android/app/src/main/java/iq/aiden/app/MainActivity.kt`
- `test_android_dtc_offline_cache_v0_31.py`

## نتائج التحقق
- Backend regression: 65/65 passed.
- Python bytecode compilation: passed.
- Android offline-cache static checks: 6/6 passed.
- Android Gradle/Kotlin build: not run; environment lacks Gradle wrapper/executable.
