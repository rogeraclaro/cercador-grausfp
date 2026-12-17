"""test_sepe_entitats_email.py — who gets the email of the SEPE entities (plan 119). No network."""
import json

import pytest

import app as app_module
import db
from scrapers import sepe_scraper
from tests.test_fpo_alerts_api import _login
from tests.test_fpo_api import fpo_data  # noqa: F401  (fixture: soc_*.json in tmp_path)
from tests.test_sepe_api import ENTITATS, SEPE_ROWS

URL = '/api/sepe/entitats/SSCE22'


@pytest.fixture
def env(fpo_data, monkeypatch):  # noqa: F811
    (fpo_data / 'sepe_especs.json').write_text(json.dumps(SEPE_ROWS), encoding='utf-8')
    monkeypatch.setattr(app_module, '_sepe_llista_cache', {'key': None, 'data': None})
    monkeypatch.setattr(app_module, 'SEPE_ENTITATS_DIR', str(fpo_data / 'sepe_entitats'))
    monkeypatch.setattr(app_module, 'SEPE_EMAIL_EXCLOSOS_PATH', str(fpo_data / 'exclosos.json'))
    monkeypatch.setattr(app_module, '_auth_rate_hits', {})
    monkeypatch.setattr(sepe_scraper, 'fetch_entitats', lambda *_a, **_k: [dict(e) for e in ENTITATS])
    test_db = str(fpo_data / 'test.db')
    monkeypatch.setenv('DB_PATH', test_db)
    db.init_db(db_path=test_db)
    return fpo_data


@pytest.fixture
def user(env):
    return _login('entitats@example.com')


def _sql(query):
    conn = db.get_db()
    conn.execute(query)
    conn.commit()
    conn.close()


def _email(client):
    return client.get(URL).get_json()['entitats'][0].get('email')


def test_signed_in_user_gets_the_email(user):
    r = user.get(URL)
    assert r.get_json()['entitats'][0]['email'] == 'info@a.es'
    assert r.get_json()['emailLimit'] is False
    assert r.headers['Cache-Control'] == 'private, no-store'


def test_anonymous_does_not_even_with_the_list_cached(user):
    user.get(URL)
    r = app_module.app.test_client().get(URL)
    assert 'email' not in r.get_json()['entitats'][0] and b'info@a.es' not in r.data


@pytest.mark.parametrize('query', [
    "UPDATE sessions SET expires_at = datetime('now', '-1 day')",
    "UPDATE users SET is_active = 0",
    "UPDATE users SET deleted_at = datetime('now')",
])
def test_expired_session_or_disabled_account_gets_no_email(user, query):
    _sql(query)
    assert _email(user) is None


def test_hourly_limit_keeps_the_list_without_emails(user, monkeypatch):
    monkeypatch.setattr(app_module, '_SEPE_EMAILS_RATE_LIMIT', 2)
    assert [_email(user) for _ in range(2)] == ['info@a.es'] * 2
    d = user.get(URL).get_json()
    assert d['total'] == 2 and d['emailLimit'] is True and 'email' not in d['entitats'][0]


def test_corrupt_exclusion_list_hides_every_address(user, env):
    (env / 'exclosos.json').write_text('[', encoding='utf-8')
    r = user.get(URL)
    assert r.status_code == 200 and b'info@a.es' not in r.data


def test_excluded_address_is_hidden(user, env):
    (env / 'exclosos.json').write_text(json.dumps([' INFO@a.es ']), encoding='utf-8')
    r = user.get(URL)
    assert b'info@a.es' not in r.data and r.get_json()['entitats'][0]['nom'] == 'ACADEMIA'
