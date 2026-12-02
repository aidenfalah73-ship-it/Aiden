# AIDEN v0.79

دفعة Backend لإدارة مراجعة أدلة انطباق المركبات.

## المسارات

- `POST /v1/admin/vehicle-fitment-evidence` — تسجيل دليل جديد بحالة انتظار المراجعة.
- `GET /v1/admin/vehicle-fitment-evidence/review-queue` — طابور مراجعة مع تصفية وترقيم صفحي.
- `GET /v1/admin/vehicle-fitment-evidence/{evidence_id}` — تفاصيل الدليل.
- `POST /v1/admin/vehicle-fitment-evidence/{evidence_id}/approve` — اعتماد مستقل.
- `POST /v1/admin/vehicle-fitment-evidence/{evidence_id}/reject` — رفض مع سبب.
- `POST /v1/admin/vehicle-fitment-evidence/{evidence_id}/withdraw` — سحب دليل معتمد.

كل المسارات الإدارية تتطلب حساب مسؤول نشط. يجب أن يكون سبب القرار واضحاً (8 أحرف على الأقل). لا يسمح لصاحب الدليل بمراجعته بنفسه.

**مهم:** اعتماد دليل الانطباق لا يعني تلقائياً السماح بعرض بيانات DTC أو الفيوزات أو المخططات. تظل البيانات الفنية محجوبة إلى حين ربط كل مجموعة بيانات بدليلها ومصدرها المطابقين.

Migration: `migrations_016_vehicle_fitment_evidence_withdrawal.sql`  
اختبارات: `backend/tests/test_vehicle_fitment_evidence_review_v079.py`
