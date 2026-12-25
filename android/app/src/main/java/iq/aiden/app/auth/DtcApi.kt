package iq.aiden.app.auth

import android.content.Context
import org.json.JSONObject
import org.json.JSONArray
import java.net.HttpURLConnection
import java.net.URL
import java.io.IOException

/** Exact-vehicle DTC lookup. The server returns approved, vehicle-fit records only. */
data class DtcStep(
    val order: Int, val procedure: String, val expected: String,
    val interpretation: String, val confidence: String,
    val sourceTitle: String, val publisher: String, val sourceUrl: String
)

data class DtcRecord(
    val code: String,
    val scope: String,
    val system: String,
    val title: String,
    val interpretation: String,
    val note: String,
    val confidence: String,
    val fitmentConfidence: String,
    val ecuId: String,
    val sourceTitle: String,
    val publisher: String,
    val sourceUrl: String,
    val fitmentSourceTitle: String,
    val fitmentSourcePublisher: String,
    val fitmentSourceUrl: String,
    val symptoms: String,
    val enableConditions: String,
    val steps: List<DtcStep>
)

data class DtcLookupResult(val status: String, val records: List<DtcRecord>, val disclaimer: String, val offline: Boolean = false)

class DtcApi(context: Context) {
    private val assets = context.applicationContext.assets
    private val catalog by lazy {
        runCatching {
            assets.open("dtc_catalog.json").bufferedReader(Charsets.UTF_8).use {
                JSONObject(it.readText()).getJSONArray("results")
            }
        }.getOrElse { JSONArray() }
    }
    // Definitions are not proof of vehicle fitment. Never label them as matched.
    private fun localGeneric(code: String): DtcLookupResult? {
        val rows = JSONArray()
        for (i in 0 until catalog.length()) {
            val row = catalog.optJSONObject(i) ?: continue
            if (row.optString("code").equals(code, ignoreCase = true) &&
                row.optString("code_scope").equals("generic", ignoreCase = true)) rows.put(row)
        }
        if (rows.length() == 0) return null
        return parseResult(JSONObject().put("status", "catalog_only").put("results", rows)
            .put("disclaimer", "تعريف عام للكود، لا يثبت انطباقه على السيارة أو تلف قطعة محددة."), offline = true)
    }
    private val cache = DtcOfflineCache(context.applicationContext)

    private fun cacheKey(vararg parts: String): String = OfflineCacheKey.of(*parts)

    private fun parseResult(json: JSONObject, offline: Boolean = false): DtcLookupResult {
        val array: JSONArray = json.optJSONArray("results") ?: JSONArray()
        val records = (0 until array.length()).mapNotNull { i -> array.optJSONObject(i)?.let { o ->
            DtcRecord(
                code = o.optString("code"), scope = o.optString("code_scope"),
                system = o.optString("system_name"), title = o.optString("title"),
                interpretation = o.optString("interpretation"), note = o.optString("note"),
                confidence = o.optString("confidence"), fitmentConfidence = o.optString("fitment_confidence"),
                ecuId = if (o.isNull("ecu_id")) "" else o.optString("ecu_id"),
                sourceTitle = o.optString("source_title"), publisher = o.optString("publisher"),
                sourceUrl = o.optString("url"),
                fitmentSourceTitle = o.optJSONObject("fitment_source")?.optString("title").orEmpty(),
                fitmentSourcePublisher = o.optJSONObject("fitment_source")?.optString("publisher").orEmpty(),
                fitmentSourceUrl = o.optJSONObject("fitment_source")?.optString("url").orEmpty(),
                symptoms = o.optString("symptoms_note"), enableConditions = o.optString("enable_conditions"),
                steps = (o.optJSONArray("diagnostic_steps") ?: JSONArray()).let { steps ->
                    (0 until steps.length()).mapNotNull { index -> steps.optJSONObject(index)?.let { step ->
                        DtcStep(step.optInt("step_order"), step.optString("procedure_text"),
                            step.optString("expected_result"), step.optString("interpretation"),
                            step.optString("confidence"), step.optString("source_title"),
                            step.optString("publisher"), step.optString("url"))
                    } }
                }
            )
        } }
        return DtcLookupResult(json.optString("status"), records,
            json.optString("disclaimer", "تفسير الكود لا يثبت وحده تلف أي قطعة."), offline)
    }
    fun lookup(
        token: String, make: String, model: String, year: String,
        engine: String, market: String, trim: String?, code: String, ecuId: Int? = null
    ): DtcLookupResult {
        val body = JSONObject()
            .put("make", make).put("model", model).put("year", year.toInt())
            .put("engine_code", engine).put("market_code", market)
            .put("code", code.trim().uppercase())
        if (!trim.isNullOrBlank()) body.put("trim_name", trim)
        if (ecuId != null) body.put("ecu_id", ecuId)
        val key = cacheKey("dtc/lookup", make, model, year, engine, market, trim.orEmpty(), code, ecuId?.toString().orEmpty())
        // Prefer a previously approved exact-vehicle result, even when online.
        // A server outage must not prevent reading an available local record.
        val local = cache.get(key)?.takeIf(::isApprovedCachePayload)
        if (local != null) {
            val json = runCatching { JSONObject(local) }.getOrNull()
            if (json != null) return parseResult(json, offline = true)
        }
        localGeneric(code.trim().uppercase())?.let { return it }
        val base = try { ApiConfig.baseUrl() } catch (e: IOException) {
            val cached = cache.get(key)?.takeIf(::isApprovedCachePayload) ?: throw e
            val cachedJson = runCatching { JSONObject(cached) }.getOrElse { throw e }
            return parseResult(cachedJson, offline = true)
        }
        val c = try {
            URL("$base/v1/dtc/lookup").openConnection() as HttpURLConnection
        } catch (e: IOException) {
            val cached = cache.get(key)?.takeIf(::isApprovedCachePayload) ?: throw e
            val cachedJson = runCatching { JSONObject(cached) }.getOrElse { throw e }
            return parseResult(cachedJson, offline = true)
        }
        try {
            c.requestMethod = "POST"; c.connectTimeout = 12000; c.readTimeout = 18000
            c.setRequestProperty("Accept", "application/json")
            if (token.isNotBlank()) c.setRequestProperty("Authorization", "Bearer $token")
            c.setRequestProperty("Content-Type", "application/json; charset=utf-8")
            c.doOutput = true
            c.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
            val statusCode = c.responseCode
            val stream = if (statusCode in 200..299) c.inputStream else c.errorStream
            val raw = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
            val json = runCatching { JSONObject(raw) }.getOrElse { JSONObject() }
            if (statusCode !in 200..299) throw ApiFailure(statusCode,
                json.optString("detail").ifBlank { "تعذر البحث عن الكود ($statusCode)" })
            if (isApprovedCachePayload(raw)) cache.put(key, raw)
            return parseResult(json)
        } catch (e: IOException) {
            val cached = cache.get(key)?.takeIf(::isApprovedCachePayload) ?: throw e
            val cachedJson = runCatching { JSONObject(cached) }.getOrElse { throw e }
            return parseResult(cachedJson, offline = true)
        } finally { c.disconnect() }
    }
}
