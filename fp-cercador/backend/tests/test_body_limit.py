"""Plan 117: MAX_CONTENT_LENGTH (64 KiB) must not reject the largest legitimate requests.

Each admin write endpoint gets its longest accepted text, written with multi-byte characters so the
JSON body is as large as a browser could send, and must save it (not answer 413).
"""
import json
import os

import pytest

os.environ.setdefault("ADMIN_TOKEN", "test-token")
os.environ.setdefault("SECRET_KEY", "test-secret")

import app as app_module  # noqa: E402
import db  # noqa: E402

flask_app = app_module.app
flask_app.config["TESTING"] = True
# JSON.stringify in the browser does not escape non-ASCII; Python's \uXXXX escapes are the worst case.
WIDE = "\U0001F600"   # 4 bytes in UTF-8, 12 bytes as a JSON escape (surrogate pair)


@pytest.fixture
def admin(tmp_path, monkeypatch):
    path = str(tmp_path / "t.db")
    monkeypatch.setenv("DB_PATH", path)
    db.init_db(db_path=path)
    with flask_app.test_client() as c:
        yield c


def _send(client, method, url, body):
    raw = json.dumps(body)               # ensure_ascii=True: the largest encoding
    return getattr(client, method)(url, data=raw, content_type="application/json",
                                   headers={"Authorization": f"Bearer {app_module.ADMIN_TOKEN}"}), len(raw)


def test_el_limit_es_de_64_kib():
    assert flask_app.config["MAX_CONTENT_LENGTH"] == 64 * 1024


def test_nota_d_un_comentari_al_maxim(admin):
    conn = db.get_db()
    conn.execute("INSERT INTO feedback (email, kind, message) VALUES ('a@b.c', 'error', 'x')")
    conn.commit()
    conn.close()
    note = WIDE * (app_module._FEEDBACK_NOTE_MAX_CHARS // 2)     # 2 UTF-16 units per emoji
    rv, size = _send(admin, "patch", "/api/admin/feedback/1", {"status": "done", "admin_note": note})
    assert rv.status_code == 200, (rv.status_code, size)


def test_titol_corregit_al_maxim(admin, monkeypatch):
    monkeypatch.setattr(app_module, "_titols_originals", lambda codi: {"ca": "Original", "es": "Original"})
    title = "à" * app_module._TITLE_OVERRIDE_MAX_CHARS
    rv, size = _send(admin, "put", "/api/admin/title-overrides/ADGG0208",
                     {"titol_ca": title, "titol_es": title})
    assert rv.status_code == 200, (rv.status_code, size, rv.get_json())


def test_terme_de_cerca_al_maxim(admin):
    rv, size = _send(admin, "put", "/api/admin/search-terms/ciutat",
                     {"es": "ñ" * app_module._SEARCH_TERM_ES_MAX})
    assert rv.status_code == 200, (rv.status_code, size, rv.get_json())


def test_que_em_falta_al_maxim_no_dona_413(admin):
    refs = ["R" * app_module._GAP_MAX_REF_LEN] * app_module._GAP_MAX_REFS
    rv, size = _send(admin, "post", "/api/que-em-falta", {"refs": refs})
    assert size > 10_000 and rv.status_code != 413
