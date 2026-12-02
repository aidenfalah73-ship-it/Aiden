# AIDEN v0.87

نسخة تجهيز مسار بناء Android بصورة قابلة للتكرار، من دون تغيير ميزات التطبيق أو قاعدة بيانات السيارات.

## الجديد

- GitHub Actions workflow لبناء Android Debug APK على Ubuntu مع JDK 17 وGradle 8.9 وAndroid SDK Platform 35.
- رفع APK الناتج كـ Artifact عند نجاح البناء.
- سكربت Windows للتحقق من متطلبات البناء وتشغيل `assembleDebug` عند توفر JDK/Gradle/SDK المطلوب.
- توثيق صريح لحدود دعم Windows 7 ولأن APK لم يُبنَ بعد.

## ثوابت المشروع

- Android Gradle Plugin: 8.7.3
- Gradle في سير العمل: 8.9
- JDK: 17
- compileSdk: 35
- Android version: `versionCode 67`, `versionName 0.67.0`
- Backend API: 0.20.0
- Database migrations: حتى 018

## الاختبارات

- Backend pytest: 155 passed, 3 subtests passed.
- فحوصات Android pipeline الجديدة: 4/4.
- Python compileall: passed.
- YAML parsing: passed إذا توفر PyYAML في بيئة الاختبار.

## حدود هذه النسخة

- لم يتم تنفيذ GitHub Actions لأن المشروع لم يُرفع إلى مستودع GitHub.
- لم يُنفذ Android Gradle build محلياً بسبب عدم توفر Gradle وAndroid SDK في بيئة التطوير الحالية.
- لم يُنتج APK ولم يُختبر على جهاز فعلي.
- Windows 7 ليس ضمن المنصات التي يسردها توثيق Gradle الحالي كمنصات مدعومة؛ لذلك مسار البناء الموثوق هو GitHub Actions أو نظام مدعوم.
- لم تتغير أي بيانات فنية للسيارات أو DTC.

راجع `ANDROID_BUILD_GUIDE_v0_87_AR.md` للتفاصيل.
