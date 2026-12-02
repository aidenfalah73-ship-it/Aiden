# AIDEN v0.22 — قسم المخططات الكهربائية وأطراف الفيش

## المنجز
- إضافة `POST /v1/wiring/lookup` لعرض المخططات الكهربائية وتعيينات أطراف الفيش المرتبطة بتهيئة مركبة معتمدة وفريدة.
- اشتراط تسجيل الدخول والتحقق من وحدة ECU إذا أُرسلت، ورفض ECU غير المعتمد أو غير المرتبط بالسيارة.
- إرجاع المخططات المعتمدة فقط، وأطراف الفيش من `v_published_connector_pinouts` فقط.
- إرفاق بيانات المصدر لكل مخطط ولكل pinout، بما فيها الناشر والرابط.
- تمييز الحالات: عدم تطابق السيارة، الحاجة إلى ECU، وعدم وجود مخططات معتمدة.
- إضافة Android `WiringApi` مع HTTPS وBearer token، وربط شاشة «المخططات الكهربائية» بعرض المخططات والصفحات والإصدارات والفيش والأطراف وألوان الأسلاك والمصادر.
- رفع Android إلى `versionName 0.22.0` و`versionCode 22`، وBackend إلى `0.11.0`.

## التحقق المنفذ
- Backend كامل: `51 passed`.
- Wiring Android static integration: `13/13`.
- Component Android static integration: `12/12`.
- DTC decision static integration: `10/10`.
- DTC lookup static integration: `9/9`.
- Vehicle selector static integration: `9/9`.
- Python compilation: passed.
- OpenAPI regenerated; `/v1/wiring/lookup` موجود.

## حدود الإصدار
- لم تتم إضافة مخططات أو pinouts حقيقية جديدة؛ الاختبار استخدم بيانات اصطناعية مع مصدر اختبار للتأكد من السلوك فقط.
- لا توجد صورة مخطط فعلية معروضة بعد؛ الواجهة تعرض مرجع ملف المخطط والصفحة والإصدار ومعلومات الأطراف المعتمدة.
- لم يُنفذ Gradle/Kotlin compile أو APK build/install أو اختبار على هاتف حقيقي؛ Android SDK/Gradle غير متاحين في بيئة التنفيذ.
- لم يُختبر اتصال HTTPS حي؛ عنوان API ما زال placeholder ويجب ضبطه عند نشر الخادم.
