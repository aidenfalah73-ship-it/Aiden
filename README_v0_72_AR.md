# AIDEN v0.72

إصدار لتحسين تدقيق مصدر المخططات الكهربائية. كل عنصر داخل `circuits[].connections[]` يُعامل كسجل مستقل، ويتطلب موضع مصدر وحالة مراجعة صريحة.

تشغيل التقرير:
`python catalog_readiness_audit_v0_72.py --output DATA_READINESS_AUDIT_v0_72.json`

اختبار المهمة:
`pytest -q test_catalog_nested_provenance_v0_72.py`

لا يعتمد هذا الإصدار أو ينشر بيانات تلقائياً.
