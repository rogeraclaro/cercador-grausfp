"""Pla 053: preferència global d'emails automàtics (PATCH /api/auth/email-prefs i filtre als serveis)."""
import json
import os

import pytest

import db
import fpo_alerts_service
from tests.test_auth import _login, _register, _verify_user  # noqa: F401 (fixtures autouse a test_auth)
from tests.test_auth import client, fresh_db  # noqa: F401
from tests.test_fpo_agenda import FAMILIES
from tests.test_fpo_alerts_service import NOUS, _alert, _user


def _logged(client):
    _register(client)
    _verify_user()
    _login(client)


def _patch(client, body):
    return client.patch('/api/auth/email-prefs', data=json.dumps(body), content_type='application/json')


def test_per_defecte_es_reben(client):
    _logged(client)
    assert client.get('/api/auth/me').get_json()['email_notifications'] is True


def test_es_poden_aturar_i_tornar_a_activar(client):
    _logged(client)
    r = _patch(client, {'email_notifications': False})
    assert r.status_code == 200 and r.get_json() == {'email_notifications': False}
    assert client.get('/api/auth/me').get_json()['email_notifications'] is False
    assert _patch(client, {'email_notifications': True}).get_json() == {'email_notifications': True}
    assert client.get('/api/auth/me').get_json()['email_notifications'] is True


def test_sense_sessio_401(client):
    assert _patch(client, {'email_notifications': False}).status_code == 401


@pytest.mark.parametrize('body', [{}, {'email_notifications': 'false'}, {'email_notifications': 0}, []])
def test_valor_invalid_400(client, body):
    _logged(client)
    assert _patch(client, body).status_code == 400
    assert client.get('/api/auth/me').get_json()['email_notifications'] is True   # no ha canviat


def test_alertes_fpo_no_s_envien_a_qui_les_ha_aturat(tmp_path, monkeypatch):
    from unittest.mock import patch
    path = str(tmp_path / 'p.db')
    monkeypatch.setenv('DB_PATH', path)
    conn = db.init_db(db_path=path)
    try:
        _alert(conn, _user(conn, 'si@example.com'), familia='ADG')
        no = _user(conn, 'no@example.com')
        conn.execute('UPDATE users SET email_notifications = 0 WHERE id = ?', (no,))
        conn.commit()
        _alert(conn, no, familia='ADG')
        with patch('email_service.send_email') as send:
            assert fpo_alerts_service.dispatch(NOUS, 'https://grausfp.test', FAMILIES) == 1
        assert [c[0][0] for c in send.call_args_list] == ['si@example.com']
    finally:
        conn.close()


@pytest.mark.parametrize('service', ['alerts_service.py', 'centres_watch_service.py',
                                     'fpo_alerts_service.py', 'sepe_entity_alerts_service.py'])
def test_tots_els_avisos_automatics_respecten_la_preferencia(service):
    # Un servei nou que enviï avisos a usuaris ha de filtrar igual (vegeu el pla 053).
    src = open(os.path.join(os.path.dirname(__file__), '..', service), encoding='utf-8').read()
    assert 'u.email_notifications = 1' in src


@pytest.mark.parametrize('service', ['alerts_service.py', 'centres_watch_service.py',
                                     'fpo_alerts_service.py', 'sepe_entity_alerts_service.py'])
def test_cap_avis_automatic_a_comptes_desactivats(service):
    # Pla 117: an account an admin has deactivated receives no automatic email.
    src = open(os.path.join(os.path.dirname(__file__), '..', service), encoding='utf-8').read()
    assert 'u.is_active = 1' in src
