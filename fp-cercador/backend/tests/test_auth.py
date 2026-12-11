"""Tests dels endpoints /api/auth/* — BD en fitxer temporal, email mockejat."""
import os
import json
import pytest
from unittest.mock import patch

# Establir totes les env vars ABANS de la primera importació d'app
os.environ.setdefault("ADMIN_TOKEN", "test-token")
os.environ.setdefault("SECRET_KEY", "test-secret")
os.environ.setdefault("BASE_URL", "http://localhost")

# Importació única de l'app (sense reload, evita reinici del scheduler)
from app import app as flask_app  # noqa: E402
import db  # noqa: E402

flask_app.config["TESTING"] = True
flask_app.config["DEBUG"] = True  # Secure=False per a cookies en tests locals


@pytest.fixture(autouse=True)
def fresh_db(tmp_path):
    """Crea una BD temporal neta per a cada test i restaura DB_PATH al final."""
    test_db = str(tmp_path / "test.db")
    original = os.environ.get("DB_PATH")
    os.environ["DB_PATH"] = test_db
    db.init_db(db_path=test_db)
    yield test_db
    if original is None:
        os.environ.pop("DB_PATH", None)
    else:
        os.environ["DB_PATH"] = original


@pytest.fixture
def client():
    with flask_app.test_client() as c:
        yield c


@pytest.fixture(autouse=True)
def sync_background(request, monkeypatch):
    """Background emails run inline so the tests can count them (not for the timing test)."""
    if request.node.name != "test_he_oblidat_la_contrasenya_no_espera_el_correu":
        import app as app_module
        monkeypatch.setattr(app_module, "_run_in_background", lambda fn: fn())


def _register(client, email="user@test.com", password="password123"):
    with patch("email_service.send_verification_email"):
        return client.post(
            "/api/auth/register",
            data=json.dumps({"email": email, "password": password}),
            content_type="application/json",
        )


def _verify_user(email="user@test.com"):
    """Marca l'usuari com a verificat directament a la BD del test actiu."""
    conn = db.get_db()  # llegeix os.environ["DB_PATH"] — establert per fresh_db
    conn.execute("UPDATE users SET verified = 1 WHERE email = ?", (email,))
    conn.commit()
    conn.close()


def _login(client, email="user@test.com", password="password123"):
    return client.post(
        "/api/auth/login",
        data=json.dumps({"email": email, "password": password}),
        content_type="application/json",
    )


# ---------------------------------------------------------------------------
# Registre
# ---------------------------------------------------------------------------

def test_register_ok(client):
    rv = _register(client)
    assert rv.status_code == 201
    assert "Revisa el teu correu" in rv.get_json()["message"]


# --- Pla 070: el registre no revela quins emails ja tenen compte ---

def _register_mails(client, email="user@test.com", password="password123"):
    """Registra i retorna (resposta, correus de verificació, correus «ja tens compte»)."""
    with patch("email_service.send_verification_email") as verify, \
         patch("email_service.send_existing_account_email") as existing:
        rv = client.post("/api/auth/register", data=json.dumps({"email": email, "password": password}),
                         content_type="application/json")
    return rv, verify, existing


def _users(email="user@test.com"):
    conn = db.get_db()
    n = conn.execute("SELECT count(*) FROM users WHERE email = ?", (email,)).fetchone()[0]
    conn.close()
    return n


def test_register_email_duplicat_respon_igual_i_avisa_per_correu(client):
    first, _, _ = _register_mails(client)
    _verify_user()
    second, verify, existing = _register_mails(client, password="unaaltra123")
    assert (second.status_code, second.get_json()) == (first.status_code, first.get_json()) == (
        201, {"message": "Revisa el teu correu: t'hem enviat un missatge per continuar."})
    assert verify.call_count == 0 and existing.call_count == 1
    assert existing.call_args[0][0] == "user@test.com"
    assert _users() == 1
    assert _login(client).status_code == 200            # la contrasenya no ha canviat
    _, _, again = _register_mails(client)              # un sol correu per email i hora
    assert again.call_count == 0


def test_register_duplicat_sense_verificar_reenvia_la_verificacio(client):
    _register_mails(client)
    _expire_verify_tokens()
    rv, verify, existing = _register_mails(client)
    assert rv.status_code == 201 and verify.call_count == 1 and existing.call_count == 0
    rv, verify, existing = _register_mails(client)      # dins del marge: res
    assert rv.status_code == 201 and verify.call_count == 0 and existing.call_count == 0


