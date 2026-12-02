# AIDEN v0.23 — Relay lookup foundation

## المنجز
- إضافة `POST /v1/relays/lookup` إلى Backend.
- لا يعرض إلا سجلات الريليات المنشورة عبر `v_published_relay_positions`، المرتبطة بتكوين مركبة معتمد.
- يتطلب مصادقة، ويشترط تحديداً فريداً للسيارة/المحرك/السوق.
- يدعم تصفية موقع العلبة (مثل interior وengine_bay وrear) ويعيد بيانات المصدر والناشر والرابط.
- إضافة عميل Android `RelayApi.kt` يستخدم HTTPS وBearer token ويحلل بيانات الريليه والمصدر.
- رفع رقم إصدار Android إلى 0.23.0.

## الاختبارات
- Backend regression: 56/56 passed.
- Android relay integration static checks: 8/8 passed.
- Python bytecode compilation: passed.

## ما لم يُنجز بعد
- لم تُربط شاشة الريليات في `MainActivity` بعد؛ أضيف عميل API فقط.
- لم يُنفذ Gradle/Kotlin compilation أو APK build/install.
- لم يُختبر التطبيق على هاتف فعلي أو خادم HTTPS حي.
- بيانات اختبار الريليات اصطناعية، وليست مخططاً أو معلومة إصلاح فعلية لأي سيارة.
- لم تُضف أي قيم فيوز/ريليه حقيقية جديدة دون مصدر OEM محدد ومراجعة بشرية.
