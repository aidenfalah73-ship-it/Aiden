# AIDEN v0.9 — دفعة نظام الحسابات والصلاحيات

## ما أُضيف فعلياً
- Migration 007: جداول الحسابات، جلسات Refresh، وسجل تدقيق المصادقة.
- Endpoints للتسجيل وتسجيل الدخول وتدوير الجلسات والخروج وقراءة الحساب.
- صلاحيات admin / technician / standard_user.
- تفعيل الحسابات وتغيير الأدوار من مسارات Admin محمية.
- Argon2id لكلمات المرور، وAccess JWT قصير العمر، وRefresh Token عشوائي مخزّن كـ hash.
- حماية إعادة استخدام Refresh Token وإبطال جلسات المستخدم عند اكتشاف إعادة الاستخدام.
- ربط حماية مسارات البيانات الحالية بحسابات JWT؛ رمز الخدمة القديم لا يعمل إلا إذا فُعّل صراحةً للاختبار الداخلي.
- حماية اقتراحات التصحيح بحيث لا يرسلها إلا فني أو مدير.

## الاختبار
- Backend: 21 اختباراً ناجحاً من 21.
- Migration 007: 3/3 اختبارات ناجحة، بما فيها idempotency والقيود والـ foreign keys.
- تشمل الاختبارات التسجيل المعلّق، تفعيل المدير، تسجيل الدخول، قراءة الحساب، تدوير Refresh، كشف إعادة الاستخدام، رفض صلاحيات المستخدم العادي، ورفض العمل عند غياب سر JWT.
- تم الحفاظ على اختبارات مساعد الذكاء الاصطناعي وسلامة بيانات الأعطال السابقة.

## ما لم يُنجز بعد
- لم يُنشأ مشروع Android أو واجهة تسجيل الدخول الفعلية في هذه الدفعة.
- لم يُربط البريد الإلكتروني للتحقق أو إعادة تعيين كلمة المرور.
- لم يُنفّذ نظام الدفع/الاشتراكات.
- لم تُنشر خدمة Backend على خادم عام ولم يُضبط نطاق أو TLS.
- لم يُبنَ APK ولم يُختبر تثبيته.

## الترقية من v0.8
1. خذ نسخة احتياطية من قاعدة البيانات.
2. طبّق `migrations_007_auth_accounts.sql` بعد migrations 001–006.
3. ثبّت متطلبات `backend/requirements.txt`.
4. اضبط `AIDEN_JWT_SECRET` وIssuer/Audience على الخادم.
5. أنشئ أول مدير من خلال `backend/bootstrap_admin.py` باستخدام متغيرات بيئة مؤقتة.
6. لا تفعّل `AIDEN_ALLOW_SERVICE_TOKEN` في الإنتاج.
7. شغّل الاختبارات من مجلد `backend`:

```bash
python -m unittest discover -s tests -v
```

## الأمن والإنتاج
- يلزم HTTPS/TLS، أسرار مُدارة، CORS محدد، نسخ احتياطي، ومراقبة.
- محدد المحاولات الحالي داخل ذاكرة عملية واحدة؛ يلزم Redis/مخزن مشترك قبل التوسع إلى أكثر من عامل أو خادم.
- SQLite للمرجع المحلي والاختبار فقط؛ قاعدة مُدارة مثل PostgreSQL مطلوبة للإنتاج متعدد المستخدمين.
- تطبيق Android يجب أن يحفظ Refresh Token داخل Android Keystore أو مخزن مشفر موثوق، وألا يخزن كلمة المرور.
- العمل دون إنترنت يقتصر على البيانات الموثقة المخزنة محلياً وفق آخر صلاحية متحققة؛ لا تسجيل دخول جديد ولا AI ولا مزامنة ولا إرسال تصحيحات دون اتصال.

## المصادر الأمنية
- OWASP Password Storage Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
- RFC 9700: https://www.rfc-editor.org/rfc/rfc9700.html
- OWASP JWT Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_for_Java_Cheat_Sheet.html

## إضافة v0.10 — Android login scaffold
- تمت إضافة مشروع Android أصلي Kotlin/Jetpack Compose ضمن `android/`.
- شاشة تسجيل الدخول والتسجيل مرتبطة بعقود Backend الحالية.
- تخزين Refresh Token مشفر باستخدام Android Keystore AES-GCM.
- HTTPS فقط، وCleartext وAndroid Backup معطلان.
- تحقق ساكن 12/12، واختبارات Backend 21/21، وMigration 007 3/3.
- لا يوجد APK حتى الآن: بيئة التطوير الحالية لا تحتوي Android SDK أو Gradle executable/Wrapper. كما أن API host ما زال placeholder حتى نشر Backend فعلي.
- التفاصيل في `ANDROID_APP_v0_10_AR.md`.