def test_register_duplicat_d_un_compte_bloquejat_no_envia_res(client):
    _register_mails(client)
    _verify_user()
    conn = db.get_db()
    conn.execute("UPDATE users SET is_active = 0 WHERE email = 'user@test.com'")
    conn.commit()
    conn.close()
    rv, verify, existing = _register_mails(client)
    assert rv.status_code == 201 and verify.call_count == 0 and existing.call_count == 0


def test_register_password_curta(client):
    rv = _register(client, password="abc")
    assert rv.status_code == 400


def test_register_email_invalid(client):
    rv = _register(client, email="noesunemail")
    assert rv.status_code == 400


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------

def test_login_sense_verificar(client):
    _register(client)
    rv = _login(client)
    assert rv.status_code == 403


def test_login_ok(client):
    _register(client)
    _verify_user()
    rv = _login(client)
    assert rv.status_code == 200
    assert rv.get_json()["user"]["email"] == "user@test.com"
    assert "session" in rv.headers.get("Set-Cookie", "")


def test_login_password_incorrecta(client):
    _register(client)
    _verify_user()
    rv = _login(client, password="wrongpassword")
    assert rv.status_code == 401


def test_login_email_inexistent(client):
    rv = _login(client, email="nobody@test.com")
    assert rv.status_code == 401


# ---------------------------------------------------------------------------
# /me
# ---------------------------------------------------------------------------

def test_me_sense_sessio(client):
    rv = client.get("/api/auth/me")
    assert rv.status_code == 401


def test_me_amb_sessio(client):
    _register(client)
    _verify_user()
    _login(client)
    rv = client.get("/api/auth/me")
    assert rv.status_code == 200
    assert rv.get_json()["email"] == "user@test.com"


# ---------------------------------------------------------------------------
# Logout
# ---------------------------------------------------------------------------

def test_logout_esborra_sessio(client):
    _register(client)
    _verify_user()
    _login(client)
    rv = client.post("/api/auth/logout")
    assert rv.status_code == 200
    assert client.get("/api/auth/me").status_code == 401


# ---------------------------------------------------------------------------
# Forgot / reset password
# ---------------------------------------------------------------------------

def test_forgot_password_sempre_200(client):
    with patch("email_service.send_password_reset_email"):
        rv = client.post(
            "/api/auth/forgot-password",
            data=json.dumps({"email": "ningú@test.com"}),
            content_type="application/json",
        )
    assert rv.status_code == 200


def test_reset_password_token_invalid(client):
    rv = client.post(
        "/api/auth/reset-password",
        data=json.dumps({"token": "tokeninexistent", "password": "novapassword123"}),
        content_type="application/json",
    )
    assert rv.status_code == 400


def test_reset_password_ok(client):
    """Flux complet: forgot → reset → login amb nova contrasenya."""
    _register(client)
    _verify_user()

    reset_token = None
    def capture_reset(email, token, base_url):
        nonlocal reset_token
        reset_token = token

    with patch("email_service.send_password_reset_email", side_effect=capture_reset):
        client.post(
            "/api/auth/forgot-password",
            data=json.dumps({"email": "user@test.com"}),
            content_type="application/json",
        )

    assert reset_token is not None
    rv = client.post(
        "/api/auth/reset-password",
        data=json.dumps({"token": reset_token, "password": "novapassword99"}),
        content_type="application/json",
    )
    assert rv.status_code == 200
    assert _login(client, password="novapassword99").status_code == 200


# ---------------------------------------------------------------------------
# Rate limiting
# ---------------------------------------------------------------------------

def test_rate_limit_login(client):
    _register(client)
    _verify_user()
    for _ in range(5):
        _login(client, password="malpassword")
    rv = _login(client, password="malpassword")
    assert rv.status_code == 429


def _login_via_proxy(client, real_ip, email="user@test.com", password="password123"):
    """Simula nginx: la connexió ve de loopback i la IP real arriba a X-Real-IP."""
    return client.post(
        "/api/auth/login",
        data=json.dumps({"email": email, "password": password}),
        content_type="application/json",
        headers={"X-Real-IP": real_ip},
        environ_base={"REMOTE_ADDR": "127.0.0.1"},
    )


