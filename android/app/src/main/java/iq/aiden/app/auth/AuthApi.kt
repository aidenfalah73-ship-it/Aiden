package iq.aiden.app.auth

import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest

class ApiFailure(val status: Int, override val message: String) : Exception(message)

data class LoginResult(val refreshToken: String, val accessToken: String, val displayName: String, val role: String)
data class RefreshResult(val refreshToken: String, val accessToken: String)

class AuthApi {
    private fun request(path: String, payload: JSONObject): JSONObject {
        val base = ApiConfig.baseUrl()
        val connection = (URL(base + path).openConnection() as HttpURLConnection).apply {
            requestMethod = "POST"
            connectTimeout = 12000
            readTimeout = 15000
            doOutput = true
            setRequestProperty("Content-Type", "application/json; charset=utf-8")
            setRequestProperty("Accept", "application/json")
        }
        return try {
            connection.outputStream.use { it.write(payload.toString().toByteArray(Charsets.UTF_8)) }
            val code = connection.responseCode
            val stream = if (code in 200..299) connection.inputStream else connection.errorStream
            val body = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
            val json = runCatching { JSONObject(body) }.getOrElse { JSONObject() }
            if (code !in 200..299) {
                val detail = json.optString("detail").ifBlank { "تعذر إكمال الطلب ($code)" }
                throw ApiFailure(code, detail)
            }
            json
        } finally { connection.disconnect() }
    }

    fun guestLogin(): LoginResult {
        val response = request("/v1/auth/guest", JSONObject())
        val user = response.getJSONObject("user")
        return LoginResult("", response.getString("access_token"),
            user.optString("display_name", "زائر"), user.optString("role", "guest"))
    }

    fun login(identifier: String, password: String): LoginResult {
        val response = request("/v1/auth/login", JSONObject()
            .put("identifier", identifier.trim()).put("password", password).put("device_label", "Android AIDEN"))
        val user = response.getJSONObject("user")
        return LoginResult(response.getString("refresh_token"), response.getString("access_token"), user.optString("display_name"), user.optString("role"))
    }

    /** Rotates the refresh token and returns a short-lived access token for background work. */
    fun refresh(refreshToken: String): RefreshResult {
        require(refreshToken.isNotBlank()) { "Refresh token is required" }
        // Stable for this refresh token: WorkManager retries can recover the exact
        // same rotation response if the server committed but the HTTP response was lost.
        val idempotencyKey = MessageDigest.getInstance("SHA-256")
            .digest(refreshToken.toByteArray(Charsets.UTF_8))
            .joinToString("") { "%02x".format(it) }
        val response = request("/v1/auth/refresh", JSONObject()
            .put("refresh_token", refreshToken)
            .put("idempotency_key", idempotencyKey))
        return RefreshResult(
            refreshToken = response.getString("refresh_token"),
            accessToken = response.getString("access_token")
        )
    }

    fun register(email: String, username: String, displayName: String, password: String): String {
        val body = JSONObject().put("email", email.trim()).put("display_name", displayName.trim()).put("password", password)
        if (username.isNotBlank()) body.put("username", username.trim())
        return request("/v1/auth/register", body).optString("message", "تم إرسال طلب إنشاء الحساب")
    }

    fun logout(refreshToken: String) {
        request("/v1/auth/logout", JSONObject().put("refresh_token", refreshToken))
    }
}
