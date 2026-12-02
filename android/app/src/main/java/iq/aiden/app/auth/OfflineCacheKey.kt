package iq.aiden.app.auth

import java.security.MessageDigest
import java.util.Locale

/** Collision-safe cache keys: each normalized field is length-prefixed before hashing. */
internal object OfflineCacheKey {
    fun of(vararg parts: String): String {
        val canonical = buildString {
            parts.forEach { part ->
                val normalized = part.trim().uppercase(Locale.ROOT)
                append(normalized.length).append(':').append(normalized).append(';')
            }
        }
        return MessageDigest.getInstance("SHA-256")
            .digest(canonical.toByteArray(Charsets.UTF_8))
            .joinToString("") { "%02x".format(it) }
    }
}