def test_rate_limit_login_per_client_darrere_proxy(client):
    """Els intents fallits d'un client no bloquegen el login d'un altre client."""
    _register(client)
    _verify_user()
    for _ in range(5):
        _login_via_proxy(client, "203.0.113.66", password="malpassword")
    assert _login_via_proxy(client, "203.0.113.66").status_code == 429
    assert _login_via_proxy(client, "198.51.100.7").status_code == 200


def test_rate_limit_login_ignora_x_real_ip_si_no_ve_del_proxy(client):
    """Un client directe no pot esquivar el límit canviant X-Real-IP."""
    _register(client)
    _verify_user()
    for i in range(5):
        client.post(
            "/api/auth/login",
            data=json.dumps({"email": "user@test.com", "password": "malpassword"}),
            content_type="application/json",
            headers={"X-Real-IP": f"10.0.0.{i}"},
            environ_base={"REMOTE_ADDR": "192.0.2.10"},
        )
    rv = client.post(
        "/api/auth/login",
        data=json.dumps({"email": "user@test.com", "password": "password123"}),
        content_type="application/json",
        headers={"X-Real-IP": "10.0.0.99"},
        environ_base={"REMOTE_ADDR": "192.0.2.10"},
    )
    assert rv.status_code == 429


# ---------------------------------------------------------------------------
# Límits d'enviament d'emails (forgot-password / register)
# ---------------------------------------------------------------------------

def _forgot(client, email="user@test.com", real_ip=None):
    kwargs = {}
    if real_ip:
        kwargs = {"headers": {"X-Real-IP": real_ip}, "environ_base": {"REMOTE_ADDR": "127.0.0.1"}}
    return client.post(
        "/api/auth/forgot-password",
        data=json.dumps({"email": email}),
        content_type="application/json",
        **kwargs,
    )


def test_forgot_password_un_sol_email_per_compte_cada_15_minuts(client):
    _register(client)
    _verify_user()
    with patch("email_service.send_password_reset_email") as send:
        first = _forgot(client, real_ip="203.0.113.1")
        second = _forgot(client, real_ip="203.0.113.2")
    assert first.status_code == 200
    assert second.status_code == 200
    assert second.get_json() == first.get_json()
    assert send.call_count == 1


def test_forgot_password_limit_per_ip(client):
    with patch("email_service.send_password_reset_email"):
        codes = [_forgot(client, email=f"nobody{i}@test.com", real_ip="203.0.113.9").status_code
                 for i in range(21)]
    assert codes[:20] == [200] * 20
    assert codes[20] == 429
    with patch("email_service.send_password_reset_email"):
        assert _forgot(client, email="altre@test.com", real_ip="198.51.100.1").status_code == 200


def test_register_limit_per_ip(client):
    def reg(i, ip):
        with patch("email_service.send_verification_email") as send:
            rv = client.post(
                "/api/auth/register",
                data=json.dumps({"email": f"u{i}@test.com", "password": "password123"}),
                content_type="application/json",
                headers={"X-Real-IP": ip},
                environ_base={"REMOTE_ADDR": "127.0.0.1"},
            )
        return rv.status_code, send.call_count
    results = [reg(i, "203.0.113.20") for i in range(21)]
    assert all(r == (201, 1) for r in results[:20])
    assert results[20] == (429, 0)
    assert reg(99, "198.51.100.2") == (201, 1)


# ---------------------------------------------------------------------------
# Google OAuth: vinculació per email
# ---------------------------------------------------------------------------

def _google_callback(client, monkeypatch, userinfo):
    """Completa el callback amb Google mockejat; retorna la resposta."""
    from unittest.mock import MagicMock
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-client")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test-secret")
    token_resp = MagicMock(ok=True)
    token_resp.json.return_value = {"access_token": "at"}
    info_resp = MagicMock(ok=True)
    info_resp.json.return_value = userinfo
    client.set_cookie("oauth_state", "st")
    with patch("app.requests.post", return_value=token_resp), \
         patch("app.requests.get", return_value=info_resp):
        return client.get("/api/auth/google/callback?state=st&code=c")


