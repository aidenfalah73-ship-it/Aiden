package iq.aiden.app.auth

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL

/** Result of synchronizing the server's append-only source-withdrawal feed. */
data class WithdrawalSyncResult(
    val appliedEvents: Int,
    val cursor: Long,
    val recoveredFromCursorConflict: Boolean
)

/** Authenticated Android client for /v1/catalog/withdrawals. */
class WithdrawalSyncClient(context: Context) {
    private val cache = DtcOfflineCache(context.applicationContext)

    fun synchronize(accessToken: String): WithdrawalSyncResult {
        require(accessToken.isNotBlank()) { "Access token is required" }
        var recovered = false
        var applied = 0
        var cursor = cache.withdrawalCursor()

        while (true) {
            val response = requestPage(accessToken, cursor)
            if (response.first == 409) {
                if (recovered) throw ApiFailure(409, "تعذر إعادة مزامنة سجل سحب المصادر")
                // A cursor ahead of the server requires explicit full cache invalidation,
                // followed by replay from zero; never silently move the cursor forward.
                cache.resetForWithdrawalResync()
                cursor = 0L
                applied = 0
                recovered = true
                continue
            }
            val (statusCode, raw) = response
            if (statusCode !in 200..299) {
                val detail = runCatching { JSONObject(raw).optString("detail") }.getOrDefault("")
                throw ApiFailure(statusCode, detail.ifBlank { "تعذر مزامنة سحب المصادر ($statusCode)" })
            }

            val json = JSONObject(raw)
            val events = json.optJSONArray("events") ?: JSONArray()
            val nextCursor = json.optLong("next_cursor", -1L)
            val serverCursor = json.optLong("server_cursor", -1L)
            val hasMore = json.optBoolean("has_more", false)
            require(nextCursor >= cursor) { "Server withdrawal cursor moved backwards" }
            require(serverCursor >= nextCursor) { "Server cursor is behind the returned page" }
            if (events.length() == 0) {
                require(nextCursor == cursor && !hasMore) { "Empty withdrawal page has inconsistent pagination" }
                return WithdrawalSyncResult(applied, cursor, recovered)
            }
            require(nextCursor > cursor) { "Withdrawal feed did not advance" }
            if (cache.applyWithdrawalBatch(events, nextCursor)) applied += events.length()
            cursor = nextCursor
            if (!hasMore) return WithdrawalSyncResult(applied, cursor, recovered)
        }
    }

    private fun requestPage(token: String, afterCursor: Long): Pair<Int, String> {
        val base = ApiConfig.baseUrl()
        val url = URL("$base/v1/catalog/withdrawals?after_cursor=$afterCursor&limit=100")
        val connection = url.openConnection() as HttpURLConnection
        try {
            connection.requestMethod = "GET"
            connection.connectTimeout = 12000
            connection.readTimeout = 18000
            connection.setRequestProperty("Accept", "application/json")
            connection.setRequestProperty("Authorization", "Bearer $token")
            val status = connection.responseCode
            val stream = if (status in 200..299) connection.inputStream else connection.errorStream
            val body = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
            return status to body
        } catch (e: IOException) {
            throw e
        } finally {
            connection.disconnect()
        }
    }
}
