# AIDEN Project – Iraq | v0.54

## هدف التحديث
ربط اختيار وحدة ECU بتكوين المركبة المطابق فعلياً، ومنع استخدام رقم وحدة تحكم تابع لسيارة أو محرك أو سوق آخر.

## التغييرات
- عند إرسال `ecu_id`، يتحقق الخادم من وجود الوحدة ومن حالة اعتمادها.
- لا تُقبل وحدة ECU إلا إذا كانت مرتبطة بأحد تكوينات المركبة المطابقة، وبعدها تُربط النتيجة بالتكوين نفسه.
- حالات الرفض أصبحت واضحة: `ecu_not_found` و`ecu_not_approved` و`ecu_configuration_mismatch`.
- عند تحديد تكوين واحد دون اختيار ECU، يعرض الخادم وحدات ECU المعتمدة المرتبطة بذلك التكوين فقط، مع رقم القطعة ورقم الهاردوير ورقم السوفتوير عند توفرها.
- اختيار ECU معتمد يمكنه حسم التباس بين أكثر من تكوين مركبة مطابق لبقية الحقول.
- أضيفت خمسة اختبارات API لتغطية اكتشاف وحدات ECU وربطها ورفض الوحدات غير الصالحة.
- أعيد توليد `backend/openapi.json` وأصبح إصدار Backend API هو `0.18.0`.
- تمت إضافة اختيار ECU داخل واجهة Android؛ يرسل التطبيق `ecu_id` المختار إلى الخادم لإعادة المطابقة قبل فتح الأقسام الفنية.
- Android versionCode أصبح 43 وversionName أصبح `0.43.0`.

## نتائج الاختبار
- Backend pytest: 97 passed، مع 3 subtests ناجحة.
- Vehicle options API: 20/20.
- Android vehicle selector static checks: 10/10.
- Android admin correction review: 23/23.
- Android correction JSON: 5/5.
- Android admin DTC: 10/10.
- Android ECU selection static checks: 9/9.
- Python compileall وOpenAPI regeneration: ناجحان.

## حدود التحديث
لم تتم إضافة أي سجلات مركبات أو وحدات ECU حقيقية؛ بيانات الاختبار اصطناعية ولا تصلح كمرجع فني للسيارات. لم يتم بناء APK أو تنفيذ Gradle/Kotlin build أو اختبار جهاز Android فعلي، لأن بيئة Android SDK غير متاحة هنا.
