package iq.aiden.app.auth

import iq.aiden.app.BuildConfig
import java.io.IOException
import java.net.URI

internal class ApiConfigurationException(message: String) : IOException(message)

/** Central API endpoint validation. A real HTTPS host must be supplied at build time. */
internal object ApiConfig {
    fun baseUrl(): String {
        val base = BuildConfig.API_BASE_URL.trim().trimEnd('/')
        if (base.isBlank()) throw ApiConfigurationException(
            "عنوان خادم AIDEN غير مضبوط. البيانات المحفوظة محلياً فقط يمكن عرضها دون اتصال."
        )
        val uri = try { URI(base) } catch (_: Exception) {
            throw ApiConfigurationException("عنوان خادم AIDEN غير صالح. تحقق من كتابة الرابط.")
        }
        if (!uri.scheme.equals("https", ignoreCase = true)) throw ApiConfigurationException(
            "عنوان خادم AIDEN يجب أن يستخدم HTTPS"
        )
        if (uri.host.isNullOrBlank() || uri.rawUserInfo != null || uri.rawQuery != null || uri.rawFragment != null) {
            throw ApiConfigurationException("عنوان خادم AIDEN يجب أن يحتوي اسم نطاق صالحاً دون بيانات دخول أو معاملات إضافية.")
        }
        if (uri.host.equals("example.invalid", ignoreCase = true)) throw ApiConfigurationException(
            "عنوان الخادم تجريبي وغير صالح. أدخل عنوان API الحقيقي."
        )
        return base
    }
}
