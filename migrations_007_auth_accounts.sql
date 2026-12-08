-- AIDEN Migration 007: user accounts, role-based access and rotating refresh sessions.
-- SQLite reference implementation. Production deployment must use TLS and a managed DB.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS app_users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    email_normalized TEXT NOT NULL UNIQUE,
    username_normalized TEXT UNIQUE,
    display_name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'standard_user'
        CHECK (role IN ('admin','technician','standard_user')),
    account_status TEXT NOT NULL DEFAULT 'pending_approval'
        CHECK (account_status IN ('pending_approval','active','suspended','disabled')),
    token_version INTEGER NOT NULL DEFAULT 0 CHECK (token_version >= 0),
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL,
    last_login_at INTEGER
);

CREATE TABLE IF NOT EXISTS auth_refresh_sessions (
    session_id TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES app_users(user_id) ON DELETE CASCADE,
    token_hash TEXT NOT NULL UNIQUE,
    device_label TEXT,
    created_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL,
    revoked_at INTEGER,
    replaced_by_session_id TEXT REFERENCES auth_refresh_sessions(session_id),
    CHECK (expires_at > created_at)
);
CREATE INDEX IF NOT EXISTS idx_auth_refresh_user_active
    ON auth_refresh_sessions(user_id, revoked_at, expires_at);

CREATE TABLE IF NOT EXISTS auth_audit_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES app_users(user_id) ON DELETE SET NULL,
    event_type TEXT NOT NULL,
    event_time INTEGER NOT NULL,
    metadata_json TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_auth_audit_user_time
    ON auth_audit_events(user_id, event_time DESC);

-- A new account is deliberately not privileged and cannot sign in until approved.
-- The first administrator is provisioned out-of-band by backend/bootstrap_admin.py.

INSERT OR IGNORE INTO schema_migrations(version, name)
VALUES (7, 'user accounts, role-based access and rotating refresh sessions');
