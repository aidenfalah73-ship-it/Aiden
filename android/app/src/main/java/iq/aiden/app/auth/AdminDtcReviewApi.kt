package iq.aiden.app.auth

import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

/** Read-only administrator access to pending DTC catalog, fitment and diagnostic-step records. */
class AdminDtcReviewApi {
    private fun get(path: String, token: String): JSONObject {
        val base = ApiConfig.baseUrl()
        val connection = URL(base + path).openConnection() as HttpURLConnection
        try {
            connection.requestMethod = "GET"
            connection.connectTimeout = 12000
            connection.readTimeout = 18000
            connection.setRequestProperty("Accept", "application/json")
            connection.setRequestProperty("Authorization", "Bearer $token")
            val status = connection.responseCode
            val stream = if (status in 200..299) connection.inputStream else connection.errorStream
            val json = runCatching { JSONObject(stream?.bufferedReader()?.use { it.readText() }.orEmpty()) }
                .getOrElse { JSONObject() }
            if (status !in 200..299) throw ApiFailure(status, json.optString("detail").ifBlank { "تعذر تحميل مراجعة DTC ($status)" })
            return json
        } finally { connection.disconnect() }
    }

    fun queue(token: String, type: String = "all", code: String = ""): JSONArray {
        require(type in setOf("all", "catalog", "fitment", "step"))
        val query = buildString {
            append("/v1/admin/dtc/review-queue?entity_type=").append(type).append("&limit=100&offset=0")
            if (code.isNotBlank()) append("&code=").append(java.net.URLEncoder.encode(code.trim(), "UTF-8"))
        }
        return get(query, token).optJSONArray("items") ?: JSONArray()
    }

    fun detail(token: String, type: String, recordId: Int): JSONObject {
        require(type in setOf("catalog", "fitment", "step"))
        require(recordId > 0)
        return get("/v1/admin/dtc/review-queue/$type/$recordId", token)
    }

    private fun decide(token: String, type: String, recordId: Int, action: String, reason: String): JSONObject {
        require(type in setOf("catalog", "fitment", "step"))
        require(recordId > 0)
        require(action in setOf("approve", "reject"))
        require(reason.trim().length >= 8) { "سبب القرار يجب ألا يقل عن 8 أحرف" }
        val base = ApiConfig.baseUrl()
        val connection = URL("$base/v1/admin/dtc/review-queue/$type/$recordId/$action").openConnection() as HttpURLConnection
        try {
            connection.requestMethod = "POST"
            connection.connectTimeout = 12000
            connection.readTimeout = 18000
            connection.doOutput = true
            connection.setRequestProperty("Accept", "application/json")
            connection.setRequestProperty("Content-Type", "application/json; charset=utf-8")
            connection.setRequestProperty("Authorization", "Bearer $token")
            val payload = JSONObject().put("reason", reason.trim()).toString()
            connection.outputStream.use { it.write(payload.toByteArray(Charsets.UTF_8)) }
            val status = connection.responseCode
            val stream = if (status in 200..299) connection.inputStream else connection.errorStream
            val json = runCatching { JSONObject(stream?.bufferedReader()?.use { it.readText() }.orEmpty()) }
                .getOrElse { JSONObject() }
            if (status !in 200..299) throw ApiFailure(status, json.optString("detail").ifBlank { "تعذر حفظ قرار المراجعة ($status)" })
            return json
        } finally { connection.disconnect() }
    }

    fun approve(token: String, type: String, recordId: Int, reason: String): JSONObject =
        decide(token, type, recordId, "approve", reason)

    fun reject(token: String, type: String, recordId: Int, reason: String): JSONObject =
        decide(token, type, recordId, "reject", reason)
}
