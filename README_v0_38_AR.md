# AIDEN v0.38.0 — تحسين موثوقية التخزين دون إنترنت

## التغيير
- أصبح التخزين المحلي لنتائج DTC والفيوزات والريليات يقبل فقط الرد الذي يحمل `status = matched` ويحتوي مصفوفة `results` غير فارغة، وكل عناصرها كائنات JSON.
- الردود مثل `no_approved_data` و`no_approved_vehicle_fitment` و`vehicle_not_uniquely_resolved` و`ecu_required` لا تُخزّن كمرجع Offline.
- أضيف الفحص نفسه عند قراءة الكاش؛ لذلك لا تُعرض السجلات القديمة غير المطابقة التي ربما خُزّنت في إصدارات سابقة.
- لم تتغير سياسة انتهاء الصلاحية (30 يوماً) أو الحد الأقصى (500 سجل) أو مفاتيح الكاش المقيدة بالمركبة.

## أساس القرار
عقد backend الحالي يرجع `status = matched` عند وجود نتائج منشورة/معتمدة، ويرجع حالات مستقلة عند غياب المطابقة أو البيانات. الفحص هنا يحمي من تخزين الردود غير الإيجابية، ولا يضيف بيانات فنية أو يخمّنها.

## التحقق
شغّل:
`python -m pytest -q test_offline_cache_approved_payload_v0_38.py test_offline_cache_key_v0_37.py test_api_config_validation_v0_36.py test_vehicle_selector_stale_filter_regression.py`
ثم اختبارات backend من مجلد `backend` باستخدام `PYTHONPATH=.`.

لم يتم بناء APK أو إجراء Kotlin/Gradle compilation أو اختبار فعلي على الهاتف في هذه البيئة.
