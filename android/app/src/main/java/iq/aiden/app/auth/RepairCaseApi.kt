package iq.aiden.app.auth

import org.json.JSONArray
import org.json.JSONObject
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL

/** Authenticated repair-case API client. Never invents a fallback server URL. */
data class RepairCaseItem(
    val id: String,
    val status: String,
    val symptoms: String,
    val vehicle: String,
    val updatedAt: Long
)

class RepairCaseApi {
    private fun request(token: String, path: String, method: String = "GET", body: JSONObject? = null): JSONObject {
        val base = ApiConfig.baseUrl()
        val c = URL(base + path).openConnection() as HttpURLConnection
        try {
            c.requestMethod = method
            c.connectTimeout = 12000
            c.readTimeout = 18000
            c.setRequestProperty("Accept", "application/json")
            c.setRequestProperty("Authorization", "Bearer $token")
            if (body != null) {
                c.setRequestProperty("Content-Type", "application/json; charset=utf-8")
                c.doOutput = true
                c.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
            }
            val code = c.responseCode
            val stream = if (code in 200..299) c.inputStream else c.errorStream
            val raw = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
            val json = runCatching { JSONObject(raw) }.getOrElse { JSONObject() }
            if (code !in 200..299) throw ApiFailure(code, json.optString("detail").ifBlank { "تعذر تنفيذ العملية ($code)" })
            return json
        } finally { c.disconnect() }
    }

    fun list(token: String): List<RepairCaseItem> {
        val arr = request(token, "/v1/repair-cases?limit=50&offset=0").optJSONArray("items") ?: JSONArray()
        return (0 until arr.length()).mapNotNull { i -> arr.optJSONObject(i)?.let(::toItem) }
    }

    fun create(token: String, make: String, model: String, year: Int, engine: String,
               market: String, trim: String?, symptoms: String, odometer: Long?): RepairCaseItem {
        val vehicle = JSONObject().put("make", make).put("model", model).put("year", year)
            .put("engine_code", engine).put("market_code", market)
        if (!trim.isNullOrBlank()) vehicle.put("trim_name", trim)
        val body = JSONObject().put("vehicle_identity", vehicle).put("reported_symptoms", symptoms)
        if (odometer != null) body.put("odometer_km", odometer)
        return toItem(request(token, "/v1/repair-cases", "POST", body))
    }

    fun report(token: String, id: String): JSONObject = request(token, "/v1/repair-cases/$id/report")

    fun addDtc(token: String, id: String, code: String) = request(token, "/v1/repair-cases/$id/dtcs", "POST", JSONObject().put("code", code).put("status", "current"))
    fun addMeasurement(token: String, id: String, name: String, value: String, unit: String?) = request(token,
        "/v1/repair-cases/$id/measurements", "POST", JSONObject().put("name", name).put("value", value).put("unit", unit ?: JSONObject.NULL))
    fun addAction(token: String, id: String, description: String) = request(token,
        "/v1/repair-cases/$id/actions", "POST", JSONObject().put("action_type", "repair").put("description", description))
    fun addVerification(token: String, id: String, result: String, details: String) = request(token,
        "/v1/repair-cases/$id/verifications", "POST", JSONObject().put("verification_type", "other").put("result", result).put("details", details))
    fun transition(token: String, id: String, target: String) = request(token,
        "/v1/repair-cases/$id/transition", "POST", JSONObject().put("target_status", target))

    private fun toItem(o: JSONObject): RepairCaseItem {
        val v = o.optJSONObject("vehicle_identity") ?: JSONObject()
        val vehicle = listOf(v.optString("make"), v.optString("model"), v.optString("year"), v.optString("engine_code"))
            .filter { it.isNotBlank() }.joinToString(" ")
        return RepairCaseItem(o.optString("case_id"), o.optString("case_status"),
            o.optString("reported_symptoms"), vehicle, o.optLong("updated_at"))
    }
}
