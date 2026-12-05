package iq.aiden.app.auth

import android.content.Context
import org.json.JSONObject
import org.json.JSONArray
import java.net.HttpURLConnection
import java.net.URL
import java.io.IOException

data class ComponentTestRecord(
    val name: String, val tools: String, val conditions: String, val procedure: String,
    val expected: String, val unit: String, val criteria: String, val safety: String,
    val confidence: String, val sourceTitle: String, val publisher: String, val sourceType: String,
    val sourceDocumentNumber: String, val sourceRevision: String, val sourcePublicationDate: String,
    val sourceAccessedAt: String, val sourceUrl: String
)
data class ComponentRecord(
    val name: String, val type: String, val note: String, val location: String,
    val access: String, val imageRef: String, val ecuId: String, val confidence: String,
    val sourceTitle: String, val publisher: String, val sourceType: String,
    val sourceDocumentNumber: String, val sourceRevision: String, val sourcePublicationDate: String,
    val sourceAccessedAt: String, val sourceUrl: String,
    val tests: List<ComponentTestRecord>
)
data class ComponentLookupResult(
    val status: String, val note: String, val safety: String,
    val records: List<ComponentRecord>, val offline: Boolean = false
)

class ComponentApi(context: Context) {
    private val cache = DtcOfflineCache(context.applicationContext)

    private fun parse(json: JSONObject, offline: Boolean = false): ComponentLookupResult {
        val array = json.optJSONArray("results") ?: JSONArray()
        val records = (0 until array.length()).mapNotNull { i -> array.optJSONObject(i)?.let { o ->
            val tests = o.optJSONArray("tests") ?: JSONArray()
            ComponentRecord(
                o.optString("component_name"), o.optString("component_type"), o.optString("general_note"),
                o.optString("location_description"), o.optString("access_note"), o.optString("image_asset_ref"),
                if (o.isNull("ecu_id")) "" else o.optString("ecu_id"), o.optString("fitment_confidence"),
                o.optString("fitment_source_title"), o.optString("fitment_source_publisher"),
                o.optString("fitment_source_type"), o.optString("fitment_source_document_number"),
                o.optString("fitment_source_revision"), o.optString("fitment_source_publication_date"),
                o.optString("fitment_source_accessed_at"), o.optString("fitment_source_url"),
                (0 until tests.length()).mapNotNull { j -> tests.optJSONObject(j)?.let { t ->
                    ComponentTestRecord(
                        t.optString("test_name"), t.optString("required_tools"), t.optString("test_conditions"),
                        t.optString("procedure_text"), t.optString("expected_value"), t.optString("unit"),
                        t.optString("pass_fail_criteria"), t.optString("safety_note"), t.optString("test_confidence"),
                        t.optString("test_source_title"), t.optString("test_source_publisher"),
                        t.optString("test_source_type"), t.optString("test_source_document_number"),
                        t.optString("test_source_revision"), t.optString("test_source_publication_date"),
                        t.optString("test_source_accessed_at"), t.optString("test_source_url")
                    )
                } }
            )
        } }
        return ComponentLookupResult(json.optString("status"), json.optString("note"),
            json.optString("safety"), records, offline)
    }

    private fun offlineResult(cacheKey: String, cause: IOException): ComponentLookupResult {
        val cached = cache.getComponent(cacheKey)?.takeIf(::isApprovedComponentCachePayload) ?: throw cause
        val cachedJson = runCatching { JSONObject(cached) }.getOrElse { throw cause }
        return parse(cachedJson, offline = true)
    }

    fun lookup(
        token: String, make: String, model: String, year: String,
        engine: String, market: String, trim: String?, ecuId: Int? = null
    ): ComponentLookupResult {
        val body = JSONObject().put("make", make).put("model", model).put("year", year.toInt())
            .put("engine_code", engine).put("market_code", market)
        if (!trim.isNullOrBlank()) body.put("trim_name", trim)
        if (ecuId != null) body.put("ecu_id", ecuId)
        val cacheKey = OfflineCacheKey.of(
            "components/lookup", make, model, year, engine, market, trim.orEmpty(), ecuId?.toString().orEmpty()
        )
        val base = try { ApiConfig.baseUrl() } catch (e: IOException) {
            return offlineResult(cacheKey, e)
        }
        val connection = try {
            URL("$base/v1/components/lookup").openConnection() as HttpURLConnection
        } catch (e: IOException) {
            return offlineResult(cacheKey, e)
        }
        try {
            connection.requestMethod = "POST"
            connection.connectTimeout = 12000
            connection.readTimeout = 18000
            connection.setRequestProperty("Accept", "application/json")
            if (token.isNotBlank()) connection.setRequestProperty("Authorization", "Bearer $token")
            connection.setRequestProperty("Content-Type", "application/json; charset=utf-8")
            connection.doOutput = true
            connection.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
            val statusCode = connection.responseCode
            val stream = if (statusCode in 200..299) connection.inputStream else connection.errorStream
            val raw = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
            val json = runCatching { JSONObject(raw) }.getOrElse { JSONObject() }
            if (statusCode !in 200..299) {
                throw ApiFailure(statusCode, json.optString("detail").ifBlank { "تعذر تحميل بيانات الحساسات ($statusCode)" })
            }
            if (isApprovedComponentCachePayload(raw)) cache.putComponent(cacheKey, raw)
            return parse(json)
        } catch (e: ApiFailure) {
            if (e.status < 500) throw e
            return offlineResult(cacheKey, IOException(e.message, e))
        } catch (e: IOException) {
            return offlineResult(cacheKey, e)
        } finally {
            connection.disconnect()
        }
    }
}
