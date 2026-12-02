# دليل بناء Android — AIDEN v0.89

## إعداد البناء المثبّت في المشروع

- Android Gradle Plugin: `8.7.3`
- Gradle: `8.9` (الحد الأدنى المطلوب لسلسلة AGP 8.7)
- JDK: `17`
- `compileSdk`: `35`
- Android SDK Platform: `35`
- Android Build Tools: `34.0.0` (الإعداد الافتراضي لسلسلة AGP 8.7)
- Kotlin Android / Compose plugins: `2.0.21`

تم اختيار Gradle 8.9 لأن جدول Android الرسمي يحدد Gradle 8.9 كحد أدنى لـ AGP 8.7، كما أن ملاحظات AGP 8.7 تحدد JDK 17 وتعلن دعم API 35. راجع الروابط الرسمية في نهاية هذا الملف.

## المسار الموصى به: GitHub Actions

أضيف سير عمل في:

`.github/workflows/android-debug-apk.yml`

بعد رفع مجلد المشروع إلى مستودع GitHub، شغّل workflow المسمى **AIDEN Android Debug APK** من تبويب Actions باستخدام `workflow_dispatch`، أو ادفع تغييراً ضمن `android/**` على فرع `main` أو `master`.

الـ workflow يثبت JDK 17 وAndroid SDK Platform 35 وBuild Tools 34.0.0 وGradle 8.9، ثم ينفذ:

`gradle --no-daemon --stacktrace --warning-mode all -p android :app:assembleDebug`

عند النجاح يرفع الملف `app-debug.apk` كـ Artifact باسم `AIDEN-v0.89.0-debug-apk` لمدة 14 يوماً. هذه آلية إعداد فقط؛ لم تُشغّل من هذه البيئة لأن المشروع لم يُرفع إلى GitHub ولم تتوفر بيئة Android SDK/Gradle محلية هنا.

## البناء المحلي على Windows

يوجد فاحص/مشغّل:

`android/build_debug_win.bat`

يتطلب JDK 17 وGradle 8.9 وAndroid SDK Platform 35 وBuild Tools 34.0.0، مع ضبط `ANDROID_SDK_ROOT` أو `ANDROID_HOME`.

**تنبيه Windows 7:** توثيق Gradle الحالي يدرج Windows 10 وWindows 11 ضمن المنصات المدعومة، ولا يدرج Windows 7. لذلك لا أضمن نجاح Gradle 8.9 على حاسبتك الحالية حتى لو توفرت بقية المتطلبات. السكربت يصدر تحذيراً ولا يخفي هذه المحدودية. المسار الموصى به للبناء هو GitHub Actions أو جهاز Windows 10/11/Linux مدعوم.

## إعداد عنوان API

يظل `AIDEN_API_BASE_URL` فارغاً افتراضياً عمداً؛ لم يتم اختراع عنوان خادم. بعد نشر Backend على HTTPS، يمكن تمرير العنوان أثناء البناء هكذا:

`gradle -p android :app:assembleDebug -PAIDEN_API_BASE_URL=https://YOUR-REAL-HOST`

لا تضع كلمات مرور أو مفاتيح API أو أسرار الخادم داخل ملف Gradle أو التطبيق.

## ما لم يحدث بعد

- لم يُنتج APK في هذه النسخة.
- لم يُشغّل GitHub Actions؛ يتطلب مستودعاً فعلياً ورفع المشروع إليه.
- لم يُختبر APK على هاتف أو محاكي.
- لم يُنشر Backend ولم يُضبط عنوان API حي.

## المراجع الرسمية

- Android Gradle Plugin compatibility: https://developer.android.com/build/releases/about-agp
- AGP 8.7 release notes: https://developer.android.com/build/releases/agp-8-7-0-release-notes
- Android build JDK requirements: https://developer.android.com/build/jdks
- Gradle platform compatibility: https://docs.gradle.org/current/userguide/compatibility.html
- Gradle 8.9 binary distribution: https://services.gradle.org/distributions/gradle-8.9-bin.zip
- Gradle official checksums: https://gradle.org/release-checksums/
