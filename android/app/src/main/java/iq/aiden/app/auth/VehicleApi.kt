package iq.aiden.app.auth

import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder

data class VehicleOptions(
    val makes: List<String> = emptyList(), val models: List<String> = emptyList(),
    val years: List<String> = emptyList(), val engines: List<String> = emptyList(),
    val markets: List<String> = emptyList(), val trims: List<String> = emptyList(),
    val candidateCount: Int = 0, val status: String = ""
)

data class VehicleEcuOption(
    val ecuId: Int,
    val systemName: String,
    val moduleName: String,
    val manufacturer: String,
    val partNumber: String,
    val hardwareNumber: String,
    val softwareNumber: String
) {
    val displayLabel: String
        get() = listOf(systemName, moduleName, partNumber, hardwareNumber, softwareNumber)
            .filter { it.isNotBlank() }.joinToString(" — ")
}

class VehicleApi {
    private fun call(path: String, token: String, method: String = "GET", body: JSONObject? = null): JSONObject {
        val base = ApiConfig.baseUrl()
        val connection = (URL(base + path).openConnection() as HttpURLConnection).apply {
            requestMethod = method; connectTimeout = 12000; readTimeout = 15000
            setRequestProperty("Accept", "application/json")
            if (token.isNotBlank()) setRequestProperty("Authorization", "Bearer $token")
            if (body != null) { doOutput = true; setRequestProperty("Content-Type", "application/json; charset=utf-8") }
        }
        return try {
            if (body != null) connection.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
            val code = connection.responseCode
            val stream = if (code in 200..299) connection.inputStream else connection.errorStream
            val json = runCatching { JSONObject(stream?.bufferedReader()?.use { it.readText() }.orEmpty()) }.getOrElse { JSONObject() }
            if (code !in 200..299) throw ApiFailure(code, json.optString("detail").ifBlank { "تعذر إكمال الطلب ($code)" })
            json
        } finally { connection.disconnect() }
    }

    fun options(token: String, make: String? = null, model: String? = null, year: String? = null,
                engine: String? = null, market: String? = null): VehicleOptions {
        val q = mutableListOf<String>()
        fun add(k: String, v: String?) { if (!v.isNullOrBlank()) q += "$k=${URLEncoder.encode(v, "UTF-8")}" }
        add("make", make); add("model", model); add("year", year); add("engine_code", engine); add("market_code", market)
        val json = call("/v1/vehicle/options" + if (q.isEmpty()) "" else "?" + q.joinToString("&"), token)
        val o = json.optJSONObject("options") ?: JSONObject()
        fun values(key: String) = o.optJSONArray(key)?.let { a -> (0 until a.length()).map { a.optString(it) } } ?: emptyList()
        return VehicleOptions(values("makes"), values("models"), values("years"), values("engines"),
            values("markets"), values("trims"), json.optInt("candidate_count"), json.optString("status"))
    }

    fun resolve(token: String, make: String, model: String, year: String, engine: String, market: String,
                trim: String?, ecuId: Int? = null): JSONObject {
        val body = JSONObject().put("make", make).put("model", model).put("year", year.toInt())
            .put("engine_code", engine).put("market_code", market)
        if (!trim.isNullOrBlank()) body.put("trim_name", trim)
        if (ecuId != null) body.put("ecu_id", ecuId)
        return call("/v1/vehicle/resolve", token, "POST", body)
    }

    fun ecuOptions(result: JSONObject): List<VehicleEcuOption> {
        val array = result.optJSONArray("ecu_options") ?: return emptyList()
        return (0 until array.length()).mapNotNull { index ->
            val item = array.optJSONObject(index) ?: return@mapNotNull null
            val id = item.optInt("ecu_id", 0)
            if (id <= 0) return@mapNotNull null
            VehicleEcuOption(id, item.optString("system_name"), item.optString("module_name"),
                item.optString("manufacturer"), item.optString("part_number"),
                item.optString("hardware_number"), item.optString("software_number"))
        }
    }
}
