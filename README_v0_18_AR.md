# AIDEN v0.18 — واجهة مراجعة DTC للمسؤول

## ما نُفذ
- إضافة عميل Android `AdminDtcReviewApi` لمسارات طابور مراجعة DTC وتفاصيل السجل.
- إضافة شاشة داخل لوحة المسؤول لعرض السجلات المعلقة من الأنواع: تعريف الكود (`catalog`)، انطباقه على السيارة (`fitment`)، وخطوات التشخيص (`step`).
- إضافة تصفية حسب نوع السجل ورمز العطل، وفتح تفاصيل السجل لعرض الحقول المتاحة بما فيها بيانات السيارة وECU والمصدر.
- الواجهة للقراءة فقط؛ لا توفر اعتماداً أو نشراً، لأن مسارات Backend الحالية مخصصة للعرض فقط.
- فرض HTTPS وإرسال Bearer access token في عميل Android.
- تحديث إصدار Android إلى 0.18.0 وversionCode 18.

## الاختبارات
- Backend regression: 39/39 passed.
- Android admin DTC static integration: 10/10 passed.
- Android DTC lookup static integration: 9/9 passed.
- Android vehicle selector static integration: 9/9 passed.
- Android scaffold static checks: 12/12 passed.
- Python compilation: passed.

## الحدود الحالية
- لم يتم بناء APK أو تشغيل Kotlin/Compose compiler؛ Gradle وAndroid SDK غير متوفرين في بيئة التنفيذ.
- لم يتم اختبار الشاشة على هاتف حقيقي أو خادم HTTPS منشور.
- الطابور لا يعتمد السجلات ولا ينشرها؛ الاعتماد يتطلب تصميم مسار مستقل مع تحقق مصدر ونطاق انطباق واختبارات إضافية.
- لا توجد في هذا الإصدار إضافة تعريفات DTC فنية جديدة أو خطوات تشخيص منشورة.

## الخطوة التالية
تصميم مسار اعتماد منفصل لكل نوع سجل (catalog/fitment/step)، يبدأ بمراجعة المصدر وتطابق السيارة/ECU، مع تسجيل تدقيق وتحديث ذري ومنع اعتماد خطوة تشخيص إذا كان سجل الانطباق الأب غير معتمد.
