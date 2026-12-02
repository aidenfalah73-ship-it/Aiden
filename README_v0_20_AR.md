# AIDEN v0.20 — ربط اعتماد DTC بواجهة Android

## المنجز
- ربط شاشة مراجعة DTC بمساري Backend لاعتماد السجل أو رفضه.
- إضافة طلب POST محمي بـ HTTPS وBearer token مع إرسال سبب القرار بصيغة JSON.
- التحقق محلياً من نوع السجل ومعرّفه وطول سبب القرار (8 أحرف على الأقل)، مع بقاء تحقق الصلاحيات والحالة وتسلسل السجلات في Backend.
- عرض تأكيد منفصل قبل القرار النهائي، وإظهار نتيجة العملية وتحديث قائمة المراجعة بعد النجاح.
- عند فشل الخادم، يبقى السجل في الواجهة وتظهر رسالة الخطأ بدلاً من إظهار نجاح غير مؤكد.
- رفع Android versionName إلى 0.20.0 وversionCode إلى 20.

## نتائج التحقق
- Backend regression: 44/44 passed.
- Android DTC decision integration static checks: 10/10 passed.
- Android DTC lookup static checks: 9/9 passed.
- Android vehicle selector static checks: 9/9 passed.
- Android scaffold static checks: 12/12 passed.
- Python compilation: passed.
- ZIP integrity: verified.

## ما لم يُنفذ
- لم يُجرَ Gradle/Kotlin compile؛ Gradle wrapper/Android SDK غير متاحين في بيئة التنفيذ.
- لم يُبنَ APK ولم يُثبت على هاتف فعلي.
- لم يُختبر اتصال HTTPS حي؛ عنوان API في BuildConfig ما زال placeholder ويجب تغييره إلى نطاق الإنتاج قبل النشر.
- لم تتم مراجعة بشرية فعلية للمصادر الفنية أو اعتماد أي سجل في قاعدة الإنتاج.

## تنبيه نشر
زر «اعتماد ونشر» ينفذ النشر فور تأكيد المسؤول، ويجب استعماله فقط بعد مراجعة المصدر ونطاق السيارة والمحرك والسوق وECU. اختبارات التكامل الثابتة لا تثبت صحة البيانات الفنية.
