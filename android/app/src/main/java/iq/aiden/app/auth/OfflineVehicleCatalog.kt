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

data class OfflineCatalogEntry(
    val title: String,
    val subtitle: String,
    val details: String,
    val sourceTitle: String,
    val sourceUrl: String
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


    /** Every detail row must have an explicit eligible evidence link and an active source. */
    private fun entries(configurationId: Int, sql: String): List<OfflineCatalogEntry> = read { db ->
        db.rawQuery(sql, arrayOf(configurationId.toString())).use { cursor ->
            buildList {
                while (cursor.moveToNext()) {
                    add(OfflineCatalogEntry(
                        title = cursor.getString(0).orEmpty(),
                        subtitle = cursor.getString(1).orEmpty(),
                        details = cursor.getString(2).orEmpty(),
                        sourceTitle = cursor.getString(3).orEmpty(),
                        sourceUrl = cursor.getString(4).orEmpty()
                    ))
                }
            }
        }
    }

    fun dtcDetails(configurationId: Int): List<OfflineCatalogEntry> {
        val codes = entries(configurationId, """
            SELECT d.code, COALESCE(d.system_name,''),
                   TRIM(d.title || ' — ' || d.interpretation ||
                     CASE WHEN COALESCE(d.note,'')='' THEN '' ELSE char(10) || d.note END ||
                     CASE WHEN COALESCE(f.symptoms_note,'')='' THEN '' ELSE char(10) || f.symptoms_note END ||
                     CASE WHEN COALESCE(f.enable_conditions,'')='' THEN '' ELSE char(10) || f.enable_conditions END),
                   s.title, COALESCE(s.url,'')
            FROM v_published_dtc_fitments f
            JOIN v_published_dtc d ON d.dtc_id=f.dtc_id
            JOIN source_documents s ON s.source_id=f.source_id AND s.source_state='active'
            JOIN eligible_technical_evidence_links el
              ON el.technical_record_type='dtc_fitments'
             AND el.technical_record_id=f.dtc_fitment_id AND el.source_id=f.source_id
            WHERE f.configuration_id=?
            ORDER BY d.code
        """.trimIndent())
        val steps = entries(configurationId, """
            SELECT d.code || ' — خطوة ' || st.step_order, 'إجراء تشخيصي معتمد',
                   TRIM(st.procedure_text ||
                     CASE WHEN COALESCE(st.expected_result,'')='' THEN '' ELSE char(10) || 'المتوقع: ' || st.expected_result END ||
                     CASE WHEN COALESCE(st.interpretation,'')='' THEN '' ELSE char(10) || st.interpretation END),
                   s.title, COALESCE(s.url,'')
            FROM dtc_diagnostic_steps st
            JOIN dtc_fitments f ON f.dtc_fitment_id=st.dtc_fitment_id AND f.review_state='approved'
            JOIN source_documents fs ON fs.source_id=f.source_id AND fs.source_state='active'
            JOIN v_published_dtc d ON d.dtc_id=f.dtc_id
            JOIN source_documents s ON s.source_id=st.source_id AND s.source_state='active'
            JOIN eligible_technical_evidence_links el
              ON el.technical_record_type='dtc_diagnostic_steps'
             AND el.technical_record_id=st.step_id AND el.source_id=st.source_id
            WHERE f.configuration_id=? AND st.review_state='approved'
              AND EXISTS (
                  SELECT 1 FROM eligible_technical_evidence_links parent
                  WHERE parent.technical_record_type='dtc_fitments'
                    AND parent.technical_record_id=f.dtc_fitment_id
                    AND parent.source_id=f.source_id
              )
            ORDER BY d.code, st.step_order
        """.trimIndent())
        return codes + steps
    }

    fun fuseDetails(configurationId: Int): List<OfflineCatalogEntry> = entries(configurationId, """
        SELECT p.slot_label, p.box_name || ' · ' || COALESCE(p.fuse_number,'رقم غير محدد') ||
                   CASE WHEN p.amperage_a IS NULL THEN '' ELSE ' · ' || CAST(p.amperage_a AS TEXT) || ' A' END,
               TRIM(COALESCE(p.circuit_name,'') ||
                   CASE WHEN COALESCE(p.function_text,'')='' THEN '' ELSE char(10) || p.function_text END ||
                   CASE WHEN COALESCE(p.physical_note,'')='' THEN '' ELSE char(10) || p.physical_note END),
               s.title, COALESCE(s.url,'')
        FROM v_published_fuse_positions p
        JOIN source_documents s ON s.source_id=p.source_id AND s.source_state='active'
        JOIN eligible_technical_evidence_links el
          ON el.technical_record_type='fuse_positions'
         AND el.technical_record_id=p.fuse_position_id AND el.source_id=p.source_id
        WHERE p.configuration_id=?
        ORDER BY p.box_name, p.slot_label
    """.trimIndent())

    fun relayDetails(configurationId: Int): List<OfflineCatalogEntry> = entries(configurationId, """
        SELECT r.position_label, r.box_name || ' · ' || COALESCE(r.relay_number,'رقم غير محدد'),
               TRIM(r.relay_function ||
                   CASE WHEN COALESCE(r.physical_note,'')='' THEN '' ELSE char(10) || r.physical_note END),
               s.title, COALESCE(s.url,'')
        FROM v_published_relay_positions r
        JOIN source_documents s ON s.source_id=r.source_id AND s.source_state='active'
        JOIN eligible_technical_evidence_links el
          ON el.technical_record_type='relay_positions'
         AND el.technical_record_id=r.relay_position_id AND el.source_id=r.source_id
        WHERE r.configuration_id=?
        ORDER BY r.box_name, r.position_label
    """.trimIndent())

    fun componentDetails(configurationId: Int): List<OfflineCatalogEntry> {
        val fitments = entries(configurationId, """
            SELECT c.component_name, c.component_type,
                   TRIM(cf.location_description ||
                     CASE WHEN COALESCE(cf.access_note,'')='' THEN '' ELSE char(10) || cf.access_note END),
                   s.title, COALESCE(s.url,'')
            FROM v_published_component_fitments cf
            JOIN component_catalog c ON c.component_id=cf.component_id
            JOIN source_documents s ON s.source_id=cf.source_id AND s.source_state='active'
            JOIN eligible_technical_evidence_links el
              ON el.technical_record_type='component_fitments'
             AND el.technical_record_id=cf.component_fitment_id AND el.source_id=cf.source_id
            WHERE cf.configuration_id=?
            ORDER BY c.component_name
        """.trimIndent())
        val tests = entries(configurationId, """
            SELECT c.component_name || ' — ' || t.test_name, 'طريقة فحص معتمدة',
                   TRIM(COALESCE(t.required_tools,'') ||
                     CASE WHEN COALESCE(t.test_conditions,'')='' THEN '' ELSE char(10) || t.test_conditions END ||
                     char(10) || t.procedure_text ||
                     CASE WHEN COALESCE(t.expected_value,'')='' THEN '' ELSE char(10) || 'القيمة المتوقعة: ' || t.expected_value || ' ' || COALESCE(t.unit,'') END ||
                     CASE WHEN COALESCE(t.pass_fail_criteria,'')='' THEN '' ELSE char(10) || t.pass_fail_criteria END ||
                     CASE WHEN COALESCE(t.safety_note,'')='' THEN '' ELSE char(10) || 'تنبيه: ' || t.safety_note END),
                   s.title, COALESCE(s.url,'')
            FROM v_published_component_tests t
            JOIN v_published_component_fitments cf ON cf.component_fitment_id=t.component_fitment_id
            JOIN component_catalog c ON c.component_id=cf.component_id
            JOIN source_documents s ON s.source_id=t.source_id AND s.source_state='active'
            JOIN eligible_technical_evidence_links el
              ON el.technical_record_type='component_tests'
             AND el.technical_record_id=t.component_test_id AND el.source_id=t.source_id
            WHERE cf.configuration_id=?
              AND EXISTS (
                  SELECT 1 FROM eligible_technical_evidence_links parent
                  WHERE parent.technical_record_type='component_fitments'
                    AND parent.technical_record_id=cf.component_fitment_id
                    AND parent.source_id=cf.source_id
              )
            ORDER BY c.component_name, t.test_name
        """.trimIndent())
        return fitments + tests
    }

    fun wiringDetails(configurationId: Int): List<OfflineCatalogEntry> {
        val diagrams = entries(configurationId, """
            SELECT d.diagram_title, d.system_name || CASE WHEN COALESCE(d.document_page,'')='' THEN '' ELSE ' · صفحة ' || d.document_page END,
                   TRIM(COALESCE(d.revision_label,'') ||
                     CASE WHEN d.ecu_id IS NULL THEN '' ELSE char(10) || 'ECU ID: ' || CAST(d.ecu_id AS TEXT) END),
                   s.title, COALESCE(s.url,'')
            FROM wiring_diagrams d
            JOIN vehicle_configurations v ON v.configuration_id=d.configuration_id AND v.record_state='approved'
            JOIN source_documents s ON s.source_id=d.source_id AND s.source_state='active'
            JOIN eligible_technical_evidence_links el
              ON el.technical_record_type='wiring_diagrams'
             AND el.technical_record_id=d.diagram_id AND el.source_id=d.source_id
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
            ORDER BY d.system_name, d.diagram_title
        """.trimIndent())
        val pins = entries(configurationId, """
            SELECT p.connector_ref || ' · ' || p.pin_label, p.terminal_function,
                   TRIM(COALESCE(p.wire_color,'') ||
                     CASE WHEN COALESCE(p.wire_gauge,'')='' THEN '' ELSE ' · ' || p.wire_gauge END ||
                     CASE WHEN COALESCE(p.circuit_name,'')='' THEN '' ELSE char(10) || p.circuit_name END),
                   s.title, COALESCE(s.url,'')
            FROM v_published_connector_pinouts p
            JOIN wiring_diagrams d ON d.diagram_id=p.diagram_id
            JOIN source_documents s ON s.source_id=p.source_id AND s.source_state='active'
            JOIN eligible_technical_evidence_links el
              ON el.technical_record_type='connector_pinouts'
             AND el.technical_record_id=p.pinout_id AND el.source_id=p.source_id
            WHERE d.configuration_id=?
              AND EXISTS (
                  SELECT 1 FROM eligible_technical_evidence_links parent
                  WHERE parent.technical_record_type='wiring_diagrams'
                    AND parent.technical_record_id=d.diagram_id
                    AND parent.source_id=d.source_id
              )
            ORDER BY p.connector_ref, p.pin_label
        """.trimIndent())
        return diagrams + pins
    }

    fun details(configurationId: Int, section: String): List<OfflineCatalogEntry> = when (section) {
        "DTC" -> dtcDetails(configurationId)
        "FUSES" -> fuseDetails(configurationId) + relayDetails(configurationId)
        "SENSORS" -> componentDetails(configurationId)
        "WIRING" -> wiringDetails(configurationId)
        else -> emptyList()
    }

    /** Summary counts use the same evidence-gated detail queries shown in the UI. */
    fun summary(configurationId: Int): OfflineReferenceSummary = OfflineReferenceSummary(
        dtc = dtcDetails(configurationId).count { !it.title.contains("خطوة") },
        fuses = fuseDetails(configurationId).size,
        relays = relayDetails(configurationId).size,
        components = componentDetails(configurationId).size,
        wiring = wiringDetails(configurationId).size
    )
}
