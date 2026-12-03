package iq.aiden.app.auth

import android.content.Context
import iq.aiden.app.BuildConfig
import android.database.sqlite.SQLiteDatabase
import java.io.File
import java.io.FileOutputStream

data class OfflineVehicleResolution(
    val configurationId: Int,
    val reviewState: String,
    val sourceTitle: String,
    val candidateCount: Int
)

data class OfflineReferenceSummary(
    val dtc: Int,
    val fuses: Int,
    val relays: Int,
    val components: Int,
    val wiring: Int
)

/**
 * Read-only catalog copied from the APK assets. It never creates an empty replacement DB
 * and never exposes pending-review records as approved technical instructions.
 */
class OfflineVehicleCatalog(context: Context) {
    private val appContext = context.applicationContext

    private fun databaseFile(): File {
        val target = File(appContext.filesDir, "aiden_reference_v0_1.sqlite")
        val preferences = appContext.getSharedPreferences("aiden_offline_catalog", Context.MODE_PRIVATE)
        val bundledVersion = preferences.getInt("bundled_db_version", -1)
        if (!target.exists() || target.length() == 0L || bundledVersion != BuildConfig.VERSION_CODE) {
            val temporary = File(appContext.filesDir, "aiden_reference_v0_1.sqlite.tmp")
            appContext.assets.open("aiden_reference_v0_1.sqlite").use { input ->
                FileOutputStream(temporary).use { output -> input.copyTo(output) }
            }
            if (target.exists()) target.delete()
            check(temporary.renameTo(target)) { "تعذر تجهيز قاعدة البيانات المحلية" }
            preferences.edit().putInt("bundled_db_version", BuildConfig.VERSION_CODE).apply()
        }
        check(target.exists() && target.length() > 0L) { "قاعدة البيانات المحلية غير متوفرة داخل التطبيق" }
        return target
    }

    private fun <T> read(block: (SQLiteDatabase) -> T): T {
        val db = SQLiteDatabase.openDatabase(databaseFile().absolutePath, null, SQLiteDatabase.OPEN_READONLY)
        return try { block(db) } finally { db.close() }
    }

    private fun distinct(db: SQLiteDatabase, sql: String, args: Array<String?>): List<String> =
        db.rawQuery(sql, args).use { cursor ->
            buildList {
                while (cursor.moveToNext()) {
                    val value = cursor.getString(0)?.trim().orEmpty()
                    if (value.isNotBlank()) add(value)
                }
            }
        }

    fun options(
        make: String? = null,
        model: String? = null,
        year: String? = null,
        engine: String? = null,
        market: String? = null
    ): VehicleOptions = read { db ->
        val filters = """
            WHERE v.record_state='approved'
              AND (v.source_id IS NULL OR EXISTS (
                  SELECT 1 FROM source_documents src
                  WHERE src.source_id=v.source_id AND src.source_state='active'
              ))
              AND (? IS NULL OR lower(m.make_name)=lower(?))
              AND (? IS NULL OR lower(mo.model_name)=lower(?))
              AND (? IS NULL OR CAST(v.model_year AS TEXT)=?)
              AND (? IS NULL OR lower(v.engine_code)=lower(?))
              AND (? IS NULL OR lower(v.market_code)=lower(?))
        """.trimIndent()
        val args = arrayOf(make, make, model, model, year, year, engine, engine, market, market)
        val from = """
            FROM vehicle_configurations v
            JOIN vehicle_models mo ON mo.model_id=v.model_id
            JOIN vehicle_makes m ON m.make_id=mo.make_id
        """.trimIndent()
        val makes = distinct(db, "SELECT DISTINCT m.make_name $from $filters ORDER BY m.make_name", args)
        val models = distinct(db, "SELECT DISTINCT mo.model_name $from $filters ORDER BY mo.model_name", args)
        val years = distinct(db, "SELECT DISTINCT CAST(v.model_year AS TEXT) $from $filters ORDER BY v.model_year DESC", args)
        val engines = distinct(db, "SELECT DISTINCT v.engine_code $from $filters ORDER BY v.engine_code", args)
        val markets = distinct(db, "SELECT DISTINCT v.market_code $from $filters ORDER BY v.market_code", args)
        val trims = distinct(db, "SELECT DISTINCT COALESCE(v.trim_name,'') $from $filters AND v.trim_name IS NOT NULL ORDER BY v.trim_name", args)
        val count = db.rawQuery("SELECT COUNT(*) $from $filters", args).use { if (it.moveToFirst()) it.getInt(0) else 0 }
        VehicleOptions(makes, models, years, engines, markets, trims, count, "offline_local")
    }

