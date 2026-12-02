# AIDEN v0.12 — واجهة خيارات تعريف السيارة

## الهدف
توفير خيارات متدرجة لواجهة اختيار السيارة من سجلات قاعدة AIDEN، بدلاً من الاعتماد على كتابة حرة قد تنتج اختلافات إملائية أو تعريفاً غير مطابق.

## المسار
`GET /v1/vehicle/options`

المصادقة: `Authorization: Bearer <access_token>` لحساب نشط.

### معاملات اختيارية
- `make`: الشركة.
- `model`: الموديل.
- `year`: سنة الصنع (1950–2100).
- `engine_code`: رمز المحرك.
- `market_code`: السوق.
- `trim_name`: الفئة.
- `include_pending=true`: للمراجعة الداخلية فقط؛ يتطلب دور `admin`.

تعيد الاستجابة قوائم متدرجة: `makes`, `models`, `years`, `engines`, `markets`, `trims`. كل قائمة تُحسب مع بقية المرشحات، مع تجاهل مرشح الحقل نفسه حتى تبقى بدائل ذلك الحقل قابلة للاختيار.

`candidate_count` يبين عدد تهيئات المركبة التي تطابق كل المرشحات الحالية. `requires_trim_choice` ينبه عند وجود أكثر من فئة مطابقة وعدم اختيار فئة. بعد اختيار الحقول الخمسة الأساسية، يجب استدعاء `POST /v1/vehicle/resolve`؛ خيارات هذا المسار لا تمنح إذناً لعرض بيانات فنية.

## سياسة النشر
- الحساب العادي والفني يرى `record_state='approved'` فقط.
- `include_pending=true` محجوز للمدير، ويشمل `approved`, `pending_review`, `draft` لأغراض المراجعة فقط.
- `technical_data_allowed` يبقى `false` في هذا المسار.
- لا تعرض الاستجابة أرقام فيوز أو أطراف أو قيم فحص أو مواقع قطع.
- جميع قيم المرشحات تمر عبر placeholders في SQLite؛ لا تُدمج قيم المستخدم داخل SQL.

## أمثلة

طلب خيارات الشركة والموديل:

```http
GET /v1/vehicle/options
Authorization: Bearer <access_token>
```

طلب خيارات المحرك والفئة لسيارة معينة:

```http
GET /v1/vehicle/options?make=Toyota&model=Corolla&year=2018
Authorization: Bearer <access_token>
```

مراجعة سجلات غير منشورة (مدير فقط):

```http
GET /v1/vehicle/options?make=Toyota&include_pending=true
Authorization: Bearer <admin_access_token>
```

## حالة قاعدة البيانات الحالية
في نسخة المرجع v0.1 التي اختُبرت لهذه الدفعة توجد 11 تهيئة مركبة، وجميعها `pending_review`، ولا توجد تهيئة `approved`. لذلك سيرى المستخدم العادي حالياً قائمة مركبات فارغة، بينما يستطيع المدير رؤية السجلات للمراجعة. لم تُنشر أي تهيئة تلقائياً.

## الاختبارات
أضيفت ستة اختبارات API تغطي المصادقة، عزل السجلات غير المنشورة، التصفية المتدرجة، التباس الفئات، صلاحية المدير، منع حقن SQL، والتحقق من السنة.

## مصادر التنفيذ
- FastAPI Request Parameters / Query: https://fastapi.tiangolo.com/reference/parameters/
- Python `sqlite3` parameter substitution: https://docs.python.org/3/library/sqlite3.html
