# AIDEN v0.9 — نظام الحسابات وتسجيل الدخول

## حالة التنفيذ
هذه الدفعة تضيف نموذج حسابات فعلياً إلى Backend التجريبي، ولا تعني أن تطبيق Android أو شاشة الدخول قد بُنيا بعد.

## الأدوار
- `admin`: تفعيل الحسابات وتغيير الأدوار وإدارة النظام.
- `technician`: استخدام وظائف التشخيص وإرسال مقترحات تصحيح فني.
- `standard_user`: قراءة الوظائف المتاحة لحسابه؛ لا يستطيع تعديل البيانات الفنية.

كل تسجيل جديد يُنشأ بدور `standard_user` وحالة `pending_approval`. لا يقبل تسجيل الدخول حتى يفعّله مسؤول. لا يمكن للعميل اختيار دوره أثناء التسجيل.

## تدفق API
1. `POST /v1/auth/register` — إنشاء حساب معلّق.
2. `POST /v1/auth/login` — البريد أو اسم المستخدم وكلمة المرور؛ يعيد Access JWT قصير العمر وRefresh Token عشوائياً.
3. `POST /v1/auth/refresh` — تدوير Refresh Token وإبطال السابق.
4. `POST /v1/auth/logout` — إبطال جلسة Refresh المحددة.
5. `GET /v1/auth/me` — معلومات الحساب الحالي.
6. `POST /v1/admin/users/{user_id}/activate` — تفعيل الحساب، للمدير فقط.
7. `PUT /v1/admin/users/{user_id}/role` — تغيير الدور وإبطال الجلسات القديمة، للمدير فقط.

## الضوابط المنفذة
- كلمات المرور تُخزّن بصيغة Argon2id عبر `argon2-cffi` بإعداد `m=19456 KiB, t=2, p=1`، ولا تُخزّن كنص صريح.
- Access JWT بخوارزمية HS256 محددة في الخادم، مع تحقق issuer/audience/expiry/token version وربط الرمز بجلسة Refresh محددة. مدة افتراضية 15 دقيقة.
- Refresh Token عشوائي 384-bit؛ يخزّن الخادم SHA-256 hash فقط، ومدته الافتراضية 30 يوماً.
- تدوير Refresh Token في كل استخدام. إعادة استخدام رمز سبق إبطاله تؤدي إلى إبطال جلسات المستخدم ورفع token_version. تسجيل الخروج يبطل جلسة الرمز الحالي فوراً، بما فيها Access Token المرتبط بها.
- حالة الحساب والدور وtoken_version تُراجع من قاعدة البيانات عند كل طلب محمي.
- التسجيل لا يسمح بتعيين الدور، والمستخدم المعلّق أو الموقوف لا يحصل على جلسة.
- مفاتيح JWT وOpenAI تبقى في متغيرات بيئة الخادم، ولا تُضمّن في APK.
- كل حساب/تسجيل/تغيير دور/نشاط جلسة يُسجل في `auth_audit_events`.

## إعداد قاعدة البيانات
طبّق `migrations_007_auth_accounts.sql` بعد migrations 001–006 على قاعدة v0.8.

## تهيئة أول مدير
اضبط `AIDEN_DB_PATH` و`AIDEN_BOOTSTRAP_ADMIN_EMAIL` و`AIDEN_BOOTSTRAP_ADMIN_PASSWORD` في بيئة الخادم، ثم نفّذ:

```bash
python backend/bootstrap_admin.py
```

السكريبت لا يستبدل مديراً موجوداً. احذف متغير كلمة مرور التهيئة من بيئة التشغيل بعد إنشاء المدير.

## متطلبات تشغيل إضافية
أضف `argon2-cffi` و`PyJWT` إلى requirements. اضبط `AIDEN_JWT_SECRET` بقيمة عشوائية لا تقل عن 32 بايت. لا تشغّل الإنتاج دون HTTPS/TLS.

## حدود معروفة قبل الإنتاج
- محددات المحاولات الحالية داخل ذاكرة عملية واحدة؛ يجب نقلها إلى Redis أو مخزن مشترك عند تعدد العمال/الخوادم.
- موافقة الحسابات حالياً يدوية عبر مسؤول؛ لم يُربط بريد تحقق أو استعادة كلمة المرور بعد.
- قاعدة SQLite مناسبة للاختبار المحلي فقط؛ يلزم PostgreSQL أو قاعدة مُدارة للإنتاج والتزامن العالي.
- لا توجد بعد بوابة دفع أو تحقق اشتراك فعلي. الدور لا يعني تلقائياً وجود اشتراك مدفوع.
- تخزين رموز الجلسة في Android يجب أن يستخدم Android Keystore/EncryptedSharedPreferences أو حلّاً معتمداً، مع عدم تخزين كلمة المرور.
- يجب ضبط CORS وTLS ونسخ احتياطية ومراقبة وأسرار مُدارة قبل النشر العام.

## مراجع أمنية
- OWASP Password Storage Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
- RFC 9700, OAuth 2.0 Security Best Current Practice, §4.14: https://www.rfc-editor.org/rfc/rfc9700.html
- OWASP JSON Web Token Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_for_Java_Cheat_Sheet.html
