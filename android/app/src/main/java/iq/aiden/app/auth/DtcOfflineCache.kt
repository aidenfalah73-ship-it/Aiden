package iq.aiden.app.auth

import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper
import org.json.JSONArray
import org.json.JSONObject

/** Only a positive, non-empty server match is safe to reuse as an offline reference. */
internal fun isApprovedCachePayload(payload: String): Boolean = runCatching {
    val json = JSONObject(payload)
    if (json.optString("status") != "matched") return@runCatching false
    val results = json.optJSONArray("results") ?: return@runCatching false
    results.length() > 0 && (0 until results.length()).all { results.optJSONObject(it) != null }
}.getOrDefault(false)

/** Component locations are cached only when every returned row retains fitment provenance. */
internal fun isApprovedComponentCachePayload(payload: String): Boolean = runCatching {
    val json = JSONObject(payload)
    if (json.optString("status") != "matched") return@runCatching false
    val results = json.optJSONArray("results") ?: return@runCatching false
    if (results.length() == 0) return@runCatching false
    (0 until results.length()).all resultLoop@ { index ->
        val row = results.optJSONObject(index) ?: return@resultLoop false
        if (row.optString("fitment_source_title").isBlank() ||
            row.optString("fitment_source_publisher").isBlank() ||
            row.optString("fitment_confidence").isBlank()) return@resultLoop false
        val tests = row.optJSONArray("tests") ?: JSONArray()
        (0 until tests.length()).all testLoop@ { testIndex ->
            val test = tests.optJSONObject(testIndex) ?: return@testLoop false
            test.optString("test_name").isNotBlank() &&
                test.optString("procedure_text").isNotBlank() &&
                test.optString("test_confidence").isNotBlank() &&
                test.optString("test_source_title").isNotBlank() &&
                test.optString("test_source_publisher").isNotBlank()
        }
    }
}.getOrDefault(false)

/** Wiring is cached only when diagrams and all included pinouts retain source and confidence metadata. */
internal fun isApprovedWiringCachePayload(payload: String): Boolean = runCatching {
    val json = JSONObject(payload)
    if (json.optString("status") != "matched") return@runCatching false
    val results = json.optJSONArray("results") ?: return@runCatching false
    if (results.length() == 0) return@runCatching false
    (0 until results.length()).all diagramLoop@ { index ->
        val diagram = results.optJSONObject(index) ?: return@diagramLoop false
        if (diagram.optString("diagram_title").isBlank() ||
            diagram.optString("confidence").isBlank() ||
            diagram.optString("source_title").isBlank() ||
            diagram.optString("publisher").isBlank()) return@diagramLoop false
        val pins = diagram.optJSONArray("pinouts") ?: JSONArray()
        (0 until pins.length()).all pinLoop@ { pinIndex ->
            val pin = pins.optJSONObject(pinIndex) ?: return@pinLoop false
            pin.optString("pin_label").isNotBlank() &&
                pin.optString("terminal_function").isNotBlank() &&
                pin.optString("confidence").isNotBlank() &&
                pin.optString("source_title").isNotBlank() &&
                pin.optString("publisher").isNotBlank()
        }
    }
}.getOrDefault(false)

/** Bounded cache for successful responses tied to an exact vehicle + DTC query. */
class DtcOfflineCache(context: Context) : SQLiteOpenHelper(context, "aiden_offline.db", null, 5) {
    companion object {
        private const val MAX_ENTRIES = 500
        private const val MAX_AGE_SECONDS = 30L * 24L * 60L * 60L
    }

    override fun onCreate(db: SQLiteDatabase) {
        db.execSQL("CREATE TABLE dtc_cache(cache_key TEXT PRIMARY KEY, payload TEXT NOT NULL, saved_at INTEGER NOT NULL)")
        db.execSQL("CREATE INDEX idx_dtc_cache_saved_at ON dtc_cache(saved_at)")
        db.execSQL("CREATE TABLE component_cache(cache_key TEXT PRIMARY KEY, payload TEXT NOT NULL, saved_at INTEGER NOT NULL)")
        db.execSQL("CREATE INDEX idx_component_cache_saved_at ON component_cache(saved_at)")
        db.execSQL("CREATE TABLE withdrawal_sync_state(singleton_id INTEGER PRIMARY KEY CHECK(singleton_id=1), cursor INTEGER NOT NULL)")
        db.execSQL("INSERT INTO withdrawal_sync_state(singleton_id,cursor) VALUES(1,0)")
        db.execSQL("CREATE TABLE applied_withdrawal_events(event_id TEXT PRIMARY KEY, cursor INTEGER NOT NULL UNIQUE, applied_at INTEGER NOT NULL)")
        db.execSQL("CREATE TABLE vehicle_cache(cache_key TEXT PRIMARY KEY, payload TEXT NOT NULL, saved_at INTEGER NOT NULL)")
        db.execSQL("CREATE INDEX idx_vehicle_cache_saved_at ON vehicle_cache(saved_at)")
    }

