# سجل العمل الفعلي — AIDEN v0.54

## نطاق التحديث
ربط هوية وحدة ECU بتكوين المركبة المحدد، وإكمال مسار الاختيار في تطبيق Android.

## Backend
- `POST /v1/vehicle/resolve` يتحقق من وجود ECU ومن حالة اعتماده ومن ارتباطه بتكوين المركبة المطابق.
- الحالات المرفوضة: `ecu_not_found`, `ecu_not_approved`, `ecu_configuration_mismatch`.
- عند وجود تكوين واحد، يعيد الخادم وحدات ECU المعتمدة التابعة له مع أرقام القطعة والهاردوير والسوفتوير المتاحة.
- عند إرسال ECU صالح، يربط نتيجة المطابقة بالتكوين الذي تتبعه الوحدة.
- API version: `0.18.0`; أعيد توليد OpenAPI.

## Android
- أضيف نموذج `VehicleEcuOption` وتحليل خيارات ECU المعتمدة.
- أضيف اختيار ECU في لوحة المركبة، وإعادة طلب المطابقة مع `ecu_id` المختار.
- لا تُفتح أقسام التشخيص إذا طلب الخادم اختيار ECU ولم يكتمل الاختيار.
- أضيف عرض هوية ECU المختار ضمن تعريف المركبة.
- Android versionCode: `43`; versionName: `0.43.0`.

## التحقق
- Backend: 97 passed، 3 subtests passed.
- Vehicle selector static checks: 10/10.
- ECU selection static checks: 9/9.
- Admin correction static checks: 23/23.
- Correction JSON static checks: 5/5.
- Admin DTC static checks: 10/10.
- Python compileall وOpenAPI JSON validation: ناجحان.

## غير منفذ
لم يتم Gradle/Kotlin compilation أو APK build أو تثبيت/اختبار على جهاز Android. لم تتم إضافة سجلات ECU أو بيانات مركبات حقيقية؛ بيانات الاختبارات اصطناعية فقط.
