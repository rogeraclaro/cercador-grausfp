-- Migration 020: verification emails sent per account (plan 117, section 3)
-- One row per verification email. Register and resend-verification share the limit: one every
-- 2 minutes and at most 3 in 24 hours. The daily purge removes rows older than 2 days.

CREATE TABLE IF NOT EXISTS verify_sends (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    sent_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_verify_sends_user ON verify_sends(user_id, sent_at);

INSERT INTO schema_version (version) VALUES (20);
