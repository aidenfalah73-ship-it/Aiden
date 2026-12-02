# AIDEN v0.3 — تصميم مساعد التشخيص عبر OpenAI Responses API

**الجهة:** AIDEN Project – Iraq  
**الحالة:** نموذج Backend قابل للاختبار محلياً؛ الربط الحي مع OpenAI لم يُفعّل بعد.

## 1. ما الذي أُضيف في v0.3؟

- المسار `POST /v1/assistant/diagnose`.
- لا يُستدعى النموذج إلا بعد تطابق فريد مع سجل سيارة معتمد وفق الشركة والموديل والسنة والمحرك والسوق، ومع الفئة إذا أُرسلت.
- إذا أُرسل `ecu_id` فيجب أن يكون وحدة تحكم معتمدة وتتبع نفس تهيئة السيارة.
- إذا أُرسل DTC، فلا يُرسل إلى النموذج إلا بعد وجود تعريف DTC وانطباق معتمدين على السيارة. وإذا كان الانطباق خاصاً بوحدة تحكم، يُطلب تحديد ECU أولاً.
- تُرفق مراجع قاعدة البيانات في استجابة API منفصلة عن نص المساعد.
- تعليمات المساعد تمنع اختلاق أرقام الفيوزات والأمبيرات والـ pinouts وقيم الفحص ومواقع القطع، وتمنع اعتبار DTC إثباتاً لتلف القطعة.
- استخدام OpenAI Responses API عبر HTTPS من الخادم فقط، مع `store: false`.
- حد منفصل أولي لطلبات الذكاء الاصطناعي: 10 طلبات/دقيقة لكل رمز تطبيق، ومهلة اتصال 25 ثانية.
- لا يُخزن سجل المحادثة في هذا النموذج؛ كل طلب مستقل.

## 2. تدفق الطلب والاستجابة

```mermaid
sequenceDiagram
    participant Android as تطبيق Android
    participant API as AIDEN Backend
    participant DB as قاعدة AIDEN
    participant AI as OpenAI Responses API
    Android->>API: POST /v1/assistant/diagnose + Bearer token
    API->>DB: Resolve exact approved vehicle
    alt Vehicle missing or ambiguous
        API-->>Android: vehicle_not_uniquely_resolved
    else Vehicle resolved
        API->>DB: Validate ECU and optional approved DTC fitment
        alt DTC/ECU fitment missing
            API-->>Android: no_approved_dtc_fitment / ecu_required
        else Approved context available
            API->>AI: Server-side request, approved context only, store=false
            AI-->>API: Generated diagnostic guidance
            API-->>Android: answer + vehicle + source references + safety flags
        end
    end
```

## 3. عقد الطلب

المسار: `POST /v1/assistant/diagnose`  
المصادقة الحالية: `Authorization: Bearer <access_token>` صادر من `/v1/auth/login` بعد تفعيل الحساب. الرمز المشترك القديم لا يعمل إلا عند تفعيل `AIDEN_ALLOW_SERVICE_TOKEN=true` للاختبار الداخلي.

مثال توضيحي فقط؛ ليس سجلاً فنياً حقيقياً:

```json
{
  "make": "Honda",
  "model": "Civic",
  "year": 2010,
  "engine_code": "R18A",
  "market_code": "US",
  "trim_name": "LX",
  "ecu_id": null,
  "dtc_code": "P0101",
  "question": "ما خطوات التشخيص الأولية لهذا الكود؟"
}
```

الحقول المطلوبة لتحديد السيارة: `make`, `model`, `year`, `engine_code`, `market_code`.  
`trim_name`, `ecu_id`, `dtc_code` اختيارية من ناحية العقد، لكن قد تكون لازمة للوصول إلى بيانات أدق.  
`question` مطلوب، من 4 إلى 2000 حرف.

## 4. حالات الاستجابة

| الحالة | المعنى | هل يُستدعى النموذج؟ |
|---|---|---:|
| `answered` | تم حل السيارة وتكوين سياق مرجعي معتمد | نعم |
| `vehicle_not_uniquely_resolved` | السيارة غير موجودة أو نتيجة المطابقة غير فريدة | لا |
| `ecu_required` | سجل DTC متاح لكنه خاص بوحدة تحكم ولم تُحدد | لا |
| `no_approved_dtc_fitment` | لا يوجد انطباق DTC معتمد لهذه التهيئة | لا |

في `answered` تُعاد `assistant_text`, `vehicle`, `references`, و`component_failure_proven: false`. لا تعني الاستجابة أن تشخيصاً مادياً أُجري على المركبة.

## 5. إعداد الخادم

تُضبط المتغيرات التالية في بيئة الخادم أو مدير الأسرار، لا في Android:

