# AIDEN v0.5 — حزمة نشرة فنية موثقة

**الهوية:** AIDEN Project – Iraq  
**الحالة:** بيانات أولية موثقة المصدر لكنها غير منشورة؛ جميع السجلات `pending_review`.

## ما أضيف
- نموذج منظم لنشرات الخدمة الفنية (OEM bulletins)، ونطاق كل نشرة حسب تهيئة السيارة، وروابط أكواد DTC، وإجراءات التشخيص ذات الفروع.
- إدخال نشرة GM رقم **18-NA-118، Version 2** كمثال محدود النطاق.
- تهيئات Chevrolet Cruze Gen II (VIN B) سنوات 2016–2019 بمحرك 1.4L LE2، وHolden Astra BL سنوات 2017–2019 بمحرك 1.4L LE2.
- خمسة أكواد مذكورة بالنشرة: P0101 وP0171 وP0172 وP0300 وP1101.
- فصل الوصف العام للكود عن الإجراء الفني الخاص بالنشرة، مع ثلاث خطوات/فروع تشخيصية.

## تحذير نطاق مهم
النشرة تذكر المناطق North America وAustralia وNew Zealand مجتمعة، لكنها لا تربط كل منطقة صراحةً بصف Chevrolet أو Holden. لذلك استخدمت `REGION_UNMAPPED` و`market_mapping_state='unmapped'`. لا تعرض هذه السجلات كملاءمة سوق مؤكدة قبل التحقق من VIN والسوق.

## تصنيف الأكواد
- P0101 وP0171 وP0172 وP0300 أُدرجت كأكواد عامة P0xxx.
- P1101 أُدرج ككود خاص بالشركة P1xxx، ووصفه محصور بسياق GM في النشرة.
- لم تُنسخ جداول SAE المحمية؛ حُفظت بيانات مرجعية للمواصفة فقط.

## ما لم تتم إضافته
لا تحتوي هذه الحزمة على أرقام فيوزات أو أمبيرات أو مواقع ريليات أو أطراف توصيل أو قيم جهد/مقاومة أو مواقع حساسات. النشرة لا تقدم هذه المعلومات، لذلك لم نخترعها.

## تطبيق الترحيل
على نسخة قاعدة بيانات AIDEN التي طبقت Migration 002:

```bash
sqlite3 aiden_reference_v0_1.sqlite < migrations_003_oem_bulletin_seed.sql
```

أو نفّذ الاختبارات:

```bash
python test_migration_003.py
```

## مصادر موثقة
- GM Service Bulletin 18-NA-118, Version 2, September 2020 (نسخة مستضافة على NHTSA): https://static.nhtsa.gov/odi/tsbs/2020/MC-10181671-9999.pdf
- California Air Resources Board, Mail Out MSC 99-12, 26 May 1999, pp. 15–16: https://ww2.arb.ca.gov/sites/default/files/classic/msprog/obdprog/msc99-12.pdf
- SAE J2012_202509: https://saemobilus.sae.org/standards/j2012_202509-diagnostic-trouble-code-definitions
- 40 CFR 85.2223 (2023 edition): https://www.govinfo.gov/content/pkg/CFR-2023-title40-vol22/html/CFR-2023-title40-vol22.htm

## القيود
هذه حزمة بيانات مرجعية أولية وليست قاعدة شاملة أو تطبيق Android نهائياً. لا يوجد APK جديد في هذا الإصدار.
