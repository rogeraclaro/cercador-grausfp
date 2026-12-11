"""Tests per a db.py — tots corren contra :memory:, mai contra dades de producció."""
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import db


# Nombre de migracions de migrations/ (001_…sql, 002_…sql…): cada una deixa una fila a schema_version.
LATEST_VERSION = max(
    int(f[:3]) for f in os.listdir(db._MIGRATIONS_DIR) if f.endswith(".sql") and f[:3].isdigit()
)


@pytest.fixture
def mem_db():
    conn = db.init_db(db_path=":memory:")
    yield conn
    conn.close()


def test_schema_creates_all_tables(mem_db):
    tables = {
        r[0]
        for r in mem_db.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
    }
    expected = {
        "users", "sessions", "tokens", "login_attempts",
        "lists", "list_items", "alerts", "schema_version",
    }
    assert expected.issubset(tables)


def test_schema_version_is_latest_migration(mem_db):
    v = mem_db.execute("SELECT MAX(version) FROM schema_version").fetchone()[0]
    assert v == LATEST_VERSION


def test_foreign_keys_cascade(mem_db):
    mem_db.execute(
        "INSERT INTO users (email, password_hash) VALUES (?, ?)",
        ("test@test.com", "hash"),
    )
    mem_db.commit()
    uid = mem_db.execute(
        "SELECT id FROM users WHERE email='test@test.com'"
    ).fetchone()[0]
    mem_db.execute(
        "INSERT INTO sessions (user_id, token, expires_at) VALUES (?, ?, ?)",
        (uid, "tok123", "2099-01-01"),
    )
    mem_db.commit()
    mem_db.execute("DELETE FROM users WHERE id=?", (uid,))
    mem_db.commit()
    count = mem_db.execute(
        "SELECT COUNT(*) FROM sessions WHERE user_id=?", (uid,)
    ).fetchone()[0]
    assert count == 0


def test_run_migrations_idempotent(mem_db):
    db.run_migrations(mem_db)
    count = mem_db.execute(
        "SELECT COUNT(*) FROM schema_version"
    ).fetchone()[0]
    assert count == LATEST_VERSION


# --- Pla 111: purga de sessions i tokens caducats ---

def test_purge_expired_esborra_nomes_els_caducats(mem_db):
    mem_db.execute("INSERT INTO users (id, email, password_hash) VALUES (1, 'a@b.c', 'x')")
    for token, exp in (('s-old', "datetime('now', '-1 hour')"), ('s-new', "datetime('now', '+1 day')")):
        mem_db.execute(f"INSERT INTO sessions (user_id, token, expires_at, ip) VALUES (1, ?, {exp}, '1.2.3.4')", (token,))
    for token, exp in (('t-old', "datetime('now', '-1 day')"), ('t-new', "datetime('now', '+365 days')")):
        mem_db.execute(f"INSERT INTO tokens (user_id, token, type, expires_at) VALUES (1, ?, 'email_verify', {exp})", (token,))
    mem_db.execute("INSERT INTO verify_sends (user_id, sent_at) VALUES (1, datetime('now', '-3 days'))")
    mem_db.execute("INSERT INTO verify_sends (user_id) VALUES (1)")
    mem_db.commit()
    assert db.purge_expired(mem_db) == {'sessions': 1, 'tokens': 1, 'verify_sends': 1}
    assert [r[0] for r in mem_db.execute("SELECT token FROM sessions")] == ['s-new']
    assert [r[0] for r in mem_db.execute("SELECT token FROM tokens")] == ['t-new']
    assert mem_db.execute("SELECT count(*) FROM verify_sends").fetchone()[0] == 1
    assert db.purge_expired(mem_db) == {'sessions': 0, 'tokens': 0, 'verify_sends': 0}


def test_job_diari_de_purga(tmp_path, monkeypatch):
    import scheduler_service
    path = str(tmp_path / 'p111.db')
    conn = db.init_db(db_path=path)
    conn.execute("INSERT INTO users (id, email, password_hash) VALUES (1, 'a@b.c', 'x')")
    conn.execute("INSERT INTO sessions (user_id, token, expires_at) VALUES (1, 'old', datetime('now', '-1 day'))")
    conn.commit()
    conn.close()
    monkeypatch.setenv('DB_PATH', path)
    scheduler_service._run_purge_job()
    conn = db.get_db(path)
    assert conn.execute("SELECT count(*) FROM sessions").fetchone()[0] == 0
    conn.close()
