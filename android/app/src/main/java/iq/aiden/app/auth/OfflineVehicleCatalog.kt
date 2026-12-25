package iq.aiden.app.auth

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject

/** Immutable build-time snapshot of approved vehicle identities, not technical fitment evidence. */
class OfflineVehicleCatalog(context: Context) {
    private val configs: List<JSONObject> by lazy {
        val root = context.applicationContext.assets.open("vehicle_catalog.json")
            .bufferedReader(Charsets.UTF_8).use { JSONObject(it.readText()) }
        val array = root.getJSONArray("configurations")
        (0 until array.length()).map { array.getJSONObject(it) }
    }

    private fun value(row: JSONObject, key: String): String =
        if (row.isNull(key)) "" else row.optString(key, "")

    private fun matches(row: JSONObject, filters: Map<String, String?>, exclude: String? = null): Boolean =
        filters.all { (key, v) -> key == exclude || v.isNullOrBlank() || value(row, key).equals(v, ignoreCase = true) }

    fun options(make: String? = null, model: String? = null, year: String? = null,
                engine: String? = null, market: String? = null): VehicleOptions {
        val filters = mapOf("make" to make, "model" to model, "year" to year, "engine" to engine, "market" to market)
        fun choices(key: String): List<String> = configs.asSequence()
            .filter { matches(it, filters, key) }.map { value(it, key) }
            .filter { it.isNotBlank() }.distinct().sorted().toList()
        val trims = configs.filter { matches(it, filters) }.map { value(it, "trim") }
            .filter { it.isNotBlank() }.distinct().sorted()
        val count = configs.count { matches(it, filters) }
        return VehicleOptions(choices("make"), choices("model"), choices("year"),
            choices("engine"), choices("market"), trims, count,
            if (count > 0) "options_available" else "no_approved_configurations")
    }

    fun resolve(make: String, model: String, year: String, engine: String, market: String,
                trim: String?, ecuId: Int? = null): JSONObject {
        val filters = mapOf("make" to make, "model" to model, "year" to year,
            "engine" to engine, "market" to market, "trim" to trim)
        val rows = configs.filter { matches(it, filters) }
        if (rows.isEmpty()) return JSONObject().put("status", "not_found")
        val candidates = rows.filter { row ->
            val ecus = row.optJSONArray("ecus") ?: JSONArray()
            ecuId == null || (0 until ecus.length()).any { ecus.getJSONObject(it).optInt("ecu_id") == ecuId }
        }
        if (candidates.isEmpty()) return JSONObject().put("status", "ecu_configuration_mismatch")
        if (candidates.size != 1) return JSONObject().put("status", "ambiguous")
        val row = candidates.single()
        val ecus = row.optJSONArray("ecus") ?: JSONArray()
        return JSONObject().put("status", "resolved").put("configuration", row)
            .put("ecu_options", ecus).put("requires_ecu_choice", ecus.length() > 0 && ecuId == null)
    }
}
