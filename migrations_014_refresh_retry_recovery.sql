-- Migration 014: short-lived, idempotent recovery for lost refresh responses.
-- The response is AES-GCM encrypted with a key derived from AIDEN_JWT_SECRET.
CREATE TABLE IF NOT EXISTS auth_refresh_recovery (
    old_token_hash TEXT PRIMARY KEY,
    idempotency_key TEXT NOT NULL,
    encrypted_response BLOB NOT NULL,
    created_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL,
    CHECK (expires_at > created_at)
);
CREATE INDEX IF NOT EXISTS idx_auth_refresh_recovery_expiry
    ON auth_refresh_recovery(expires_at);