    override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) {
        if (oldVersion < 2) {
            db.execSQL("CREATE INDEX IF NOT EXISTS idx_dtc_cache_saved_at ON dtc_cache(saved_at)")
        }
        if (oldVersion < 3) {
            db.execSQL("CREATE TABLE IF NOT EXISTS component_cache(cache_key TEXT PRIMARY KEY, payload TEXT NOT NULL, saved_at INTEGER NOT NULL)")
            db.execSQL("CREATE INDEX IF NOT EXISTS idx_component_cache_saved_at ON component_cache(saved_at)")
        }
        if (oldVersion < 4) {
            db.execSQL("CREATE TABLE IF NOT EXISTS withdrawal_sync_state(singleton_id INTEGER PRIMARY KEY CHECK(singleton_id=1), cursor INTEGER NOT NULL)")
            db.execSQL("INSERT OR IGNORE INTO withdrawal_sync_state(singleton_id,cursor) VALUES(1,0)")
            db.execSQL("CREATE TABLE IF NOT EXISTS applied_withdrawal_events(event_id TEXT PRIMARY KEY, cursor INTEGER NOT NULL UNIQUE, applied_at INTEGER NOT NULL)")
        }
        if (oldVersion < 5) {
            db.execSQL("CREATE TABLE IF NOT EXISTS vehicle_cache(cache_key TEXT PRIMARY KEY, payload TEXT NOT NULL, saved_at INTEGER NOT NULL)")
            db.execSQL("CREATE INDEX IF NOT EXISTS idx_vehicle_cache_saved_at ON vehicle_cache(saved_at)")
        }
    }


    /** Current server withdrawal cursor. A zero cursor means no feed has been applied yet. */
    fun withdrawalCursor(): Long = readableDatabase.rawQuery(
        "SELECT cursor FROM withdrawal_sync_state WHERE singleton_id=1", null
    ).use { if (it.moveToFirst()) it.getLong(0) else 0L }

    /**
     * Apply a contiguous server withdrawal batch atomically.
     * Any new withdrawal invalidates all offline catalog caches: the current payload schema
     * does not yet carry a complete source-to-cache-key index, so broad invalidation is safer
     * than selectively retaining potentially withdrawn technical instructions.
     *
     * Expected event fields: event_id (non-empty string), cursor (positive integer).
     * Returns true when one or more new events were applied; replayed batches return false.
     */
    fun applyWithdrawalBatch(events: JSONArray, nextCursor: Long): Boolean {
        require(nextCursor >= 0L) { "Withdrawal cursor cannot be negative" }
        val db = writableDatabase
        db.beginTransaction()
        try {
            val current = db.rawQuery(
                "SELECT cursor FROM withdrawal_sync_state WHERE singleton_id=1", null
            ).use { if (it.moveToFirst()) it.getLong(0) else 0L }
            if (nextCursor <= current) {
                db.setTransactionSuccessful()
                return false
            }

            var expected = current + 1L
            val parsed = ArrayList<Pair<String, Long>>(events.length())
            for (index in 0 until events.length()) {
                val event = events.optJSONObject(index)
                    ?: throw IllegalArgumentException("Withdrawal event $index is not an object")
                val eventId = event.optString("event_id").trim()
                val cursor = if (event.has("cursor")) event.optLong("cursor", -1L) else -1L
                require(eventId.isNotEmpty()) { "Withdrawal event ID is missing" }
                require(cursor == expected) { "Withdrawal feed gap or out-of-order cursor" }
                parsed.add(eventId to cursor)
                expected += 1L
            }
            require(parsed.isNotEmpty() && parsed.last().second == nextCursor) {
                "Withdrawal batch does not reach next_cursor"
            }

            parsed.forEach { (eventId, cursor) ->
                db.execSQL(
                    "INSERT INTO applied_withdrawal_events(event_id,cursor,applied_at) VALUES(?,?,strftime('%s','now'))",
                    arrayOf(eventId, cursor)
                )
            }
            // Conservative invalidation: DTC, component/sensor, fuse/relay and wiring/pinout.
            db.delete("dtc_cache", null, null)
            db.delete("component_cache", null, null)
            db.delete("vehicle_cache", null, null)
            db.execSQL("UPDATE withdrawal_sync_state SET cursor=? WHERE singleton_id=1", arrayOf(nextCursor))
            db.setTransactionSuccessful()
            return true
        } finally {
            db.endTransaction()
        }
    }

    /** Full, explicit recovery for HTTP 409 (local cursor ahead of server).
     * Clears every technical cache and resets the event ledger in one transaction.
     * The client must then replay the withdrawal feed from cursor zero.
     */
    fun resetForWithdrawalResync() {
        val db = writableDatabase
        db.beginTransaction()
        try {
            db.delete("dtc_cache", null, null)
            db.delete("component_cache", null, null)
            db.delete("vehicle_cache", null, null)
            db.delete("applied_withdrawal_events", null, null)
            db.execSQL("UPDATE withdrawal_sync_state SET cursor=0 WHERE singleton_id=1")
            db.setTransactionSuccessful()
        } finally {
            db.endTransaction()
        }
    }

    /** Approved vehicle selector responses for offline reuse; withdrawals invalidate this cache. */
    fun getVehicle(key: String): String? {
        val now = System.currentTimeMillis() / 1000L
        val maxAge = 30L * 24L * 60L * 60L
        writableDatabase.delete("vehicle_cache", "saved_at < ?", arrayOf((now - maxAge).toString()))
        return readableDatabase.rawQuery(
            "SELECT payload FROM vehicle_cache WHERE cache_key=? AND saved_at>=?",
            arrayOf(key, (now - maxAge).toString())
        ).use { if (it.moveToFirst()) it.getString(0) else null }
    }

    fun putVehicle(key: String, payload: String) {
        val db = writableDatabase
        db.beginTransaction()
        try {
            db.execSQL(
                "INSERT OR REPLACE INTO vehicle_cache(cache_key,payload,saved_at) VALUES(?,?,strftime('%s','now'))",
                arrayOf(key, payload)
            )
            db.execSQL(
                "DELETE FROM vehicle_cache WHERE cache_key NOT IN (SELECT cache_key FROM vehicle_cache ORDER BY saved_at DESC LIMIT ?)",
                arrayOf(500)
            )
            db.setTransactionSuccessful()
        } finally { db.endTransaction() }
    }

    /** Expired records are removed and never returned as valid offline results. */
    fun get(key: String): String? {
        val now = System.currentTimeMillis() / 1000L
        writableDatabase.delete("dtc_cache", "saved_at < ?", arrayOf((now - MAX_AGE_SECONDS).toString()))
        return readableDatabase.rawQuery(
            "SELECT payload FROM dtc_cache WHERE cache_key=? AND saved_at>=?",
            arrayOf(key, (now - MAX_AGE_SECONDS).toString())
        ).use { if (it.moveToFirst()) it.getString(0) else null }
    }

    /** Shared bounded cache for approved fuse, relay, component, and wiring responses. */
    fun getComponent(key: String): String? {
        val now = System.currentTimeMillis() / 1000L
        writableDatabase.delete("component_cache", "saved_at < ?", arrayOf((now - MAX_AGE_SECONDS).toString()))
        return readableDatabase.rawQuery(
            "SELECT payload FROM component_cache WHERE cache_key=? AND saved_at>=?",
            arrayOf(key, (now - MAX_AGE_SECONDS).toString())
        ).use { if (it.moveToFirst()) it.getString(0) else null }
    }

    fun putComponent(key: String, payload: String) {
        val db = writableDatabase
        db.beginTransaction()
        try {
            db.execSQL(
                "INSERT OR REPLACE INTO component_cache(cache_key,payload,saved_at) VALUES(?,?,strftime('%s','now'))",
                arrayOf(key, payload)
            )
            db.execSQL(
                "DELETE FROM component_cache WHERE cache_key NOT IN (SELECT cache_key FROM component_cache ORDER BY saved_at DESC LIMIT ?)",
                arrayOf(MAX_ENTRIES)
            )
            db.setTransactionSuccessful()
        } finally { db.endTransaction() }
    }

    /** Stores only successful server payloads; keep the newest 500 entries. */
    fun put(key: String, payload: String) {
        val db = writableDatabase
        db.beginTransaction()
        try {
            db.execSQL(
                "INSERT OR REPLACE INTO dtc_cache(cache_key,payload,saved_at) VALUES(?,?,strftime('%s','now'))",
                arrayOf(key, payload)
            )
            db.execSQL(
                "DELETE FROM dtc_cache WHERE cache_key NOT IN (SELECT cache_key FROM dtc_cache ORDER BY saved_at DESC LIMIT ?)",
                arrayOf(MAX_ENTRIES)
            )
            db.setTransactionSuccessful()
        } finally {
            db.endTransaction()
        }
    }
}
