# AIDEN v0.68

استكمال توثيق المصدر ونطاق التطبيق لمجموعة Toyota Corolla T-SB-0009-23.

- DTC: 3 سجلات، جميعها pending_review مع مصدر PDF p.3.
- Vehicle scopes: 3 تكوينات Corolla (2018/2019 2ZR و2020 M20)، سوق USA، موثقة من PDF p.1.
- Fitments: 9 روابط DTC/vehicle، موثقة بصفحتَي التطبيق والأكواد.
- لا توجد موافقات آلية ولا قيم فنية جديدة.
- صفحة 6 لا تسرد مرجع فحص الضغط لنسخ Corolla في هذه المجموعة؛ يلزم دليل Toyota TIS المطابق للـVIN قبل عرض خطوات القياس.

تشغيل الاختبارات:
```bash
pytest -q test_catalog_readiness_audit_v0_67.py test_corolla_tsb_provenance_v0_68.py
python catalog_readiness_audit_v0_67.py --output DATA_READINESS_AUDIT_v0_68.json
```

المصدر: https://static.nhtsa.gov/odi/tsbs/2023/MC-10235216-9999.pdf
