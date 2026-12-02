# AIDEN v0.64 — تقرير العمل الفعلي

## الإنجاز
- إضافة `WithdrawalSyncClient.kt` لقراءة `GET /v1/catalog/withdrawals` باستخدام Bearer token وHTTPS الذي تفرضه ApiConfig.
- دعم الصفحات المتتابعة بحجم 100 حدث، والتحقق من next_cursor وserver_cursor واتساق has_more.
- ربط العميل ببدء جلسة لوحة التحكم: تتم مزامنة السحب قبل تحميل خيارات السيارة.
- عند HTTP 409: تنفيذ إعادة مزامنة صريحة مرة واحدة؛ تُمسح جميع ذاكرات البيانات الفنية وسجل الأحداث ويُعاد المؤشر إلى صفر داخل معاملة، ثم يعاد تشغيل التغذية من البداية.
- عند فشل الشبكة لا يتقدم المؤشر، وتظهر رسالة تحذير بشأن احتمال تقادم البيانات المحلية.
- رفع versionCode إلى 64 وversionName إلى 0.64.0.

## التحقق الفعلي
- 20 اختبار pytest ناجحاً (5 اختبارات جديدة، 5 اختبارات cache سابقة، و10 اختبارات Backend للسحب).
- ترجمة `WithdrawalSyncClient.kt` منفرداً باستخدام kotlinc مع stubs اختبارية لـ Android/JSON/Cache؛ نجحت مع تحذير Java deprecated لـ URL(String).
- لم تُنفذ ترجمة Android الكاملة أو Gradle؛ لا يوجد Gradle executable/wrapper في الحزمة ولا Android SDK متاح في هذه البيئة.
- لم يُنشر الخادم ولم يُختبر اتصال حي بهاتف حقيقي.

## الملفات المعدلة/المضافة
- `android/app/src/main/java/iq/aiden/app/auth/WithdrawalSyncClient.kt` (جديد)
- `android/app/src/main/java/iq/aiden/app/auth/DtcOfflineCache.kt` (إضافة resetForWithdrawalResync)
- `android/app/src/main/java/iq/aiden/app/MainActivity.kt` (تشغيل المزامنة عند تسجيل الدخول وعرض الحالة)
- `android/app/build.gradle.kts` (إصدار 0.64.0)
- `CATALOG_WITHDRAWAL_ANDROID_CONTRACT_v0_64.json` (جديد)
- `test_android_withdrawal_sync_client_v0_64.py` (جديد)

## قيود مهمة
- مزامنة السحب تعمل عند بدء جلسة لوحة التحكم فقط؛ لا يوجد polling دوري أو WorkManager بعد.
- إذا فشلت المزامنة، تعرض الواجهة تحذيراً لكن لا تمنع كل أقسام البحث؛ يجب عدم الاعتماد على نتائج offline إلى أن تنجح المزامنة.
- استعادة 409 تفترض أن سجل أحداث السحب على الخادم كامل ومتاح من cursor=0.
- لم تتغير أي قيمة فنية خاصة بسيارة أو DTC أو فيوز أو حساس أو pinout.