- `AIDEN_JWT_SECRET`: سر توقيع JWT (32 بايت على الأقل) على الخادم فقط.
- `AIDEN_JWT_ISSUER` و`AIDEN_JWT_AUDIENCE`: قيود التحقق من الرمز.
- `AIDEN_ACCESS_TOKEN_SECONDS`: عمر Access Token القصير.
- `AIDEN_REFRESH_TOKEN_SECONDS`: عمر Refresh Token الدوار.
- `AIDEN_DB_PATH`: مسار قاعدة SQLite.
- `AIDEN_RATE_LIMIT_PER_MINUTE`: حد طلبات API العام.
- `AIDEN_AI_RATE_LIMIT_PER_MINUTE`: حد طلبات AI، الافتراضي 10.
- `OPENAI_API_KEY`: مفتاح API على الخادم فقط.
- `AIDEN_OPENAI_MODEL`: اسم نموذج مفعّل في مشروع OpenAI الخاص بالمالك؛ لا يوجد افتراض لنموذج بعينه.
- `AIDEN_OPENAI_TIMEOUT_SECONDS`: مهلة الاتصال، الافتراضي 25 ثانية.

بعد ضبط المتغيرات يجب إعادة تشغيل خدمة Backend. لا تضع المفتاح في ملف `.env` مرفوع إلى Git أو داخل APK أو قاعدة بيانات العميل.

## 6. التعامل مع الانقطاع والتخزين المؤقت والمزامنة

هذه السياسات موثقة كتصميم للمرحلة التالية، وليست كلها منفذة في v0.3:

1. **عند انقطاع الإنترنت:** يستمر التطبيق في عرض قاعدة البيانات المحلية المنشورة والمعتمدة فقط. يعرض أن خدمة AI غير متاحة، ولا يستبدل ذلك بمعلومة مولّدة محلياً أو غير موثقة.
2. **إعادة المحاولة:** لا يعاد إرسال طلب AI تلقائياً بشكل متكرر. يمكن للواجهة عرض زر إعادة المحاولة بعد فشل الشبكة أو انتهاء المهلة.
3. **التخزين المؤقت:** الأولوية لتخزين بيانات المرجع المعتمدة محلياً. لا يُعتمد تخزين جواب AI حالياً. إذا أضيف لاحقاً، فيجب ربط مفتاحه ببصمة السؤال وإصدار البيانات ورقم prompt وتهيئة السيارة وECU والكود، مع مدة صلاحية قصيرة وإبطال عند صدور بيانات جديدة.
4. **مزامنة البيانات:** تُنشر حزم بيانات مرقمة عبر `dataset_releases`، وتُطبّق على العميل في معاملة ذرية بعد التحقق من التوقيع/الـ hash. لا تُزامن سجلات `draft` أو `pending_review` إلى قاعدة العميل المنشورة.
5. **اقتراحات التصحيح:** تُرسل إلى مسار المراجعة ولا تغيّر البيانات المنشورة. اعتماد التصحيح يجب أن يسجل المراجع والوقت والسبب وإصدار البيانات.

## 7. ما زال مطلوباً قبل الإنتاج

- استكمال التحقق عبر البريد واستعادة كلمة المرور وإدارة الجلسات من واجهة Android.
- نقل حدود المعدل الحالية داخل الذاكرة إلى مخزن مشترك مثل Redis حتى تعمل بصورة صحيحة مع عدة نسخ Backend.
- TLS، مدير أسرار، تدوير المفاتيح، مراقبة الاستهلاك وحدود الإنفاق.
- سجل تدقيق دائم يربط الطلب بالمستخدم وإصدار قاعدة البيانات ونسخة prompt، مع سياسة احتفاظ وخصوصية واضحة.
- اختبارات تكامل حية بعد توفير مفتاح API صالح وتحديد النموذج المسموح للمشروع.
- بناء تطبيق Android وربطه بهذا المسار؛ لا يوجد APK ضمن هذه الدفعة.

## 8. المصادر الرسمية

- OpenAI API quickstart / Responses API: https://platform.openai.com/overview — يوضح إرسال الطلب إلى `/v1/responses` واستخدام `model` و`input` من الخادم.
- OpenAI Best Practices for API Key Safety: https://help.openai.com/en/articles/5112595-best-practices-for-api-key-safety — يمنع وضع المفتاح في تطبيقات الهاتف أو البيئات العميلة ويوصي بتوجيه الطلبات عبر Backend وحفظ المفتاح في متغيرات البيئة أو مدير أسرار.

## 9. نتيجة الاختبارات في هذه الدفعة

تم تشغيل اختبارات Backend محلياً: **13/13 ناجحة**. اختبارات استدعاء النموذج تستخدم mock ولا ترسل أي طلب مدفوع إلى OpenAI. لم يتم اختبار مفتاح حقيقي أو اتصال حي بالخدمة، ولم يتم إنشاء تطبيق Android أو APK.
