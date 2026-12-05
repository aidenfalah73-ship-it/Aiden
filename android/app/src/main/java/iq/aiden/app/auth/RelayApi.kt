package iq.aiden.app.auth

import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

data class RelayRecord(
    val boxName: String, val locationType: String, val position: String,
    val relayNumber: String, val function: String, val physicalNote: String,
    val confidence: String, val sourceTitle: String, val publisher: String, val sourceUrl: String
)
data class RelayLookupResult(val status: String, val note: String, val relays: List<RelayRecord>, val offline: Boolean = false)

class RelayApi(context: android.content.Context) {
    private val cache = DtcOfflineCache(context.applicationContext)

    private fun key(vararg parts: String): String = OfflineCacheKey.of(*parts)

    private fun parse(json: JSONObject, offline: Boolean = false): RelayLookupResult {
        val arr = json.optJSONArray("results") ?: JSONArray()
        val rows = (0 until arr.length()).mapNotNull { i -> arr.optJSONObject(i)?.let { r -> RelayRecord(r.optString("box_name"), r.optString("location_type"), r.optString("position_label"),
                    r.optString("relay_number"), r.optString("relay_function"), r.optString("physical_note"),
                    r.optString("confidence"), r.optString("source_title"), r.optString("publisher"), r.optString("source_url")) } }
        return RelayLookupResult(json.optString("status"), json.optString("note"), rows, offline)
    }

    fun lookup(token: String, make: String, model: String, year: String, engine: String,
               market: String, trim: String?, locationType: String? = null): RelayLookupResult {
        val body = JSONObject().put("make", make).put("model", model).put("year", year.toInt())
            .put("engine_code", engine).put("market_code", market)
        if (!trim.isNullOrBlank()) body.put("trim_name", trim)
        if (!locationType.isNullOrBlank()) body.put("location_type", locationType)
        val cacheKey = key("relays/lookup", make, model, year, engine, market, trim.orEmpty(), locationType.orEmpty())
        val base = try { ApiConfig.baseUrl() } catch (e: java.io.IOException) {
            val cached = cache.getComponent(cacheKey)?.takeIf(::isApprovedCachePayload) ?: throw e
            val cachedJson = runCatching { JSONObject(cached) }.getOrElse { throw e }
            return parse(cachedJson, offline = true)
        }
        val c = URL("$base/v1/relays/lookup").openConnection() as HttpURLConnection
        try {
            c.requestMethod = "POST"; c.connectTimeout = 12000; c.readTimeout = 18000
            c.setRequestProperty("Accept", "application/json")
            if (token.isNotBlank()) c.setRequestProperty("Authorization", "Bearer $token")
            c.setRequestProperty("Content-Type", "application/json; charset=utf-8"); c.doOutput = true
            c.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
            val code = c.responseCode
            val stream = if (code in 200..299) c.inputStream else c.errorStream
            val raw = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
            val json = runCatching { JSONObject(raw) }.getOrElse { JSONObject() }
            if (code !in 200..299) throw ApiFailure(code, json.optString("detail").ifBlank { "تعذر تحميل بيانات الريليات ($code)" })
            if (isApprovedCachePayload(raw)) cache.putComponent(cacheKey, raw)
            return parse(json)
        } catch (e: ApiFailure) {
            if (e.status < 500) throw e
            val cached = cache.getComponent(cacheKey)?.takeIf(::isApprovedCachePayload) ?: throw e
            val cachedJson = runCatching { JSONObject(cached) }.getOrElse { throw e }
            return parse(cachedJson, offline = true)
        } catch (e: java.io.IOException) {
            val cached = cache.getComponent(cacheKey)?.takeIf(::isApprovedCachePayload) ?: throw e
            val cachedJson = runCatching { JSONObject(cached) }.getOrElse { throw e }
            return parse(cachedJson, offline = true)
        } finally { c.disconnect() }
    }
}