    fun resolve(
        make: String, model: String, year: String, engine: String, market: String, trim: String?
    ): OfflineVehicleResolution? = read { db ->
        val sql = """
            SELECT v.configuration_id, v.record_state, COALESCE(s.title,'')
            FROM vehicle_configurations v
            JOIN vehicle_models mo ON mo.model_id=v.model_id
            JOIN vehicle_makes m ON m.make_id=mo.make_id
            LEFT JOIN source_documents s ON s.source_id=v.source_id
            WHERE v.record_state='approved'
              AND (v.source_id IS NULL OR EXISTS (
                  SELECT 1 FROM source_documents src
                  WHERE src.source_id=v.source_id AND src.source_state='active'
              ))
              AND lower(m.make_name)=lower(?)
              AND lower(mo.model_name)=lower(?)
              AND v.model_year=?
              AND lower(v.engine_code)=lower(?)
              AND lower(v.market_code)=lower(?)
              AND (? IS NULL OR lower(COALESCE(v.trim_name,''))=lower(?))
            ORDER BY v.configuration_id
        """.trimIndent()
        val args = arrayOf(make, model, year, engine, market, trim, trim)
        db.rawQuery(sql, args).use { cursor ->
            if (!cursor.moveToFirst()) null
            else {
                val first = OfflineVehicleResolution(
                    cursor.getInt(0), cursor.getString(1).orEmpty(),
                    cursor.getString(2).orEmpty(), 1
                )
                if (cursor.moveToNext()) first.copy(candidateCount = 2) else first
            }
        }
    }

    /** Counts are taken only from consumer-facing published views, never raw pending tables. */
    fun summary(configurationId: Int): OfflineReferenceSummary = read { db ->
        fun count(sql: String): Int = db.rawQuery(sql, arrayOf(configurationId.toString())).use {
            if (it.moveToFirst()) it.getInt(0) else 0
        }
        OfflineReferenceSummary(
            dtc = count("SELECT COUNT(*) FROM v_published_dtc_fitments WHERE configuration_id=?"),
            fuses = count("SELECT COUNT(*) FROM v_published_fuse_positions WHERE configuration_id=?"),
            relays = count("SELECT COUNT(*) FROM v_published_relay_positions WHERE configuration_id=?"),
            components = count("SELECT COUNT(*) FROM v_published_component_fitments WHERE configuration_id=?"),
            wiring = count("""
                SELECT COUNT(*)
                FROM wiring_diagrams d
                JOIN source_documents ds ON ds.source_id=d.source_id AND ds.source_state='active'
                JOIN vehicle_configurations v ON v.configuration_id=d.configuration_id AND v.record_state='approved'
                WHERE d.configuration_id=? AND d.review_state='approved'
                  AND (v.source_id IS NULL OR EXISTS (
                      SELECT 1 FROM source_documents vs
                      WHERE vs.source_id=v.source_id AND vs.source_state='active'
                  ))
                  AND (d.ecu_id IS NULL OR EXISTS (
                      SELECT 1 FROM ecu_modules e
                      JOIN source_documents es ON es.source_id=e.source_id AND es.source_state='active'
                      WHERE e.ecu_id=d.ecu_id AND e.review_state='approved'
                  ))
            """.trimIndent())
        )
    }
}
