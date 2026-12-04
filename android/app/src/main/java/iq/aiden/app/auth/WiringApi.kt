package iq.aiden.app.auth

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL

data class PinoutRecord(val connector: String, val pin: String, val function: String, val color: String,
                        val gauge: String, val circuit: String, val confidence: String,
                        val sourceTitle: String, val publisher: String, val sourceUrl: String,
                        val sourceDocumentNumber: String, val sourceDocumentRevision: String, val sourcePublicationDate: String)
data class WiringDiagramRecord(val id: String, val ecuId: String, val system: String, val title: String,
                               val page: String, val assetRef: String, val revision: String,
                               val confidence: String, val sourceTitle: String, val publisher: String,
                               val sourceUrl: String, val sourceDocumentNumber: String, val sourceDocumentRevision: String,
                               val sourcePublicationDate: String, val pins: List<PinoutRecord>)
data class EcuOption(val id: Int, val system: String, val module: String,
                    val manufacturer: String, val partNumber: String)
data class WiringLookupResult(val status: String, val note: String, val safety: String,
                              val diagrams: List<WiringDiagramRecord>, val ecuOptions: List<EcuOption> = emptyList(),
                              val offline: Boolean = false)
data class SubscriptionEntitlement(
    val active: Boolean,
    val status: String,
    val planCode: String,
    val endsAt: Long?
)

class WiringApi(context: Context) {
    private val cache = DtcOfflineCache(context.applicationContext)

    private fun parse(json: JSONObject, offline: Boolean = false): WiringLookupResult {
        val arr = json.optJSONArray("results") ?: JSONArray()
        val diagrams = (0 until arr.length()).mapNotNull { i -> arr.optJSONObject(i)?.let { d ->
            val pins = d.optJSONArray("pinouts") ?: JSONArray()
            WiringDiagramRecord(
                d.optString("diagram_id"), if (d.isNull("ecu_id")) "" else d.optString("ecu_id"),
                d.optString("system_name"), d.optString("diagram_title"), d.optString("document_page"),
                d.optString("asset_ref"), d.optString("revision_label"), d.optString("confidence"),
                d.optString("source_title"), d.optString("publisher"), d.optString("source_url"),
                d.optString("source_document_number"), d.optString("source_document_revision"),
                d.optString("source_publication_date"),
                (0 until pins.length()).mapNotNull { j -> pins.optJSONObject(j)?.let { p ->
                    PinoutRecord(
                        p.optString("connector_ref"), p.optString("pin_label"), p.optString("terminal_function"),
                        p.optString("wire_color"), p.optString("wire_gauge"), p.optString("circuit_name"),
                        p.optString("confidence"), p.optString("source_title"), p.optString("publisher"),
                        p.optString("source_url"), p.optString("source_document_number"),
                        p.optString("source_document_revision"), p.optString("source_publication_date")
                    )
                } }
            )
        } }
        val ecuArray = json.optJSONArray("ecu_options") ?: JSONArray()
        val ecuOptions = (0 until ecuArray.length()).mapNotNull { i -> ecuArray.optJSONObject(i)?.let { e ->
            EcuOption(e.optInt("ecu_id"), e.optString("system_name"), e.optString("module_name"),
                e.optString("manufacturer"), e.optString("part_number"))
        } }
        return WiringLookupResult(json.optString("status"), json.optString("note"),
            json.optString("safety"), diagrams, ecuOptions, offline)
    }

    private fun offlineResult(cacheKey: String, cause: IOException): WiringLookupResult {
        val cached = cache.getComponent(cacheKey)?.takeIf(::isApprovedWiringCachePayload) ?: throw cause
        val cachedJson = runCatching { JSONObject(cached) }.getOrElse { throw cause }
        return parse(cachedJson, offline = true)
    }

    fun subscriptionStatus(token: String): SubscriptionEntitlement {
        val base = ApiConfig.baseUrl()
        val connection = URL("$base/v1/subscription/status").openConnection() as HttpURLConnection
        try {
            connection.requestMethod = "GET"
            connection.connectTimeout = 12000
            connection.readTimeout = 12000
            connection.setRequestProperty("Accept", "application/json")
            connection.setRequestProperty("Authorization", "Bearer $token")
            val statusCode = connection.responseCode
            val stream = if (statusCode in 200..299) connection.inputStream else connection.errorStream
            val raw = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
            val json = runCatching { JSONObject(raw) }.getOrElse { JSONObject() }
            if (statusCode !in 200..299) {
                throw ApiFailure(statusCode, json.optString("detail").ifBlank { "تعذر التحقق من الاشتراك ($statusCode)" })
            }
            return SubscriptionEntitlement(
                active = json.optBoolean("active", false),
                status = json.optString("status", "unknown"),
                planCode = json.optString("plan_code", ""),
                endsAt = if (json.isNull("ends_at") || !json.has("ends_at")) null else json.optLong("ends_at")
            )
        } finally {
            connection.disconnect()
        }
    }

    fun lookup(
        token: String, make: String, model: String, year: String,
        engine: String, market: String, trim: String?, ecuId: Int? = null
    ): WiringLookupResult {
        val body = JSONObject().put("make", make).put("model", model).put("year", year.toInt())
            .put("engine_code", engine).put("market_code", market)
        if (!trim.isNullOrBlank()) body.put("trim_name", trim)
        if (ecuId != null) body.put("ecu_id", ecuId)
        val cacheKey = OfflineCacheKey.of(
            "wiring/lookup", make, model, year, engine, market, trim.orEmpty(), ecuId?.toString().orEmpty()
        )
        val base = try { ApiConfig.baseUrl() } catch (e: IOException) {
            return offlineResult(cacheKey, e)
        }
        val connection = try {
            URL("$base/v1/wiring/lookup").openConnection() as HttpURLConnection
        } catch (e: IOException) {
            return offlineResult(cacheKey, e)
        }
        try {
            connection.requestMethod = "POST"
            connection.connectTimeout = 12000
            connection.readTimeout = 18000
            connection.setRequestProperty("Accept", "application/json")
            connection.setRequestProperty("Authorization", "Bearer $token")
            connection.setRequestProperty("Content-Type", "application/json; charset=utf-8")
            connection.doOutput = true
            connection.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
            val statusCode = connection.responseCode
            val stream = if (statusCode in 200..299) connection.inputStream else connection.errorStream
            val raw = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
            val json = runCatching { JSONObject(raw) }.getOrElse { JSONObject() }
            if (statusCode !in 200..299) {
                throw ApiFailure(statusCode, json.optString("detail").ifBlank { "تعذر تحميل المخططات ($statusCode)" })
            }
            if (isApprovedWiringCachePayload(raw)) cache.putComponent(cacheKey, raw)
            return parse(json)
        } catch (e: IOException) {
            return offlineResult(cacheKey, e)
        } finally {
            connection.disconnect()
        }
    }
}
