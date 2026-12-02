package iq.aiden.app.auth

import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

/** Client for technician correction submission and administrator review. */
data class CorrectionProposal(
    val id: Int, val table: String, val recordId: String, val field: String,
    val oldValue: String, val newValue: String, val sourceTitle: String,
    val sourcePublisher: String, val sourceUrl: String, val reason: String, val status: String
)

data class SourceDocument(
    val id: Int, val title: String, val publisher: String,
    val documentNumber: String, val revision: String, val sourceType: String,
    val url: String, val publicationDate: String
)

data class CorrectionSubmission(
    val targetTable: String,
    val targetRecordId: Int,
    val fieldPath: String,
    val oldValue: Any?,
    val proposedNewValue: Any?,
    val sourceId: Int,
    val reason: String
)

class AdminReviewApi {
    private fun call(path: String, token: String, method: String = "GET", body: JSONObject? = null): JSONObject {
        require(token.isNotBlank()) { "رمز الدخول مفقود" }
        val base = ApiConfig.baseUrl()
        val c = URL(base + path).openConnection() as HttpURLConnection
        try {
            c.requestMethod = method
            c.connectTimeout = 12000
            c.readTimeout = 18000
            c.setRequestProperty("Accept", "application/json")
            c.setRequestProperty("Authorization", "Bearer $token")
            if (body != null) {
                c.doOutput = true
                c.setRequestProperty("Content-Type", "application/json; charset=utf-8")
                c.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
            }
            val code = c.responseCode
            val stream = if (code in 200..299) c.inputStream else c.errorStream
            val json = runCatching { JSONObject(stream?.bufferedReader()?.use { it.readText() }.orEmpty()) }
                .getOrElse { JSONObject() }
            if (code !in 200..299) {
                throw ApiFailure(code, json.optString("detail").ifBlank { "تعذر إكمال الطلب ($code)" })
            }
            return json
        } finally {
            c.disconnect()
        }
    }

    fun sources(token: String, query: String = ""): List<SourceDocument> {
        val encoded = java.net.URLEncoder.encode(query.trim(), "UTF-8")
        val arr = call("/v1/sources?limit=200&offset=0&q=$encoded", token).optJSONArray("items") ?: JSONArray()
        return (0 until arr.length()).mapNotNull { i -> arr.optJSONObject(i)?.let { o ->
            SourceDocument(o.optInt("source_id"), o.optString("title"), o.optString("publisher"),
                o.optString("document_number"), o.optString("revision"), o.optString("source_type"),
                o.optString("url"), o.optString("publication_date"))
        } }
    }

    /** Fetch authoritative current values for a correction target; never trust typed old values. */
    fun targetValues(token: String, table: String, recordId: Int): JSONObject {
        require(table in ALLOWED_TARGETS) { "نوع السجل غير مدعوم للتصحيح" }
        require(recordId > 0) { "رقم السجل غير صالح" }
        return call("/v1/corrections/targets/$table/$recordId", token).optJSONObject("values") ?: JSONObject()
    }

    /** Submit a proposed technical correction; the server stores it pending human review. */
    fun submit(token: String, proposal: CorrectionSubmission): JSONObject {
        require(proposal.targetTable in ALLOWED_TARGETS) { "نوع السجل غير مدعوم للتصحيح" }
        require(proposal.fieldPath in PROTECTED_FIELDS[proposal.targetTable].orEmpty()) { "الحقل غير مسموح بتعديله" }
        require(proposal.targetRecordId > 0) { "رقم السجل غير صالح" }
        require(proposal.sourceId > 0) { "معرّف المصدر غير صالح" }
        require(proposal.reason.trim().length in 5..1000) { "سبب التصحيح يجب أن يكون بين 5 و1000 حرف" }
        val payload = JSONObject()
            .put("target_table", proposal.targetTable)
            .put("target_record_id", proposal.targetRecordId)
            .put("field_path", proposal.fieldPath)
            .put("old_value", proposal.oldValue ?: JSONObject.NULL)
            .put("proposed_new_value", proposal.proposedNewValue ?: JSONObject.NULL)
            .put("source_id", proposal.sourceId)
            .put("reason", proposal.reason.trim())
        return call("/v1/corrections/proposals", token, "POST", payload)
    }

    /** Administrator-only queue. The backend remains authoritative for role checks. */
    fun list(token: String, status: String = "pending", limit: Int = 100, offset: Int = 0): List<CorrectionProposal> {
        require(status in setOf("pending", "approved", "rejected", "withdrawn", "all"))
        require(limit in 1..200)
        require(offset >= 0)
        val query = "/v1/admin/corrections/proposals?status=$status&limit=$limit&offset=$offset"
        val arr: JSONArray = call(query, token).optJSONArray("items") ?: JSONArray()
        return (0 until arr.length()).mapNotNull { i -> arr.optJSONObject(i)?.let { o ->
            CorrectionProposal(
                o.optInt("proposal_id"), o.optString("target_table"), o.optString("target_record_id"),
                o.optString("field_path"), o.opt("old_value")?.toString() ?: "null",
                o.opt("proposed_new_value")?.toString() ?: "null", o.optString("source_title"),
                o.optString("source_publisher"), o.optString("source_url"), o.optString("reason"),
                o.optString("status")
            )
        } }
    }

    fun pending(token: String): List<CorrectionProposal> = list(token, status = "pending", limit = 100)

    fun decide(token: String, id: Int, approve: Boolean, reason: String): JSONObject {
        require(id > 0) { "رقم الاقتراح غير صالح" }
        require(reason.trim().length in 5..1000) { "سبب القرار يجب أن يكون بين 5 و1000 حرف" }
        return call(
            "/v1/admin/corrections/proposals/$id/${if (approve) "approve" else "reject"}",
            token, "POST", JSONObject().put("reason", reason.trim())
        )
    }

    private companion object {
        val ALLOWED_TARGETS = setOf(
            "fuse_positions", "relay_positions", "connector_pinouts", "component_tests", "component_fitments"
        )
        val PROTECTED_FIELDS = mapOf(
            "fuse_positions" to setOf("fuse_number", "amperage_a", "physical_note", "function_text"),
            "relay_positions" to setOf("relay_number", "position_label", "physical_note", "relay_function"),
            "connector_pinouts" to setOf("pin_label", "terminal_function", "wire_color"),
            "component_tests" to setOf("expected_value", "procedure_text"),
            "component_fitments" to setOf("location_description")
        )
    }
}
