-- AIDEN Migration 019: paid subscription entitlement ledger.
-- Payment processing is intentionally external; only an administrator-confirmed
-- payment/subscription is recorded here. No users are granted access by this migration.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS app_subscriptions (
    subscription_id TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES app_users(user_id) ON DELETE RESTRICT,
    plan_code TEXT NOT NULL CHECK(length(trim(plan_code)) BETWEEN 1 AND 40),
    status TEXT NOT NULL CHECK(status IN ('active','pending_payment','expired','cancelled','revoked')),
    starts_at INTEGER NOT NULL,
    ends_at INTEGER NOT NULL,
    payment_provider TEXT,
    payment_reference TEXT,
    activated_by INTEGER REFERENCES app_users(user_id) ON DELETE RESTRICT,
    activation_note TEXT NOT NULL CHECK(length(trim(activation_note)) BETWEEN 8 AND 500),
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL,
    revoked_by INTEGER REFERENCES app_users(user_id) ON DELETE RESTRICT,
    revoked_at INTEGER,
    revoke_note TEXT,
    CHECK(ends_at > starts_at),
    CHECK((payment_provider IS NULL AND payment_reference IS NULL)
       OR (payment_provider IS NOT NULL AND payment_reference IS NOT NULL)),
    CHECK((status='revoked' AND revoked_at IS NOT NULL AND revoked_by IS NOT NULL)
       OR status<>'revoked')
);

CREATE INDEX IF NOT EXISTS idx_app_subscriptions_user_status_expiry
    ON app_subscriptions(user_id,status,starts_at,ends_at);
CREATE UNIQUE INDEX IF NOT EXISTS idx_app_subscriptions_payment_reference
    ON app_subscriptions(payment_provider,payment_reference)
    WHERE payment_provider IS NOT NULL AND payment_reference IS NOT NULL;

INSERT OR IGNORE INTO schema_migrations(version,name)
VALUES(19,'Paid subscription entitlements and auditable admin activation ledger');
