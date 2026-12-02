package iq.aiden.app.auth

import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

/** Admin-only client for matching an approved DTC step with its exact approved applicability evidence. */
class AdminDtcEvidenceLinkApi {
    private fun request(path: String, token: String, method: String = "GET", payload: JSONObject? = null): JSONObject {
        val connection = URL(ApiConfig.baseUrl() + path).openConnection() as HttpURLConnection
        try {
            connection.requestMethod = method
            connection.connectTimeout = 12000
            connection.readTimeout = 18000
            connection.setRequestProperty("Accept", "application/json")
            connection.setRequestProperty("Authorization", "Bearer $token")
            if (payload != null) {
                connection.doOutput = true
                connection.setRequestProperty("Content-Type", "application/json; charset=utf-8")
                connection.outputStream.use { it.write(payload.toString().toByteArray(Charsets.UTF_8)) }
            }
            val status = connection.responseCode
            val stream = if (status in 200..299) connection.inputStream else connection.errorStream
            val result = runCatching {
                JSONObject(stream?.bufferedReader()?.use { it.readText() }.orEmpty())
            }.getOrElse { JSONObject() }
            if (status !in 200..299) {
                throw ApiFailure(status, result.optString("detail").ifBlank { "تعذر تنفيذ عملية ربط الدليل ($status)" })
            }
            return result
        } finally {
            connection.disconnect()
        }
    }

    fun candidates(token: String, code: String = ""): JSONArray {
        val query = buildString {
            append("/v1/admin/dtc/diagnostic-steps/evidence-link-candidates?limit=200&offset=0")
            if (code.isNotBlank()) append("&code=").append(java.net.URLEncoder.encode(code.trim(), "UTF-8"))
        }
        return request(query, token).optJSONArray("items") ?: JSONArray()
    }

    fun approvedEvidence(token: String, sourceId: Int): JSONArray {
        require(sourceId > 0)
        return request(
            "/v1/admin/vehicle-fitment-evidence/review-queue?review_state=approved&source_id=$sourceId&limit=200&offset=0",
            token
        ).optJSONArray("items") ?: JSONArray()
    }

    fun link(
        token: String,
        stepId: Int,
        evidenceId: Int,
        chassisCodeConfirmed: Boolean,
        diagramRevisionConfirmed: Boolean,
        reason: String
    ): JSONObject {
        require(stepId > 0 && evidenceId > 0)
        require(chassisCodeConfirmed && diagramRevisionConfirmed) {
            "يجب تأكيد رمز الشاصي وإصدار المخطط بعد مراجعة المصدر"
        }
        require(reason.trim().length >= 16) { "سبب الربط يجب ألا يقل عن 16 حرفاً" }
        val payload = JSONObject()
            .put("evidence_id", evidenceId)
            .put("chassis_code_confirmed", chassisCodeConfirmed)
            .put("diagram_revision_confirmed", diagramRevisionConfirmed)
            .put("reason", reason.trim())
        return request(
            "/v1/admin/dtc/diagnostic-steps/$stepId/evidence-link",
            token,
            method = "POST",
            payload = payload
        )
    }
}
