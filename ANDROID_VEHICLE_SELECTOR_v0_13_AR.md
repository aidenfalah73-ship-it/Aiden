# AIDEN v0.13 — ربط اختيار السيارة مع Backend

## ما أُضيف
- `VehicleApi.kt`: عميل Android لقراءة `GET /v1/vehicle/options` باستخدام Bearer access token، وإرسال `POST /v1/vehicle/resolve`.
- شاشة Android تستخدم خيارات متدرجة من قاعدة البيانات: الشركة، الموديل، السنة، رمز المحرك، السوق، والفئة عند تعددها.
- إعادة ضبط الحقول التابعة عند تغيير اختيار أعلى في التسلسل.
- لا تُعتبر السيارة مؤكدة إلا إذا أعاد الخادم `status=resolved`؛ حالات `ambiguous` و`not_found` لا تفتح الأقسام.
- حفظ refresh token المشفر في Android Keystore مستمر كما في النسخة السابقة؛ access token يبقى في حالة الذاكرة ولا يوضع في ملفات أو قاعدة بيانات العميل.
- رفع إصدار Android إلى `versionCode=13`, `versionName=0.13.0`.

## نقاط API
- `GET /v1/vehicle/options?make=...&model=...&year=...&engine_code=...&market_code=...`
- `POST /v1/vehicle/resolve` مع make/model/year/engine_code/market_code وtrim_name عند الحاجة.
- المصادقة: `Authorization: Bearer <access_token>`.
- لا توجد مفاتيح OpenAI داخل Android.

## حدود هذه الدفعة
- لم يتم نشر الخادم، وقيمة API_BASE_URL ما زالت `https://api.example.invalid`.
- لا يمكن اختبار اتصال حي أو نجاح مطابقة مركبة على خادم منشور.
- لم يتم بناء APK أو تثبيته على جهاز.
- هذه الدفعة لا تضيف بيانات فنية جديدة ولا تجعل أي سجل غير معتمد منشوراً.