def _google_id(email):
    conn = db.get_db()
    row = conn.execute("SELECT google_id FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()
    return row[0] if row else None


def test_google_sobre_compte_no_verificat_invalida_la_contrasenya_previa(client, monkeypatch):
    """Pre-hijack: qui registra l'email d'un altre no pot entrar després que el titular usi Google."""
    _register(client, email="victim@test.com", password="attackerpass1")
    rv = _google_callback(client, monkeypatch,
                          {"sub": "g-victim", "email": "victim@test.com", "email_verified": True})
    assert rv.status_code == 302 and "google=1" in rv.headers["Location"]
    assert _google_id("victim@test.com") == "g-victim"
    with flask_app.test_client() as attacker:
        assert _login(attacker, email="victim@test.com", password="attackerpass1").status_code == 401


def test_google_sobre_compte_verificat_conserva_la_contrasenya(client, monkeypatch):
    _register(client, email="owner@test.com", password="ownerpass99")
    _verify_user("owner@test.com")
    rv = _google_callback(client, monkeypatch,
                          {"sub": "g-owner", "email": "owner@test.com", "email_verified": True})
    assert "google=1" in rv.headers["Location"]
    with flask_app.test_client() as other:
        assert _login(other, email="owner@test.com", password="ownerpass99").status_code == 200


@pytest.mark.parametrize("claim", [{"email_verified": False}, {}])
def test_google_sense_email_verificat_no_vincula_ni_inicia_sessio(client, monkeypatch, claim):
    _register(client, email="owner@test.com", password="ownerpass99")
    _verify_user("owner@test.com")
    rv = _google_callback(client, monkeypatch, {"sub": "g-x", "email": "owner@test.com", **claim})
    assert "google_error=" in rv.headers["Location"]
    assert _google_id("owner@test.com") is None
    assert "session=" not in rv.headers.get("Set-Cookie", "")


# ---------------------------------------------------------------------------
# Reset de contrasenya: revoca sessions i altres tokens de reset
# ---------------------------------------------------------------------------

def test_reset_password_revoca_sessions_i_altres_tokens(client):
    _register(client)
    _verify_user()
    assert _login(client).status_code == 200  # sessió prèvia al reset
    with patch("email_service.send_password_reset_email"):
        client.post("/api/auth/forgot-password", data=json.dumps({"email": "user@test.com"}),
                    content_type="application/json")
    conn = db.get_db()
    tok_a = conn.execute("SELECT token FROM tokens WHERE type = 'password_reset'").fetchone()[0]
    # un segon token de reset pendent (p. ex. demanat abans del cooldown)
    conn.execute("INSERT INTO tokens (user_id, token, type, expires_at) "
                 "SELECT id, 'tok-b', 'password_reset', datetime('now', '+1 hour') FROM users")
    conn.commit()
    conn.close()

    with flask_app.test_client() as other:
        rv = other.post("/api/auth/reset-password",
                        data=json.dumps({"token": tok_a, "password": "novapassword99"}),
                        content_type="application/json")
        assert rv.status_code == 200
        reuse = other.post("/api/auth/reset-password",
                           data=json.dumps({"token": "tok-b", "password": "altrapassword99"}),
                           content_type="application/json")
        assert reuse.status_code == 400

    assert client.get("/api/auth/me").status_code == 401


# ---------------------------------------------------------------------------
# Reenviament de la verificació
# ---------------------------------------------------------------------------

def _resend(client, email="user@test.com"):
    return client.post("/api/auth/resend-verification", data=json.dumps({"email": email}),
                       content_type="application/json")


def _expire_verify_tokens():
    # Simulates the passing of time: the tokens expire and the earlier sends leave the limit windows.
    conn = db.get_db()
    conn.execute("UPDATE tokens SET created_at = '2000-01-01 00:00:00', expires_at = '2000-01-02 00:00:00' "
                 "WHERE type = 'email_verify'")
    conn.execute("UPDATE verify_sends SET sent_at = '2000-01-01 00:00:00'")
    conn.commit()
    conn.close()


def test_login_no_verificat_indica_que_es_pot_reenviar(client):
    _register(client)
    resp = _login(client)
    assert resp.status_code == 403
    assert resp.get_json()["code"] == "unverified"


def test_reenviament_dona_un_enllac_nou_que_verifica_el_compte(client):
    _register(client)
    _expire_verify_tokens()
    with patch("email_service.send_verification_email") as send:
        resp = _resend(client)
    assert resp.status_code == 200
    assert send.call_count == 1
    token = send.call_args[0][1]
    assert client.get(f"/api/auth/verify?token={token}").status_code == 302
    assert _login(client).status_code == 200


def test_reenviament_no_revela_res_ni_envia_si_no_toca(client):
    _register(client)                       # token acabat de crear: dins del marge de 2 minuts
    _register(client, email="ok@test.com")
    _verify_user("ok@test.com")
    with patch("email_service.send_verification_email") as send:
        responses = [_resend(client), _resend(client, "ok@test.com"), _resend(client, "ningu@test.com"),
                     client.post("/api/auth/resend-verification", data="[1]", content_type="application/json")]
    assert send.call_count == 0
    assert {r.status_code for r in responses} == {200}
    assert len({json.dumps(r.get_json(), sort_keys=True) for r in responses}) == 1


# ---------------------------------------------------------------------------
# Pla 117: pre-registration and verification email limit
# ---------------------------------------------------------------------------

def _age_verify_sends(minutes):
    conn = db.get_db()
    conn.execute("UPDATE verify_sends SET sent_at = datetime(sent_at, ?)", (f"-{minutes} minutes",))
    conn.commit()
    conn.close()


def test_registre_previ_no_fixa_la_contrasenya_en_verificar(client):
    _, first, _ = _register_mails(client, password="atacant123")
    first_token = first.call_args[0][1]
    _age_verify_sends(3)
    _, second, _ = _register_mails(client, password="victima123")
    second_token = second.call_args[0][1]
    assert client.get(f"/api/auth/verify?token={first_token}").status_code == 400
    assert client.get(f"/api/auth/verify?token={second_token}").status_code == 302
    assert _login(client, password="atacant123").status_code == 401
    assert _login(client, password="victima123").status_code == 200


def test_verificar_tanca_les_sessions_i_tokens_anteriors(client):
    _, verify, _ = _register_mails(client)
    token = verify.call_args[0][1]
    conn = db.get_db()
    uid = conn.execute("SELECT id FROM users WHERE email = 'user@test.com'").fetchone()[0]
    conn.execute("INSERT INTO sessions (user_id, token, expires_at, ip) "
                 "VALUES (?, 'old-session', datetime('now', '+1 day'), '1.2.3.4')", (uid,))
    conn.execute("INSERT INTO tokens (user_id, token, type, expires_at) "
                 "VALUES (?, 'old-reset', 'password_reset', datetime('now', '+1 day'))", (uid,))
    conn.commit()
    conn.close()
    assert client.get(f"/api/auth/verify?token={token}").status_code == 302
    conn = db.get_db()
    left = (conn.execute("SELECT count(*) FROM sessions WHERE user_id = ?", (uid,)).fetchone()[0],
            conn.execute("SELECT count(*) FROM tokens WHERE user_id = ?", (uid,)).fetchone()[0])
    conn.close()
    assert left == (0, 0)


def test_maxim_tres_correus_de_verificacio_al_dia(client):
    sent = 0
    for i in range(30):
        if i % 2:
            _, verify, _ = _register_mails(client)
            sent += verify.call_count
        else:
            with patch("email_service.send_verification_email") as verify:
                _resend(client)
            sent += verify.call_count
        _age_verify_sends(3)          # past the 2-minute cooldown, still inside the 24 h window
    assert sent == 3


def test_login_fallit_sempre_comprova_un_hash(client):
    _register(client)
    _verify_user()
    conn = db.get_db()
    conn.execute("INSERT INTO users (email, password_hash, verified) VALUES ('g@test.com', 'google', 1)")
    conn.commit()
    conn.close()
    import werkzeug.security as ws
    for email, password in (("ningu@test.com", "x" * 10), ("g@test.com", "google"),
                            ("user@test.com", "incorrecta1")):
        with patch.object(ws, "check_password_hash", wraps=ws.check_password_hash) as check:
            assert _login(client, email=email, password=password).status_code == 401
        assert check.call_count == 1, email


def test_he_oblidat_la_contrasenya_no_espera_el_correu(client):
    # Pla 117: an existing account must not answer slower than a missing one.
    import time
    _register(client)
    _verify_user()
    with patch("email_service.send_password_reset_email", side_effect=lambda *a: time.sleep(0.5)) as send:
        start = time.monotonic()
        rv = client.post("/api/auth/forgot-password", data=json.dumps({"email": "user@test.com"}),
                         content_type="application/json")
        elapsed = time.monotonic() - start
        time.sleep(0.6)                      # let the thread finish inside the patch
    assert rv.status_code == 200 and elapsed < 0.2
    assert send.call_count == 1
