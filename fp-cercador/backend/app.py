"""
app.py — Flask application: rutes REST per al Cercador FP España.

Rutes:
  GET    /health                       → {"status": "ok"} (sense auth)
  GET    /api/ofertes                  → array JSON dels registres (200) o 503 si no hi ha dades
  GET    /api/refresh-status           → estat del darrer refresh (idle/running/done/error)
  GET    /api/refresh-history          → historial de refreshos (sense auth, màx 20 entrades)
  GET    /api/observatory              → dades agregades Observatori FP (públic)
  GET    /api/next-refresh             → data del proper refresh programat (sense auth)
  GET    /api/feed.rss               → Feed RSS 2.0 de novetats (sense auth)
  GET    /api/feed.json              → Feed JSON Feed 1.1 de novetats (sense auth)
  GET    /api/centres                  → centres per oferta (?codigo=ADGG0408 o ?id=12664)
  GET    /api/centres/count            → dict {clau: recompte} per a totes les ofertes
  POST   /api/admin/refresh            → llança el pipeline en background (requereix Bearer token)
  GET    /api/admin/scheduler          → retorna config scheduler periòdic (Phase 6, D-08)
  POST   /api/admin/scheduler          → actualitza config scheduler (Phase 6, D-08)
  DELETE /api/admin/scheduler          → desactiva scheduler (Phase 6, D-08)
  POST   /api/admin/refresh-centres    → llança scraping de centres en background (requereix Bearer token)
  GET    /api/admin/centres-status     → estat del darrer scraping de centres (sense auth)
  POST   /api/admin/refresh-ocupaciones → regenera ocupaciones.json (requereix Bearer token)
  GET    /api/admin/ocupaciones-status  → estat de la darrera regeneració (sense auth)
  GET    /api/favorites                → favorits de l'usuari autenticat (amb centres seleccionats)
  POST   /api/favorites                → afegeix oferta als favorits
  DELETE /api/favorites/<ref>        → elimina oferta dels favorits
  POST   /api/favorites/<ref>/centres         → marca un centre dins d'un favorit
  DELETE /api/favorites/<ref>/centres/<centre_id> → desmarca un centre d'un favorit
  POST   /api/feedback               → comentari d'usuari (anònim amb email; Pla 069)
  GET    /api/admin/feedback         → llista de comentaris (admin)
  PATCH  /api/admin/feedback/<id>    → estat i nota d'un comentari (admin)

Decisions de disseny:
  - Sense Blueprints: rutes no justifiquen la complexitat addicional
  - refresh_state.py: mòdul separat per a l'estat compartit (evita circulars)
  - hmac.compare_digest: comparació constant-time per evitar timing attacks
  - Thread(daemon=True): el pipeline no bloqueja l'aturada del servidor
  - DATA_PATH relatiu a __file__: correcte independentment del cwd de l'execució
  - scheduler_service.py: wrapper APScheduler per al refresh periòdic (Phase 6)
"""
import hmac
import json
import logging
import os
import re
import sys
import tempfile
import threading
import time
from datetime import date, datetime, timezone
from urllib.parse import urlsplit

import requests
import werkzeug.security as _werkzeug_security
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from flask import Flask, Response, jsonify, redirect, request
from flask_cors import CORS

import ca_es_terms
import cd_lomloe
import export_estructura
import compare
import gap
import familia_stats
import fpo_agenda
import fpo_alerts_service
import fpo_ext
import feed
import og_page
import especialitat_page
import grau_page
import graus_retirats
import sepe_retirades
import history
import itinerary
import itinerary_graph
import centres_inherit
import oferta_ref
import refresh_state
import scheduler_service
import sepe_entity_alerts_service
import titols
import uc_corr
import uc_index
from scrapers import buscador_scraper, pipeline, sepe_scraper
from scrapers.centres_scraper import build_centres_data

# ---------------------------------------------------------------------------
# Inicialització
# ---------------------------------------------------------------------------

load_dotenv()

ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")
if not ADMIN_TOKEN:
    raise RuntimeError("ADMIN_TOKEN not set. Create .env from .env.example.")

SECRET_KEY = os.environ.get("SECRET_KEY", "")
BASE_URL = os.environ.get("BASE_URL", "http://localhost:5001")
# Pla 077: domini públic per a canonical, og:url, sitemap i robots (sense barra final).
SITE_URL = os.environ.get("SITE_URL", "https://grausfp.es").rstrip("/")

DATA_PATH = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "data", "ofertes.json")
)

_DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
CICLOS_PATH = os.path.join(_DATA_DIR, "ciclos_fp.json")
# Pla 056: {codigo_c: [UC####_N]}. Els codis són les capçaleres MF de l'annex amb el prefix canviat, no UC
# llegides (pla 107): només serveix per relacionar el certificat amb els seus mòduls B (bloc C).
BC_LOE_PATH = os.path.join(_DATA_DIR, "bc_loe.json")
BC_LOMLOE_PATH = os.path.join(_DATA_DIR, "bc_lomloe.json")  # Pla 057: {codigo_c: [codigo_b]}
C_MODULOS_PATH = os.path.join(_DATA_DIR, "c_modulos.json")  # Pla 078: {codigo_c: [{num, name}]}
D_MODULOS_PATH = os.path.join(_DATA_DIR, "d_modulos.json")  # Pla 058: {str(id_d): {modulos, ensenanzaFP}}
C_LOE_ESTRUCTURA_PATH = os.path.join(_DATA_DIR, "c_loe_estructura.json")  # Pla 093: {codigo_c: {total_h, mf, mp}}
D_UC_CORR_PATH = os.path.join(_DATA_DIR, "d_uc_corr.json")  # Pla 091: {ref_d: {decret, vigent, convalida, acredita, notes}}
# Pla 107: {codigo_c: {ucs, font}}, la relació d'UC de l'annex de cada certificat LOE (les UC llegides).
C_LOE_UCS_PATH = os.path.join(_DATA_DIR, "c_loe_ucs.json")
B_CONTINGUT_PATH = os.path.join(_DATA_DIR, "b_contingut.json")  # Pla 068: {codigo_b: {ecp, ra}}
C_ECP_PATH = os.path.join(_DATA_DIR, "c_ecp.json")  # Pla 106: {codigo_c: [{codigo, text}]} (C del pla nou)
# Pla 107: errades d'impremta de les fonts que el cercador mostra corregides (fitxer versionat)
UC_ERRADES_PATH = os.path.join(os.path.dirname(__file__), "uc_errades_font.json")
A_LOE_PARES_PATH = os.path.join(_DATA_DIR, "a_loe_pares.json")  # Pla 068: {codigo_uf: [codigo_mf]}
CE_ACCES_PATH = os.path.join(_DATA_DIR, "ce_acces.json")  # Pla 074: {str(id_e): {d_ids, unmatched}}
SOC_CURSOS_PATH = os.path.join(_DATA_DIR, "soc_cursos.json")    # Pla 059: cursos FPO (SOC)
SOC_ESPECS_PATH = os.path.join(_DATA_DIR, "soc_especs.json")    # Pla 059: especialitats formatives (SOC)
SOC_CENTRES_PATH = os.path.join(_DATA_DIR, "soc_centres.json")  # Pla 059: centres de formació (SOC)
SEPE_ESPECS_PATH = os.path.join(_DATA_DIR, "sepe_especs.json")  # Pla 081: catàleg d'especialitats del SEPE
SEPE_PROGRAMES_DIR = os.path.join(_DATA_DIR, "sepe_programes")  # Pla 082: cache dels PDF de programa
SEPE_ENTITATS_DIR = os.path.join(_DATA_DIR, "sepe_entitats")  # Pla 099: cache de les entitats per especialitat
# Plan 119: JSON list of entity addresses never to show (an entity asked us to remove it). Optional file.
SEPE_EMAIL_EXCLOSOS_PATH = os.path.join(_DATA_DIR, "sepe_email_exclosos.json")
SEPE_PROGRAMES_PATH = os.path.join(_DATA_DIR, "sepe_programes.json")  # Pla 100: programes i ocupacions extrets
SEPE_RETIRADES_PATH = os.path.join(_DATA_DIR, sepe_retirades.REGISTRY_FILE)  # Pla 101: especialitats que surten del catàleg
FUNDAE_CURSOS_PATH = os.path.join(_DATA_DIR, "fundae_cursos.json")  # Pla 110: cursos subvencionats de tot l'Estat
EXT_CURSOS_PATH = os.path.join(_DATA_DIR, "ext_cursos.json")   # Pla 062: cursos FPO de PIMEC i Foment
_SOC_STALE_DAYS = 7  # llindar per avisar de dades FPO velles
OCUPACIONES_PATH = os.path.join(_DATA_DIR, "ocupaciones.json")
GRAUS_RETIRATS_PATH = graus_retirats.REGISTRY_PATH      # Pla 108: {ref: {registre, vist_per_ultim_cop, absent_des_de}}
GRAUS_SUBSTITUTS_PATH = graus_retirats.SUBSTITUTS_PATH  # Pla 108: fitxer versionat, revisat a mà
# Pla 113: [{old_code, old_name, old_norma, ref, norma, boe_id, on, cita}], equivalències oficials
# «certificat derogat → certificat nou» llegides del BOE (scripts/boe_equivalencies.py)
C_EQUIVALENCIES_PATH = os.path.join(_DATA_DIR, "c_equivalencies.json")
_CENTRES_PATH = os.path.join(_DATA_DIR, "centres.json")
_OFERTA_CENTRES_PATH = os.path.join(_DATA_DIR, "oferta_centres.json")
_CENTRES_NOUS_PATH = os.path.join(_DATA_DIR, "centres_nous_per_oferta.json")
_CENTRES_REFRESH_HISTORY_PATH = os.path.join(_DATA_DIR, "centres_refresh_history.json")
SOC_REFRESH_HISTORY_PATH = os.path.join(_DATA_DIR, "soc_refresh_history.json")  # Pla 059


def _append_centres_history(entry: dict) -> None:
    """Afegeix una entrada a l'historial de scraping de centres (fail-soft).

    Historial separat del de refresh d'ofertes (history.py) perquè aquell
    mòdul està especialitzat en families/denominacions/grados — forçar-hi
    el domini de centres seria pitjor que aquesta petita duplicació.
    """
    try:
        if os.path.exists(_CENTRES_REFRESH_HISTORY_PATH):
            with open(_CENTRES_REFRESH_HISTORY_PATH, encoding="utf-8") as f:
                hist = json.load(f)
        else:
            hist = []
    except (OSError, json.JSONDecodeError):
        hist = []
    hist.insert(0, entry)
    try:
        with open(_CENTRES_REFRESH_HISTORY_PATH, "w", encoding="utf-8") as f:
            json.dump(hist, f, ensure_ascii=False)
    except OSError as exc:
        logger.error("No s'ha pogut escriure %s: %s", _CENTRES_REFRESH_HISTORY_PATH, exc)
_centres_index: dict | None = None
_oferta_centres: dict | None = None


def _load_centres_data(force: bool = False):
    """force=True rellegeix els fitxers; cada global es reassigna d'un sol cop,
    de manera que una petició concurrent no troba mai None a mig recarregar."""
    global _centres_index, _oferta_centres
    if force:
        with open(_CENTRES_PATH, encoding="utf-8") as f:
            centres_index = {c["id"]: c for c in json.load(f)}
        with open(_OFERTA_CENTRES_PATH, encoding="utf-8") as f:
            oferta_centres = json.load(f)
        _centres_index, _oferta_centres = centres_index, oferta_centres
        return
    if _centres_index is None:
        with open(_CENTRES_PATH, encoding="utf-8") as f:
            centres_list = json.load(f)
        _centres_index = {c["id"]: c for c in centres_list}
    if _oferta_centres is None:
        with open(_OFERTA_CENTRES_PATH, encoding="utf-8") as f:
            _oferta_centres = json.load(f)


_effective_oc_cache: dict = {"key": None, "data": None}


def _get_effective_oferta_centres() -> dict:
    """
    oferta_centres.json (dades crues del scraping) + centres heretats per a
    A/B LOE via el certificat C pare (Pla 056), amb clau str(id) com D/E.
    Cache invalidada per mtimes de ofertes.json, bc_loe.json i
    oferta_centres.json. No es persisteix mai: seria ~20 MB de duplicats.
    """
    _load_centres_data()

    def _mtime(path):
        return os.path.getmtime(path) if os.path.exists(path) else None

    key = (_mtime(DATA_PATH), _mtime(BC_LOE_PATH), _mtime(BC_LOMLOE_PATH),
           _mtime(_OFERTA_CENTRES_PATH), _mtime(A_LOE_PARES_PATH))
    if _effective_oc_cache["key"] == key and _effective_oc_cache["data"] is not None:
        return _effective_oc_cache["data"]

    inherited: dict = {}
    catalog = _get_catalog()
    if catalog:
        inherited = centres_inherit.build_inherited(
            catalog["records"], _get_itinerary_index(), _get_bc_loe_inverse(), _oferta_centres,
            bc_lomloe=_get_bc_lomloe(),
        )

    data = {**_oferta_centres, **inherited}
    _effective_oc_cache.update(key=key, data=data)
    return data


# ---------------------------------------------------------------------------
# Pla 076 — catàleg per ref (clau estable) i traducció dels paràmetres antics
# ---------------------------------------------------------------------------

_catalog_cache: dict = {"key": None, "data": None}


def _get_catalog() -> dict | None:
    """
    ofertes.json amb `ref` garantit (els fitxers d'abans del Pla 076 no en
    porten) i índexs per ref, per id vigent i per codi. None si no es pot llegir.
    """
    try:
        key = (DATA_PATH, os.path.getmtime(DATA_PATH))
    except OSError:
        return None
    if _catalog_cache["key"] == key:
        return _catalog_cache["data"]
    try:
        with open(DATA_PATH, encoding="utf-8") as f:
            records = oferta_ref.ensure_refs(json.load(f))
    except (OSError, ValueError) as exc:
        logger.error("_get_catalog: ofertes.json il·legible o amb refs repetits: %s", exc)
        return None
    by_codigo: dict = {}
    for r in records:
        if r.get("codigo"):
            by_codigo.setdefault(r["codigo"], []).append(r)
    data = {
        "records": records,
        "by_ref": {r["ref"]: r for r in records},
        "by_id": {r["id"]: r for r in records},
        "by_codigo": by_codigo,
    }
    _catalog_cache.update(key=key, data=data)
    return data


def _resolve_oferta(ref=None, oferta_id=None, codigo=None) -> dict | None:
    """
    Registre vigent per ref; o, per als paràmetres antics, per id (pot apuntar
    a un altre grau si hi ha hagut un refresc pel mig) i per codi, que mana si
    no coincideix amb el registre de l'id.
    """
    catalog = _get_catalog()
    if not catalog:
        return None
    if ref is not None:
        return catalog["by_ref"].get(ref) if isinstance(ref, str) else None
    rec = catalog["by_id"].get(oferta_id) if isinstance(oferta_id, int) else None
    if codigo and (not rec or rec.get("codigo") != codigo):
        rec = (catalog["by_codigo"].get(codigo) or [None])[0]
    return rec


def _ref_from_url_key(key: str) -> str | None:
    """Clau d'una ruta /api/favorites/<key>: un ref, o un id antic (només dígits)."""
    if key.isascii() and key.isdigit():
        rec = _resolve_oferta(oferta_id=int(key))
        return rec["ref"] if rec else None
    return key if oferta_ref.REF_RE.match(key) else None


app = Flask(__name__)
# Pla 117: no JSON body is buffered past 64 KiB (the largest legitimate one, que-em-falta, is ~11 KiB).
app.config['MAX_CONTENT_LENGTH'] = 64 * 1024
CORS(app)  # wildcard per a l'API pública
# localhost:8765 és el servidor estàtic de desenvolupament (plans/ESTAT.md).
_AUTH_ORIGINS = {"https://grausfp.es", "https://cercadorfp.com", "http://localhost:5001",
                 "http://localhost:8080", "http://localhost:8765"}


def _set_auth_cors(response):
    """Afegeix headers CORS amb credentials per a les rutes /api/auth/* i /api/favorites*."""
    origin = request.headers.get("Origin", "")
    if origin in _AUTH_ORIGINS:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Credentials"] = "true"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
        response.headers["Vary"] = "Origin"
    return response


def _needs_auth_cors(path):
    return (path.startswith("/api/auth/") or path.startswith("/api/favorites")
            or path.startswith("/api/fpo/favorites") or path.startswith("/api/fpo/alerts")
            or path.startswith("/api/alerts") or path.startswith("/api/centres-watch")
            or path.startswith("/api/feedback") or path.startswith("/api/admin/feedback")
            or path.startswith("/api/admin/title-overrides") or path.startswith("/api/admin/search-terms")
            or path.startswith("/api/admin/empty-searches")
            or path.startswith("/api/admin/baixes-sense-equivalencia")   # Pla 115
            or path.startswith("/api/held") or path.startswith("/api/lists")
            or path.startswith("/api/sepe/entitats")    # Pla 119: qui té sessió rep el correu
            or path.startswith("/api/sepe/entity-alerts")   # Pla 102
            or path.startswith("/api/admin/sepe-programes"))


@app.before_request
def _auth_preflight():
    """Respon directament als preflight OPTIONS per a /api/auth/* i /api/favorites*."""
    if request.method == "OPTIONS" and _needs_auth_cors(request.path):
        from flask import make_response
        return _set_auth_cors(make_response("", 204))


@app.after_request
def _auth_cors(response):
    """Afegeix CORS amb credentials a les respostes de /api/auth/* i /api/favorites*."""
    if _needs_auth_cors(request.path):
        _set_auth_cors(response)
    return response

# Inicialitza la BD (crea les taules si no existeixen via migracions).
# Neteja les entrades antigues de login_attempts (> 1 dia) a cada restart;
# evita creixement il·limitat sense necessitat de cron extern.
import db as _db_init
_db_conn = _db_init.init_db()
_db_conn.execute(
    "DELETE FROM login_attempts WHERE attempted_at < datetime('now', '-1 day')"
)
_db_conn.commit()
_db_init.purge_expired(_db_conn)   # Pla 111: sessions i tokens caducats (també cada dia, scheduler_service)
_db_conn.close()
del _db_conn, _db_init

# Phase 6 (D-06/D-07): Arrenca APScheduler i programa el job persistit (si enabled).
scheduler_service.init_scheduler()

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Helper d'autenticació
# ---------------------------------------------------------------------------


def _check_auth(req) -> bool:
    """Verifica el token Bearer amb comparació constant-time (evita timing attacks)."""
    auth = req.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return False
    provided = auth[7:]
    return hmac.compare_digest(provided, ADMIN_TOKEN)


def _check_admin(req) -> bool:
    """Accepta Bearer ADMIN_TOKEN (scripts) O sessió d'usuari amb is_admin=1 (UI)."""
    if _check_auth(req):
        return True
    import db as _db
    token = req.cookies.get("session")
    if not token:
        return False
    conn = _db.get_db()
    try:
        row = _db.query_one(
            conn,
            """SELECT u.id FROM sessions s
               JOIN users u ON u.id = s.user_id
               WHERE s.token = ? AND s.expires_at > datetime('now')
               AND u.is_admin = 1 AND u.is_active = 1 AND u.deleted_at IS NULL""",
            (token,),
        )
        return bool(row)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Rutes
# ---------------------------------------------------------------------------


@app.route("/health")
def health():
    """API-07: Health check sense autenticació."""
    return jsonify({"status": "ok"}), 200


@app.route("/api/centres")
def get_centres():
    """
    GET /api/centres?ref=<ref>         (qualsevol grau; Pla 076)
    GET /api/centres?codigo=ADGG0408   (antic: codi del grau)
    GET /api/centres?id=12664          (antic: id vigent; millor esforç)
    Retorna array JSON de centres per a l'oferta indicada.
    """
    try:
        oferta_centres = _get_effective_oferta_centres()
    except FileNotFoundError:
        return jsonify({"error": "centres.json no disponible"}), 503

    clau = request.args.get("ref")
    if not clau and (request.args.get("codigo") or request.args.get("id")):
        id_ = request.args.get("id") or ""
        rec = _resolve_oferta(oferta_id=int(id_) if id_.isascii() and id_.isdigit() else None,
                              codigo=request.args.get("codigo"))
        clau = rec["ref"] if rec else request.args.get("codigo")
    if not clau:
        return jsonify({"error": "cal el paràmetre ref"}), 400

    ids = oferta_centres.get(clau, [])
    centres = [_centres_index[i] for i in ids if i in _centres_index]
    return jsonify(centres)


@app.route("/api/centres/count")
def get_centres_count():
    """GET /api/centres/count → {clau: recompte} per a totes les ofertes (heretats inclosos)."""
    try:
        oferta_centres = _get_effective_oferta_centres()
    except FileNotFoundError:
        return jsonify({}), 200
    return jsonify({k: len(v) for k, v in oferta_centres.items()})


@app.route("/api/centres-refresh-history")
def get_centres_refresh_history():
    """
    GET /api/centres-refresh-history → historial paginat (més recent
    primer) del scraping de centres. Públic, sense auth (mateix criteri
    que /api/refresh-history). Query params: page, limit (mateix contracte).
    """
    if not os.path.exists(_CENTRES_REFRESH_HISTORY_PATH):
        return jsonify({"items": [], "total": 0, "page": 1, "limit": 20}), 200
    try:
        with open(_CENTRES_REFRESH_HISTORY_PATH, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return jsonify({"items": [], "total": 0, "page": 1, "limit": 20}), 200
    page, limit = _parse_pagination(request)
    start = (page - 1) * limit
    return jsonify({
        "items": data[start:start + limit],
        "total": len(data),
        "page": page,
        "limit": limit,
    }), 200


@app.route("/api/fpo-refresh-history")
def get_fpo_refresh_history():
    """Pla 059: historial paginat dels snapshots de cursos FPO (SOC). Públic."""
    if not os.path.exists(SOC_REFRESH_HISTORY_PATH):
        return jsonify({"items": [], "total": 0, "page": 1, "limit": 20}), 200
    try:
        with open(SOC_REFRESH_HISTORY_PATH, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return jsonify({"items": [], "total": 0, "page": 1, "limit": 20}), 200
    page, limit = _parse_pagination(request)
    start = (page - 1) * limit
    return jsonify({
        "items": data[start:start + limit],
        "total": len(data),
        "page": page,
        "limit": limit,
    }), 200


@app.route("/api/centres/info")
def get_centres_info():
    """
    GET /api/centres/info?ids=id1,id2,... → array de centres del catàleg,
    existeixin o no vinculats a cap oferta actualment. Pensat per mostrar
    centres que un usuari va marcar com a favorits i que ja no imparteixen
    cap grau (amb el catàleg acumulatiu, encara en tenim les dades).
    """
    try:
        _load_centres_data()
    except FileNotFoundError:
        return jsonify([]), 200
    ids = [i for i in (request.args.get("ids") or "").split(",") if i]
    return jsonify([_centres_index[i] for i in ids if i in _centres_index])


@app.route("/api/centres/nous")
def get_centres_nous():
    """
    GET /api/centres/nous → {clau: [centre_id, ...]} amb els centres que van
    aparèixer vinculats a cada oferta al darrer scraping (calculat a
    admin_refresh_centres). Buit si mai s'ha fet cap scraping des que es va
    afegir aquesta funcionalitat.
    """
    if not os.path.exists(_CENTRES_NOUS_PATH):
        return jsonify({}), 200
    try:
        with open(_CENTRES_NOUS_PATH, encoding="utf-8") as f:
            return app.response_class(f.read(), mimetype="application/json")
    except (OSError, json.JSONDecodeError):
        return jsonify({}), 200


_ofertes_cache = {"mtime": None, "body": None}


@app.route("/api/ofertes")
def get_ofertes():
    """API-01 / API-02: Retorna tots els registres (cache en memòria per mtime)."""
    if not os.path.exists(DATA_PATH):
        return jsonify({"error": "Data not available. Run /api/admin/refresh first."}), 503
    try:
        mtime = os.path.getmtime(DATA_PATH)
        if _ofertes_cache["mtime"] != mtime:
            with open(DATA_PATH, "r", encoding="utf-8") as f:
                body = f.read()
            json.loads(body)  # valida abans de cachejar
            _ofertes_cache.update(mtime=mtime, body=body)
        return app.response_class(_ofertes_cache["body"], mimetype="application/json")
    except (OSError, json.JSONDecodeError) as exc:
        logger.error("ofertes.json unreadable: %s", exc)
        return jsonify({"error": "Data file is corrupt. Run /api/admin/refresh."}), 503


_uc_index_cache = {"key": None, "body": None}


def _uc_index_source(path: str):
    """JSON d'una font de l'índex d'UC; None (amb avís) si falta o és invàlid."""
    if not os.path.exists(path):
        logger.warning("uc-index: %s no existeix, s'ignora", os.path.basename(path))
        return None
    return _load_json_dict(path)  # ja avisa si és invàlid


@app.route("/api/uc-index")
def get_uc_index():
    """Pla 106: {codi UC/ECP tal com l'escriu la font: {refs, derogats, font?}} per a la cerca per UC.
    Cache per mtime de totes les fonts, com /api/ofertes. Sense cap font, {}."""
    paths = (DATA_PATH, C_LOE_UCS_PATH, B_CONTINGUT_PATH, C_ECP_PATH, D_UC_CORR_PATH, UC_ERRADES_PATH)
    key = tuple(os.path.getmtime(p) if os.path.exists(p) else None for p in paths)
    if _uc_index_cache["key"] != key or _uc_index_cache["body"] is None:
        records = []
        if os.path.exists(DATA_PATH):
            try:
                with open(DATA_PATH, encoding="utf-8") as f:
                    records = json.load(f)
            except (OSError, json.JSONDecodeError) as exc:
                logger.warning("uc-index: ofertes.json illegible: %s", exc)
        errades = (_uc_index_source(UC_ERRADES_PATH) or {}).get("errades")
        index = uc_index.build(
            records if isinstance(records, list) else [],
            _uc_index_source(C_LOE_UCS_PATH), _uc_index_source(B_CONTINGUT_PATH),
            _uc_index_source(C_ECP_PATH), _uc_index_source(D_UC_CORR_PATH),
            errades if isinstance(errades, list) else [])
        _uc_index_cache.update(key=key, body=json.dumps(index, ensure_ascii=False, separators=(",", ":")))
    return app.response_class(_uc_index_cache["body"], mimetype="application/json")


@app.route("/api/refresh-status")
def refresh_status():
    """API-06: Retorna l'estat del darrer procés de refresh."""
    state = refresh_state.get_state()
    # Pla 095: data de l'últim refresc correcte (sobreviu als reinicis, a diferència de l'estat).
    state["last_success"] = scheduler_service.last_success_iso()
    return jsonify(state), 200


def _parse_pagination(req) -> tuple[int, int]:
    """Llegeix i sanititza page/limit dels query params. page >= 1, 1 <= limit <= 100."""
    try:
        page = max(1, int(req.args.get("page", 1)))
    except (TypeError, ValueError):
        page = 1
    try:
        limit = min(100, max(1, int(req.args.get("limit", 20))))
    except (TypeError, ValueError):
        limit = 20
    return page, limit


@app.route("/api/refresh-history")
def refresh_history():
    """
    Retorna l'historial de refreshos, paginat (públic, sense auth).
    Query params: page (1-indexed, default 1), limit (default 20, max 100).
    """
    if not os.path.exists(history.HISTORY_PATH):
        return jsonify({"items": [], "total": 0, "page": 1, "limit": 20}), 200
    try:
        with open(history.HISTORY_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return jsonify({"items": [], "total": 0, "page": 1, "limit": 20}), 200
    page, limit = _parse_pagination(request)
    start = (page - 1) * limit
    return jsonify({
        "items": data[start:start + limit],
        "total": len(data),
        "page": page,
        "limit": limit,
    }), 200


@app.route("/api/observatory")
def observatory():
    """Retorna les dades agregades de l'Observatori FP (públic, sense auth)."""
    import db as _db
    try:
        conn = _db.init_db()
        rows = _db.query_observatory(conn)
        conn.close()
    except Exception as exc:
        logger.warning("observatory endpoint error: %s", exc)
        return jsonify({"error": "unavailable"}), 503

    series = [
        {
            "ts": row["ts"],
            "total": row["total"],
            "A": row["total_a"],
            "B": row["total_b"],
            "C": row["total_c"],
            "D": row["total_d"],
            "E": row["total_e"],
            "n_altes": row["n_altes"],
            "n_baixes": row["n_baixes"],
        }
        for row in rows
    ]

    current = series[-1] if series else {}

    # Darreres novetats: de refresh_history.json (les 5 darreres amb altes)
    recent_changes = []
    try:
        import json as _json
        with open(history.HISTORY_PATH, "r", encoding="utf-8") as f:
            hist = _json.load(f)
        for entry in hist[:10]:
            c = entry.get("changes") or {}
            if not c.get("has_changes"):
                continue
            recent_changes.append({
                "ts": entry["ts"],
                "new_by_grado": c.get("new_by_grado") or {},
            })
            if len(recent_changes) >= 5:
                break
    except Exception:
        pass

    return jsonify({
        "current": current,
        "series": series,
        "recent_changes": recent_changes,
    }), 200


@app.route("/api/feed.rss")
def api_feed_rss():
    items = feed.load_feed_items()
    rss = feed.render_rss(items, base_url=SITE_URL)
    return app.response_class(
        rss,
        mimetype="application/rss+xml",
        headers={"Cache-Control": "public, max-age=3600"},
    )


@app.route("/api/feed.json")
def api_feed_json():
    items = feed.load_feed_items()
    data = feed.render_json_feed(items, base_url=SITE_URL)
    return jsonify(data), 200, {"Cache-Control": "public, max-age=3600"}


@app.route("/api/admin/refresh", methods=["POST"])
def admin_refresh():
    """API-03 / API-04 / API-05: Llança el pipeline en background si el token és vàlid."""
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401

    acquired = refresh_state._lock.acquire(blocking=False)
    logger.info("admin_refresh: lock acquired=%s", acquired)
    if not acquired:
        return jsonify({"error": "Refresh already running"}), 409

    # Marcar estat "running" SÍNCRON ABANS de retornar, perquè el polling immediat
    # del client no vegi un transitori "idle" o l'estat "error" anterior (fix D-12).
    refresh_state.set_state(
        status="running",
        last_run=datetime.now(timezone.utc).isoformat(),
        total=None,
        by_grado=None,
        duration_seconds=None,
        errors=[],
        warnings=[],
        phase=None,
    )

    try:
        t = threading.Thread(target=scheduler_service.run_refresh_job, daemon=True)
        t.start()
        logger.info("admin_refresh: thread started ident=%s", t.ident)
    except Exception as exc:
        refresh_state.set_state(status="error", errors=[f"thread start failed: {exc}"])
        refresh_state._lock.release()
        logger.error("Could not start refresh thread: %s", exc)
        return jsonify({"error": "Could not start refresh"}), 500

    return jsonify({"status": "started"}), 200


@app.route("/api/next-refresh")
def next_refresh():
    """Retorna la data del proper refresh programat (públic, sense auth)."""
    next_run = scheduler_service.get_next_run_iso()
    return jsonify({"next_run": next_run}), 200


@app.route("/api/admin/scheduler", methods=["GET"])
def scheduler_get():
    """D-08: Retorna l'estat actual del scheduler periòdic."""
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    cfg = scheduler_service.load_config()
    cfg["next_run"] = scheduler_service.get_next_run_iso()
    return jsonify(cfg), 200


@app.route("/api/admin/scheduler", methods=["POST"])
def scheduler_set():
    """D-08: Actualitza la config del scheduler i la persisteix."""
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    body = request.get_json(silent=True) or {}
    try:
        validated = scheduler_service.save_config(body)
        scheduler_service.apply_config(validated)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except OSError as exc:
        logger.error("scheduler save failed: %s", exc)
        return jsonify({"error": "Could not write scheduler.json"}), 500
    validated["next_run"] = scheduler_service.get_next_run_iso()
    return jsonify(validated), 200


@app.route("/api/admin/scheduler", methods=["DELETE"])
def scheduler_delete():
    """D-08: Desactiva el scheduler i elimina el job."""
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    cfg = scheduler_service.load_config()
    cfg["enabled"] = False
    try:
        scheduler_service.save_config(cfg)
        scheduler_service.apply_config(cfg)
    except (ValueError, OSError) as exc:
        logger.error("scheduler delete failed: %s", exc)
        return jsonify({"error": "Could not disable scheduler"}), 500
    return jsonify({"status": "disabled"}), 200


# ---------------------------------------------------------------------------
# Gestió d'usuaris (admin)
# ---------------------------------------------------------------------------


@app.route("/api/admin/users", methods=["GET"])
def admin_users_list():
    """Retorna la llista d'usuaris registrats (sense password_hash)."""
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    import db as _db
    conn = _db.get_db()
    try:
        rows = _db.query_all(
            conn,
            "SELECT id, email, verified, is_active, created_at FROM users WHERE deleted_at IS NULL ORDER BY created_at DESC",
        )
        return jsonify([dict(r) for r in rows]), 200
    finally:
        conn.close()


@app.route("/api/admin/users/<int:user_id>", methods=["PATCH"])
def admin_users_toggle(user_id):
    """Activa o desactiva un compte d'usuari."""
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    import db as _db
    body = request.get_json(silent=True) or {}
    if "is_active" not in body:
        return jsonify({"error": "Cal el camp is_active (0 o 1)"}), 400
    is_active = 1 if body["is_active"] else 0
    conn = _db.get_db()
    try:
        conn.execute(
            "UPDATE users SET is_active = ? WHERE id = ? AND deleted_at IS NULL",
            (is_active, user_id),
        )
        conn.commit()
        if conn.execute("SELECT changes()").fetchone()[0] == 0:
            return jsonify({"error": "Usuari no trobat"}), 404
        return jsonify({"id": user_id, "is_active": is_active}), 200
    finally:
        conn.close()


@app.route("/api/admin/users/<int:user_id>", methods=["DELETE"])
def admin_users_delete(user_id):
    """Elimina permanentment un usuari i totes les seves dades (CASCADE)."""
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    import db as _db
    conn = _db.get_db()
    try:
        conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
        if conn.execute("SELECT changes()").fetchone()[0] == 0:
            return jsonify({"error": "Usuari no trobat"}), 404
        return jsonify({"deleted": user_id}), 200
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Scraping de centres (manual, des del panell admin)
# ---------------------------------------------------------------------------

_centres_scrape_state: dict = {"status": "idle", "started_at": None,
                                "finished_at": None, "total_centres": None,
                                "total_ofertes": None, "error": None,
                                "phase": None, "phase_current": None,
                                "phase_total": None, "unique_centres": None,
                                "centres_nous": None, "centres_eliminats": None}


def _all_linked_centre_ids(oferta_centres: dict | None) -> set:
    """Unió de tots els ids de centre vinculats a alguna oferta."""
    if not oferta_centres:
        return set()
    ids: set = set()
    for lst in oferta_centres.values():
        ids.update(lst)
    return ids
_centres_scrape_lock = threading.Lock()

# ---------------------------------------------------------------------------
# Generació de l'índex d'ocupacions (F6) — admin manual o job mensual
# ---------------------------------------------------------------------------

_ocup_build_state: dict = {
    "status": "idle", "started_at": None,
    "finished_at": None, "total_entries": None, "error": None,
}
_ocup_build_lock = threading.Lock()


@app.route("/api/admin/ocupaciones-status")
def ocupaciones_build_status():
    """Retorna l'estat de la darrera regeneració de l'índex d'ocupacions."""
    return jsonify(_ocup_build_state), 200


@app.route("/api/admin/refresh-ocupaciones", methods=["POST"])
def admin_refresh_ocupaciones():
    """Regenera ocupaciones.json en background (requereix Bearer token).

    Crida scripts/generate_ocupaciones.py com a subprocess per aïllament i per
    reutilitzar el codi existent sense moure-ho. Tarda ~2-3 min.
    Retorna 409 si ja hi ha una regeneració en curs.
    """
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401

    if not _ocup_build_lock.acquire(blocking=False):
        return jsonify({"error": "Regeneració d'ocupacions ja en curs"}), 409

    _ocup_build_state.update(
        status="running",
        started_at=datetime.now(timezone.utc).isoformat(),
        finished_at=None, total_entries=None, error=None,
    )

    def _run():
        repo_root = os.path.normpath(os.path.join(os.path.dirname(__file__), '..'))
        script = os.path.join(repo_root, 'scripts', 'generate_ocupaciones.py')
        try:
            import subprocess
            result = subprocess.run(
                [sys.executable, script],
                capture_output=True, text=True, check=True,
            )
            logger.info("refresh-ocupaciones: completat\n%s", result.stdout[-2000:])
            # Recompta les entrades del fitxer generat
            total = 0
            if os.path.exists(OCUPACIONES_PATH):
                try:
                    with open(OCUPACIONES_PATH, encoding='utf-8') as f:
                        total = len(json.load(f))
                except (OSError, json.JSONDecodeError):
                    pass
            # Invalida la cache en memòria perquè el proper /api/ocupaciones llegeixi
            # el fitxer nou.
            _ocupaciones_cache.update(mtime=None, entries=None)
            _ocup_build_state.update(
                status="done",
                finished_at=datetime.now(timezone.utc).isoformat(),
                total_entries=total, error=None,
            )
        except subprocess.CalledProcessError as exc:
            logger.error("refresh-ocupaciones: error\n%s", exc.stderr[-2000:])
            _ocup_build_state.update(
                status="error", error=exc.stderr[-500:],
                finished_at=datetime.now(timezone.utc).isoformat(),
            )
        except Exception as exc:
            logger.error("refresh-ocupaciones: error inesperat: %s", exc)
            _ocup_build_state.update(
                status="error", error=str(exc),
                finished_at=datetime.now(timezone.utc).isoformat(),
            )
        finally:
            _ocup_build_lock.release()

    threading.Thread(target=_run, daemon=True).start()
    return jsonify({"status": "started"}), 200


# ---------------------------------------------------------------------------
# Refresc del snapshot FPO (SOC) — admin manual  (Pla 061)
# ---------------------------------------------------------------------------

_fpo_refresh_state: dict = {
    "status": "idle",          # idle | running | done | error
    "started_at": None, "finished_at": None,
    "cursos": None, "especs": None, "centres": None,
    "last_error": None,
}
_fpo_refresh_lock = threading.Lock()


@app.route("/api/admin/fpo-status")
def fpo_refresh_status():
    """Estat del darrer refresc del snapshot FPO + data de l'últim fitxer."""
    st = dict(_fpo_refresh_state)
    st["last_snapshot"] = (
        os.path.getmtime(SOC_CURSOS_PATH) if os.path.exists(SOC_CURSOS_PATH) else None
    )
    return jsonify(st), 200


def _run_fpo_refresh(data_dir):
    """Regenera els soc_*.json. Actualitza _fpo_refresh_state. Allibera el lock."""
    try:
        from scrapers.soc_scraper import build_soc_data, write_soc_data
        from scrapers.pipeline import fpo_snapshot, notify_fpo_new_courses
        fpo_before = fpo_snapshot(data_dir)
        soc = build_soc_data()
        write_soc_data(soc, data_dir)
        for cache in (_soc_cursos_cache, _soc_especs_cache, _soc_centres_cache):
            cache.update(mtime=None, index=None)
        _soc_espec_index_cache.update(key=None, data=None)
        try:
            from scrapers.pipeline import refresh_ext_cursos
            refresh_ext_cursos(data_dir)
        except Exception as ext_exc:  # una font extra no ha de tombar el refresc del SOC
            logger.warning("refresh-fpo: PIMEC/Foment ha fallat: %s", ext_exc)
        _ext_cursos_cache.update(mtime=None, index=None)
        _ext_index_cache.update(key=None, data=None)
        notify_fpo_new_courses(data_dir, fpo_before)   # Pla 086: mateix avís que al refresc setmanal
        n = {k: len(soc.get(k, [])) for k in ("cursos", "especs", "centres")}
        _fpo_refresh_state.update(
            status="done", finished_at=datetime.now(timezone.utc).isoformat(),
            last_error=None, **n,
        )
        logger.info("refresh-fpo: completat (%(cursos)d cursos / %(especs)d especs / "
                    "%(centres)d centres)", n)
    except Exception as exc:
        logger.error("refresh-fpo: error: %r", exc)
        try:
            from scrapers.pipeline import _notify_admin_soc_failure
            _notify_admin_soc_failure(data_dir, exc)
        except Exception as notify_exc:
            logger.warning("refresh-fpo: no s'ha pogut avisar l'admin: %s", notify_exc)
        _fpo_refresh_state.update(
            status="error", finished_at=datetime.now(timezone.utc).isoformat(),
            last_error=str(exc),
        )
    finally:
        _fpo_refresh_lock.release()


@app.route("/api/admin/refresh-fpo", methods=["POST"])
def admin_refresh_fpo():
    """Regenera els soc_*.json i ext_cursos.json (PIMEC/Foment) en background
    (no el pipeline sencer). Requereix ADMIN_TOKEN o sessió admin.
    El client consulta l'estat a GET /api/admin/fpo-status."""
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401

    if not _fpo_refresh_lock.acquire(blocking=False):
        return jsonify({"error": "Refresc FPO ja en curs"}), 409

    data_dir = os.path.dirname(SOC_CURSOS_PATH)
    _fpo_refresh_state.update(
        status="running",
        started_at=datetime.now(timezone.utc).isoformat(),
        finished_at=None, last_error=None,
    )
    threading.Thread(target=_run_fpo_refresh, args=(data_dir,), daemon=True).start()
    return jsonify({"status": "started"}), 200


@app.route("/api/admin/centres-status")
def centres_scrape_status():
    """Retorna l'estat del darrer scraping de centres (sense auth — només estat)."""
    return jsonify(_centres_scrape_state), 200


@app.route("/api/admin/refresh-centres", methods=["POST"])
def admin_refresh_centres():
    """Llança el scraping de centres en background (requereix Bearer token)."""
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401

    if not _centres_scrape_lock.acquire(blocking=False):
        return jsonify({"error": "Scraping de centres ja en curs"}), 409

    _centres_scrape_state.update(status="running",
                                  started_at=datetime.now(timezone.utc).isoformat(),
                                  finished_at=None, total_centres=None,
                                  total_ofertes=None, error=None,
                                  phase=None, phase_current=None,
                                  phase_total=None, unique_centres=None,
                                  centres_nous=None, centres_eliminats=None)

    def _run():
        _start_time = time.time()

        def _on_progress(phase, current, total, unique_centres):
            _centres_scrape_state.update(phase=phase, phase_current=current,
                                          phase_total=total, unique_centres=unique_centres)

        try:
            try:
                _load_centres_data()
            except FileNotFoundError:
                pass  # primer scraping — no hi ha estat previ per comparar
            ids_abans = _all_linked_centre_ids(_oferta_centres)
            oferta_centres_abans = dict(_oferta_centres) if _oferta_centres else {}

            build_centres_data(on_progress=_on_progress)
            # Recarrega la cache en memòria perquè les noves dades siguin visibles
            _load_centres_data(force=True)
            _effective_oc_cache.update(key=None, data=None)

            ids_despres = _all_linked_centre_ids(_oferta_centres)
            centres_nous = ids_despres - ids_abans
            centres_eliminats = ids_abans - ids_despres

            # Diff per oferta (per resaltar centres nous a cada fitxa) — només
            # es guarden les ofertes que en tenen algun, per no inflar el fitxer.
            nous_per_oferta = {}
            for oferta_key, ids_now in _oferta_centres.items():
                ids_abans_oferta = set(oferta_centres_abans.get(oferta_key, []))
                nous_oferta = [i for i in ids_now if i not in ids_abans_oferta]
                if nous_oferta:
                    nous_per_oferta[oferta_key] = nous_oferta
            try:
                with open(_CENTRES_NOUS_PATH, "w", encoding="utf-8") as f:
                    json.dump(nous_per_oferta, f, ensure_ascii=False)
            except OSError as exc_w:
                logger.error("No s'ha pogut escriure %s: %s", _CENTRES_NOUS_PATH, exc_w)

            _append_centres_history({
                "ts": datetime.now(timezone.utc).isoformat(),
                "duration_seconds": round(time.time() - _start_time, 2),
                "total_centres": len(_centres_index),
                "total_ofertes": len(_oferta_centres),
                "centres_nous": len(centres_nous),
                "centres_eliminats": len(centres_eliminats),
            })

            _centres_scrape_state.update(
                status="done",
                finished_at=datetime.now(timezone.utc).isoformat(),
                total_centres=len(_centres_index),
                total_ofertes=len(_oferta_centres),
                error=None,
                phase=None,
                centres_nous=len(centres_nous),
                centres_eliminats=len(centres_eliminats),
            )
            try:
                import centres_watch_service
                centres_watch_service.dispatch_centres_watch(base_url=BASE_URL)
            except Exception as exc_cw:
                logger.error("Could not dispatch centres watch notifications: %s", exc_cw)
        except Exception as exc:
            logger.error("Centres scraping failed: %s", exc)
            _centres_scrape_state.update(status="error", error=str(exc), phase=None,
                                          finished_at=datetime.now(timezone.utc).isoformat())
        finally:
            _centres_scrape_lock.release()

    threading.Thread(target=_run, daemon=True).start()
    return jsonify({"status": "started"}), 200


# ---------------------------------------------------------------------------
# Endpoint on-demand: fitxa BOE d'un Grado C LOE
# ---------------------------------------------------------------------------

_CERT_BASE = 'https://www.todofp.es/buscadorcertificados'
_CODIGO_RE = re.compile(r'^[A-Z0-9_]{4,20}$')
_BOE_HOSTS = {'boe.es', 'www.boe.es'}
_cert_boe_cache: dict = {'key': None, 'urls': {}}  # url_boe per codi, vàlid per a un catàleg


def _is_boe_url(href):
    """True només per a URLs http(s) amb host boe.es: el valor acaba a window.open al frontend."""
    if not href:
        return False
    try:
        parts = urlsplit(href.strip())
    except ValueError:
        return False
    return parts.scheme in ('http', 'https') and (parts.hostname or '') in _BOE_HOSTS


@app.route('/api/certificado/<string:codigo>')
def get_certificado_detail(codigo):
    """Retorna url_boe per a un Grado C LOE (plan_antiguo=True). Fa POST a fichaCP on-demand."""
    if not _CODIGO_RE.match(codigo):
        return jsonify({'error': 'Codi invàlid'}), 400

    if not os.path.exists(DATA_PATH):
        return jsonify({'error': 'Data not available. Run /api/admin/refresh first.'}), 503

    catalog = _get_catalog()
    if catalog is None:
        return jsonify({'error': 'Data file is corrupt.'}), 503

    # L'enllaç al BOE no canvia entre refrescos: una sola consulta a todofp per codi i
    # catàleg. Sense això, cada visita feia dues peticions lentes dins d'un dels 4 fils.
    if _cert_boe_cache['key'] != _catalog_cache['key']:
        _cert_boe_cache.update(key=_catalog_cache['key'], urls={})
    if codigo in _cert_boe_cache['urls']:
        return jsonify({'codigo': codigo, 'url_boe': _cert_boe_cache['urls'][codigo]})

    record = next(
        (r for r in catalog['by_codigo'].get(codigo, []) if r.get('plan_antiguo')),
        None
    )
    if not record:
        return jsonify({'error': 'Certificat no trobat o no és pla antic'}), 404

    cert_id = record.get('cert_id_buscador')
    if not cert_id:
        return jsonify({'error': 'cert_id_buscador no disponible (cal fer un refresh)'}), 404

    try:
        session = requests.Session()
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': _CERT_BASE + '/buscador',
        })
        session.get(_CERT_BASE + '/buscador', timeout=10)

        data = {
            'certificadoID': str(cert_id),
            'limite': '0', 'paso': '10', 'total': '1',
            'codigo': codigo, 'denominacion': '', 'familia': '0',
            'nivelFiltro': '0', 'origen': 'busquedaCP',
        }
        resp = session.post(_CERT_BASE + '/fichaCP', data=data, timeout=15)
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, 'html.parser')
        boe_link = soup.find('a', class_='enlace-ficha-boe', href=_is_boe_url)
        url_boe = boe_link['href'].strip() if boe_link else None

        _cert_boe_cache['urls'][codigo] = url_boe
        return jsonify({'codigo': codigo, 'url_boe': url_boe})

    except Exception as exc:
        logger.error("get_certificado_detail: error cridant fichaCP per %s: %s", codigo, exc)
        return jsonify({'error': "No s'ha pogut consultar la fitxa oficial"}), 502


# ---------------------------------------------------------------------------
# Redirecció a la fitxa oficial dels Graus A/B/C (pla nou)
#
# El ministeri reassigna els 'id' interns cada cop que refà la seva BD, així que
# el ficha_id guardat al refresc queda obsolet i l'enllaç directe acaba portant
# a una fitxa equivocada. Aquest endpoint resol l'id VIU per codigo (estable)
# en el moment del clic i redirigeix, amb una cache TTL per no escanejar a cada
# petició. Vegeu el mòdul buscador_scraper per al detall del scraping.
# ---------------------------------------------------------------------------

_FICHA_BASE = 'https://www.todofp.es/buscadorgradosfp'
_FICHA_INDEX_TTL = 3600  # segons
# Marge mínim entre reconstruccions (també si fallen): sense ell, cada codigo
# inventat (anònim) disparava ~10 peticions a todofp sota el lock global.
_FICHA_MISS_REBUILD_FLOOR = 300  # segons
# {codigo: id_viu}. Reconstruït quan expira el TTL o davant un miss.
_ficha_index = {"built_at": 0.0, "map": {}, "last_attempt": float("-inf")}
_ficha_index_lock = threading.Lock()


def _build_ficha_index() -> dict:
    """Escaneja l'API viva de todofp i retorna {codigo: id} per a tots els A/B/C."""
    data = buscador_scraper.parse_buscador_all()
    index = {}
    for records in data.values():
        for r in records:
            fid = r.get('ficha_id')
            if r.get('codigo') and fid is not None:
                index[r['codigo']] = fid
    return index


def _resolve_ficha_id(codigo: str):
    """Retorna l'id viu per codigo, reconstruint la cache si cal (amb lock)."""
    now = time.monotonic()
    cached = _ficha_index["map"].get(codigo)
    fresh = (now - _ficha_index["built_at"]) < _FICHA_INDEX_TTL
    if cached is not None and fresh:
        return cached

    # Pla 117: a rebuild scans todofp for seconds. Only one request waits for it; the others get
    # the map as it is (or the caller's fallback redirect) instead of queueing on the lock.
    if not _ficha_index_lock.acquire(blocking=False):
        return cached
    try:
        now = time.monotonic()
        needs_rebuild = (now - _ficha_index["built_at"]) >= _FICHA_INDEX_TTL or codigo not in _ficha_index["map"]
        if needs_rebuild and (now - _ficha_index["last_attempt"]) >= _FICHA_MISS_REBUILD_FLOOR:
            _ficha_index["last_attempt"] = now
            new_map = _build_ficha_index()
            _ficha_index.update(built_at=time.monotonic(), map=new_map)
        return _ficha_index["map"].get(codigo)
    finally:
        _ficha_index_lock.release()


@app.route('/api/og-page/<page>')
def og_page_es(page):
    """Pàgina pública amb les metadades de previsualització en castellà (nginx hi envia ?lang=es)."""
    body = og_page.render_es(page, SITE_URL)
    if body is None:
        return jsonify({'error': 'not found'}), 404
    return body, 200, {'Content-Type': 'text/html; charset=utf-8'}


@app.route('/api/ficha-redirect')
def ficha_redirect():
    """302 cap a la fitxa oficial del Grau, resolent l'id viu per codigo.

    GET /api/ficha-redirect?grado=A&codigo=AGA_A_3050_01
    Si no es pot resoldre l'id, redirigeix a la pàgina del buscador del grau
    perquè l'usuari no acabi en una fitxa equivocada.
    """
    grado = (request.args.get('grado') or '').upper()
    codigo = request.args.get('codigo') or ''

    if grado not in ('A', 'B', 'C'):
        return jsonify({'error': 'grado ha de ser A, B o C'}), 400
    if not _CODIGO_RE.match(codigo):
        return jsonify({'error': 'Codi invàlid'}), 400

    fallback = f'{_FICHA_BASE}/buscador?grado={grado}'
    try:
        ficha_id = _resolve_ficha_id(codigo)
    except Exception as exc:
        logger.error("ficha_redirect: no s'ha pogut resoldre %s: %s", codigo, exc)
        return redirect(fallback, code=302)

    if ficha_id is None:
        logger.warning("ficha_redirect: codigo %s no trobat a l'índex viu", codigo)
        return redirect(fallback, code=302)

    return redirect(f'{_FICHA_BASE}/ficha?grado={grado}&id={ficha_id}', code=302)


# ---------------------------------------------------------------------------
# F5 — Itineraris formatius A→B (local) + C→D via ciclosFP
# ---------------------------------------------------------------------------

_itinerary_index_cache: dict = {"mtime": None, "index": None}
_a_loe_pares_cache: dict = {"mtime": None, "index": None}


def _get_a_loe_pares() -> dict:
    """
    Ampliació 068: {codigo_uf: [codigo_mf, ...]} de a_loe_pares.json (pares
    reals dels A LOE segons la seva fitxa). Cache per mtime. {} si no existeix.
    """
    if not os.path.exists(A_LOE_PARES_PATH):
        return {}
    mtime = os.path.getmtime(A_LOE_PARES_PATH)
    if _a_loe_pares_cache["mtime"] == mtime and _a_loe_pares_cache["index"] is not None:
        return _a_loe_pares_cache["index"]
    try:
        with open(A_LOE_PARES_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if not isinstance(data, dict):
            logger.warning("_get_a_loe_pares: a_loe_pares.json no és un objecte — s'ignora")
            return {}
        _a_loe_pares_cache.update(mtime=mtime, index=data)
        return data
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("_get_a_loe_pares: error llegint a_loe_pares.json: %s", exc)
        return {}


def _get_itinerary_index() -> dict:
    """Retorna l'índex A→B, reconstruint-lo si ofertes.json o a_loe_pares.json han canviat."""
    if not os.path.exists(DATA_PATH):
        return {}
    pares_mtime = os.path.getmtime(A_LOE_PARES_PATH) if os.path.exists(A_LOE_PARES_PATH) else None
    mtime = (os.path.getmtime(DATA_PATH), pares_mtime)
    if _itinerary_index_cache["mtime"] == mtime and _itinerary_index_cache["index"]:
        return _itinerary_index_cache["index"]
    try:
        with open(DATA_PATH, 'r', encoding='utf-8') as f:
            records = json.load(f)
        idx = itinerary.build_ab_index(records, _get_a_loe_pares())
        _itinerary_index_cache.update(mtime=mtime, index=idx)
        return idx
    except (OSError, json.JSONDecodeError) as exc:
        logger.error("_get_itinerary_index: error: %s", exc)
        return {}


_bc_lomloe_cache: dict = {"mtime": None, "index": None}


def _get_bc_lomloe() -> dict:
    """
    Pla 057: {codigo_c: [codigo_b, ...]} de bc_lomloe.json (C LOMLOE → mòduls B).
    Cache invalidada per mtime. {} si el fitxer no existeix o és corrupte.
    """
    if not os.path.exists(BC_LOMLOE_PATH):
        return {}
    mtime = os.path.getmtime(BC_LOMLOE_PATH)
    if _bc_lomloe_cache["mtime"] == mtime and _bc_lomloe_cache["index"] is not None:
        return _bc_lomloe_cache["index"]
    try:
        with open(BC_LOMLOE_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if not isinstance(data, dict):
            logger.warning("_get_bc_lomloe: bc_lomloe.json no és un objecte — s'ignora")
            return {}
        _bc_lomloe_cache.update(mtime=mtime, index=data)
        return data
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("_get_bc_lomloe: error llegint bc_lomloe.json: %s", exc)
        return {}


_c_modulos_cache: dict = {"mtime": None, "index": None}

# Pla 078: mòduls sense Grau B al catàleg que el decret sí que ofereix com a Grau B
# (forat del catàleg) o el C dels quals no té decret localitzat. Porten una nota
# neutra en lloc de la de l'art. 58.3. Font: plans/outputs/audit_c_modulos_boe.md.
# Pla 080: ARG_C_008_5B 1800 en va sortir (el RD 87/2026 no l'ofereix com a B ni l'associa a cap UC).
_C_MODULOS_NOTA_NEUTRA = {('HOT_C_003_5B', '0178')}

# Pla 080: mòduls que el decret associa a un estàndard de competència (taules de correspondència)
# però no ofereix com a Grau B: la nota de l'art. 58.3 ("no associat a cap estàndard") hi seria falsa.
# {(codigo_c, num): (uc, rd, boe_id)}. Font: plans/080 (fase 3).
_UC_PRL_CONSTRUCCIO = 'UC2327_2'
_UC_PRL_BASIC = 'UC2519_2'
_RD_1157_CORR = ('RD 1157/2024, corrección de errores', 'BOE-A-2025-10206')
_C_MODULOS_UC_SENSE_B = {
    ('EOC_C_009_4B', '1724'): (_UC_PRL_CONSTRUCCIO, 'RD 405/2025', 'BOE-A-2025-11811'),
    ('EOC_C_010_4B', '1724'): (_UC_PRL_CONSTRUCCIO, 'RD 406/2025', 'BOE-A-2025-11812'),
    ('EOC_C_011_4B', '1724'): (_UC_PRL_CONSTRUCCIO, 'RD 404/2025', 'BOE-A-2025-11810'),
    ('SSC_C_002_4B', '1732'): (_UC_PRL_BASIC, 'RD 533/2025', 'BOE-A-2025-14086'),
    **{(f'SEA_C_00{i}_4B', '1732'): (_UC_PRL_BASIC, *_RD_1157_CORR) for i in range(1, 7)},
}


def _uc_sense_b(codigo: str, num: str) -> dict | None:
    src = _C_MODULOS_UC_SENSE_B.get((codigo, num))
    if not src:
        return None
    uc, rd, boe_id = src
    return {'codi': uc, 'rd': rd, 'url': f'https://www.boe.es/buscar/act.php?id={boe_id}'}

# Pla 079: mòduls de l'annex I del decret que la fitxa de todofp omet (verificat amb el
# text del BOE, plans/079). {codigo_c: [(num, nom, rd, boe_id)]}. S'afegeixen només si
# la fitxa encara no els té, i per això la correcció s'apaga sola si todofp l'arregla.
_RD_208, _RD_209, _RD_212 = ('RD 208/2025', 'BOE-A-2025-7040'), ('RD 209/2025', 'BOE-A-2025-6699'), \
    ('RD 212/2025', 'BOE-A-2025-7193')
_C_MODULOS_BOE_AFEGITS = {
    'COM_C_001_4B': [('1233', 'Aplicaciones informáticas para el comercio', *_RD_212)],
    'COM_C_002_4B': [('1233', 'Aplicaciones informáticas para el comercio', *_RD_212)],
    'COM_C_003_4B': [('1233', 'Aplicaciones informáticas para el comercio', *_RD_212)],
    'COM_C_004_4B': [('1614', 'Ofimática aplicada al comercio alimentario', *_RD_212)],
    'IMA_C_002_4B': [('0310', 'Montaje y mantenimiento de instalaciones de agua', *_RD_209),
                     ('0266', 'Configuración de instalaciones caloríficas', *_RD_209)],
    'IMA_C_006_5B': [('0944', 'Simulación de sistemas mecatrónicos', *_RD_209)],
    'IMP_C_003_4B': [('0640', 'Imagen corporal y hábitos saludables', *_RD_209)],
    'IMP_C_009_5B': [('1268', 'Diseño gráfico aplicado', *_RD_209)],
    'SSC_C_002_3B': [('3146', 'Seguridad en el ámbito doméstico', *_RD_208)],
    'SSC_C_012_5B': [('1117', 'Intervención con personas con dificultades de comunicación', *_RD_208)],
}
# Pla 079: mòduls de la fitxa que l'annex I del decret no té. Es mantenen, amb nota.
_C_MODULOS_NO_AL_DECRET = {('IMA_C_001_4B', '0266'): _RD_209}


def _boe_font(tipus: str, rd: str, boe_id: str) -> dict:
    return {'tipus': tipus, 'rd': rd, 'url': f'https://www.boe.es/buscar/act.php?id={boe_id}'}


def _apply_c_modulos_boe(data: dict) -> dict:
    """Pla 079: aplica _C_MODULOS_BOE_AFEGITS i _C_MODULOS_NO_AL_DECRET (camp 'font')."""
    for codigo, mods in data.items():
        for m in mods:
            src = _C_MODULOS_NO_AL_DECRET.get((codigo, m.get('num')))
            if src:
                m['font'] = _boe_font('no_al_decret', *src)
    for codigo, afegits in _C_MODULOS_BOE_AFEGITS.items():
        mods = data.get(codigo)
        if mods is None:  # C sense fitxa llegida: no inventar-ne la llista
            continue
        nums = {m.get('num') for m in mods}
        mods.extend({'num': num, 'name': name, 'font': _boe_font('afegit', rd, boe_id)}
                    for num, name, rd, boe_id in afegits if num not in nums)
    return data


def _get_c_modulos() -> dict:
    """Pla 078: {codigo_c: [{num, name}]} de c_modulos.json. {} si no existeix o és corrupte.
    Pla 079: corregit amb el BOE (_apply_c_modulos_boe)."""
    if not os.path.exists(C_MODULOS_PATH):
        return {}
    mtime = os.path.getmtime(C_MODULOS_PATH)
    if _c_modulos_cache["mtime"] == mtime and _c_modulos_cache["index"] is not None:
        return _c_modulos_cache["index"]
    try:
        with open(C_MODULOS_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if not isinstance(data, dict):
            logger.warning("_get_c_modulos: c_modulos.json no és un objecte — s'ignora")
            return {}
        data = _apply_c_modulos_boe(data)
        _c_modulos_cache.update(mtime=mtime, index=data)
        return data
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("_get_c_modulos: error llegint c_modulos.json: %s", exc)
        return {}


def _build_modulos_c(codigo: str, b_by_code: dict) -> list[tuple[dict, dict | None, str | None]]:
    """
    Pla 078: [(mòdul, registre B o None, nota)] per a tots els mòduls de la fitxa del C.
    nota: None (B de la família, via bc_lomloe), 'altra_familia' (només hi ha B d'una
    altra família), 'neutra' (_C_MODULOS_NOTA_NEUTRA), 'uc_sense_b' (_C_MODULOS_UC_SENSE_B, pla 080)
    o 'art583' (RD 659/2023, art. 58.3).
    """
    linked = {b.rsplit('_', 1)[1]: b for b in _get_bc_lomloe().get(codigo, []) if b in b_by_code}
    result = []
    for m in _get_c_modulos().get(codigo, []):
        num = m.get('num')
        if num in linked:
            result.append((m, b_by_code[linked[num]], None))
            continue
        others = sorted(c for c in b_by_code if re.fullmatch(rf'[A-Z]{{3}}_B_{num}', c))
        if others:
            result.append((m, b_by_code[others[0]], 'altra_familia'))
        elif (codigo, num) in _C_MODULOS_NOTA_NEUTRA:
            result.append((m, None, 'neutra'))
        elif (codigo, num) in _C_MODULOS_UC_SENSE_B:
            result.append((m, None, 'uc_sense_b'))
        else:
            result.append((m, None, 'art583'))
    return result


def _get_bc_lomloe_inverse() -> dict:
    """{codigo_b: [codigo_c, ...]} derivat de _get_bc_lomloe()."""
    inverse: dict = {}
    for codigo_c, b_codes in _get_bc_lomloe().items():
        for codigo_b in b_codes:
            inverse.setdefault(codigo_b, []).append(codigo_c)
    return inverse


_d_modulos_cache: dict = {"mtime": None, "index": None}


def _get_d_modulos() -> dict:
    """
    Pla 058: {str(id_d): {modulos: [{num, name}], ensenanzaFP}} de d_modulos.json.
    Cache invalidada per mtime. {} si el fitxer no existeix o és corrupte.
    """
    if not os.path.exists(D_MODULOS_PATH):
        return {}
    mtime = os.path.getmtime(D_MODULOS_PATH)
    if _d_modulos_cache["mtime"] == mtime and _d_modulos_cache["index"] is not None:
        return _d_modulos_cache["index"]
    try:
        with open(D_MODULOS_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if not isinstance(data, dict):
            logger.warning("_get_d_modulos: d_modulos.json no és un objecte — s'ignora")
            return {}
        _d_modulos_cache.update(mtime=mtime, index=data)
        return data
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("_get_d_modulos: error llegint d_modulos.json: %s", exc)
        return {}


# ---------------------------------------------------------------------------
# Pla 091 — Correspondència oficial UC ↔ mòdul professional (taules del BOE)
# ---------------------------------------------------------------------------

_d_uc_corr_cache: dict = {"mtime": None, "index": None}


def _get_d_uc_corr() -> dict:
    """{ref_d: {decret, vigent, convalida, acredita, notes}} de d_uc_corr.json. {} si no n'hi ha."""
    if not os.path.exists(D_UC_CORR_PATH):
        return {}
    mtime = os.path.getmtime(D_UC_CORR_PATH)
    if _d_uc_corr_cache["mtime"] == mtime and _d_uc_corr_cache["index"] is not None:
        return _d_uc_corr_cache["index"]
    data = _load_json_dict(D_UC_CORR_PATH) or {}
    _d_uc_corr_cache.update(mtime=mtime, index=data)
    return data


_json_dict_cache: dict = {}


def _cached_json_dict(path: str) -> dict:
    """Contingut d'un JSON objecte amb cache per mtime; {} si no existeix o és corrupte."""
    mtime = os.path.getmtime(path) if os.path.exists(path) else None
    hit = _json_dict_cache.get(path)
    if hit is None or hit[0] != mtime:
        hit = (mtime, (_load_json_dict(path) or {}) if mtime else {})
        _json_dict_cache[path] = hit
    return hit[1]


def _get_loe_ucs() -> dict:
    """Pla 107: {certificat LOE: [UC]} llegides a la relació d'UC del seu annex (c_loe_ucs.json).
    Un certificat sense relació llegible no hi és: no se n'afirma cap UC."""
    return {cp: v['ucs'] for cp, v in _cached_json_dict(C_LOE_UCS_PATH).items()
            if isinstance(v, dict) and isinstance(v.get('ucs'), list)}


def _get_loe_modules(code: str) -> list[dict]:
    """Pla 107: [{mf, uc, uc_font}] d'un certificat LOE (uc_corr.loe_modules). Sense estructura de
    l'annex, els mòduls B del catàleg que bc_loe.json relaciona amb el certificat, sense UC."""
    b_by_uc = (_get_itinerary_index() or {}).get('b_by_uc', {})
    fallback = [b_by_uc[k]['codigo'] for k in _cached_json_dict(BC_LOE_PATH).get(code, []) if k in b_by_uc]
    return uc_corr.loe_modules(_cached_json_dict(C_LOE_ESTRUCTURA_PATH).get(code),
                               _get_loe_ucs().get(code) or [], fallback)


def _get_mf_ucs() -> dict:
    """Pla 107: {MF: UC} dels mòduls B del pla antic, llegida als annexos (uc_corr.module_ucs)."""
    return uc_corr.module_ucs(_cached_json_dict(C_LOE_ESTRUCTURA_PATH), _get_loe_ucs())


def _corr_cycles_for(ucs: list, catalog: dict) -> list[dict]:
    """Cicles amb alguna d'aquestes UC a les taules del BOE, els de taula vigent primer."""
    cicles = []
    for ref, entry in _get_d_uc_corr().items():
        rec = catalog['by_ref'].get(ref)
        results = uc_corr.cycles_for_ucs(entry, ucs) if rec else []
        moduls = _corr_moduls(rec, entry) if results else []
        for got in results:  # la taula vigent i, si aporta mòduls, la substituïda
            done = set(got['moduls_convalidats'])
            got.update(_corr_cicle(rec), notes=entry.get('notes') or [],
                       moduls_cicle=len(moduls) or None,
                       moduls_restants=[m for m in moduls if m['num'] not in done])
            got['moduls_pendents'] = len(got['moduls_restants']) if moduls else None
            cicles.append(got)
    cicles.sort(key=lambda c: (c['derogada'], -len(c['moduls_convalidats']), c['denominacion'] or ''))
    return cicles


def _corr_certs_by_uc(entry: dict, catalog: dict) -> dict:
    """Pla 092: {UC: [{codigo, ref, denominacion}]} dels certificats LOE amb cada UC de les taules vigents."""
    in_tables = {u for key in ('convalida', 'acredita') for row in entry.get(key) or [] for u in row['uc']}
    certs: dict = {}
    for code, ucs in _get_loe_ucs().items():
        cert = next((r for r in catalog['by_codigo'].get(code, [])
                     if r.get('grado') == 'C' and r.get('plan_antiguo')), None)
        for uc in in_tables.intersection(ucs if cert and isinstance(ucs, list) else ()):
            certs.setdefault(uc, []).append({'codigo': code, 'ref': cert['ref'],
                                             'denominacion': cert.get('denominacion')})
    return {uc: sorted(v, key=lambda c: c['codigo']) for uc, v in sorted(certs.items())}


def _corr_cicle(rec: dict) -> dict:
    return {'ref': rec['ref'], 'denominacion': rec.get('denominacion'),
            'nivel': rec.get('nivel'), 'familia': rec.get('familia')}


def _corr_moduls(rec: dict, entry: dict) -> list[dict]:
    """Mòduls del cicle (d_modulos.json) amb el número omplert des de les taules del BOE."""
    modulos = (_get_d_modulos().get(str(rec.get('id'))) or {}).get('modulos') or []
    return uc_corr.cycle_modules(modulos, entry)


@app.route('/api/correspondencia')
def api_correspondencia():
    """Pla 091: correspondència oficial entre UC i mòduls professionals d'un cicle D.

    GET /api/correspondencia?cicle=<ref>
      → {"cicle": {ref, denominacion, nivel, familia}, "decret": "BOE-A-…", "vigent": "BOE-A-…",
         "convalida": [{"uc": [...], "moduls": [{num, name}]}],
         "acredita": [{"moduls": [...], "uc": [...]}], "notes": [...], "moduls": [{num, name}],
         "certificats": {"UC…": [{codigo, ref, denominacion}]}}   (certificats LOE amb cada UC)
         (+ "vigent_acredita" i "convalida_anterior" quan n'hi ha). Sense taula: decret i
         vigent a null i les llistes buides.

    GET /api/correspondencia?cp=<codi>   (certificat LOE)
      → {"cp": {codigo, denominacion, uc: [...]},
         "cicles": [{ref, denominacion, nivel, familia, decret, vigent, derogada, substituida_per,
                     uc, convalida, a_mitges, moduls_convalidats, moduls_cicle, moduls_pendents,
                     moduls_restants, notes}]}
         Una fila només convalida quan el certificat en té totes les UC; "a_mitges" són les
         files on en falta alguna. "derogada": la taula és la que un decret posterior va
         substituir (el certificat porta els codis d'UC antics).
    """
    cicle, cp = request.args.get('cicle'), request.args.get('cp')
    if (cicle is None) == (cp is None):
        return jsonify({'error': 'cal un sol paràmetre: cicle o cp'}), 400
    catalog = _get_catalog()
    if not catalog:
        return jsonify({'error': 'Dades no disponibles'}), 503
    index = _get_d_uc_corr()

    if cicle is not None:
        if not oferta_ref.REF_RE.match(cicle):
            return jsonify({'error': 'ref invàlid'}), 400
        rec = catalog['by_ref'].get(cicle)
        if not rec or rec.get('grado') != 'D':
            return jsonify({'error': 'Cicle no trobat'}), 404
        entry = index.get(cicle) or {}
        body = {'cicle': _corr_cicle(rec), 'decret': entry.get('decret'), 'vigent': entry.get('vigent'),
                'convalida': entry.get('convalida') or [], 'acredita': entry.get('acredita') or [],
                'notes': entry.get('notes') or [], 'moduls': _corr_moduls(rec, entry)}
        body.update({k: entry[k] for k in ('vigent_acredita', 'convalida_anterior') if k in entry})
        body['certificats'] = _corr_certs_by_uc(entry, catalog)
        return jsonify(body)

    if not _CODIGO_RE.match(cp):
        return jsonify({'error': 'Codi invàlid'}), 400
    cert = next((r for r in catalog['by_codigo'].get(cp, [])
                 if r.get('grado') == 'C' and r.get('plan_antiguo')), None)
    if not cert:
        return jsonify({'error': 'Certificat no trobat'}), 404
    ucs = _get_loe_ucs().get(cp) or []  # sense relació d'UC llegible: cap UC ni cap convalidació
    return jsonify({'cp': {'codigo': cp, 'denominacion': cert.get('denominacion'), 'uc': ucs},
                    'cicles': _corr_cycles_for(ucs, catalog) if ucs else []})


_EXPORT_MAX_REFS = 100


@app.route('/api/export/estructura')
def api_export_estructura():
    """Pla 093: CSV relacional (`;`, BOM UTF-8) de la selecció.

    GET /api/export/estructura?refs=<ref,…>   (fins a 100; tots graus C o tots graus D)
      · Graus C → una fila per UF de cada MF del certificat (LOMLOE: per A de cada mòdul B).
      · Graus D → una fila per mòdul del cicle amb les UC que el convaliden i els certificats LOE.
    """
    refs = list(dict.fromkeys(r.strip() for r in (request.args.get('refs') or '').split(',') if r.strip()))
    if not refs or len(refs) > _EXPORT_MAX_REFS:
        return jsonify({'error': f'cal entre 1 i {_EXPORT_MAX_REFS} ref'}), 400
    if not all(oferta_ref.REF_RE.match(r) for r in refs):
        return jsonify({'error': 'ref invàlid'}), 400
    catalog = _get_catalog()
    if not catalog:
        return jsonify({'error': 'Dades no disponibles'}), 503
    recs = [catalog['by_ref'].get(r) for r in refs]
    if not all(recs):
        return jsonify({'error': 'ref no trobat'}), 404
    grados = {r.get('grado') for r in recs}
    if len(grados) != 1 or grados - {'C', 'D'}:
        return jsonify({'error': 'només graus C o només graus D'}), 400

    if grados == {'C'}:
        estructura = _cached_json_dict(C_LOE_ESTRUCTURA_PATH)
        bc_lomloe = _get_bc_lomloe()
        b_by_num = {r['codigo'][2:6]: r for r in catalog['records']
                    if r.get('grado') == 'B' and r.get('plan_antiguo') and (r.get('codigo') or '').startswith('MF')}
        uf_names = {r['codigo']: r.get('denominacion') for r in catalog['records']
                    if r.get('grado') == 'A' and r.get('plan_antiguo')}
        index = _get_itinerary_index()
        rows = []
        for cert in recs:
            code = cert['codigo']
            if cert.get('plan_antiguo'):
                rows += export_estructura.cert_rows_loe(cert, estructura.get(code), _get_loe_modules(code),
                                                        b_by_num, uf_names)
            else:
                modules = [catalog['by_codigo'][b][0] for b in bc_lomloe.get(code) or [] if b in catalog['by_codigo']]
                rows += export_estructura.cert_rows_lomloe(
                    cert, modules, lambda b: itinerary.get_children_a(b, index))
        header, name = export_estructura.CERT_HEADER, 'grausfp-estructura-certificats.csv'
    else:
        rows = []
        for cycle in recs:
            entry = _get_d_uc_corr().get(cycle['ref']) or {}
            by_uc = _corr_certs_by_uc(entry, catalog)
            rows += export_estructura.cycle_rows(
                _corr_cicle(cycle), _corr_moduls(cycle, entry), entry,
                lambda ucs: uc_corr.certs_with_all(ucs, by_uc))
        header, name = export_estructura.CYCLE_HEADER, 'grausfp-estructura-cicles.csv'
    return Response(export_estructura.to_csv(header, rows), mimetype='text/csv; charset=utf-8',
                    headers={'Content-Disposition': f'attachment; filename="{name}"'})


_b_contingut_cache: dict = {"mtime": None, "index": None}


def _get_b_contingut() -> dict:
    """
    Pla 068: {codigo_b: {ecp: [{codigo, text}], ra: [{codigo, text}]}} de b_contingut.json.
    Cache invalidada per mtime. {} si el fitxer no existeix o és corrupte.
    """
    if not os.path.exists(B_CONTINGUT_PATH):
        return {}
    mtime = os.path.getmtime(B_CONTINGUT_PATH)
    if _b_contingut_cache["mtime"] == mtime and _b_contingut_cache["index"] is not None:
        return _b_contingut_cache["index"]
    try:
        with open(B_CONTINGUT_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if not isinstance(data, dict):
            logger.warning("_get_b_contingut: b_contingut.json no és un objecte — s'ignora")
            return {}
        _b_contingut_cache.update(mtime=mtime, index=data)
        return data
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("_get_b_contingut: error llegint b_contingut.json: %s", exc)
        return {}


_cd_lomloe_cache: dict = {"key": None, "data": None}


def _get_c_lomloe_to_d() -> dict:
    """
    Pla 058: derivació C LOMLOE → [cicles D] via mòduls compartits.
    Retorna {'index': {codigo_c: [{id, shared, total}]}, 'd_by_id': {str(id): rec_d}}.
    Cache invalidada per mtimes d'ofertes.json, bc_lomloe.json, d_modulos.json i c_modulos.json.
    """
    def _mt(path):
        return os.path.getmtime(path) if os.path.exists(path) else None

    key = (_mt(DATA_PATH), _mt(BC_LOMLOE_PATH), _mt(D_MODULOS_PATH), _mt(C_MODULOS_PATH))
    if _cd_lomloe_cache["key"] == key and _cd_lomloe_cache["data"] is not None:
        return _cd_lomloe_cache["data"]
    try:
        with open(DATA_PATH, 'r', encoding='utf-8') as f:
            records = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("_get_c_lomloe_to_d: error llegint ofertes.json: %s", exc)
        records = []
    index = cd_lomloe.build_c_lomloe_to_d(records, _get_bc_lomloe(), _get_d_modulos(), _get_c_modulos())
    d_by_id = {str(r['id']): r for r in records if r.get('grado') == 'D'}
    try:
        oferta_ref.ensure_refs(records)  # 'ref' als cicles D retornats (Pla 076)
    except ValueError as exc:
        logger.warning("_get_c_lomloe_to_d: sense refs: %s", exc)
    data = {'index': index, 'd_by_id': d_by_id}
    _cd_lomloe_cache.update(key=key, data=data)
    return data


# ---------------------------------------------------------------------------
# Pla 059 — FPO (SOC Catalunya): soc_*.json + /api/fpo/*
# ---------------------------------------------------------------------------

_soc_cursos_cache: dict = {"mtime": None, "index": None}
_soc_especs_cache: dict = {"mtime": None, "index": None}
_soc_centres_cache: dict = {"mtime": None, "index": None}
_soc_espec_index_cache: dict = {"key": None, "data": None}
_sepe_especs_cache: dict = {"mtime": None, "index": None}
_sepe_index_cache: dict = {"key": None, "data": None}
_ext_cursos_cache: dict = {"mtime": None, "index": None}
_ext_index_cache: dict = {"key": None, "data": None}



def _read_soc_list(path: str, cache: dict) -> list:
    """Llegeix un soc_*.json (llista). Cache per mtime. [] si falta/corrupte."""
    if not os.path.exists(path):
        return []
    mtime = os.path.getmtime(path)
    if cache["mtime"] == mtime and cache["index"] is not None:
        return cache["index"]
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if not isinstance(data, list):
            logger.warning("_read_soc_list: %s no és una llista — s'ignora", path)
            return []
        cache.update(mtime=mtime, index=data)
        return data
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("_read_soc_list: error llegint %s: %s", path, exc)
        return []


def _get_soc_cursos() -> list:
    return _read_soc_list(SOC_CURSOS_PATH, _soc_cursos_cache)


def _get_soc_especs() -> list:
    return _read_soc_list(SOC_ESPECS_PATH, _soc_especs_cache)


def _get_soc_centres() -> list:
    return _read_soc_list(SOC_CENTRES_PATH, _soc_centres_cache)


def _get_ext_cursos() -> list:
    return _read_soc_list(EXT_CURSOS_PATH, _ext_cursos_cache)


def _get_sepe_especs() -> list:
    return _read_soc_list(SEPE_ESPECS_PATH, _sepe_especs_cache)


def _sepe_index() -> dict:
    """{codi: fila} del catàleg SEPE (Pla 081). {} si el fitxer falta. Cache per mtime.
    Pla 096: el codi és el net (CTRC0001), el mateix que fa servir el SOC."""
    key = os.path.getmtime(SEPE_ESPECS_PATH) if os.path.exists(SEPE_ESPECS_PATH) else None
    if _sepe_index_cache["key"] == key and _sepe_index_cache["data"] is not None:
        return _sepe_index_cache["data"]
    data = {r['codi']: r for r in _get_sepe_especs() if isinstance(r, dict) and r.get('codi')}
    _sepe_index_cache.update(key=key, data=data)
    return data


def _sepe_lookup(codi: str):
    """Fila SEPE pel codi net o, per compatibilitat, pel codi antic (FCOV0001) o pel
    format amb parèntesi que es desava abans del Pla 096 («CTRC0001 (FCOV0001)»)."""
    idx = _sepe_index()
    codi = (codi or '').strip()
    if codi in idx:
        return idx[codi]
    net = codi.split(' ')[0]
    if net in idx:
        return idx[net]
    return next((r for r in idx.values() if r.get('codiAntic') == codi), None)


# ---------------------------------------------------------------------------
# Pla 098 — correccions de títol d'especialitats (taula title_overrides)
# ---------------------------------------------------------------------------

# Puja a cada canvi des del panell; forma part de la clau de cache de les funcions que
# apliquen les correccions (_soc_espec_index, _sepe_llista). gunicorn corre amb 1 worker.
_title_overrides_version = 0
_title_overrides_cache: dict = {"key": None, "data": None}
_TITLE_OVERRIDE_MAX_CHARS = 300


def _title_overrides_key() -> tuple:
    # DB_PATH entra a la clau perquè cada test fa servir la seva BD.
    return (_title_overrides_version, os.environ.get("DB_PATH"))


def _title_overrides() -> dict:
    """{codi: {'ca': str|None, 'es': str|None}}. {} si la taula no hi és (fail-soft)."""
    key = _title_overrides_key()
    if _title_overrides_cache["key"] == key and _title_overrides_cache["data"] is not None:
        return _title_overrides_cache["data"]
    import db as _db
    import sqlite3
    try:
        conn = _db.get_db()
        try:
            rows = _db.query_all(conn, "SELECT codi, titol_ca, titol_es FROM title_overrides")
        finally:
            conn.close()
        data = {r["codi"]: {"ca": r["titol_ca"], "es": r["titol_es"]} for r in rows}
    except sqlite3.Error as exc:
        logger.warning("_title_overrides: no es poden llegir les correccions: %s", exc)
        data = {}
    _title_overrides_cache.update(key=key, data=data)
    return data


def _titol_corregit(codi: str, titol: dict | None) -> dict:
    """El títol {'ca','es'} amb la correcció del panell aplicada, si n'hi ha."""
    titol = titol if isinstance(titol, dict) else {'ca': '', 'es': ''}
    ov = _title_overrides().get(codi)
    if not ov:
        return titol
    return {**titol, 'ca': ov['ca'] or titol.get('ca', ''), 'es': ov['es'] or titol.get('es', '')}


def _titols_originals(codi: str) -> dict | None:
    """Títols tal com venen de les fonts, sense correccions: CA del SOC; ES com es mostra
    al SEPE (titol_mostra) o, si no hi és, el del SOC. None si el codi no és a cap índex."""
    soc = next((e for e in _get_soc_especs() if isinstance(e, dict) and e.get('codi') == codi), None)
    sepe = _sepe_index().get(codi)
    if not soc and not sepe:
        return None
    soc_t = (soc or {}).get('titol') or {}
    es = ((sepe.get('titol_mostra') or titols.display_title(sepe.get('titol_es') or ''))
          if sepe else '') or soc_t.get('es') or ''
    return {'ca': soc_t.get('ca') or '', 'es': es}


def _fpo_today() -> str:
    """Data d'avui (ISO). Funció a part perquè els tests la puguin fixar (Pla 063)."""
    return date.today().isoformat()


def _fpo_families() -> dict:
    """{codi_familia: {'ca':.., 'es':..}} a partir dels soc_especs.json."""
    out: dict = {}
    for e in _get_soc_especs():
        f = e.get('familia') or {}
        if f.get('codi') and f['codi'] not in out:
            out[f['codi']] = f.get('desc') or {'ca': f['codi'], 'es': f['codi']}
    return out


def _ext_index() -> dict:
    """Índex dels cursos externs (fpo_ext.build_index). Cache per mtimes + dia (l'estat
    'finalitzat' depèn de la data)."""
    def _mt(path):
        return os.path.getmtime(path) if os.path.exists(path) else None

    key = (_mt(EXT_CURSOS_PATH), _mt(SOC_ESPECS_PATH), _fpo_today())
    if _ext_index_cache["key"] == key and _ext_index_cache["data"] is not None:
        return _ext_index_cache["data"]
    data = fpo_ext.build_index(_get_ext_cursos(), _fpo_families(), _fpo_today())
    _ext_index_cache.update(key=key, data=data)
    return data


def _fpo_llista() -> list:
    """Especialitats SOC (font='soc') + externes, ordenades per títol."""
    soc = [{**e, 'font': 'soc', 'tipus': ['Subvencionat']} for e in _soc_espec_index()['list']]
    llista = soc + _ext_index()['list']
    llista.sort(key=lambda x: ((x['titol'].get('ca') or x['codi']).lower(), x['codi']))
    return llista


def _soc_warning() -> str | None:
    if not os.path.exists(SOC_ESPECS_PATH) or not _get_soc_especs():
        return "L'oferta de cursos FPO no està disponible temporalment."
    age = time.time() - os.path.getmtime(SOC_ESPECS_PATH)
    if age > _SOC_STALE_DAYS * 86400:
        return "Les dades de cursos FPO poden estar desactualitzades."
    return None


_soc_fitxa_url = fpo_agenda.soc_fitxa_url


def _soc_espec_index() -> dict:
    """
    {'list': [entrada_llista, ...], 'cursos_by_espec': {codi: [curs, ...]}}
    Només especialitats amb ≥1 curs. Cache per mtimes de cursos+especs.
    """
    def _mt(path):
        return os.path.getmtime(path) if os.path.exists(path) else None

    key = (_mt(SOC_CURSOS_PATH), _mt(SOC_ESPECS_PATH), _mt(SEPE_ESPECS_PATH), _title_overrides_key())
    if _soc_espec_index_cache["key"] == key and _soc_espec_index_cache["data"] is not None:
        return _soc_espec_index_cache["data"]

    cursos_by_espec: dict = {}
    for c in _get_soc_cursos():
        codi = (c.get('especialitat') or {}).get('codi')
        if codi:
            cursos_by_espec.setdefault(codi, []).append(c)

    sepe_idx = _sepe_index()
    llista = []
    for e in _get_soc_especs():
        codi = e.get('codi')
        cursos = cursos_by_espec.get(codi)
        if not codi or not cursos:
            continue
        sepe = sepe_idx.get(codi)
        if e.get('esCertProf'):
            vinculacio = 'grauC'
        elif sepe:
            vinculacio = 'sepe'
        elif sepe_idx:
            vinculacio = 'propiaSoc'
        else:
            vinculacio = None  # sense catàleg SEPE no podem distingir 'sepe' de 'propiaSoc'
        llista.append({
            'codi': codi,
            'titol': _titol_corregit(codi, e.get('titol', {'ca': '', 'es': ''})),   # Pla 098
            'familia': e.get('familia', {}),
            'area': e.get('area', {}),
            'nivell': e.get('nivell', 0),
            'hores': e.get('hores', 0.0),
            'esCertProf': bool(e.get('esCertProf')),
            'rd': e.get('rd'),
            'programaUrl': e.get('programaUrl', ''),
            'nCursos': len(cursos),
            'comarques': sorted({c.get('comarca', '') for c in cursos if c.get('comarca')}),
            'municipis': sorted({c.get('municipi', '') for c in cursos if c.get('municipi')}),
            'estats': sorted({c.get('estat', '') for c in cursos if c.get('estat')}),
            'modalitats': sorted({c.get('modalitat', '') for c in cursos if c.get('modalitat')}),
            'vinculacio': vinculacio,
            'vigenciaFi': (sepe or {}).get('vigenciaFi'),
            'competenciaTransversal': (sepe or {}).get('competenciaTransversal'),
            'modalitatOficial': (sepe or {}).get('modalitat'),
        })
    llista.sort(key=lambda x: (x['titol'].get('ca') or x['codi']).lower())
    data = {'list': llista, 'cursos_by_espec': cursos_by_espec}
    _soc_espec_index_cache.update(key=key, data=data)
    return data


def _soc_curs_public(c: dict) -> dict:
    return {
        'idCurs': c.get('idCurs', ''),
        'titol': c.get('titol', {'ca': '', 'es': ''}),
        'centre': c.get('centre', {}),
        'dataInici': c.get('dataInici'),
        'dataFi': c.get('dataFi'),
        'estat': c.get('estat', ''),
        'modalitat': c.get('modalitat', ''),
        'fitxaUrl': _soc_fitxa_url(c),
    }


@app.route('/api/fpo/especialitats')
def api_fpo_especialitats():
    """Pla 059: especialitats FPO amb ≥1 curs actiu a Catalunya."""
    resp = {'especialitats': _fpo_llista()}
    w = _soc_warning()
    if w:
        resp['warning'] = w
    return jsonify(resp)


@app.route('/api/fpo/especialitat/<path:codi>')
def api_fpo_especialitat(codi):
    """Pla 059: detall d'una especialitat FPO (mòduls + cursos actius)."""
    if fpo_ext.is_ext_codi(codi):
        cursos = _ext_index()['cursos_by_codi'].get(codi)
        if not cursos:
            return jsonify({}), 404
        avui = _fpo_today()
        buit = {'ca': '', 'es': ''}
        return jsonify({
            'codi': codi,
            'descripcio': fpo_ext.titol_net(cursos[0].get('titol')),
            'queAprendras': buit, 'requisits': buit, 'sortides': buit,
            'moduls': [], 'programaUrl': '',
            'cursos': [fpo_ext.curs_public(c, avui) for c in cursos],
        })
    idx = _soc_espec_index()
    cursos = idx['cursos_by_espec'].get(codi)
    if not cursos:
        return jsonify({}), 404
    espec = next((e for e in _get_soc_especs() if e.get('codi') == codi), {})
    sepe = _sepe_index().get(codi)

    def _first_nonempty(field):
        for c in cursos:
            v = c.get(field) or {}
            if v.get('ca') or v.get('es'):
                return v
        return {'ca': '', 'es': ''}

    resp = {
        'codi': codi,
        'descripcio': _titol_corregit(codi, espec.get('titol', {'ca': '', 'es': ''})),   # Pla 098
        'queAprendras': _first_nonempty('queAprendras'),
        'requisits': _first_nonempty('requisits'),
        'sortides': _first_nonempty('sortides'),
        'moduls': espec.get('moduls', []),
        'programaUrl': espec.get('programaUrl', ''),
        'sepe': ({k: sepe.get(k) for k in ('idSepe', 'vigenciaInici', 'vigenciaFi', 'versio')}
                 if sepe else None),
        'cursos': [_soc_curs_public(c) for c in cursos],
    }
    # Pla 082: programa del SEPE només quan el SOC no en dona cap
    if sepe and sepe.get('idSepe') and not espec.get('programaUrl'):
        resp['programaSepeUrl'] = f'/api/sepe/programa/{codi}'
    return jsonify(resp)


# ---------------------------------------------------------------------------
# Pla 082 — Catàleg estatal d'especialitats formatives (SEPE): /api/sepe/*
# ---------------------------------------------------------------------------

_sepe_llista_cache: dict = {"key": None, "data": None}
# Pla 096: família virtual per a les especialitats de competència transversal.
_SEPE_TRANSVERSAL = 'CTR'
# Nom de la família professional ACT del RD 69/2025 (annex III).
_SEPE_TRANSVERSAL_DESC = {'ca': 'Activitats i competències transversals', 'es': 'Actividades y Competencias Transversales'}

_SEPE_PDF_TTL = 30 * 86400        # un PDF baixat es reaprofita 30 dies
_SEPE_NOPDF_TTL = 7 * 86400       # "sense programa" es recorda 7 dies per no repicar el SEPE
_SEPE_PDF_RATE_LIMIT = 10         # descàrregues no cachejades per IP i minut
_SEPE_PDF_RATE_WINDOW = 60
_SEPE_ENTITATS_TTL = 7 * 86400   # Pla 099: llista d'entitats reaprofitada 7 dies
_SEPE_ENTITATS_RATE_LIMIT = 10    # consultes no cachejades per IP i minut
_SEPE_ENTITATS_RATE_WINDOW = 60
# Plan 119: signed-in users get the entities' email. Cap per user, so one account cannot copy the directory.
_SEPE_EMAILS_RATE_LIMIT = 30
_SEPE_EMAILS_RATE_WINDOW = 3600
# Camps que veu tothom. El correu només l'admin; el NIF i el titular ni es desen.
_SEPE_ENTITAT_PUBLIC = ('id', 'nom', 'tipus', 'provincia', 'adreca', 'telefon', 'web')


_fundae_cache: dict = {"mtime": None, "data": None}
_FUNDAE_URL_PREFIX = 'https://experienciafundae.es/'
_FUNDAE_MODALITATS = ('teleformacio', 'mixta', 'presencial')


def _fundae_index() -> dict:
    """Pla 110: {'actualitzat', 'cursos': {codi: [{modalitat, hores, provincies, url}]}} de
    fundae_cursos.json. Cache per mtime; {'actualitzat': None, 'cursos': {}} si falta o és corrupte.
    Només es tornen els camps permesos (dades de fet + enllaç a Fundae)."""
    buit = {'actualitzat': None, 'cursos': {}}
    if not os.path.exists(FUNDAE_CURSOS_PATH):
        return buit
    mtime = os.path.getmtime(FUNDAE_CURSOS_PATH)
    if _fundae_cache["mtime"] == mtime and _fundae_cache["data"] is not None:
        return _fundae_cache["data"]
    try:
        with open(FUNDAE_CURSOS_PATH, encoding='utf-8') as f:
            raw = json.load(f)
    except (OSError, ValueError) as exc:
        logger.warning("_fundae_index: error llegint %s: %s", FUNDAE_CURSOS_PATH, exc)
        return buit
    cursos = {}
    for codi, llista in ((raw.get('cursos') if isinstance(raw, dict) else None) or {}).items():
        nets = [{'modalitat': c['modalitat'], 'hores': c.get('hores'),
                 'provincies': [p for p in c.get('provincies') or [] if isinstance(p, str)],
                 'url': c['url']}
                for c in (llista if isinstance(llista, list) else [])
                if isinstance(c, dict) and c.get('modalitat') in _FUNDAE_MODALITATS
                and isinstance(c.get('url'), str) and c['url'].startswith(_FUNDAE_URL_PREFIX)]
        if nets:
            cursos[codi] = nets
    data = {'actualitzat': raw.get('actualitzat') if isinstance(raw, dict) else None, 'cursos': cursos}
    _fundae_cache.update(mtime=mtime, data=data)
    return data


def _sepe_llista() -> dict:
    """Llistat compacte del catàleg SEPE + diccionaris de famílies i àrees (CA del SOC si n'hi ha).
    Cache per mtimes del SEPE i dels fitxers SOC (títols en català i nombre de cursos)."""
    def _mt(path):
        return os.path.getmtime(path) if os.path.exists(path) else None

    key = (_mt(SEPE_ESPECS_PATH), _mt(SOC_ESPECS_PATH), _mt(SOC_CURSOS_PATH), _title_overrides_key(),
           _mt(FUNDAE_CURSOS_PATH))
    if _sepe_llista_cache["key"] == key and _sepe_llista_cache["data"] is not None:
        return _sepe_llista_cache["data"]

    soc_by_codi = {e['codi']: e for e in _get_soc_especs() if isinstance(e, dict) and e.get('codi')}
    cursos_by_espec = _soc_espec_index()['cursos_by_espec']
    fundae = _fundae_index()['cursos']
    overrides = _title_overrides()
    families: dict = {}
    arees: dict = {}
    for e in soc_by_codi.values():
        for field, out in (('familia', families), ('area', arees)):
            v = e.get(field) or {}
            if v.get('codi') and isinstance(v.get('desc'), dict):
                out.setdefault(v['codi'], {'ca': v['desc'].get('ca') or None, 'es': None})

    especialitats = []
    for r in _get_sepe_especs():
        if not isinstance(r, dict) or not r.get('codi'):
            continue
        codi = r['codi']
        # Pla 096: les competències transversals no tenen família al SEPE → família virtual.
        transversal = bool(r.get('competenciaTransversal')) and not r.get('familia_es')
        familia = _SEPE_TRANSVERSAL if transversal else r.get('familia_codi')
        for field, out, desc in (('familia_codi', families, r.get('familia_es')),
                                 ('area_codi', arees, r.get('area_es'))):
            entry = out.setdefault(familia if field == 'familia_codi' else r.get(field),
                                   {'ca': None, 'es': None})
            entry['es'] = entry['es'] or desc
        tca = ((soc_by_codi.get(codi) or {}).get('titol') or {}).get('ca') or None
        if tca and tca == tca.upper():      # el SOC també en té alguns en majúscules
            tca = titols.display_title(tca)
        t_es = r.get('titol_es') or ''
        tm = r.get('titol_mostra') or titols.display_title(t_es)
        ov = overrides.get(codi)            # Pla 098: correcció des del panell
        if ov:
            tca = ov['ca'] or tca
            if ov['es']:
                t_es = tm = ov['es']
        especialitats.append({
            'c': codi, 't': t_es, 'tca': tca,
            'tm': tm,
            'ca': r.get('codiAntic'), 'sx': r.get('sufix'),
            'f': familia, 'a': r.get('area_codi'), 'n': r.get('nivell'),
            'm': r.get('modalitat') or '', 'h': r.get('hores'),
            'ct': r.get('competenciaTransversal'), 'v': r.get('versio'),
            'vi': r.get('vigenciaInici'), 'vf': r.get('vigenciaFi'),
            'nc': len(cursos_by_espec.get(codi, [])),
            # Pla 105: admet aula virtual / tutoria presencial (None = dada no disponible)
            'av': r.get('aulaVirtual'), 'tp': r.get('tutoriaPresencial'),
            # Pla 110: cursos subvencionats oberts a Fundae (tot l'Estat) i quants són de teleformació
            'fu': len(fundae.get(codi, [])),
            'fut': sum(1 for c in fundae.get(codi, []) if c['modalitat'] == 'teleformacio'),
        })
    families[_SEPE_TRANSVERSAL] = dict(_SEPE_TRANSVERSAL_DESC)
    # Només es retornen les famílies i àrees que surten al catàleg SEPE.
    usades_f = {e['f'] for e in especialitats}
    usades_a = {e['a'] for e in especialitats}
    data = {
        'especialitats': especialitats,
        'families': {k: {'ca': v['ca'] or v['es'] or k, 'es': v['es'] or v['ca'] or k}
                     for k, v in families.items() if k in usades_f},
        'arees': {k: {'ca': v['ca'] or v['es'] or k, 'es': v['es'] or v['ca'] or k}
                  for k, v in arees.items() if k in usades_a},
        'actualitzat': (datetime.fromtimestamp(key[0], tz=timezone.utc).isoformat()
                        if key[0] else None),
    }
    _sepe_llista_cache.update(key=key, data=data)
    return data


@app.route('/api/sepe/especialitats')
def api_sepe_especialitats():
    """Pla 082: tot el catàleg estatal d'especialitats formatives, en format compacte."""
    resp = dict(_sepe_llista())
    if not resp['especialitats']:
        resp['warning'] = "El catàleg d'especialitats del SEPE no està disponible temporalment."
    return jsonify(resp)


def _sepe_pdf_paths(codi: str) -> tuple:
    # El codi ve de l'índex SEPE (validat), però es filtra igualment per no sortir mai del directori.
    nom = re.sub(r'[^A-Za-z0-9_-]', '_', codi)
    return (os.path.join(SEPE_PROGRAMES_DIR, f'{nom}.pdf'),
            os.path.join(SEPE_PROGRAMES_DIR, f'{nom}.nopdf'))


def _fresh(path: str, ttl: int) -> bool:
    return os.path.exists(path) and time.time() - os.path.getmtime(path) < ttl


def _write_atomic(path: str, content: bytes) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=os.path.dirname(path), suffix='.tmp')
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(content)
        os.replace(tmp_path, path)
    except BaseException:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


def _sepe_pdf_response(content: bytes, codi: str):
    resp = Response(content, mimetype='application/pdf')
    resp.headers['Content-Disposition'] = f'inline; filename="{os.path.basename(_sepe_pdf_paths(codi)[0])}"'
    resp.headers['Cache-Control'] = 'public, max-age=86400'
    return resp


@app.route('/api/sepe/programa/<path:codi>')
def api_sepe_programa(codi):
    """Pla 082: PDF del programa formatiu, via el SEPE amb cache en disc.
    Només codis del catàleg: l'id intern del SEPE surt de l'índex, mai de l'usuari."""
    sepe = _sepe_lookup(codi)
    if not sepe or not sepe.get('idSepe'):
        return jsonify({'error': 'no_trobat'}), 404
    codi = sepe['codi']   # la cache i el nom del fitxer sempre amb el codi net
    pdf_path, nopdf_path = _sepe_pdf_paths(codi)
    if _fresh(pdf_path, _SEPE_PDF_TTL):
        with open(pdf_path, 'rb') as f:
            return _sepe_pdf_response(f.read(), codi)
    if _fresh(nopdf_path, _SEPE_NOPDF_TTL):
        return jsonify({'error': 'sense_programa'}), 404
    if not _auth_rate_ok('sepe_pdf', _client_ip(request),
                         limit=_SEPE_PDF_RATE_LIMIT, window=_SEPE_PDF_RATE_WINDOW):
        return jsonify({'error': 'massa_peticions'}), 429
    try:
        content = sepe_scraper.fetch_programa_pdf(sepe['idSepe'])
    except requests.RequestException as exc:
        logger.warning("api_sepe_programa: %s: error del SEPE: %s", codi, exc)
        if os.path.exists(pdf_path):  # millor un PDF caducat que cap
            with open(pdf_path, 'rb') as f:
                return _sepe_pdf_response(f.read(), codi)
        return jsonify({'error': 'sepe_no_disponible'}), 502
    if content is None:
        _write_atomic(nopdf_path, b'')
        return jsonify({'error': 'sense_programa'}), 404
    _write_atomic(pdf_path, content)
    if os.path.exists(nopdf_path):
        os.unlink(nopdf_path)
    return _sepe_pdf_response(content, codi)


def _sepe_entitats_path(codi: str) -> str:
    return os.path.join(SEPE_ENTITATS_DIR, re.sub(r'[^A-Za-z0-9_-]', '_', codi) + '.json')


def _read_sepe_entitats(path: str):
    try:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        return data if isinstance(data, dict) and isinstance(data.get('entitats'), list) else None
    except (OSError, ValueError):
        return None


def _sepe_email_exclosos() -> set:
    """Plan 119: addresses to hide, lowercase. Raises ValueError if the file is corrupt."""
    try:
        with open(SEPE_EMAIL_EXCLOSOS_PATH, encoding='utf-8') as fh:
            return {str(e).strip().lower() for e in json.load(fh)}
    except FileNotFoundError:
        return set()


def _sepe_emails_access() -> tuple[bool, bool]:
    """Plan 119: (can see the emails, over the hourly limit) for the current request."""
    if _check_admin(request):
        return True, False
    user_id = _get_session_user(request)
    if not user_id:
        return False, False
    allowed = _auth_rate_ok('sepe_emails', f'user:{user_id}',
                            limit=_SEPE_EMAILS_RATE_LIMIT, window=_SEPE_EMAILS_RATE_WINDOW)
    return allowed, not allowed


@app.route('/api/sepe/entitats/<path:codi>')
def api_sepe_entitats(codi):
    """Pla 099: entitats autoritzades a impartir una especialitat, via el SEPE amb cache en disc.
    Només codis del catàleg: l'id intern del SEPE surt de l'índex, mai de l'usuari.
    Pla 119: el correu de les entitats només surt cap a un usuari amb sessió (o un administrador)."""
    sepe = _sepe_lookup(codi)
    if not sepe or not sepe.get('idSepe'):
        return jsonify({'error': 'no_trobat'}), 404
    codi = sepe['codi']
    path = _sepe_entitats_path(codi)
    data = _read_sepe_entitats(path) if _fresh(path, _SEPE_ENTITATS_TTL) else None
    if data is None:
        if not _auth_rate_ok('sepe_entitats', _client_ip(request),
                             limit=_SEPE_ENTITATS_RATE_LIMIT, window=_SEPE_ENTITATS_RATE_WINDOW):
            return jsonify({'error': 'massa_peticions'}), 429
        try:
            entitats = sepe_scraper.fetch_entitats(sepe['idSepe'])
        except (requests.RequestException, sepe_scraper.SepeDataError) as exc:
            logger.warning("api_sepe_entitats: %s: error del SEPE: %s", codi, exc)
            data = _read_sepe_entitats(path)   # millor una còpia caducada que res
            if data is None:
                return jsonify({'error': 'sepe_no_disponible'}), 502
        else:
            data = {'entitats': entitats, 'actualitzat': datetime.now(timezone.utc).isoformat()}
            _write_atomic(path, json.dumps(data, ensure_ascii=False).encode('utf-8'))
    with_email, email_limit = _sepe_emails_access()
    camps = _SEPE_ENTITAT_PUBLIC + (('email',) if with_email else ())
    entitats = [{k: e.get(k) for k in camps} for e in data['entitats'] if isinstance(e, dict)]
    if with_email:
        try:
            exclosos = _sepe_email_exclosos()
        except (ValueError, TypeError, OSError) as exc:   # unreadable list: hide them all, never leak one
            logger.error("api_sepe_entitats: %s: %s", SEPE_EMAIL_EXCLOSOS_PATH, exc)
            exclosos = {''}
        for e in entitats:
            if any(x in (e['email'] or '').lower() for x in exclosos):
                e['email'] = None
    # Pla 105: si l'especialitat admet aula virtual (per a la nota del panell al mode FPO)
    resp = jsonify({'entitats': entitats, 'actualitzat': data.get('actualitzat'), 'total': len(entitats),
                    'av': sepe.get('aulaVirtual'), 'emailLimit': email_limit})
    resp.headers['Cache-Control'] = 'private, no-store'   # la resposta depèn de qui la demana
    return resp


# ---------------------------------------------------------------------------
# Pla 100 — Programes formatius i ocupacions extrets (scripts/sepe_descarrega_programes.py)
# ---------------------------------------------------------------------------

_sepe_programes_cache: dict = {"mtime": None, "data": None}
# Camps del programa que surten a l'API (moduls_ok/moduls_error són per a l'informe).
_SEPE_PROGRAMA_PUBLIC = ('format', 'objectiu', 'moduls', 'requisits_acces', 'tutories_presencials_h',
                         'vinculacions', 'hores_presencial', 'hores_teleformacio')
_SEPE_PROGRAMES_AVIS_DIES = 122       # ~4 mesos sense repassada completa → avís al panell
_SEPE_PROGRAMES_AVIS_PENDENTS = 100
_SEPE_PROGRAMES_REMOT = '/home/masellas-grausfp/htdocs/grausfp.masellas.info/fp-cercador/backend/data/'


def _get_sepe_programes() -> dict:
    """{codi: {versio, baixat, programa, ocupacions, sense_pdf}}. {} si falta o és corrupte.
    Cache per mtime: el fitxer es copia des de l'ordinador del propietari sense reiniciar."""
    if not os.path.exists(SEPE_PROGRAMES_PATH):
        return {}
    mtime = os.path.getmtime(SEPE_PROGRAMES_PATH)
    if _sepe_programes_cache["mtime"] == mtime and _sepe_programes_cache["data"] is not None:
        return _sepe_programes_cache["data"]
    try:
        with open(SEPE_PROGRAMES_PATH, encoding='utf-8') as f:
            data = json.load(f)
    except (OSError, ValueError) as exc:
        logger.warning("_get_sepe_programes: error llegint %s: %s", SEPE_PROGRAMES_PATH, exc)
        return {}
    if not isinstance(data, dict):
        logger.warning("_get_sepe_programes: %s no és un objecte — s'ignora", SEPE_PROGRAMES_PATH)
        return {}
    _sepe_programes_cache.update(mtime=mtime, data=data)
    return data


def _sepe_programa_public(programa):
    if not isinstance(programa, dict):
        return None
    out = {k: programa.get(k) for k in _SEPE_PROGRAMA_PUBLIC}
    if isinstance(out['moduls'], list):   # el SEPE els dona en majúscules
        out['moduls'] = [{'nom': titols.display_title(m.get('nom') or ''), 'hores': m.get('hores')}
                         for m in out['moduls'] if isinstance(m, dict)]
    return out


def _sepe_programa_vigent(sepe: dict) -> dict | None:
    """Entrada de sepe_programes.json d'una especialitat, només si és de la versió vigent."""
    entry = _get_sepe_programes().get(sepe.get('codi'))
    return entry if isinstance(entry, dict) and entry.get('versio') == sepe.get('versio') else None


@app.route('/api/sepe/especialitat/<path:codi>')
def api_sepe_especialitat(codi):
    """Pla 100: detall d'una especialitat — catàleg + programa extret + ocupacions.
    El programa i les ocupacions només si són de la versió vigent del catàleg."""
    sepe = _sepe_lookup(codi)
    if not sepe:
        return jsonify({'error': 'no_trobat'}), 404
    codi = sepe['codi']
    entry = _get_sepe_programes().get(codi)
    vigent = isinstance(entry, dict) and entry.get('versio') == sepe.get('versio')
    ocupacions = entry.get('ocupacions') if vigent else None
    return jsonify({
        'especialitat': {k: sepe.get(k) for k in (
            'codi', 'codiAntic', 'sufix', 'titol_es', 'titol_mostra', 'versio', 'familia_es', 'area_es',
            'competenciaTransversal', 'nivell', 'modalitat', 'hores', 'vigenciaInici', 'vigenciaFi',
            'aulaVirtual', 'tutoriaPresencial')},
        'programa': _sepe_programa_public(entry.get('programa')) if vigent else None,
        'ocupacions': [{'codi': o.get('codi'), 'nom': titols.display_title(o.get('nom') or '')}
                       for o in (ocupacions if isinstance(ocupacions, list) else []) if isinstance(o, dict)],
        'baixat': entry.get('baixat') if vigent else None,
        'programaUrl': f'/api/sepe/programa/{codi}' if sepe.get('idSepe') else None,
        'fundae': _fundae_especialitat(codi),
    })


def _fundae_especialitat(codi: str) -> dict:
    """Pla 110: {'actualitzat', 'cursos'} de Fundae per a una especialitat (cursos [] si no n'hi ha)."""
    idx = _fundae_index()
    return {'actualitzat': idx['actualitzat'], 'cursos': idx['cursos'].get(codi, [])}


def _sepe_programes_ordres() -> dict:
    avui = datetime.now().date().isoformat()
    scp = f'scp backend/data/sepe_programes.json contabo:{_SEPE_PROGRAMES_REMOT}'
    return {
        'completa': f'caffeinate -i python3 scripts/sepe_descarrega_programes.py --des-de {avui}',
        'canvis': 'caffeinate -i python3 scripts/sepe_descarrega_programes.py --nomes-canvis',
        'copia': scp,
        'propietari': f'ssh contabo chown masellas-grausfp: {_SEPE_PROGRAMES_REMOT}sepe_programes.json',
    }


@app.route('/api/admin/sepe-programes-status')
def admin_sepe_programes_status():
    """Pla 100: estat de la descàrrega dels programes del SEPE i, si cal, què s'ha de fer."""
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    programes = _get_sepe_programes()
    cataleg = [r for r in _sepe_index().values() if r.get('idSepe')]
    pendents = sense_programa = 0
    baixats = []
    for r in cataleg:
        entry = programes.get(r['codi'])
        if not isinstance(entry, dict) or entry.get('versio') != r.get('versio'):
            pendents += 1
            continue
        if entry.get('baixat'):
            baixats.append(entry['baixat'])
        if not entry.get('programa'):
            sense_programa += 1
    # La més antiga de les vigents = quan va començar l'última passada que les va tocar totes.
    repassada = min(baixats) if baixats else None
    vella = True
    if repassada:
        try:
            vella = (datetime.now(timezone.utc) - datetime.fromisoformat(repassada)).days > _SEPE_PROGRAMES_AVIS_DIES
        except ValueError:
            vella = True
    motiu = None
    if not programes:
        motiu = 'cap'
    elif vella:
        motiu = 'antiga'
    elif pendents > _SEPE_PROGRAMES_AVIS_PENDENTS:
        motiu = 'pendents'
    return jsonify({
        'total': len(cataleg),
        'pendents': pendents,
        'senseProgramaLlegit': sense_programa,
        'darreraDescarrega': max(baixats) if baixats else None,
        'repassadaCompleta': repassada,
        'fitxer': (datetime.fromtimestamp(os.path.getmtime(SEPE_PROGRAMES_PATH), tz=timezone.utc).isoformat()
                   if os.path.exists(SEPE_PROGRAMES_PATH) else None),
        'avis': motiu,
        'ordres': _sepe_programes_ordres(),
    })


_fpo_agenda_cache: dict = {}   # {dies: (clau, agenda)}


def _fpo_agenda(dies: int) -> dict:
    """Agenda de `dies` dies. La finestra es mou cada dia: la data forma part de la clau,
    a més dels fitxers."""
    def _mt(path):
        return os.path.getmtime(path) if os.path.exists(path) else None

    avui = _fpo_today()
    key = (_mt(SOC_CURSOS_PATH), _mt(EXT_CURSOS_PATH), _mt(SOC_ESPECS_PATH), avui)
    cached = _fpo_agenda_cache.get(dies)
    if not cached or cached[0] != key:
        cached = (key, fpo_agenda.build_agenda(_get_soc_cursos() + _get_ext_cursos(), date.fromisoformat(avui),
                                               dies, families=_fpo_families()))
        _fpo_agenda_cache[dies] = cached
    return cached[1]


@app.route('/api/fpo/agenda')
def api_fpo_agenda():
    """Pla 086: cursos FPO (SOC i externs) que comencen d'avui a `dies` dies, per data d'inici."""
    try:
        dies = int(request.args.get('dies', fpo_agenda.DIES_DEFAULT))
    except ValueError:
        dies = fpo_agenda.DIES_DEFAULT
    dies = max(1, min(dies, fpo_agenda.DIES_MAX))
    resp = dict(_fpo_agenda(dies))
    w = _soc_warning()
    if w:
        resp['warning'] = w
    return jsonify(resp)


@app.route('/api/fpo/by-cert')
def api_fpo_by_cert():
    """Pla 059: cursos FPO l'especialitat dels quals és un certificat de
    professionalitat concret (codi = codigo d'un Grado C de pla antic)."""
    codigo = request.args.get('codigo') or ''
    cursos = _soc_espec_index()['cursos_by_espec'].get(codigo)
    if not cursos:
        return jsonify({})
    return jsonify({
        'especialitat': codigo,
        'nCursos': len(cursos),
        'cursos': [_soc_curs_public(c) for c in cursos],
    })


_bc_loe_inverse_cache: dict = {"mtime": None, "index": None}


def _get_bc_loe_inverse() -> dict:
    """
    Retorna l'índex invers de bc_loe.json: {uc_key: [codigo_c]}.
    Cache invalidat per mtime. Retorna {} si bc_loe.json no existeix.
    """
    if not os.path.exists(BC_LOE_PATH):
        return {}
    mtime = os.path.getmtime(BC_LOE_PATH)
    if _bc_loe_inverse_cache["mtime"] == mtime and _bc_loe_inverse_cache["index"] is not None:
        return _bc_loe_inverse_cache["index"]
    try:
        with open(BC_LOE_PATH, 'r', encoding='utf-8') as f:
            bc_loe = json.load(f)
        inverse: dict = {}
        for codigo_c, uc_codes in bc_loe.items():
            for uc in uc_codes:
                inverse.setdefault(uc, []).append(codigo_c)
        _bc_loe_inverse_cache.update(mtime=mtime, index=inverse)
        return inverse
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("_get_bc_loe_inverse: error llegint bc_loe.json: %s", exc)
        return {}


import re as _re_ocup
import unicodedata as _ud_ocup

# Diccionari CA→ES per a arrels divergents (termes comuns del domini FP).
# Pla 098: la font de veritat és la taula search_terms (editable al panell); aquest
# diccionari és la sembra inicial i la reserva si la BD no respon (ca_es_terms.py).
_CA_ES_TERMS: dict[str, str] = ca_es_terms.SEED_TERMS

# Regles de sufix CA→ES (sobre text ja normalitzat, en ordre d'aplicació).
# Exemple: 'comunicacio' → 'comunicacion', 'electricitat' → 'electricidad'.
_CA_ES_SUFFIXES: list[tuple[str, str]] = [
    ('acio', 'acion'),   # -ació → -ación   (comunicació, educació, animació…)
    ('itat', 'idad'),    # -itat → -idad     (electricitat, seguretat, activitat…)
    ('ment', 'miento'),  # -ment → -miento   (manteniment, funcionament…)
    ('atge', 'aje'),     # -atge → -aje      (muntatge, emmagatzematge…)
]


# Pla 098: equivalències vives (taula search_terms), amb cache en memòria que es refà quan
# canvien des del panell (versió) o quan canvia la BD (tests).
_search_terms_version = 0
_search_terms_cache: dict = {"key": None, "data": None}


def _search_terms() -> dict:
    """{ca: es} de la taula search_terms; el diccionari de partida si la BD no respon."""
    key = (_search_terms_version, os.environ.get("DB_PATH"))
    if _search_terms_cache["key"] == key and _search_terms_cache["data"] is not None:
        return _search_terms_cache["data"]
    import db as _db
    import sqlite3
    try:
        conn = _db.get_db()
        try:
            data = {r["ca"]: r["es"] for r in _db.query_all(conn, "SELECT ca, es FROM search_terms ORDER BY ca")}
        finally:
            conn.close()
    except sqlite3.Error as exc:
        logger.warning("_search_terms: no es poden llegir les equivalències: %s", exc)
        return dict(_CA_ES_TERMS)   # no es cacheja: es torna a provar a la propera
    _search_terms_cache.update(key=key, data=data)
    return data


def _expand_token(t: str) -> list[str]:
    """Retorna [t] + variants ES si t sembla un terme en català.

    Ordre: primer el diccionari d'arrels (prioritat), després les regles de sufix.
    Si es troba coincidència al diccionari, NO s'apliquen les regles de sufix
    (evita dobles transformacions).
    """
    terms = _search_terms()
    if t in terms:
        es = terms[t]
        return [t, es] if es != t else [t]
    for ca_sfx, es_sfx in _CA_ES_SUFFIXES:
        if t.endswith(ca_sfx) and len(t) > len(ca_sfx) + 2:
            es_form = t[:-len(ca_sfx)] + es_sfx
            return [t, es_form]
    return [t]


def _number_variants(words: list[str]) -> list[str]:
    """Pla 109: cada paraula + el seu plural i singular castellans, perquè «gerocultor» trobi
    «Gerocultores y gerocultoras» (C LOMLOE, en plural) i «camareros» trobi «Camarero» (C LOE).
    Regla de cerca: el text desat de les ocupacions no canvia."""
    out = []
    for w in words:
        forms = [w, w + 's', w + 'es']
        if w.endswith('z'):
            forms.append(w[:-1] + 'ces')
        if w.endswith('ces') and len(w) > 5:
            forms.append(w[:-3] + 'z')
        if w.endswith('es') and len(w) > 5:
            forms.append(w[:-2])
        if w.endswith('s') and len(w) > 4:
            forms.append(w[:-1])
        out += [f for f in forms if f not in out]
    return out


@app.route('/api/ca-es-terms')
def api_ca_es_terms():
    """Taules d'expansió CA→ES (mateixa font que la cerca d'ocupació).

    El frontend les fa servir perquè la cerca de la taula principal accepti
    termes en català. Pla 098: els termes surten de la taula search_terms (editable al
    panell); cache curta perquè un canvi es vegi aviat.
    """
    resp = jsonify({
        'terms': _search_terms(),
        'suffixes': [list(p) for p in _CA_ES_SUFFIXES],
    })
    resp.headers['Cache-Control'] = 'public, max-age=300'
    return resp


_ocupaciones_cache: dict = {"mtime": None, "entries": None}


def _get_ocupaciones() -> list[dict]:
    """
    Retorna la llista d'entrades ocupació→grau de ocupaciones.json.
    Cache invalidat per mtime. Retorna [] si el fitxer no existeix.
    """
    if not os.path.exists(OCUPACIONES_PATH):
        return []
    mtime = os.path.getmtime(OCUPACIONES_PATH)
    if _ocupaciones_cache["mtime"] == mtime and _ocupaciones_cache["entries"] is not None:
        return _ocupaciones_cache["entries"]
    try:
        with open(OCUPACIONES_PATH, 'r', encoding='utf-8') as f:
            entries = json.load(f)
        _ocupaciones_cache.update(mtime=mtime, entries=entries)
        return entries
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("_get_ocupaciones: error llegint ocupaciones.json: %s", exc)
        return []


def _norm_ocup(s: str) -> str:
    s = (s or '').lower()
    s = ''.join(c for c in _ud_ocup.normalize('NFD', s) if _ud_ocup.category(c) != 'Mn')
    s = _re_ocup.sub(r'/\s+', '/', s)
    return _re_ocup.sub(r'\s+', ' ', s).strip()


_sepe_ocup_cache: dict = {"key": None, "index": None}


def _sepe_ocup_index() -> dict:
    """Pla 103: {ocupació normalitzada: {"nom": nom del SEPE, "codis": [especialitat]}} de les ocupacions
    que el SEPE informa a cada programa (sepe_programes.json, pla 100). Cache per mtime."""
    key = os.path.getmtime(SEPE_PROGRAMES_PATH) if os.path.exists(SEPE_PROGRAMES_PATH) else None
    if _sepe_ocup_cache["key"] == key and _sepe_ocup_cache["index"] is not None:
        return _sepe_ocup_cache["index"]
    index: dict = {}
    for codi, entry in _get_sepe_programes().items():
        for ocup in (entry.get('ocupacions') or []) if isinstance(entry, dict) else []:
            nom = ocup.get('nom') if isinstance(ocup, dict) else None
            if not nom:
                continue
            item = index.setdefault(_norm_ocup(nom), {'nom': nom, 'codis': []})
            if codi not in item['codis']:
                item['codis'].append(codi)
    _sepe_ocup_cache.update(key=key, index=index)
    return index


def _sepe_per_ocupacio(compiled_groups: list) -> list[dict]:
    """Pla 103: especialitats del catàleg SEPE amb alguna ocupació que casa amb la cerca (mateixa regla
    que els graus). Camps compactes com /api/sepe/especialitats (c, t, tm, tca, h, m) + `ocupacions`."""
    by_codi = {e['c']: e for e in _sepe_llista()['especialitats']}
    found: dict = {}
    for norm, item in _sepe_ocup_index().items():
        if all(any(p.search(norm) for p in grp) for grp in compiled_groups):
            for codi in item['codis']:
                if codi in by_codi:
                    nom = item['nom']
                    found.setdefault(codi, []).append(titols.display_title(nom) if nom == nom.upper() else nom)
    out = []
    for codi, ocups in found.items():
        e = by_codi[codi]
        out.append({'c': codi, 't': e['t'], 'tm': e['tm'], 'tca': e['tca'], 'h': e['h'], 'm': e['m'],
                    'ocupacions': sorted(ocups, key=str.lower)})
    out.sort(key=lambda r: (-len(r['ocupacions']), (r['tm'] or r['t'] or '').lower()))
    return out


@app.route('/api/ocupaciones')
def api_ocupaciones():
    """F6: cerca de graus per ocupació/sortida professional (castellà).

    GET /api/ocupaciones?q=soldador
      → {"query": "soldador", "n": 8, "resultados": [
            {"grado": "C", "codigo": "FMEC0110", "id": 123,
             "denominacion": "...", "familia": "...", "ficha_url": null,
             "ocupaciones": ["Soldadores por TIG", ...]}, ...],
          "sepe": [{"c": "FMEC0110", "t": "...", "tm": "...", "tca": "...", "h": 640, "m": "...",
                    "ocupacions": ["Soldadores por arco eléctrico", ...]}, ...]}   (Pla 103)
    """
    q = request.args.get('q', '')
    q = q[:200]
    # Cada token compila regex i recorre tot l'índex: se'n limita el nombre.
    tokens = [t for t in _norm_ocup(q).split() if len(t) >= 2][:8]
    if not tokens:
        return jsonify({'query': q, 'n': 0, 'resultados': [], 'sepe': []})

    entries = _get_ocupaciones()
    # Match per paraula completa: cada token ha de ser una paraula del 'norm'.
    # Cada token s'expandeix a [original, equivalent_ES] (si és terme en català).
    # Pla 109: i cada variant, amb el seu plural i singular (els C LOMLOE diuen «Cocineros/as»).
    token_groups = [_number_variants(_expand_token(t)) for t in tokens]
    # Compile patterns per grup: per a cada grup, almenys una variant ha de coincidir.
    compiled_groups = [
        [_re_ocup.compile(r'\b' + _re_ocup.escape(v) + r'\b') for v in grp]
        for grp in token_groups
    ]

    grouped: dict = {}
    for e in entries:
        hay = e.get('norm', '')
        if all(any(p.search(hay) for p in grp) for grp in compiled_groups):
            key = e['codigo'] if e['grado'] == 'C' else f"{e['grado']}-{e['id']}"
            g = grouped.setdefault(key, {
                'grado': e['grado'], 'codigo': e.get('codigo'), 'id': e.get('id'),
                'denominacion': e['denominacion'], 'familia': e.get('familia', ''),
                'ficha_url': e.get('ficha_url'), 'ocupaciones': [],
            })
            g['ocupaciones'].append(e['ocupacio'])

    resultados = sorted(grouped.values(), key=lambda g: -len(g['ocupaciones']))
    # Pla 103: també les especialitats del SEPE amb aquesta ocupació (bloc a part a la interfície)
    return jsonify({'query': q, 'n': len(resultados), 'resultados': resultados,
                    'sepe': _sepe_per_ocupacio(compiled_groups)})


@app.route('/api/a-loe-pares')
def api_a_loe_pares():
    """Ampliació 068: {codigo_uf: [codigo_mf, ...]} tal qual (badge i panell dels A LOE).
    {} si el fitxer encara no s'ha generat."""
    return jsonify(_get_a_loe_pares())


def _contingut_a(codigo: str, idx: dict) -> tuple[list, dict]:
    """
    Pla 068: B pares d'un A i "en què consisteix" l'A = el seu RA (mateix sufix,
    _A_ → _RA_) dins la fitxa del B pare, més l'ECP de tots els pares sense
    duplicats. Els B LOE no tenen RA. Retorna (pares, {'ra': … | None, 'ecp': [...]}).
    """
    parents = itinerary.get_parents_b({'grado': 'A', 'codigo': codigo}, idx)
    b_contingut = _get_b_contingut()
    ra_codigo = codigo.replace('_A_', '_RA_', 1)
    ra = None
    ecp: list = []
    for p in parents:
        b_cont = b_contingut.get(p['codigo'], {})
        ra = ra or next((x for x in b_cont.get('ra', []) if x.get('codigo') == ra_codigo), None)
        ecp += [x for x in b_cont.get('ecp', []) if x not in ecp]
    return parents, {'ra': ra, 'ecp': ecp}


@app.route('/api/itinerari')
def api_itinerari():
    """F5: Retorna l'itinerari local per a un registre A, B o C LOE.

    GET /api/itinerari?grado=A&codigo=ADG_A_3001_01
      → {"parent_b": {"codigo": "ADG_B_3001", "denominacion": "...", "grado": "B"},
         "contingut": {"ra": {"codigo": "ADG_RA_3001_01", "text": "..."} | null, "ecp": [...]}}

    GET /api/itinerari?grado=B&codigo=ADG_B_3001
      → {"children_a": [{"codigo": "ADG_A_3001_01", "denominacion": "...", "grado": "A"}, ...]}

    GET /api/itinerari?grado=C&codigo=COML0110
      → {"ciclos_d": [{"denominacion": "...", "familia": "..."}]}
    """
    grado = (request.args.get('grado') or '').upper()
    codigo = request.args.get('codigo') or ''

    if grado not in ('A', 'B', 'C'):
        return jsonify({'error': 'grado ha de ser A, B o C'}), 400
    if not codigo:
        return jsonify({'error': 'falta el paràmetre codigo'}), 400

    def _serialize(r):
        return {
            'codigo': r.get('codigo'),
            'denominacion': r.get('denominacion'),
            'grado': r.get('grado'),
            'nivel': r.get('nivel'),
            'familia': r.get('familia'),
        }

    if grado == 'C':
        # Pla 057: C LOMLOE → mòduls B (bc_lomloe.json). Buit per a C LOE.
        _idx_c = _get_itinerary_index()
        _b_by_code = _idx_c.get('b_by_code', {}) if _idx_c else {}
        parent_b_lomloe = [_serialize(_b_by_code[b]) for b in _get_bc_lomloe().get(codigo, [])
                           if b in _b_by_code]
        modulos_c = [{'num': m.get('num'), 'name': m.get('name'),
                      'b': _serialize(b) if b else None, 'nota': nota, 'font': m.get('font'),
                      'uc': _uc_sense_b(codigo, m.get('num')) if nota == 'uc_sense_b' else None}
                     for m, b, nota in _build_modulos_c(codigo, _b_by_code)]

        # Pla 058: C LOMLOE → cicles D via mòduls compartits (no passa per ciclos_fp.json).
        if re.match(r'^[A-Z]{3}_C_\d+_\w+$', codigo):
            cd = _get_c_lomloe_to_d()
            d_by_id = cd['d_by_id']
            ciclos_lomloe = []
            for e in cd['index'].get(codigo, []):
                d = d_by_id.get(str(e['id']))
                if not d:
                    continue
                ciclos_lomloe.append({
                    'id': int(e['id']),
                    'ref': d.get('ref'),
                    'denominacion': d.get('denominacion'),
                    'familia': d.get('familia'),
                    'ficha_url': d.get('ficha_url'),
                    'shared': e['shared'],
                    'total': e['total'],
                })
            return jsonify({'ciclos_d': ciclos_lomloe, 'parent_b_loe': [],
                            'parent_b_lomloe': parent_b_lomloe, 'modulos_c': modulos_c})

        if not os.path.exists(CICLOS_PATH):
            return jsonify({'ciclos_d': [], 'parent_b_loe': [],
                            'parent_b_lomloe': parent_b_lomloe,
                            'warning': 'ciclos_fp.json no disponible — cal fer un refresh'}), 200
        try:
            with open(CICLOS_PATH, 'r', encoding='utf-8') as f:
                ciclos_index = json.load(f)
        except (OSError, json.JSONDecodeError) as exc:
            logger.error("api_itinerari C: error llegint ciclos_fp.json: %s", exc)
            return jsonify({'error': 'Error llegint dades de cicles'}), 503
        ciclos = ciclos_index.get(codigo, [])

        # B→C LOE: mòduls B LOE acreditats per aquest certificat C
        parent_b_loe: list[dict] = []
        if os.path.exists(BC_LOE_PATH):
            try:
                with open(BC_LOE_PATH, 'r', encoding='utf-8') as f:
                    bc_loe_index = json.load(f)
                uc_codes = bc_loe_index.get(codigo, [])
                if uc_codes:
                    it_idx = _get_itinerary_index()
                    b_by_uc = it_idx.get('b_by_uc', {})
                    for uc in uc_codes:
                        b_rec = b_by_uc.get(uc)
                        if b_rec:
                            parent_b_loe.append(_serialize(b_rec))
            except (OSError, json.JSONDecodeError) as exc:
                logger.warning("api_itinerari C: error llegint bc_loe.json: %s", exc)

        return jsonify({'ciclos_d': ciclos, 'parent_b_loe': parent_b_loe,
                        'parent_b_lomloe': parent_b_lomloe})

    idx = _get_itinerary_index()
    if not idx:
        return jsonify({'error': 'Dades no disponibles'}), 503

    if grado == 'A':
        # Ampliació 068: un A LOE pot tenir diversos B pares; 'parent_b' (el
        # primer) es manté per compatibilitat.
        parents, contingut = _contingut_a(codigo, idx)
        return jsonify({'parent_b': _serialize(parents[0]) if parents else None,
                        'parents_b': [_serialize(p) for p in parents],
                        'contingut': contingut})

    # grado == 'B'
    mock_rec = {'grado': 'B', 'codigo': codigo}
    children = itinerary.get_children_a(mock_rec, idx)
    response: dict = {'children_a': [_serialize(c) for c in children]}

    # B→C: certificats C que contenen aquest mòdul B.
    #   LOE    (MF####_N):   via UC####_N → bc_loe.json
    #   LOMLOE (FAM_B_NNNN): via bc_lomloe.json (Pla 057)
    # 'children_c' és el camp canònic; 'children_c_loe' es manté com a àlies
    # per a frontends cachejats.
    children_c: list = []
    _m_b_loe = re.match(r'^MF(\d{4})_(\d+)$', codigo)
    if _m_b_loe:
        uc_key = f"UC{_m_b_loe.group(1)}_{_m_b_loe.group(2)}"
        c_loe_by_code = idx.get('c_loe_by_code', {})
        for cc in _get_bc_loe_inverse().get(uc_key, []):
            c_rec = c_loe_by_code.get(cc)
            if c_rec:
                children_c.append(_serialize(c_rec))
    elif re.match(r'^[A-Z]{3}_B_\d{4}$', codigo):
        c_lomloe_by_code = idx.get('c_lomloe_by_code', {})
        for cc in _get_bc_lomloe_inverse().get(codigo, []):
            c_rec = c_lomloe_by_code.get(cc)
            if c_rec:
                children_c.append(_serialize(c_rec))
    response['children_c'] = children_c
    response['children_c_loe'] = children_c

    return jsonify(response)


# ---------------------------------------------------------------------------
# Pla 071 — Itinerari complet A→B→C→D(→E) com a nodes + arestes
# ---------------------------------------------------------------------------

_itinerary_graph_cache: dict = {"key": None, "data": None}


def _load_json_dict(path: str):
    """Contingut d'un JSON objecte, o None si no existeix / és corrupte."""
    if not os.path.exists(path):
        return None
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("_load_json_dict: error llegint %s: %s", path, exc)
        return None
    return data if isinstance(data, dict) else None


def _get_c_loe_corr() -> dict:
    """Pla 092: {certificat LOE: [{ref, conv, total, derogada}]} amb les taules del BOE (pla 091)."""
    catalog = _get_catalog()
    if not catalog or not _get_d_uc_corr():
        return {}
    out = {}
    for code, ucs in _get_loe_ucs().items():
        cicles = _corr_cycles_for(ucs, catalog) if isinstance(ucs, list) else []
        # Una aresta per cicle: la del resultat que convalida més mòduls (a igualtat, la vigent).
        best: dict = {}
        for c in cicles:
            if c['ref'] not in best or len(c['moduls_convalidats']) > best[c['ref']]['conv']:
                best[c['ref']] = {'ref': c['ref'], 'conv': len(c['moduls_convalidats']),
                                  'total': c['moduls_cicle'], 'derogada': c['derogada']}
        if best:
            out[code] = list(best.values())
    return out


def _get_itinerary_graph():
    """
    Graf complet (itinerary_graph.build_graph) + avisos de fonts que falten.
    Cache invalidada per mtimes de tots els fitxers que hi intervenen.
    None si ofertes.json no es pot llegir.
    """
    def _mt(path):
        return os.path.getmtime(path) if os.path.exists(path) else None

    sources = {'a_loe_pares.json': A_LOE_PARES_PATH, 'bc_loe.json': BC_LOE_PATH,
               'bc_lomloe.json': BC_LOMLOE_PATH, 'd_modulos.json': D_MODULOS_PATH,
               'ciclos_fp.json': CICLOS_PATH}
    key = (_mt(DATA_PATH), _mt(CE_ACCES_PATH), _mt(D_UC_CORR_PATH), _mt(C_LOE_UCS_PATH),
           *(_mt(p) for p in sources.values()))
    if _itinerary_graph_cache["key"] == key and _itinerary_graph_cache["data"] is not None:
        return _itinerary_graph_cache["data"]
    try:
        with open(DATA_PATH, 'r', encoding='utf-8') as f:
            records = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        logger.error("_get_itinerary_graph: error llegint ofertes.json: %s", exc)
        return None

    graph = itinerary_graph.build_graph(
        records,
        a_loe_pares=_get_a_loe_pares(),
        bc_loe=_load_json_dict(BC_LOE_PATH),
        bc_lomloe=_get_bc_lomloe(),
        c_lomloe_to_d=_get_c_lomloe_to_d()['index'],
        ciclos_fp=_load_json_dict(CICLOS_PATH),
        ce_acces=_load_json_dict(CE_ACCES_PATH),  # opcional (Pla 074): sense avís si falta
        c_loe_corr=_get_c_loe_corr(),  # opcional (Pla 092): sense avís si falta
    )
    warnings = [f'{name} no disponible — cal fer un refresh'
                for name, path in sources.items() if not os.path.exists(path)]
    data = {'graph': graph, 'warnings': warnings}
    _itinerary_graph_cache.update(key=key, data=data)
    return data


@app.route('/api/itinerari/complet')
def api_itinerari_complet():
    """Pla 071: cadena completa d'un grau (ascendents + descendents).

    GET /api/itinerari/complet?grado=A|B|C|D|E&ref=…  [&depth=1]   (Pla 076)
      → {"focus": "C:ADG_C_001_3B", "nodes": [...], "edges": [...], "warnings": [...]}
    Paràmetres antics, millor esforç: ?grado=A|B|C&codigo=… i ?grado=D|E&id=… (id vigent).
    """
    grado = (request.args.get('grado') or '').upper()
    ref = request.args.get('ref')
    codigo = request.args.get('codigo')
    id_ = request.args.get('id')
    depth = request.args.get('depth')

    if grado not in ('A', 'B', 'C', 'D', 'E'):
        return jsonify({'error': 'grado ha de ser A, B, C, D o E'}), 400
    if sum(p is not None for p in (ref, codigo, id_)) != 1:
        return jsonify({'error': 'cal un sol paràmetre: ref'}), 400
    if ref is not None:
        if not oferta_ref.REF_RE.match(ref):
            return jsonify({'error': 'ref invàlid'}), 400
    elif codigo is not None:
        if grado not in ('A', 'B', 'C') or not _CODIGO_RE.match(codigo):
            return jsonify({'error': 'Codi invàlid'}), 400
        rec = next((r for r in ((_get_catalog() or {}).get('by_codigo', {}).get(codigo) or [])
                    if r.get('grado') == grado), None)
        ref = rec['ref'] if rec else codigo
    else:
        if grado not in ('D', 'E') or not (id_.isascii() and id_.isdigit()):
            return jsonify({'error': 'id invàlid'}), 400
        rec = _resolve_oferta(oferta_id=int(id_))
        if not rec:
            return jsonify({'error': 'Grau no trobat'}), 404
        ref = rec['ref']
    focus = f'{grado}:{ref}'
    if depth not in (None, '1'):
        return jsonify({'error': 'depth només admet 1'}), 400

    data = _get_itinerary_graph()
    if data is None:
        return jsonify({'error': 'Dades no disponibles'}), 503
    if focus not in data['graph']['records']:
        return jsonify({'error': 'Grau no trobat'}), 404

    body = itinerary_graph.subgraph(data['graph'], focus, depth=1 if depth else None)
    body['warnings'] = data['warnings'] + body['warnings']
    return jsonify(body)


# ---------------------------------------------------------------------------
# Pla 077 — Pàgines públiques per grau i família, sitemap i robots (SEO)
# nginx reescriu /grau/…, /familia/…, /families, /sitemap.xml i /robots.txt cap aquí.
# ---------------------------------------------------------------------------

_seo_cache: dict = {"key": None, "data": None}
_SEO_CACHE_CONTROL = 'public, max-age=3600'


def _get_seo_data() -> dict | None:
    """
    Índexs derivats per a les pàgines públiques: ocupacions per grau,
    ce_acces, famílies i sitemap. Es refan quan canvia el mtime d'ofertes.json
    (o d'un dels fitxers que hi intervenen). None si el catàleg no es pot llegir.
    """
    catalog = _get_catalog()
    if not catalog:
        return None

    def _mt(path):
        return os.path.getmtime(path) if os.path.exists(path) else None

    key = (_catalog_cache["key"], _mt(OCUPACIONES_PATH), _mt(BC_LOE_PATH), _mt(CE_ACCES_PATH),
           SITE_URL, _mt(_OFERTA_CENTRES_PATH), _mt(_CENTRES_PATH), _mt(history.HISTORY_PATH),
           _mt(SEPE_ESPECS_PATH), _mt(SEPE_PROGRAMES_PATH))
    if _seo_cache["key"] == key and _seo_cache["data"] is not None:
        return _seo_cache["data"]

    # Ocupacions: els C per codi; els D/E per ficha_url (estable) o, si no, per id vigent.
    ocupacions: dict = {}
    for e in _get_ocupaciones():
        if e.get('grado') == 'C':
            k = ('C', e.get('codigo'))
        else:
            k = ('url', e['ficha_url']) if e.get('ficha_url') else ('id', e.get('id'))
        noms = ocupacions.setdefault(k, [])
        if e.get('ocupacio') and e['ocupacio'] not in noms:
            noms.append(e['ocupacio'])

    families: dict = {}  # prefix → (família, [registres])
    for r in catalog["records"]:
        prefix = oferta_ref.family_prefix(r.get('familia'))
        if prefix:
            families.setdefault(prefix, (r['familia'], []))[1].append(r)
    families_list = sorted(((p, f, len(recs)) for p, (f, recs) in families.items()),
                           key=lambda t: t[1])

    # Pla 088: xifres de cada família (centres per comunitat, novetats, ocupacions).
    try:
        oferta_centres = _get_effective_oferta_centres()
    except (OSError, ValueError) as exc:
        logger.warning("_get_seo_data: centres no disponibles: %s", exc)
        oferta_centres = {}
    history_data = history._load_json(history.HISTORY_PATH) or []
    stats = {p: familia_stats.build_familia_stats(f, recs, ocupacions, oferta_centres,
                                                  _centres_index or {}, history_data)
             for p, (f, recs) in families.items()}

    lastmod = date.fromtimestamp(os.path.getmtime(DATA_PATH)).isoformat()
    entries = [(SITE_URL + path, lastmod) for path in grau_page.STATIC_PAGES]
    entries += [(f'{SITE_URL}/familia/{p}', lastmod) for p, _, _ in families_list]
    entries += [(SITE_URL + grau_page.grau_path(r['ref']), lastmod) for r in catalog["records"]]
    # Pla 101: només les especialitats SEPE amb el programa llegit (la resta porten noindex).
    for codi, sepe in sorted(_sepe_index().items()):
        entry = _sepe_programa_vigent(sepe)
        if entry and entry.get('programa'):
            entries.append((SITE_URL + especialitat_page.especialitat_path(codi),
                            (entry.get('baixat') or '')[:10] or lastmod))

    data = {
        'ocupacions': ocupacions,
        'ce_acces': _load_json_dict(CE_ACCES_PATH) or {},
        'families': families,
        'families_list': families_list,
        'familia_stats': stats,
        'lastmod': lastmod,
        'sitemap': grau_page.render_sitemap(entries),
    }
    _seo_cache.update(key=key, data=data)
    return data


def _grau_centres(ref: str) -> dict:
    """Recompte de centres (el mateix que /api/centres/count, heretats inclosos) i per comunitat."""
    try:
        ids = _get_effective_oferta_centres().get(ref, [])
    except (OSError, ValueError) as exc:
        logger.warning("_grau_centres: centres no disponibles: %s", exc)
        return {'total': 0, 'per_ccaa': []}
    per_ccaa: dict = {}
    for i in ids:
        ccaa = (_centres_index.get(i) or {}).get('ccaa')
        if ccaa:
            per_ccaa[ccaa] = per_ccaa.get(ccaa, 0) + 1
    return {'total': len(ids),
            'per_ccaa': sorted(per_ccaa.items(), key=lambda kv: (-kv[1], kv[0]))}


def _grau_context(rec: dict, seo: dict) -> dict:
    """Dades de la pàgina d'un grau (grau_page.render_grau) a partir dels índexs en memòria."""
    grado, codigo, ref = rec.get('grado'), rec.get('codigo'), rec['ref']

    previs: list = []
    seguents: list = []
    graph_data = _get_itinerary_graph()
    focus = f'{grado}:{ref}'
    if graph_data and focus in graph_data['graph']['records']:
        sub = itinerary_graph.subgraph(graph_data['graph'], focus, depth=1)
        nodes = {n['key']: n for n in sub['nodes']}
        for e in sub['edges']:
            if e['to'] == focus and nodes[e['from']] not in previs:
                previs.append(nodes[e['from']])
            elif e['from'] == focus and nodes[e['to']] not in seguents:
                seguents.append(nodes[e['to']])
    order = lambda n: (n.get('grado') or '', n.get('denominacion') or '')  # noqa: E731
    previs.sort(key=order)
    seguents.sort(key=order)

    contingut: dict = {}
    if grado == 'A' and codigo:
        _, c = _contingut_a(codigo, _get_itinerary_index())
        contingut = {'ra': [c['ra']] if c['ra'] else [], 'ecp': c['ecp']}
    elif grado == 'B' and codigo:
        c = _get_b_contingut().get(codigo) or {}
        contingut = {'ecp': c.get('ecp') or [], 'ra': c.get('ra') or []}
    elif grado == 'C' and rec.get('plan_antiguo') and codigo:
        # Pla 107: mòduls formatius de l'annex, amb la UC només si s'ha llegit.
        by_codigo = (_get_catalog() or {}).get('by_codigo', {})
        contingut = {'moduls_loe': [
            dict(m, nombre=next((r.get('denominacion') for r in by_codigo.get(m['mf'], []) if r.get('grado') == 'B'), None))
            for m in _get_loe_modules(codigo)]}
    elif grado == 'D':
        modulos = (_get_d_modulos().get(str(rec.get('id'))) or {}).get('modulos') or []
        contingut = {'modulos': [m['name'] for m in modulos if m.get('name')]}
        # Pla 092: taula oficial UC → mòduls convalidables, amb els certificats LOE que les porten totes.
        entry = _get_d_uc_corr().get(ref) or {}
        catalog = _get_catalog()
        if entry.get('convalida') and catalog:
            by_uc = _corr_certs_by_uc(entry, catalog)
            contingut['correspondencia'] = {'vigent': entry['vigent'], 'files': [
                {'moduls': row['moduls'], 'uc': row['uc'],
                 'certs': uc_corr.certs_with_all(row['uc'], by_uc)} for row in entry['convalida']]}
    elif grado == 'E':
        # Els D que hi donen accés ja són els veïns "previs" del graf (ce_acces.json):
        # es mostren com a requisits d'accés i no es repeteixen a l'itinerari.
        entry = seo['ce_acces'].get(str(rec.get('id'))) or {}
        contingut = {'acceso': previs, 'acceso_otros': entry.get('unmatched') or []}
        previs = []

    if grado == 'C':
        ocup_key = ('C', codigo)
    else:
        ocup_key = ('url', rec['ficha_url']) if rec.get('ficha_url') else ('id', rec.get('id'))

    return {
        'contingut': contingut,
        'ocupaciones': seo['ocupacions'].get(ocup_key, []),
        'centres': _grau_centres(ref),
        'previs': previs,
        'seguents': seguents,
        'familia_prefix': oferta_ref.family_prefix(rec.get('familia')),
        'lastmod': seo['lastmod'],
        # Pla 113: certificats derogats que una norma declara equivalents a aquest
        'equivalencies': [e for e in _get_equivalencies()
                          if isinstance(e, dict) and e.get('ref') in {ref, codigo}],
    }


def _seo_response(body: str, status: int = 200, mimetype: str = 'text/html'):
    cache = _SEO_CACHE_CONTROL if status == 200 else 'public, max-age=300'
    return body, status, {'Content-Type': f'{mimetype}; charset=utf-8', 'Cache-Control': cache}


def _seo_error(status: int):
    return _seo_response(grau_page.render_error(SITE_URL, not_found=status == 404), status)


_substituts_cache: dict = {"mtime": None, "data": {}}


def _get_graus_substituts() -> dict:
    """Pla 108: graus_substituts.json validat (cache per mtime); {} si no hi és o té errors."""
    path = GRAUS_SUBSTITUTS_PATH
    mtime = os.path.getmtime(path) if os.path.exists(path) else None
    if _substituts_cache["mtime"] != mtime:
        _substituts_cache.update(mtime=mtime, data=graus_retirats.load_substituts(path) if mtime else {})
    return _substituts_cache["data"]


def _retirat_info(ref: str) -> dict | None:
    """Pla 108: tot el que se sap d'un grau retirat del catàleg; None si no ho és."""
    catalog = _get_catalog() or {}
    return graus_retirats.info(ref, _cached_json_dict(GRAUS_RETIRATS_PATH), _get_graus_substituts(),
                               catalog.get("by_ref", {}))


@app.route('/api/grau/<path:ref>')
def grau_publica(ref):
    """Pàgina pública d'un grau (/grau/<ref>). 410 si el ministeri l'ha retirat (Pla 108),
    404 en HTML si el ref no ha existit mai."""
    seo = _get_seo_data()
    if seo is None:
        return _seo_error(503)
    rec = _resolve_oferta(ref=ref) if oferta_ref.REF_RE.match(ref) else None
    if not rec:
        info = _retirat_info(ref) if oferta_ref.REF_RE.match(ref) else None
        if info:
            prefix = oferta_ref.family_prefix(info.get('familia'))
            return _seo_response(grau_page.render_retirat(info, SITE_URL, prefix), 410)
        return _seo_error(404)
    return _seo_response(grau_page.render_grau(rec, _grau_context(rec, seo), SITE_URL))


def _especialitat_compacta(fila: dict) -> dict:
    """Pla 101: fila de sepe_especs.json → format de /api/sepe/especialitats (per a les retirades)."""
    return {'c': fila.get('codi'), 't': fila.get('titol_es'),
            'tm': fila.get('titol_mostra') or titols.display_title(fila.get('titol_es') or ''),
            'ca': fila.get('codiAntic'), 'sx': fila.get('sufix'), 'n': fila.get('nivell'),
            'm': fila.get('modalitat') or '', 'h': fila.get('hores'), 'ct': fila.get('competenciaTransversal'),
            'vi': fila.get('vigenciaInici'), 'vf': fila.get('vigenciaFi'), 'nc': 0,
            'av': fila.get('aulaVirtual')}


@app.route('/api/especialitat/<path:codi>')
def especialitat_publica(codi):
    """Pla 101: pàgina pública d'una especialitat SEPE (/especialitat/<codi>). El codi antic
    redirigeix (301) al net; una especialitat que ha sortit del catàleg es serveix amb 410 i
    noindex durant un any (sepe_retirades.json); la resta, 404."""
    sepe = _sepe_lookup(codi)
    if sepe and sepe['codi'] != codi:
        return redirect(especialitat_page.especialitat_path(sepe['codi']), code=301)
    if not sepe:
        ret = sepe_retirades.find(_cached_json_dict(SEPE_RETIRADES_PATH), codi)
        fila = (ret or {}).get('fila') or {}
        if not fila.get('codi'):
            return _seo_error(404)
        if fila['codi'] != codi:
            return redirect(especialitat_page.especialitat_path(fila['codi']), code=301)
        ctx = {'familia': {'es': titols.display_title(fila['familia_es']) if fila.get('familia_es') else None},
               'area': {'es': titols.display_title(fila['area_es']) if fila.get('area_es') else None},
               'retirada': ret, 'indexable': False}
        return _seo_response(especialitat_page.render_especialitat(
            _especialitat_compacta(fila), ctx, SITE_URL), 410)

    llista = _sepe_llista()
    esp = next((e for e in llista['especialitats'] if e['c'] == codi), None) or _especialitat_compacta(sepe)
    entry = _sepe_programa_vigent(sepe) or {}
    seo = _get_seo_data()
    fam_graus = (seo or {}).get('families', {}).get(esp.get('f') or sepe.get('familia_codi'))
    def _nom(desc):   # el SEPE dona les famílies i àrees en majúscules
        return titols.display_title(desc) if desc and desc == desc.upper() else desc

    familia_es = fam_graus[0] if fam_graus else _nom(sepe.get('familia_es')
                                                    or (llista['families'].get(esp.get('f')) or {}).get('es'))
    ctx = {
        'familia': {'es': familia_es},
        'area': {'es': _nom(sepe.get('area_es'))},   # la de la llista pot ser la del SOC, en català
        'programa': _sepe_programa_public(entry.get('programa')),
        'ocupacions': [{'codi': o.get('codi'), 'nom': titols.display_title(o.get('nom') or '')}
                       for o in (entry.get('ocupacions') or []) if isinstance(o, dict)],
        'baixat': entry.get('baixat'),
        'id_sepe': bool(sepe.get('idSepe')),
        'graus_familia': fam_graus[0] if fam_graus else None,
        'retirada': None,
        'indexable': bool(entry.get('programa')),
        'fundae': _fundae_especialitat(codi),
    }
    return _seo_response(especialitat_page.render_especialitat(esp, ctx, SITE_URL))


_equivalencies_cache: dict = {"mtime": None, "data": []}


def _get_equivalencies() -> list:
    """Pla 113: c_equivalencies.json (cache per mtime); [] si no hi és o és illegible."""
    path = C_EQUIVALENCIES_PATH
    mtime = os.path.getmtime(path) if os.path.exists(path) else None
    if _equivalencies_cache["mtime"] != mtime:
        data = []
        if mtime:
            try:
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
            except (OSError, json.JSONDecodeError) as exc:
                logger.warning("c_equivalencies.json illegible: %s", exc)
        _equivalencies_cache.update(mtime=mtime, data=data if isinstance(data, list) else [])
    return _equivalencies_cache["data"]


@app.route('/api/equivalencies')
def equivalencies_api():
    """
    Pla 113: equivalències oficials dels certificats derogats, per a la cerca per codi o nom antic:
    [{old_code, old_name, old_norma, ref, norma, boe_id, on}]. La cita literal només surt a /grau/<ref>.
    """
    keys = ('old_code', 'old_name', 'old_norma', 'ref', 'norma', 'boe_id', 'on')
    resp = jsonify([{k: e.get(k) for k in keys} for e in _get_equivalencies() if isinstance(e, dict)])
    resp.headers['Cache-Control'] = 'public, max-age=3600'
    return resp


@app.route('/api/graus-retirats')
def graus_retirats_api():
    """
    Pla 108: graus que el ministeri ha tret del catàleg, per al frontend (favorits, llistes,
    comparador, itinerari…): {ref: {denominacion, grado, absent_des_de, tipus, substituts,
    norma|motius, certificat, moduls}}. La cita literal només surt a /grau/<ref>.
    """
    result = {}
    for ref in _cached_json_dict(GRAUS_RETIRATS_PATH):
        info = _retirat_info(ref)
        if not info:
            continue
        item = {k: info.get(k) for k in ('denominacion', 'grado', 'codigo', 'familia', 'nivel', 'vist_per_ultim_cop',
                                         'absent_des_de', 'tipus', 'substituts', 'moduls')}
        if info['tipus'] == 'oficial':
            item.update(norma=info['norma'], on=info['on'], font=info['font'])
        elif info['tipus'] == 'deduit':
            item['motius'] = info['motius']
        cert = info.get('certificat')
        item['certificat'] = ({k: cert[k] for k in ('codigo', 'denominacion', 'equivalent', 'norma', 'on', 'font')}
                              if cert else None)
        result[ref] = item
    response = jsonify(result)
    response.headers['Cache-Control'] = 'public, max-age=3600'
    return response


_COMPARE_MAX = 3


@app.route('/api/compara')
def compara():
    """Comparador (Pla 085): GET /api/compara?refs=a,b,c amb 2 o 3 ref del catàleg."""
    seo = _get_seo_data()
    if seo is None:
        return jsonify({"error": "Data not available. Run /api/admin/refresh first."}), 503
    refs = list(dict.fromkeys(r.strip() for r in (request.args.get('refs') or '').split(',') if r.strip()))
    recs = {ref: _resolve_oferta(ref=ref) if oferta_ref.REF_RE.match(ref) else None
            for ref in refs[:_COMPARE_MAX + 1]}
    invalids = [ref for ref, rec in recs.items() if not rec]
    if invalids or not 2 <= len(refs) <= _COMPARE_MAX:
        return jsonify({"error": f"calen entre 2 i {_COMPARE_MAX} ref del catàleg", "invalids": invalids}), 400
    contexts = []
    for rec in recs.values():
        ctx = _grau_context(rec, seo)
        if rec.get('grado') == 'C' and not rec.get('plan_antiguo'):
            # Els C del pla nou no porten contingut a _grau_context: els mòduls són a c_modulos.json.
            ctx['contingut'] = {'modulos': [m['name'] for m in _get_c_modulos().get(rec.get('codigo'), [])
                                            if m.get('name')]}
        contexts.append({**ctx, 'rec': rec})
    response = jsonify(compare.build_comparison(contexts))
    response.headers['Cache-Control'] = 'public, max-age=3600'
    return response


@app.route('/api/familia/<path:prefix>')
def familia_publica(prefix):
    """Graus d'una família professional (/familia/<prefix>), agrupats per grau."""
    seo = _get_seo_data()
    if seo is None:
        return _seo_error(503)
    if prefix not in seo['families']:
        return _seo_error(404)
    familia, records = seo['families'][prefix]
    # El bloc de l'FPO depèn del dia: es calcula a part, sobre l'agenda (amb memòria cau per dia).
    stats = dict(seo['familia_stats'][prefix], lastmod=seo['lastmod'],
                 fpo=familia_stats.fpo_soon(prefix, _fpo_agenda(familia_stats.FPO_DIES)['cursos'],
                                            date.fromisoformat(_fpo_today())))
    return _seo_response(grau_page.render_familia(familia, prefix, records, SITE_URL, stats=stats))


@app.route('/api/families')
def families_publica():
    """Llista de famílies professionals (/families)."""
    seo = _get_seo_data()
    if seo is None:
        return _seo_error(503)
    per_grado = {p: s['per_grado'] for p, s in seo['familia_stats'].items()}
    return _seo_response(grau_page.render_families(seo['families_list'], SITE_URL, per_grado=per_grado))


@app.route('/api/sitemap.xml')
def sitemap_xml():
    """Sitemap dinàmic: pàgines estàtiques, famílies i un URL per grau (/sitemap.xml)."""
    seo = _get_seo_data()
    if seo is None:
        return _seo_error(503)
    return _seo_response(seo['sitemap'], mimetype='application/xml')


@app.route('/api/robots.txt')
def robots_txt():
    """robots.txt amb la línia Sitemap: segons SITE_URL (/robots.txt)."""
    return _seo_response(grau_page.render_robots(SITE_URL), mimetype='text/plain')


# ---------------------------------------------------------------------------
# Auth — /api/auth/*
# ---------------------------------------------------------------------------


def _get_session_user(req):
    """Retorna el user_id de la sessió activa, o None si no hi ha sessió vàlida."""
    import db as _db
    token = req.cookies.get("session")
    if not token:
        return None
    conn = _db.get_db()
    try:
        row = _db.query_one(
            conn,
            """SELECT s.user_id FROM sessions s
               JOIN users u ON u.id = s.user_id
               WHERE s.token = ? AND s.expires_at > datetime('now')
               AND u.is_active = 1 AND u.deleted_at IS NULL""",
            (token,),
        )
        return row["user_id"] if row else None
    finally:
        conn.close()


# Límit per IP dels endpoints anònims que envien email (register, forgot-password).
# Generós perquè una classe sencera pot registrar-se des de la IP d'una escola.
_AUTH_EMAIL_IP_LIMIT = 20
_AUTH_EMAIL_IP_WINDOW = 3600
_AUTH_RESET_COOLDOWN_MINUTES = 15   # un sol email de reset per compte i finestra
_AUTH_VERIFY_RESEND_COOLDOWN_MINUTES = 2  # curt: qui el demana sol acabar-se de registrar

# En memòria, com _feedback_hits: gunicorn corre amb 1 worker.
_auth_rate_hits: dict = {}
_auth_rate_lock = threading.Lock()


def _auth_rate_ok(bucket: str, ip: str, *, limit: int = _AUTH_EMAIL_IP_LIMIT,
                  window: int = _AUTH_EMAIL_IP_WINDOW) -> bool:
    """Registra una petició de `bucket` per a `ip` i diu si és dins del límit."""
    key = (bucket, ip)
    now = time.time()
    with _auth_rate_lock:
        recent = [t for t in _auth_rate_hits.get(key, []) if now - t < window]
        if len(recent) >= limit:
            _auth_rate_hits[key] = recent
            return False
        recent.append(now)
        _auth_rate_hits[key] = recent
        return True


def _auth_rate_blocked(bucket: str, ip: str) -> bool:
    """Diu si `ip` ja ha gastat el límit de `bucket`, sense registrar cap petició."""
    now = time.time()
    with _auth_rate_lock:
        recent = [t for t in _auth_rate_hits.get((bucket, ip), []) if now - t < _AUTH_EMAIL_IP_WINDOW]
    return len(recent) >= _AUTH_EMAIL_IP_LIMIT


_REGISTER_OK_MESSAGE = "Revisa el teu correu: t'hem enviat un missatge per continuar."
_REGISTER_EXISTING_WINDOW = 3600   # un correu «ja tens compte» per email i hora (Pla 070)


_AUTH_VERIFY_DAILY_LIMIT = 3  # Pla 117: verification emails per account in 24 h (register + resend)

# Pla 117: a failed login always checks one password hash, so the response time does not reveal
# whether the email has an account (or a Google-only one, whose password_hash is 'google').
_DUMMY_PW_HASH = _werkzeug_security.generate_password_hash(os.urandom(16).hex())


def _issue_verification_token(conn, user_id: int):
    """Nou token de verificació, o None si el límit d'enviaments no ho permet.

    Pla 117: the limit counts emails sent (verify_sends), not stored tokens, so deleting old
    tokens (a re-register) does not reset it. One every 2 minutes, at most 3 in 24 hours.
    """
    import secrets as _secrets
    import db as _db
    from datetime import datetime, timezone, timedelta
    recent, today = _db.query_one(
        conn,
        "SELECT COALESCE(SUM(sent_at > datetime('now', ?)), 0), COUNT(*) FROM verify_sends "
        "WHERE user_id = ? AND sent_at > datetime('now', '-24 hours')",
        (f"-{_AUTH_VERIFY_RESEND_COOLDOWN_MINUTES} minutes", user_id),
    )
    if recent or today >= _AUTH_VERIFY_DAILY_LIMIT:
        return None
    token = _secrets.token_hex(32)
    expires = (datetime.now(timezone.utc) + timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S")
    conn.execute("DELETE FROM tokens WHERE user_id = ? AND type = 'email_verify'", (user_id,))
    conn.execute(
        "INSERT INTO tokens (user_id, token, type, expires_at) VALUES (?, ?, 'email_verify', ?)",
        (user_id, token, expires),
    )
    conn.execute("INSERT INTO verify_sends (user_id) VALUES (?)", (user_id,))
    conn.commit()
    return token


@app.route("/api/auth/register", methods=["POST"])
def auth_register():
    import db as _db
    from werkzeug.security import generate_password_hash
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    if not email or "@" not in email or len(password) < 8:
        return jsonify({"error": "Email o contrasenya invàlids"}), 400
    if not _auth_rate_ok("register", _client_ip(request)):
        return jsonify({"error": "Massa intents. Torna-ho a provar més tard."}), 429
    # Pla 070: la resposta és la mateixa tant si l'email ja té compte com si no (no revela quins
    # emails són usuaris). El hash es calcula sempre perquè el temps de resposta tampoc ho delati.
    pw_hash = generate_password_hash(password)
    conn = _db.get_db()
    try:
        existing = _db.query_one(
            conn, "SELECT id, verified, is_active, deleted_at FROM users WHERE email = ?", (email,))
        if existing:
            verify_token = None
            if existing["deleted_at"] is None and existing["is_active"] and not existing["verified"]:
                # Pla 117: the last registration sets the password and earlier links stop working,
                # so an unverified sign-up by someone else cannot be activated with their password.
                conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (pw_hash, existing["id"]))
                conn.execute("DELETE FROM tokens WHERE user_id = ? AND type = 'email_verify'",
                             (existing["id"],))
                conn.commit()
                verify_token = _issue_verification_token(conn, existing["id"])
        else:
            conn.execute(
                "INSERT INTO users (email, password_hash) VALUES (?, ?)", (email, pw_hash)
            )
            conn.commit()
            user_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
            token = _issue_verification_token(conn, user_id)
    finally:
        conn.close()
    try:
        import email_service
        if not existing:
            email_service.send_verification_email(email, token, BASE_URL)
        elif verify_token:
            # Compte sense verificar: el correu útil és el de verificació (amb el mateix cooldown que reenviar)
            email_service.send_verification_email(email, verify_token, BASE_URL)
        elif (existing["deleted_at"] is None and existing["is_active"] and existing["verified"]
              and _auth_rate_ok("register_existing", email, limit=1, window=_REGISTER_EXISTING_WINDOW)):
            email_service.send_existing_account_email(email, BASE_URL)
    except Exception as exc:
        logger.error("Error enviant email de registre: %s", exc)
    return jsonify({"message": _REGISTER_OK_MESSAGE}), 201


@app.route("/api/auth/resend-verification", methods=["POST"])
def auth_resend_verification():
    """Torna a enviar el correu de verificació d'un compte encara no verificat.

    Sense això, un compte amb l'enllaç caducat (24 h) o el correu perdut quedava
    bloquejat al login (403). La resposta no revela si el compte existeix.
    """
    import db as _db
    response = jsonify({"message": "Si el compte està pendent de verificar, rebràs un correu."})
    data = request.get_json(silent=True)
    email = data.get("email") if isinstance(data, dict) else None
    if not isinstance(email, str) or not email.strip():
        return response, 200
    email = email.strip().lower()
    if not _auth_rate_ok("resend_verification", _client_ip(request)):
        return jsonify({"error": "Massa intents. Torna-ho a provar més tard."}), 429
    token = None
    conn = _db.get_db()
    try:
        user = _db.query_one(
            conn,
            "SELECT id FROM users WHERE email = ? AND verified = 0 "
            "AND deleted_at IS NULL AND is_active = 1",
            (email,),
        )
        if user:
            token = _issue_verification_token(conn, user["id"])
    finally:
        conn.close()
    if token:
        try:
            import email_service
            email_service.send_verification_email(email, token, BASE_URL)
        except Exception as exc:
            logger.error("Error reenviant email de verificació: %s", exc)
    return response, 200


@app.route("/api/auth/verify", methods=["GET"])
def auth_verify():
    import db as _db
    from flask import redirect
    token = request.args.get("token", "")
    if not token:
        return jsonify({"error": "Token invàlid"}), 400
    conn = _db.get_db()
    try:
        row = _db.query_one(
            conn,
            "SELECT user_id FROM tokens WHERE token = ? AND type = 'email_verify' AND expires_at > datetime('now')",
            (token,),
        )
        if not row:
            return jsonify({"error": "Token invàlid o caducat"}), 400
        updated = conn.execute("UPDATE users SET verified = 1 WHERE id = ? AND verified = 0",
                               (row["user_id"],)).rowcount
        if updated:
            # Pla 117: as in google_callback, nothing from before verification survives it.
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (row["user_id"],))
            conn.execute("DELETE FROM tokens WHERE user_id = ?", (row["user_id"],))
        else:
            conn.execute("DELETE FROM tokens WHERE token = ?", (token,))
        conn.commit()
    finally:
        conn.close()
    return redirect("/?verified=1")


@app.route("/api/auth/login", methods=["POST"])
def auth_login():
    import secrets as _secrets
    import db as _db
    from werkzeug.security import check_password_hash
    from datetime import datetime, timezone, timedelta
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    # Darrere nginx remote_addr és sempre 127.0.0.1: sense això el límit és global.
    ip = _client_ip(request)
    conn = _db.get_db()
    try:
        attempts = _db.query_one(
            conn,
            "SELECT COUNT(*) FROM login_attempts WHERE ip = ? AND success = 0 AND attempted_at > datetime('now', '-15 minutes')",
            (ip,),
        )[0]
        if attempts >= 5:
            return jsonify({"error": "Massa intents. Espera 15 minuts."}), 429
        user = _db.query_one(
            conn,
            "SELECT id, password_hash, verified, is_admin FROM users WHERE email = ? AND deleted_at IS NULL AND is_active = 1",
            (email,),
        )
        stored = (user["password_hash"] or "") if user else ""
        is_pw_hash = stored.startswith(("scrypt:", "pbkdf2:"))
        pw_ok = check_password_hash(stored if is_pw_hash else _DUMMY_PW_HASH, password)
        ok = bool(user) and is_pw_hash and pw_ok
        conn.execute(
            "INSERT INTO login_attempts (ip, email, success) VALUES (?, ?, ?)",
            (ip, email, 1 if ok else 0),
        )
        conn.commit()
        if not ok:
            return jsonify({"error": "Email o contrasenya incorrectes"}), 401
        if not user["verified"]:
            # "code" permet al login oferir el reenviament del correu de verificació.
            return jsonify({"error": "Compte no verificat. Revisa el teu email.", "code": "unverified"}), 403
        session_token = _secrets.token_hex(32)
        expires = (datetime.now(timezone.utc) + timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S")
        conn.execute(
            "INSERT INTO sessions (user_id, token, expires_at, ip, user_agent) VALUES (?, ?, ?, ?, ?)",
            (user["id"], session_token, expires, ip, request.headers.get("User-Agent", "")),
        )
        conn.commit()
        uid = user["id"]
        is_admin = bool(user["is_admin"])
    finally:
        conn.close()
    resp = jsonify({"user": {"id": uid, "email": email, "is_admin": is_admin}})
    secure = not app.debug
    resp.set_cookie(
        "session", session_token,
        httponly=True, secure=secure, samesite="Lax",
        max_age=30 * 24 * 3600,
    )
    return resp


@app.route("/api/auth/logout", methods=["POST"])
def auth_logout():
    import db as _db
    token = request.cookies.get("session")
    if token:
        conn = _db.get_db()
        try:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            conn.commit()
        finally:
            conn.close()
    resp = jsonify({"message": "Sessió tancada"})
    resp.set_cookie("session", "", max_age=0)
    return resp


@app.route("/api/auth/google", methods=["GET"])
def auth_google_start():
    """Pas 1 OAuth: redirigeix a Google amb state anti-CSRF."""
    import secrets as _secrets
    import urllib.parse
    client_id = os.environ.get("GOOGLE_CLIENT_ID", "")
    if not client_id:
        return jsonify({"error": "Google OAuth no configurat"}), 503
    state = _secrets.token_hex(16)
    redirect_uri = BASE_URL + "/api/auth/google/callback"
    params = urllib.parse.urlencode({
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email",
        "state": state,
        "prompt": "select_account",
    })
    resp = redirect("https://accounts.google.com/o/oauth2/v2/auth?" + params, code=302)
    secure = not app.debug
    resp.set_cookie("oauth_state", state, httponly=True, secure=secure,
                    samesite="Lax", max_age=300)
    return resp


@app.route("/api/auth/google/callback", methods=["GET"])
def auth_google_callback():
    """Pas 2 OAuth: intercanvia el codi, crea/troba l'usuari i inicia sessió."""
    import secrets as _secrets
    import db as _db
    from datetime import datetime, timezone, timedelta
    from flask import redirect as _redirect

    # Verificació anti-CSRF
    state_cookie = request.cookies.get("oauth_state", "")
    state_param  = request.args.get("state", "")
    if not state_cookie or state_cookie != state_param:
        return _redirect("/?google_error=state")

    code = request.args.get("code", "")
    if not code:
        return _redirect("/?google_error=no_code")

    client_id     = os.environ.get("GOOGLE_CLIENT_ID", "")
    client_secret = os.environ.get("GOOGLE_CLIENT_SECRET", "")
    redirect_uri  = BASE_URL + "/api/auth/google/callback"

    # Intercanvi codi → tokens
    token_resp = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "code": code,
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        },
        timeout=10,
    )
    if not token_resp.ok:
        logger.error("Google token error: %s", token_resp.text)
        return _redirect("/?google_error=token")

    access_token = token_resp.json().get("access_token", "")
    if not access_token:
        return _redirect("/?google_error=no_token")

    # Obtenir info de l'usuari
    userinfo_resp = requests.get(
        "https://www.googleapis.com/oauth2/v3/userinfo",
        headers={"Authorization": "Bearer " + access_token},
        timeout=10,
    )
    if not userinfo_resp.ok:
        return _redirect("/?google_error=userinfo")

    info       = userinfo_resp.json()
    google_sub = info.get("sub", "")
    email      = (info.get("email") or "").strip().lower()
    if not email or not google_sub:
        return _redirect("/?google_error=no_email")
    # L'email és la clau de vinculació amb comptes existents: només si Google l'ha verificat.
    if info.get("email_verified") is not True:
        return _redirect("/?google_error=unverified_email")

    conn = _db.get_db()
    try:
        # Cerca per google_id primer, després per email (merge de compte existent)
        user = _db.query_one(conn, "SELECT id, is_admin FROM users WHERE google_id = ?", (google_sub,))
        if not user:
            user = _db.query_one(
                conn,
                "SELECT id, is_admin, verified FROM users WHERE email = ? AND deleted_at IS NULL AND is_active = 1",
                (email,),
            )
            if user:
                if not user["verified"]:
                    # Ningú no havia demostrat ser el titular de l'email: la contrasenya,
                    # sessions i tokens previs poden ser d'un tercer (pre-hijack).
                    conn.execute("UPDATE users SET password_hash = 'google' WHERE id = ?", (user["id"],))
                    conn.execute("DELETE FROM sessions WHERE user_id = ?", (user["id"],))
                    conn.execute("DELETE FROM tokens WHERE user_id = ?", (user["id"],))
                # Vincula google_id a compte existent
                conn.execute("UPDATE users SET google_id = ?, verified = 1 WHERE id = ?",
                             (google_sub, user["id"]))
            else:
                # Nou usuari
                conn.execute(
                    "INSERT INTO users (email, password_hash, verified, google_id) VALUES (?, 'google', 1, ?)",
                    (email, google_sub),
                )
                conn.commit()
                user = _db.query_one(conn, "SELECT id, is_admin FROM users WHERE google_id = ?", (google_sub,))

        conn.commit()
        uid      = user["id"]

        # Crea sessió (idèntic al login normal)
        session_token = _secrets.token_hex(32)
        expires = (datetime.now(timezone.utc) + timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S")
        ip = _client_ip(request)
        conn.execute(
            "INSERT INTO sessions (user_id, token, expires_at, ip, user_agent) VALUES (?, ?, ?, ?, ?)",
            (uid, session_token, expires, ip, request.headers.get("User-Agent", "")),
        )
        conn.commit()
    finally:
        conn.close()

    secure = not app.debug
    resp = _redirect("/?google=1")
    resp.set_cookie("session", session_token,
                    httponly=True, secure=secure, samesite="Lax",
                    max_age=30 * 24 * 3600)
    resp.set_cookie("oauth_state", "", max_age=0)
    return resp


@app.route("/api/auth/me", methods=["GET"])
def auth_me():
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    conn = _db.get_db()
    try:
        user = _db.query_one(
            conn,
            "SELECT id, email, is_admin, email_notifications FROM users "
            "WHERE id = ? AND deleted_at IS NULL AND is_active = 1",
            (user_id,),
        )
    finally:
        conn.close()
    if not user:
        return jsonify({"error": "Usuari no trobat"}), 404
    return jsonify({"id": user["id"], "email": user["email"], "is_admin": bool(user["is_admin"]),
                    "email_notifications": bool(user["email_notifications"])})


@app.route("/api/auth/email-prefs", methods=["PATCH"])
def auth_email_prefs():
    """Pla 053: activa o atura tots els emails automàtics de l'usuari (alertes de graus, seguiment de
    centres, alertes de cursos FPO i d'entitats SEPE). Els de verificació i contrasenya s'envien sempre."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("email_notifications"), bool):
        return jsonify({"error": "Cal email_notifications (true o false)"}), 400
    value = 1 if data["email_notifications"] else 0
    conn = _db.get_db()
    try:
        conn.execute("UPDATE users SET email_notifications = ? WHERE id = ?", (value, user_id))
        conn.commit()
    finally:
        conn.close()
    return jsonify({"email_notifications": bool(value)})


@app.route("/api/auth/forgot-password", methods=["POST"])
def auth_forgot_password():
    import secrets as _secrets
    import db as _db
    from datetime import datetime, timezone, timedelta
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    if not email:
        return jsonify({"message": "Si l'email existeix, rebràs un missatge."}), 200
    if not _auth_rate_ok("forgot", _client_ip(request)):
        return jsonify({"error": "Massa intents. Torna-ho a provar més tard."}), 429
    conn = _db.get_db()
    try:
        user = _db.query_one(
            conn, "SELECT id FROM users WHERE email = ? AND deleted_at IS NULL AND is_active = 1", (email,)
        )
        recent_reset = user and _db.query_one(
            conn,
            "SELECT 1 FROM tokens WHERE user_id = ? AND type = 'password_reset' "
            "AND created_at > datetime('now', ?)",
            (user["id"], f"-{_AUTH_RESET_COOLDOWN_MINUTES} minutes"),
        )
        # Resposta idèntica encara que no s'enviï res: no revela si el compte existeix.
        if user and not recent_reset:
            token = _secrets.token_hex(32)
            expires = (datetime.now(timezone.utc) + timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")
            conn.execute(
                "INSERT INTO tokens (user_id, token, type, expires_at) VALUES (?, ?, 'password_reset', ?)",
                (user["id"], token, expires),
            )
            conn.commit()

            def send(email=email, token=token):
                try:
                    import email_service
                    email_service.send_password_reset_email(email, token, BASE_URL)
                except Exception as exc:
                    logger.error("Error enviant email de reset: %s", exc)
            # Pla 117: sent after the response, so its time does not reveal that the account exists.
            _run_in_background(send)
    finally:
        conn.close()
    return jsonify({"message": "Si l'email existeix, rebràs un missatge."}), 200


@app.route("/api/auth/reset-password", methods=["POST"])
def auth_reset_password():
    import db as _db
    from werkzeug.security import generate_password_hash
    data = request.get_json(silent=True) or {}
    token = data.get("token") or ""
    new_password = data.get("password") or ""
    if not token or len(new_password) < 8:
        return jsonify({"error": "Token o contrasenya invàlids"}), 400
    conn = _db.get_db()
    try:
        row = _db.query_one(
            conn,
            "SELECT user_id FROM tokens WHERE token = ? AND type = 'password_reset' AND expires_at > datetime('now')",
            (token,),
        )
        if not row:
            return jsonify({"error": "Token invàlid o caducat"}), 400
        pw_hash = generate_password_hash(new_password)
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?", (pw_hash, row["user_id"])
        )
        # Recuperar el compte ha d'expulsar qualsevol sessió o reset previ.
        conn.execute(
            "DELETE FROM tokens WHERE user_id = ? AND type = 'password_reset'", (row["user_id"],)
        )
        conn.execute("DELETE FROM sessions WHERE user_id = ?", (row["user_id"],))
        conn.commit()
    finally:
        conn.close()
    return jsonify({"message": "Contrasenya actualitzada correctament."})


# ---------------------------------------------------------------------------
# Favorits — /api/favorites
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Pla 083 — «Què em falta?»: graus que ja té l'usuari i objectius a prop
# ---------------------------------------------------------------------------

_GAP_MAX_REFS = 50
_GAP_MAX_REF_LEN = 200
_ciclos_fp_cache: dict = {"mtime": None, "index": None}


def _get_ciclos_fp() -> dict:
    """{codi_C_LOE: [{denominacion, familia, ficha_url}]} de ciclos_fp.json; {} si no hi és."""
    try:
        mtime = os.path.getmtime(CICLOS_PATH)
    except OSError:
        return {}
    if _ciclos_fp_cache["mtime"] != mtime or _ciclos_fp_cache["index"] is None:
        _ciclos_fp_cache.update(mtime=mtime, index=_load_json_dict(CICLOS_PATH) or {})
    return _ciclos_fp_cache["index"]


def _parse_held_refs(req) -> list | None:
    """La llista `refs` del cos, sense repetits; None si no compleix els límits."""
    data = req.get_json(silent=True)
    refs = data.get("refs") if isinstance(data, dict) else None
    if not isinstance(refs, list) or len(refs) > _GAP_MAX_REFS:
        return None
    if any(not isinstance(r, str) or not 0 < len(r) <= _GAP_MAX_REF_LEN for r in refs):
        return None
    return list(dict.fromkeys(refs))


@app.route("/api/que-em-falta", methods=["POST"])
def que_em_falta():
    """Body: {refs: [...]} amb els graus B, C i D que la persona ja té. Pública."""
    refs = _parse_held_refs(request)
    if refs is None:
        return jsonify({"error": f"refs ha de ser una llista de fins a {_GAP_MAX_REFS} referències"}), 400
    catalog = _get_catalog()
    if not catalog:
        return jsonify({"error": "Data not available. Run /api/admin/refresh first."}), 503
    body = gap.compute_gap(refs, catalog["records"], _get_bc_lomloe(), _get_c_modulos(),
                           _get_d_modulos(), _get_ciclos_fp())
    # Pla 092: convalidacions oficials (taules del BOE) per les UC dels certificats i mòduls del
    # pla antic. Van a part dels objectius; els «relacionats» queden per als cicles sense taula.
    held = [catalog["by_ref"][h["ref"]] for h in body["held"]]
    ucs = uc_corr.held_ucs(held, _get_loe_ucs(), _get_mf_ucs())
    held_refs = {h["ref"] for h in body["held"]}
    body["convalidacions"] = [c for c in _corr_cycles_for(ucs, catalog) if c["ref"] not in held_refs] if ucs else []
    amb_taula = {catalog["by_ref"][c["ref"]].get("ficha_url") for c in body["convalidacions"]}
    body["relacionats"] = [r for r in body["relacionats"] if r.get("ficha_url") not in amb_taula]
    return jsonify(body), 200


@app.route("/api/held", methods=["GET"])
def held_get():
    """Graus que l'usuari autenticat ha marcat com a «ja el tinc»."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    conn = _db.get_db()
    try:
        rows = _db.query_all(
            conn, "SELECT oferta_ref FROM user_held WHERE user_id = ? ORDER BY rowid", (user_id,))
        return jsonify({"refs": [row["oferta_ref"] for row in rows]}), 200
    finally:
        conn.close()


@app.route("/api/held", methods=["PUT"])
def held_put():
    """Substitueix la llista sencera. Només es desen graus B, C i D del catàleg vigent."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    refs = _parse_held_refs(request)
    if refs is None:
        return jsonify({"error": f"refs ha de ser una llista de fins a {_GAP_MAX_REFS} referències"}), 400
    catalog = _get_catalog()
    if not catalog:
        return jsonify({"error": "Data not available. Run /api/admin/refresh first."}), 503
    by_ref = catalog["by_ref"]
    refs = [r for r in refs if by_ref.get(r, {}).get("grado") in ("B", "C", "D")]
    conn = _db.get_db()
    try:
        conn.execute("DELETE FROM user_held WHERE user_id = ?", (user_id,))
        conn.executemany("INSERT INTO user_held (user_id, oferta_ref) VALUES (?, ?)",
                         [(user_id, r) for r in refs])
        conn.commit()
        return jsonify({"refs": refs}), 200
    finally:
        conn.close()


def _get_or_create_favorites_list(conn, user_id):
    """Retorna l'id de la llista 'Favorits' de l'usuari, creant-la si cal."""
    import db as _db
    row = _db.query_one(conn, "SELECT id FROM lists WHERE user_id = ? AND kind = 'favorites' LIMIT 1", (user_id,))
    if row:
        return row["id"]
    conn.execute("INSERT INTO lists (user_id, name) VALUES (?, 'Favorits')", (user_id,))
    conn.commit()
    return conn.execute("SELECT last_insert_rowid()").fetchone()[0]


@app.route("/api/favorites", methods=["GET"])
def favorites_get():
    """Retorna els favorits de l'usuari autenticat. `ref` és la clau estable (Pla 076);
    `oferta_id` és l'id vigent del grau (canvia a cada refresc del catàleg)."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    conn = _db.get_db()
    try:
        list_id_row = _db.query_one(conn, "SELECT id FROM lists WHERE user_id = ? AND kind = 'favorites' LIMIT 1", (user_id,))
        if not list_id_row:
            return jsonify([]), 200
        items = _db.query_all(
            conn,
            "SELECT id, oferta_id, oferta_codigo, oferta_ref, added_at FROM list_items "
            "WHERE list_id = ? ORDER BY added_at DESC",
            (list_id_row["id"],),
        )
        result = []
        for item in items:
            centres = _db.query_all(
                conn,
                "SELECT centre_id FROM list_item_centres WHERE list_item_id = ? ORDER BY added_at",
                (item["id"],),
            )
            rec = _resolve_oferta(ref=item["oferta_ref"]) if item["oferta_ref"] else None
            result.append({
                "ref": item["oferta_ref"],
                "oferta_id": rec["id"] if rec else item["oferta_id"],
                "oferta_codigo": item["oferta_codigo"],
                "added_at": item["added_at"],
                "centres": [c["centre_id"] for c in centres],
            })
        return jsonify(result), 200
    finally:
        conn.close()


@app.route("/api/favorites", methods=["POST"])
def favorites_add():
    """
    Afegeix una oferta als favorits. Body: {ref} (Pla 076), validat contra el catàleg.
    Període de transició: també {oferta_id, oferta_codigo}, traduït al ref vigent.
    """
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    data = request.get_json(silent=True) or {}
    if "ref" in data:
        rec = _resolve_oferta(ref=data.get("ref"))
    elif isinstance(data.get("oferta_id"), int):
        rec = _resolve_oferta(oferta_id=data["oferta_id"], codigo=data.get("oferta_codigo") or None)
    else:
        return jsonify({"error": "ref és obligatori"}), 400
    if not rec:
        return jsonify({"error": "Grau desconegut"}), 400
    conn = _db.get_db()
    try:
        list_id = _get_or_create_favorites_list(conn, user_id)
        existing = _db.query_one(
            conn, "SELECT id FROM list_items WHERE list_id = ? AND oferta_ref = ?", (list_id, rec["ref"])
        )
        if existing:
            return jsonify({"status": "already_exists"}), 200
        conn.execute(
            "INSERT INTO list_items (list_id, oferta_id, oferta_codigo, oferta_ref) VALUES (?, ?, ?, ?)",
            (list_id, rec["id"], rec.get("codigo"), rec["ref"]),
        )
        conn.commit()
        return jsonify({"status": "added", "ref": rec["ref"]}), 201
    finally:
        conn.close()


@app.route("/api/favorites/<key>", methods=["DELETE"])
def favorites_remove(key):
    """Elimina una oferta dels favorits. <key> = ref (o id antic, millor esforç)."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    ref = _ref_from_url_key(key)
    conn = _db.get_db()
    try:
        list_id_row = _db.query_one(conn, "SELECT id FROM lists WHERE user_id = ? AND kind = 'favorites' LIMIT 1", (user_id,))
        if not list_id_row or not ref:
            return jsonify({"status": "not_found"}), 404
        conn.execute(
            "DELETE FROM list_items WHERE list_id = ? AND oferta_ref = ?",
            (list_id_row["id"], ref),
        )
        conn.commit()
        return "", 204
    finally:
        conn.close()



def _get_favorite_list_item(conn, user_id, key):
    """Retorna la fila de list_items del favorit indicat (ref o id antic), o None."""
    import db as _db
    ref = _ref_from_url_key(key)
    if not ref:
        return None
    return _db.query_one(
        conn,
        "SELECT list_items.id FROM list_items "
        "JOIN lists ON lists.id = list_items.list_id "
        "WHERE lists.user_id = ? AND lists.kind = 'favorites' AND list_items.oferta_ref = ?",
        (user_id, ref),
    )


# Pla 117: ids stored for favourites. SOC course ids carry slashes (26/FOAP/781/0194991/021) and
# external ones a long slug (FOMENT:<slug>:<edition>, ~130 characters).
_FAV_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9:./_-]{0,199}")
_FPO_FAVORITES_MAX = 30        # saved FPO specialities per user
_FPO_FAV_COURSES_MAX = 100     # tracked FPO courses per user, all specialities together
_FAV_CENTRES_MAX = 100         # marked centres per user, all favourites together


def _fav_id_ok(value, max_len=200) -> bool:
    return isinstance(value, str) and len(value) <= max_len and bool(_FAV_ID_RE.fullmatch(value))


@app.route("/api/favorites/<key>/centres", methods=["POST"])
def favorites_add_centre(key):
    """Marca un centre dins d'un favorit. Body: {centre_id}."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    data = request.get_json(silent=True) or {}
    centre_id = data.get("centre_id")
    if not isinstance(centre_id, str) or not centre_id.strip():
        return jsonify({"error": "centre_id és obligatori i ha de ser una cadena no buida"}), 400
    if not _fav_id_ok(centre_id, 40):
        return jsonify({"error": "centre_id no té un format vàlid"}), 400
    conn = _db.get_db()
    try:
        item = _get_favorite_list_item(conn, user_id, key)
        if not item:
            return jsonify({"error": "Favorit no trobat"}), 404
        existing = _db.query_one(
            conn,
            "SELECT id FROM list_item_centres WHERE list_item_id = ? AND centre_id = ?",
            (item["id"], centre_id),
        )
        if existing:
            return jsonify({"status": "already_exists"}), 200
        marked = _db.query_one(
            conn,
            "SELECT COUNT(*) FROM list_item_centres c JOIN list_items i ON i.id = c.list_item_id "
            "JOIN lists l ON l.id = i.list_id WHERE l.user_id = ?",
            (user_id,),
        )[0]
        if marked >= _FAV_CENTRES_MAX:
            return jsonify({"error": f"Límit de {_FAV_CENTRES_MAX} centres marcats"}), 429
        conn.execute(
            "INSERT INTO list_item_centres (list_item_id, centre_id) VALUES (?, ?)",
            (item["id"], centre_id),
        )
        conn.commit()
        return jsonify({"status": "added"}), 201
    finally:
        conn.close()


@app.route("/api/favorites/<key>/centres/<centre_id>", methods=["DELETE"])
def favorites_remove_centre(key, centre_id):
    """Desmarca un centre d'un favorit."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    conn = _db.get_db()
    try:
        item = _get_favorite_list_item(conn, user_id, key)
        if not item:
            return jsonify({"status": "not_found"}), 404
        conn.execute(
            "DELETE FROM list_item_centres WHERE list_item_id = ? AND centre_id = ?",
            (item["id"], centre_id),
        )
        conn.commit()
        return "", 204
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Alertes de cursos FPO nous — /api/fpo/alerts  (Pla 086)
# ---------------------------------------------------------------------------

_FPO_ALERT_COMARCA_MAX = 60
_FPO_ALERT_ESPEC_MAX = 160
_FPO_ALERT_FAMILIA_RE = re.compile(r'^[A-Z]{3}$')


def _fpo_alert_fields(data):
    """Valida el cos d'una alerta. Torna (comarca, familia_codi, espec_codi, inclou_en_linia) o None."""
    if not isinstance(data, dict):
        return None
    values = []
    for key, max_len in (("comarca", _FPO_ALERT_COMARCA_MAX), ("familia_codi", 3),
                         ("espec_codi", _FPO_ALERT_ESPEC_MAX)):
        value = data.get(key)
        if value is not None:
            if not isinstance(value, str) or not value.strip() or len(value.strip()) > max_len:
                return None
            value = value.strip()
        values.append(value)
    comarca, familia, espec = values
    if familia is not None and not _FPO_ALERT_FAMILIA_RE.match(familia):
        return None
    en_linia = data.get("inclou_en_linia", True)
    if not isinstance(en_linia, bool) or not (comarca or familia or espec):
        return None
    return comarca, familia, espec, en_linia


@app.route("/api/fpo/alerts", methods=["GET"])
def fpo_alerts_get():
    """Les alertes de cursos FPO de l'usuari, amb el nom de la família i de l'especialitat."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    conn = _db.get_db()
    try:
        rows = _db.query_all(
            conn,
            "SELECT id, comarca, familia_codi, espec_codi, inclou_en_linia, active, created_at, last_sent_at "
            "FROM fpo_alerts WHERE user_id = ? ORDER BY id DESC", (user_id,))
    finally:
        conn.close()
    families = _fpo_families()
    return jsonify([{
        "id": r["id"], "comarca": r["comarca"],
        "familia_codi": r["familia_codi"], "familia_desc": families.get(r["familia_codi"]),
        "espec_codi": r["espec_codi"],
        # Pla 102: una especialitat sense cursos al SOC pren el títol del catàleg SEPE.
        "espec_titol": ((_fpo_espec_by_codi(r["espec_codi"]) or _sepe_espec_as_fpo(r["espec_codi"])).get("titol")
                        if r["espec_codi"] else None),
        "inclou_en_linia": bool(r["inclou_en_linia"]), "active": bool(r["active"]),
        "created_at": r["created_at"], "last_sent_at": r["last_sent_at"],
    } for r in rows]), 200


@app.route("/api/fpo/alerts", methods=["POST"])
def fpo_alerts_create():
    """Crea una alerta. Cos: {comarca?, familia_codi?, espec_codi?, inclou_en_linia?}; cal algun filtre."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    fields = _fpo_alert_fields(request.get_json(silent=True))
    if fields is None:
        return jsonify({"error": "cal comarca, familia_codi o espec_codi vàlids"}), 400
    comarca, familia, espec, en_linia = fields
    conn = _db.get_db()
    try:
        rows = _db.query_all(
            conn, "SELECT id, comarca, familia_codi, espec_codi, inclou_en_linia FROM fpo_alerts WHERE user_id = ?",
            (user_id,))
        for r in rows:
            if ((r["comarca"] or "").casefold(), r["familia_codi"], r["espec_codi"], bool(r["inclou_en_linia"])) \
                    == ((comarca or "").casefold(), familia, espec, en_linia):
                conn.execute("UPDATE fpo_alerts SET active = 1 WHERE id = ?", (r["id"],))
                conn.commit()
                return jsonify({"status": "already_exists", "id": r["id"]}), 200
        # Compten totes les files, també les pausades.
        if len(rows) >= fpo_alerts_service.ALERTS_MAX_PER_USER:
            return jsonify({"error": f"Límit de {fpo_alerts_service.ALERTS_MAX_PER_USER} alertes"}), 429
        cur = conn.execute(
            "INSERT INTO fpo_alerts (user_id, comarca, familia_codi, espec_codi, inclou_en_linia) "
            "VALUES (?, ?, ?, ?, ?)", (user_id, comarca, familia, espec, int(en_linia)))
        conn.commit()
        return jsonify({"status": "created", "id": cur.lastrowid}), 201
    finally:
        conn.close()


def _fpo_alert_owned(conn, user_id, alert_id):
    import db as _db
    return _db.query_one(conn, "SELECT id FROM fpo_alerts WHERE id = ? AND user_id = ?", (alert_id, user_id))


def _fpo_alert_drop_tokens(conn, alert_id):
    prefix = f"{fpo_alerts_service.TOKEN_KIND}_{alert_id}_"
    conn.execute("DELETE FROM tokens WHERE type = ? AND substr(token, 1, ?) = ?",
                 (fpo_alerts_service.TOKEN_TYPE, len(prefix), prefix))


@app.route("/api/fpo/alerts/<int:alert_id>", methods=["PATCH"])
def fpo_alerts_update(alert_id):
    """Activa o pausa una alerta. Cos: {active: bool}."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("active"), bool):
        return jsonify({"error": "active ha de ser true o false"}), 400
    conn = _db.get_db()
    try:
        if not _fpo_alert_owned(conn, user_id, alert_id):
            return jsonify({"error": "Alerta no trobada"}), 404
        conn.execute("UPDATE fpo_alerts SET active = ? WHERE id = ?", (int(data["active"]), alert_id))
        conn.commit()
        return jsonify({"status": "updated", "active": data["active"]}), 200
    finally:
        conn.close()


@app.route("/api/fpo/alerts/<int:alert_id>", methods=["DELETE"])
def fpo_alerts_delete(alert_id):
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    conn = _db.get_db()
    try:
        if not _fpo_alert_owned(conn, user_id, alert_id):
            return jsonify({"error": "Alerta no trobada"}), 404
        conn.execute("DELETE FROM fpo_alerts WHERE id = ?", (alert_id,))
        _fpo_alert_drop_tokens(conn, alert_id)
        conn.commit()
        return "", 204
    finally:
        conn.close()


@app.route("/api/fpo/alerts/<int:alert_id>/unsubscribe", methods=["GET"])
def fpo_alerts_unsubscribe(alert_id):
    """Baixa sense sessió des de l'enllaç del correu: pausa l'alerta. Sempre redirigeix a
    la portada, amb l'avís de baixa feta o, si el token no val, amb l'avís d'error."""
    import db as _db
    from flask import redirect
    stored_token = f"{fpo_alerts_service.TOKEN_KIND}_{alert_id}_{request.args.get('token', '')}"
    conn = _db.get_db()
    try:
        row = _db.query_one(
            conn, "SELECT id FROM tokens WHERE token = ? AND type = ? AND expires_at > datetime('now')",
            (stored_token, fpo_alerts_service.TOKEN_TYPE))
        if not row:
            return redirect("/?unsubscribe_error=1")
        conn.execute("UPDATE fpo_alerts SET active = 0 WHERE id = ?", (alert_id,))
        conn.execute("DELETE FROM tokens WHERE id = ?", (row["id"],))
        conn.commit()
    finally:
        conn.close()
    return redirect("/?unsubscribed=1")


# ---------------------------------------------------------------------------
# Alertes d'entitats SEPE autoritzades noves — /api/sepe/entity-alerts  (Pla 102)
# ---------------------------------------------------------------------------

_SEPE_ENT_ALERT_CODI_MAX = 40
_SEPE_ENT_ALERT_PROVINCIA_MAX = 60


def _sepe_ent_alert_fields(data):
    """Valida el cos d'una alerta d'entitats. Torna (codi_net, provincia, nomes_teleformacio) o None."""
    if not isinstance(data, dict):
        return None
    codi = data.get("codi")
    if not isinstance(codi, str) or not codi.strip() or len(codi.strip()) > _SEPE_ENT_ALERT_CODI_MAX:
        return None
    sepe = _sepe_lookup(codi)   # només codis del catàleg; es desa sempre el codi net
    if not sepe:
        return None
    provincia = data.get("provincia")
    if provincia is not None:
        if not isinstance(provincia, str) or len(provincia.strip()) > _SEPE_ENT_ALERT_PROVINCIA_MAX:
            return None
        provincia = provincia.strip() or None
    tele = data.get("nomes_teleformacio", False)
    if not isinstance(tele, bool):
        return None
    return sepe["codi"], provincia, tele


@app.route("/api/sepe/entity-alerts", methods=["GET"])
def sepe_entity_alerts_get():
    """Les alertes d'entitats SEPE de l'usuari, amb el títol de l'especialitat."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    conn = _db.get_db()
    try:
        rows = _db.query_all(
            conn,
            "SELECT id, codi, provincia, nomes_teleformacio, active, created_at, last_sent_at "
            "FROM sepe_entity_alerts WHERE user_id = ? ORDER BY id DESC", (user_id,))
    finally:
        conn.close()
    return jsonify([{
        "id": r["id"], "codi": r["codi"], "titol": _sepe_espec_as_fpo(r["codi"]).get("titol"),
        "provincia": r["provincia"], "nomes_teleformacio": bool(r["nomes_teleformacio"]),
        "active": bool(r["active"]), "created_at": r["created_at"], "last_sent_at": r["last_sent_at"],
    } for r in rows]), 200


@app.route("/api/sepe/entity-alerts", methods=["POST"])
def sepe_entity_alerts_create():
    """Crea una alerta. Cos: {codi, provincia?, nomes_teleformacio?}."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    fields = _sepe_ent_alert_fields(request.get_json(silent=True))
    if fields is None:
        return jsonify({"error": "cal un codi del catàleg SEPE i filtres vàlids"}), 400
    codi, provincia, tele = fields
    conn = _db.get_db()
    try:
        rows = _db.query_all(
            conn, "SELECT id, codi, provincia, nomes_teleformacio FROM sepe_entity_alerts WHERE user_id = ?",
            (user_id,))
        for r in rows:
            if (r["codi"], (r["provincia"] or "").casefold(), bool(r["nomes_teleformacio"])) \
                    == (codi, (provincia or "").casefold(), tele):
                conn.execute("UPDATE sepe_entity_alerts SET active = 1 WHERE id = ?", (r["id"],))
                conn.commit()
                return jsonify({"status": "already_exists", "id": r["id"]}), 200
        # Compten totes les files, també les pausades.
        if len(rows) >= sepe_entity_alerts_service.ALERTS_MAX_PER_USER:
            return jsonify({"error": f"Límit de {sepe_entity_alerts_service.ALERTS_MAX_PER_USER} alertes"}), 429
        cur = conn.execute(
            "INSERT INTO sepe_entity_alerts (user_id, codi, provincia, nomes_teleformacio) VALUES (?, ?, ?, ?)",
            (user_id, codi, provincia, int(tele)))
        conn.commit()
        # Les entitats que l'usuari ja ha vist al panell són la instantània de partida: així no es perd
        # res entre la subscripció i el proper refresc. Sense fitxer de cache, el refresc la crearà.
        if sepe_entity_alerts_service.load_snapshot(conn, codi) is None:
            cached = _read_sepe_entitats(_sepe_entitats_path(codi))
            if cached:
                sepe_entity_alerts_service.save_snapshot(
                    conn, codi, {sepe_entity_alerts_service.entity_key(e)
                                 for e in cached["entitats"] if isinstance(e, dict)})
        return jsonify({"status": "created", "id": cur.lastrowid}), 201
    finally:
        conn.close()


def _sepe_ent_alert_owned(conn, user_id, alert_id):
    import db as _db
    return _db.query_one(conn, "SELECT id FROM sepe_entity_alerts WHERE id = ? AND user_id = ?",
                         (alert_id, user_id))


@app.route("/api/sepe/entity-alerts/<int:alert_id>", methods=["PATCH"])
def sepe_entity_alerts_update(alert_id):
    """Activa o pausa una alerta. Cos: {active: bool}."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("active"), bool):
        return jsonify({"error": "active ha de ser true o false"}), 400
    conn = _db.get_db()
    try:
        if not _sepe_ent_alert_owned(conn, user_id, alert_id):
            return jsonify({"error": "Alerta no trobada"}), 404
        conn.execute("UPDATE sepe_entity_alerts SET active = ? WHERE id = ?", (int(data["active"]), alert_id))
        conn.commit()
        return jsonify({"status": "updated", "active": data["active"]}), 200
    finally:
        conn.close()


@app.route("/api/sepe/entity-alerts/<int:alert_id>", methods=["DELETE"])
def sepe_entity_alerts_delete(alert_id):
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    conn = _db.get_db()
    try:
        if not _sepe_ent_alert_owned(conn, user_id, alert_id):
            return jsonify({"error": "Alerta no trobada"}), 404
        conn.execute("DELETE FROM sepe_entity_alerts WHERE id = ?", (alert_id,))
        prefix = f"{sepe_entity_alerts_service.TOKEN_KIND}_{alert_id}_"
        conn.execute("DELETE FROM tokens WHERE type = ? AND substr(token, 1, ?) = ?",
                     (sepe_entity_alerts_service.TOKEN_TYPE, len(prefix), prefix))
        conn.commit()
        return "", 204
    finally:
        conn.close()


@app.route("/api/sepe/entity-alerts/<int:alert_id>/unsubscribe", methods=["GET"])
def sepe_entity_alerts_unsubscribe(alert_id):
    """Baixa sense sessió des de l'enllaç del correu: pausa l'alerta. Sempre redirigeix a
    la portada, amb l'avís de baixa feta o, si el token no val, amb l'avís d'error."""
    import db as _db
    from flask import redirect
    stored_token = f"{sepe_entity_alerts_service.TOKEN_KIND}_{alert_id}_{request.args.get('token', '')}"
    conn = _db.get_db()
    try:
        row = _db.query_one(
            conn, "SELECT id FROM tokens WHERE token = ? AND type = ? AND expires_at > datetime('now')",
            (stored_token, sepe_entity_alerts_service.TOKEN_TYPE))
        if not row:
            return redirect("/?unsubscribe_error=1")
        conn.execute("UPDATE sepe_entity_alerts SET active = 0 WHERE id = ?", (alert_id,))
        conn.execute("DELETE FROM tokens WHERE id = ?", (row["id"],))
        conn.commit()
    finally:
        conn.close()
    return redirect("/?unsubscribed=1")


# ---------------------------------------------------------------------------
# Llistes compartibles — /api/lists i /api/llista/<token>  (Pla 084)
# ---------------------------------------------------------------------------

_LISTS_MAX_PER_USER = 20
_LISTS_MAX_ITEMS = 30
_LISTS_NAME_MAX = 80
_LISTS_MESSAGE_MAX = 500
_LISTS_NOTES_MAX = 300
_LISTS_INVALID = object()   # sentinella: None és un valor vàlid (camp buit)


def _lists_text(value, max_len):
    """Text opcional retallat: None si és buit, _LISTS_INVALID si no és text o és massa llarg."""
    if value is None:
        return None
    if not isinstance(value, str):
        return _LISTS_INVALID
    value = value.strip()
    return _LISTS_INVALID if len(value) > max_len else (value or None)


def _lists_fields(data, required=()):
    """Valida `name` i `message` del cos. Torna {camp: valor} dels presents, o None si no és vàlid."""
    if not isinstance(data, dict):
        return None
    fields = {}
    for key, max_len in (("name", _LISTS_NAME_MAX), ("message", _LISTS_MESSAGE_MAX)):
        if key not in data:
            if key in required:
                return None
            continue
        value = _lists_text(data[key], max_len)
        if value is _LISTS_INVALID or (key == "name" and value is None):
            return None
        fields[key] = value
    return fields


def _lists_owned(conn, user_id, list_id):
    """La llista compartible `list_id` si és de l'usuari; None si no (mai la de favorits)."""
    import db as _db
    return _db.query_one(
        conn,
        "SELECT id, name, message, share_token, updated_at FROM lists "
        "WHERE id = ? AND user_id = ? AND kind = 'shared'",
        (list_id, user_id),
    )


def _lists_touch(conn, list_id):
    conn.execute("UPDATE lists SET updated_at = datetime('now') WHERE id = ?", (list_id,))


def _lists_items(conn, list_id):
    """Graus de la llista amb les dades vigents del catàleg; els que ja no hi són, `disponible: false`."""
    import db as _db
    by_ref = (_get_catalog() or {}).get("by_ref", {})
    try:
        centres = _get_effective_oferta_centres()
    except (OSError, ValueError):
        centres = {}
    retirats = _cached_json_dict(GRAUS_RETIRATS_PATH)
    items = []
    for row in _db.query_all(
            conn, "SELECT oferta_ref, notes FROM list_items WHERE list_id = ? ORDER BY id", (list_id,)):
        rec = by_ref.get(row["oferta_ref"]) or {}
        # Pla 108: un grau retirat del catàleg porta les dades que tenia (i `retirat: true`).
        old = {} if rec else (retirats.get(row["oferta_ref"]) or {}).get("registre") or {}
        items.append({
            "ref": row["oferta_ref"],
            "notes": row["notes"],
            "disponible": bool(rec),
            "retirat": bool(old),
            **{k: (rec or old).get(k) for k in ("grado", "codigo", "denominacion", "familia", "nivel")},
            "n_centres": len(centres.get(row["oferta_ref"], [])) if rec else 0,
        })
    return items


def _lists_session():
    """(user_id, None) amb sessió; (None, resposta 401) sense."""
    user_id = _get_session_user(request)
    if not user_id:
        return None, (jsonify({"error": "No autenticat"}), 401)
    return user_id, None


_LISTS_NOT_FOUND = ({"error": "Llista no trobada"}, 404)


@app.route("/api/lists", methods=["GET"])
def lists_index():
    """Les llistes compartibles de l'usuari (la de favorits no hi surt)."""
    import db as _db
    user_id, err = _lists_session()
    if err:
        return err
    conn = _db.get_db()
    try:
        rows = _db.query_all(
            conn,
            "SELECT l.id, l.name, l.message, l.share_token, l.updated_at, "
            "(SELECT COUNT(*) FROM list_items i WHERE i.list_id = l.id) AS n_items "
            "FROM lists l WHERE l.user_id = ? AND l.kind = 'shared' ORDER BY l.updated_at DESC, l.id DESC",
            (user_id,),
        )
        return jsonify([{
            "id": r["id"], "name": r["name"], "message": r["message"], "n_items": r["n_items"],
            "shared": r["share_token"] is not None, "updated_at": r["updated_at"],
        } for r in rows]), 200
    finally:
        conn.close()


@app.route("/api/lists", methods=["POST"])
def lists_create():
    """Crea una llista. Cos: {name, message?}."""
    import db as _db
    user_id, err = _lists_session()
    if err:
        return err
    fields = _lists_fields(request.get_json(silent=True), required=("name",))
    if fields is None:
        return jsonify({"error": f"name és obligatori (fins a {_LISTS_NAME_MAX} caràcters)"}), 400
    conn = _db.get_db()
    try:
        n = conn.execute("SELECT COUNT(*) FROM lists WHERE user_id = ? AND kind = 'shared'",
                         (user_id,)).fetchone()[0]
        if n >= _LISTS_MAX_PER_USER:
            return jsonify({"error": f"Límit de {_LISTS_MAX_PER_USER} llistes"}), 429
        cur = conn.execute(
            "INSERT INTO lists (user_id, name, message, kind, updated_at) "
            "VALUES (?, ?, ?, 'shared', datetime('now'))",
            (user_id, fields["name"], fields.get("message")),
        )
        conn.commit()
        return jsonify({"id": cur.lastrowid, "name": fields["name"], "message": fields.get("message")}), 201
    finally:
        conn.close()


@app.route("/api/lists/<int:list_id>", methods=["GET"])
def lists_get(list_id):
    """La llista sencera, amb els graus i, si està compartida, el seu token."""
    import db as _db
    user_id, err = _lists_session()
    if err:
        return err
    conn = _db.get_db()
    try:
        row = _lists_owned(conn, user_id, list_id)
        if not row:
            return _LISTS_NOT_FOUND
        return jsonify({
            "id": row["id"], "name": row["name"], "message": row["message"],
            "share_token": row["share_token"], "updated_at": row["updated_at"],
            "items": _lists_items(conn, list_id),
        }), 200
    finally:
        conn.close()


@app.route("/api/lists/<int:list_id>", methods=["PATCH"])
def lists_update(list_id):
    """Canvia `name` i/o `message`."""
    import db as _db
    user_id, err = _lists_session()
    if err:
        return err
    fields = _lists_fields(request.get_json(silent=True))
    if not fields:
        return jsonify({"error": "cal name i/o message vàlids"}), 400
    conn = _db.get_db()
    try:
        if not _lists_owned(conn, user_id, list_id):
            return _LISTS_NOT_FOUND
        for column, value in fields.items():   # `column` només pot ser name o message
            conn.execute(f"UPDATE lists SET {column} = ? WHERE id = ?", (value, list_id))
        _lists_touch(conn, list_id)
        conn.commit()
        return jsonify({"status": "updated", **fields}), 200
    finally:
        conn.close()


@app.route("/api/lists/<int:list_id>", methods=["DELETE"])
def lists_delete(list_id):
    """Esborra la llista (els seus graus cauen per ON DELETE CASCADE)."""
    import db as _db
    user_id, err = _lists_session()
    if err:
        return err
    conn = _db.get_db()
    try:
        if not _lists_owned(conn, user_id, list_id):
            return _LISTS_NOT_FOUND
        conn.execute("DELETE FROM lists WHERE id = ?", (list_id,))
        conn.commit()
        return "", 204
    finally:
        conn.close()


@app.route("/api/lists/<int:list_id>/items/<ref>", methods=["PUT"])
def lists_put_item(list_id, ref):
    """Afegeix el grau a la llista o en canvia la nota. Cos opcional: {notes?}."""
    import db as _db
    user_id, err = _lists_session()
    if err:
        return err
    data = request.get_json(silent=True) if request.get_data() else {}
    notes = _lists_text(data.get("notes"), _LISTS_NOTES_MAX) if isinstance(data, dict) else _LISTS_INVALID
    if notes is _LISTS_INVALID:
        return jsonify({"error": f"notes ha de ser text de fins a {_LISTS_NOTES_MAX} caràcters"}), 400
    conn = _db.get_db()
    try:
        if not _lists_owned(conn, user_id, list_id):
            return _LISTS_NOT_FOUND
        rec = _resolve_oferta(ref=ref)
        if not rec:
            return jsonify({"error": "Grau desconegut"}), 400
        existing = _db.query_one(
            conn, "SELECT id FROM list_items WHERE list_id = ? AND oferta_ref = ?", (list_id, ref))
        if existing:
            if "notes" in data:
                conn.execute("UPDATE list_items SET notes = ? WHERE id = ?", (notes, existing["id"]))
                _lists_touch(conn, list_id)
                conn.commit()
            return jsonify({"status": "updated", "ref": ref}), 200
        n = conn.execute("SELECT COUNT(*) FROM list_items WHERE list_id = ?", (list_id,)).fetchone()[0]
        if n >= _LISTS_MAX_ITEMS:
            return jsonify({"error": f"Límit de {_LISTS_MAX_ITEMS} graus per llista"}), 429
        conn.execute(
            "INSERT INTO list_items (list_id, oferta_id, oferta_codigo, oferta_ref, notes) VALUES (?, ?, ?, ?, ?)",
            (list_id, rec["id"], rec.get("codigo"), ref, notes),
        )
        _lists_touch(conn, list_id)
        conn.commit()
        return jsonify({"status": "added", "ref": ref}), 201
    finally:
        conn.close()


@app.route("/api/lists/<int:list_id>/items/<ref>", methods=["DELETE"])
def lists_delete_item(list_id, ref):
    """Treu el grau de la llista (també si ja no és al catàleg)."""
    import db as _db
    user_id, err = _lists_session()
    if err:
        return err
    conn = _db.get_db()
    try:
        if not _lists_owned(conn, user_id, list_id):
            return _LISTS_NOT_FOUND
        conn.execute("DELETE FROM list_items WHERE list_id = ? AND oferta_ref = ?", (list_id, ref))
        _lists_touch(conn, list_id)
        conn.commit()
        return "", 204
    finally:
        conn.close()


@app.route("/api/lists/<int:list_id>/share", methods=["POST"])
def lists_share(list_id):
    """Activa l'enllaç públic. Si ja n'hi havia un, en fa un de nou i l'antic deixa de funcionar."""
    import secrets as _secrets
    import db as _db
    user_id, err = _lists_session()
    if err:
        return err
    conn = _db.get_db()
    try:
        if not _lists_owned(conn, user_id, list_id):
            return _LISTS_NOT_FOUND
        token = _secrets.token_urlsafe(24)
        conn.execute("UPDATE lists SET share_token = ? WHERE id = ?", (token, list_id))
        conn.commit()
        return jsonify({"share_token": token}), 200
    finally:
        conn.close()


@app.route("/api/lists/<int:list_id>/share", methods=["DELETE"])
def lists_unshare(list_id):
    """Revoca l'enllaç públic."""
    import db as _db
    user_id, err = _lists_session()
    if err:
        return err
    conn = _db.get_db()
    try:
        if not _lists_owned(conn, user_id, list_id):
            return _LISTS_NOT_FOUND
        conn.execute("UPDATE lists SET share_token = NULL WHERE id = ?", (list_id,))
        conn.commit()
        return "", 204
    finally:
        conn.close()


@app.route("/api/llista/<token>", methods=["GET"])
def shared_list_public(token):
    """
    Vista pública, només lectura, d'una llista compartida. No porta cap dada de l'autor.
    Només els tokens inexistents gasten el límit per IP: una classe sencera darrere la
    IP d'una escola ha de poder obrir el mateix enllaç, i qui prova tokens queda aturat.
    """
    import db as _db
    ip = _client_ip(request)

    def _reply(body, status):
        response = jsonify(body)
        response.headers["X-Robots-Tag"] = "noindex"
        return response, status

    if _auth_rate_blocked("shared_list", ip):
        return _reply({"error": "Massa peticions"}, 429)
    conn = _db.get_db()
    try:
        row = _db.query_one(
            conn, "SELECT l.id, l.name, l.message FROM lists l JOIN users u ON u.id = l.user_id "
                  "WHERE l.share_token = ? AND l.kind = 'shared' "
                  "AND u.is_active = 1 AND u.deleted_at IS NULL", (token,))   # Pla 117
        if not row:
            _auth_rate_ok("shared_list", ip)
            return _reply({"error": "Llista no trobada"}, 404)
        return _reply({"name": row["name"], "message": row["message"],
                       "items": _lists_items(conn, row["id"])}, 200)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Favorits FPO — /api/fpo/favorites  (Pla 061)
# ---------------------------------------------------------------------------


def _fpo_espec_by_codi(codi):
    """Especialitat FPO per codi (SOC o externa), o {} si no hi és."""
    if fpo_ext.is_ext_codi(codi):
        return next((e for e in _ext_index()["list"] if e["codi"] == codi), {})
    for e in _get_soc_especs():
        if e.get("codi") == codi:
            return e
    return {}


def _sepe_espec_as_fpo(codi):
    """Pla 102: fila del catàleg SEPE amb la forma d'una especialitat FPO (la que emet
    /api/fpo/favorites), o {} si el codi no és al catàleg. Els títols porten les correccions del Pla 098."""
    sepe = _sepe_lookup(codi)
    if not sepe:
        return {}
    llista = _sepe_llista()
    row = next((r for r in llista['especialitats'] if r['c'] == sepe['codi']), None)
    if row is None:
        return {}

    def dict_of(kind, code):
        return {'codi': code, 'desc': llista[kind][code]} if code in llista[kind] else {}

    return {
        'font': 'sepe',
        'titol': {'ca': row['tca'] or row['tm'], 'es': row['tm']},
        'familia': dict_of('families', row['f']),
        'area': dict_of('arees', row['a']),
        'nivell': row['n'] or 0,
        'hores': row['h'] or 0.0,
        'modalitat': row['m'],
        'esCertProf': False,
        'programaUrl': f"/api/sepe/programa/{sepe['codi']}" if sepe.get('idSepe') else '',
    }


def _fpo_curs_by_id(curs_id):
    """Curs FPO per idCurs (SOC o extern), o None si ja no hi és."""
    if fpo_ext.is_ext_codi(curs_id):
        return next((c for c in _get_ext_cursos() if c.get("idCurs") == curs_id), None)
    for c in _get_soc_cursos():
        if c.get("idCurs") == curs_id:
            return c
    return None


def _fpo_fav_course_public(row):
    """Enriqueix una fila de fpo_favorite_courses amb dades del snapshot (SOC o extern)."""
    curs = _fpo_curs_by_id(row["curs_id"])
    ext = curs is not None and curs.get("font") in fpo_ext.FONTS
    estat = ""
    if curs is not None:
        estat = fpo_ext.estat(curs, _fpo_today()) if ext else curs.get("estat", "")
    out = {
        "curs_id": row["curs_id"],
        "centre_id": row["centre_id"],
        "created_at": row["created_at"],
        # Els estats del SOC mai són 'finalitzat': aquest valor només surt dels externs.
        "finalitzat": curs is None or estat == "finalitzat",
    }
    if curs is not None:
        out.update({
            "titol": fpo_ext.titol_net(curs.get("titol")) if ext else curs.get("titol", {"ca": "", "es": ""}),
            "centre": curs.get("centre", {}),
            "dataInici": curs.get("dataInici"),
            "dataFi": curs.get("dataFi"),
            "estat": estat,
            "modalitat": curs.get("modalitat", ""),
            "fitxaUrl": curs.get("fitxaUrl", "") if ext else _soc_fitxa_url(curs),
            "font": curs.get("font", "soc"),
            "tipus": curs.get("tipus", ""),
            "horariText": curs.get("horariText", ""),
        })
    return out


@app.route("/api/fpo/favorites", methods=["GET"])
def fpo_favorites_get():
    """Especialitats FPO desades per l'usuari, enriquides amb el snapshot."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    conn = _db.get_db()
    try:
        favs = _db.query_all(
            conn,
            "SELECT especialitat_codi, created_at FROM fpo_favorites "
            "WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,),
        )
        result = []
        for fav in favs:
            codi = fav["especialitat_codi"]
            # Pla 102: el catàleg SEPE només omple el que el SOC (o l'extern) no té.
            espec = _fpo_espec_by_codi(codi) or _sepe_espec_as_fpo(codi)
            courses = _db.query_all(
                conn,
                "SELECT curs_id, centre_id, created_at FROM fpo_favorite_courses "
                "WHERE user_id = ? AND especialitat_codi = ? ORDER BY created_at",
                (user_id, codi),
            )
            result.append({
                "especialitat_codi": codi,
                "font": espec.get("font", "soc"),
                "created_at": fav["created_at"],
                "titol": espec.get("titol", {"ca": "", "es": ""}),
                "familia": espec.get("familia", {}),
                "area": espec.get("area", {}),
                "nivell": espec.get("nivell", 0),
                "hores": espec.get("hores", 0.0),
                "esCertProf": bool(espec.get("esCertProf")),
                "programaUrl": espec.get("programaUrl", ""),
                "modalitat": espec.get("modalitat", ""),
                "cursos": [_fpo_fav_course_public(c) for c in courses],
            })
        return jsonify(result), 200
    finally:
        conn.close()


@app.route("/api/fpo/favorites", methods=["POST"])
def fpo_favorites_add():
    """Desa una especialitat FPO. Body: {especialitat_codi}. Idempotent."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    data = request.get_json(silent=True)
    codi = data.get("especialitat_codi") if isinstance(data, dict) else None
    codi = codi.strip() if isinstance(codi, str) else ""
    if not codi:
        return jsonify({"error": "especialitat_codi és obligatori"}), 400
    if not _fav_id_ok(codi):
        return jsonify({"error": "especialitat_codi no té un format vàlid"}), 400
    conn = _db.get_db()
    try:
        existing = _db.query_one(
            conn,
            "SELECT 1 FROM fpo_favorites WHERE user_id = ? AND especialitat_codi = ?",
            (user_id, codi),
        )
        if existing:
            return jsonify({"status": "already_exists"}), 200
        if _db.query_one(conn, "SELECT COUNT(*) FROM fpo_favorites WHERE user_id = ?",
                         (user_id,))[0] >= _FPO_FAVORITES_MAX:
            return jsonify({"error": f"Límit de {_FPO_FAVORITES_MAX} especialitats desades"}), 429
        conn.execute(
            "INSERT INTO fpo_favorites (user_id, especialitat_codi) VALUES (?, ?)",
            (user_id, codi),
        )
        conn.commit()
        return jsonify({"status": "added"}), 201
    finally:
        conn.close()


@app.route("/api/fpo/favorites/<codi>", methods=["DELETE"])
def fpo_favorites_remove(codi):
    """Treu una especialitat FPO desada i tots els seus cursos marcats."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    conn = _db.get_db()
    try:
        conn.execute(
            "DELETE FROM fpo_favorite_courses WHERE user_id = ? AND especialitat_codi = ?",
            (user_id, codi),
        )
        conn.execute(
            "DELETE FROM fpo_favorites WHERE user_id = ? AND especialitat_codi = ?",
            (user_id, codi),
        )
        conn.commit()
        return "", 204
    finally:
        conn.close()


@app.route("/api/fpo/favorites/<codi>/courses", methods=["POST"])
def fpo_favorites_add_course(codi):
    """Marca un curs concret dins d'un favorit. Body: {curs_id, centre_id}."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = {}
    curs_id = data.get("curs_id")
    curs_id = curs_id.strip() if isinstance(curs_id, str) else ""
    centre_id = data.get("centre_id") or None
    if not curs_id:
        return jsonify({"error": "curs_id és obligatori"}), 400
    if not _fav_id_ok(curs_id) or (centre_id is not None and not _fav_id_ok(centre_id, 40)):
        return jsonify({"error": "curs_id o centre_id no tenen un format vàlid"}), 400
    conn = _db.get_db()
    try:
        fav = _db.query_one(
            conn,
            "SELECT 1 FROM fpo_favorites WHERE user_id = ? AND especialitat_codi = ?",
            (user_id, codi),
        )
        if not fav:
            return jsonify({"error": "Especialitat no desada"}), 404
        existing = _db.query_one(
            conn,
            "SELECT 1 FROM fpo_favorite_courses "
            "WHERE user_id = ? AND especialitat_codi = ? AND curs_id = ?",
            (user_id, codi, curs_id),
        )
        if existing:
            return jsonify({"status": "already_exists"}), 200
        if _db.query_one(conn, "SELECT COUNT(*) FROM fpo_favorite_courses WHERE user_id = ?",
                         (user_id,))[0] >= _FPO_FAV_COURSES_MAX:
            return jsonify({"error": f"Límit de {_FPO_FAV_COURSES_MAX} cursos marcats"}), 429
        conn.execute(
            "INSERT INTO fpo_favorite_courses (user_id, especialitat_codi, curs_id, centre_id) "
            "VALUES (?, ?, ?, ?)",
            (user_id, codi, curs_id, centre_id),
        )
        conn.commit()
        return jsonify({"status": "added"}), 201
    finally:
        conn.close()


@app.route("/api/fpo/favorites/<codi>/courses/<curs_id>", methods=["DELETE"])
def fpo_favorites_remove_course(codi, curs_id):
    """Desmarca un curs d'un favorit (l'especialitat es manté)."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    conn = _db.get_db()
    try:
        conn.execute(
            "DELETE FROM fpo_favorite_courses "
            "WHERE user_id = ? AND especialitat_codi = ? AND curs_id = ?",
            (user_id, codi, curs_id),
        )
        conn.commit()
        return "", 204
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Alertes — /api/alerts  (F3)
# ---------------------------------------------------------------------------

VALID_GRADOS = {"A", "B", "C", "D", "E"}
CENTRES_WATCH_MAX_PER_USER = 10


@app.route("/api/alerts", methods=["GET"])
def alerts_get():
    """Retorna les alertes actives i inactives de l'usuari autenticat."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    conn = _db.get_db()
    try:
        rows = _db.query_all(
            conn,
            "SELECT id, filter_json, active, created_at, last_sent_at FROM alerts "
            "WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,),
        )
        return jsonify([dict(r) for r in rows]), 200
    finally:
        conn.close()


@app.route("/api/alerts", methods=["POST"])
def alerts_create():
    """Crea una nova alerta. Body: {"filter_json": {...}}. Màxim 10 alertes per usuari (també les pausades)."""
    import db as _db
    import json as _json
    import secrets as _secrets
    from datetime import datetime, timezone, timedelta
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    data = request.get_json(silent=True) or {}
    filter_dict = data.get("filter_json")
    if not isinstance(filter_dict, dict):
        return jsonify({"error": "filter_json ha de ser un objecte JSON"}), 400
    criteria_keys = {"grado", "familia", "nivel", "texto"}
    # Pla 117: only the known criteria are stored.
    filter_dict = {k: v for k, v in filter_dict.items() if k in criteria_keys}
    if not any(filter_dict.get(k) for k in criteria_keys):
        return jsonify({"error": "L'alerta ha de tenir almenys un criteri (grado, familia, nivel o texto)"}), 400
    if filter_dict.get("grado") and filter_dict["grado"] not in VALID_GRADOS:
        return jsonify({"error": "grado ha de ser A, B, C, D o E"}), 400
    for key in ("familia", "texto"):
        value = filter_dict.get(key)
        if value is not None and (not isinstance(value, str) or len(value) > 200):
            return jsonify({"error": f"{key} ha de ser un text de 200 caràcters com a màxim"}), 400
    nivel = filter_dict.get("nivel")
    if nivel is not None and nivel != "" and not str(nivel).isdigit():
        return jsonify({"error": "nivel ha de ser un número"}), 400
    conn = _db.get_db()
    try:
        count = _db.query_one(
            conn,
            "SELECT COUNT(*) FROM alerts WHERE user_id = ?",   # Pla 117: paused ones count too
            (user_id,),
        )[0]
        if count >= 10:
            return jsonify({"error": "Màxim 10 alertes per usuari"}), 429
        filter_str = _json.dumps(filter_dict, ensure_ascii=False)
        conn.execute(
            "INSERT INTO alerts (user_id, filter_json) VALUES (?, ?)",
            (user_id, filter_str),
        )
        conn.commit()
        alert_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        raw_token = _secrets.token_hex(32)
        stored_token = f"alert_{alert_id}_{raw_token}"
        expires = (datetime.now(timezone.utc) + timedelta(days=365)).strftime("%Y-%m-%d %H:%M:%S")
        conn.execute(
            "INSERT INTO tokens (user_id, token, type, expires_at) VALUES (?, ?, 'alert_unsubscribe', ?)",
            (user_id, stored_token, expires),
        )
        conn.commit()
        row = _db.query_one(
            conn,
            "SELECT id, filter_json, active, created_at, last_sent_at FROM alerts WHERE id = ?",
            (alert_id,),
        )
        return jsonify(dict(row)), 201
    finally:
        conn.close()


@app.route("/api/alerts/<int:alert_id>", methods=["DELETE"])
def alerts_delete(alert_id):
    """Esborra una alerta de l'usuari autenticat."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    conn = _db.get_db()
    try:
        row = _db.query_one(
            conn, "SELECT id FROM alerts WHERE id = ? AND user_id = ?", (alert_id, user_id)
        )
        if not row:
            return jsonify({"error": "Alerta no trobada"}), 404
        conn.execute("DELETE FROM alerts WHERE id = ?", (alert_id,))
        # substr i no LIKE: a LIKE el '_' és comodí i 'alert_1_%' també casava 'alert_10_...'.
        prefix = f"alert_{alert_id}_"
        conn.execute(
            "DELETE FROM tokens WHERE user_id = ? AND type = 'alert_unsubscribe' "
            "AND substr(token, 1, ?) = ?",
            (user_id, len(prefix), prefix),
        )
        conn.commit()
        return "", 204
    finally:
        conn.close()


@app.route("/api/alerts/<int:alert_id>", methods=["PATCH"])
def alerts_toggle(alert_id):
    """Activa o desactiva una alerta. Body: {"active": true/false}."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    data = request.get_json(silent=True) or {}
    if "active" not in data:
        return jsonify({"error": "Cal el camp active"}), 400
    active = 1 if data["active"] else 0
    conn = _db.get_db()
    try:
        row = _db.query_one(
            conn, "SELECT id, active FROM alerts WHERE id = ? AND user_id = ?", (alert_id, user_id)
        )
        if not row:
            return jsonify({"error": "Alerta no trobada"}), 404
        # El límit de creació també s'ha de complir en reactivar (si no, desactivar-crear-reactivar el salta).
        if active and not row["active"]:
            count = _db.query_one(
                conn, "SELECT COUNT(*) FROM alerts WHERE user_id = ? AND active = 1", (user_id,)
            )[0]
            if count >= 10:
                return jsonify({"error": "Màxim 10 alertes actives per usuari"}), 429
        conn.execute("UPDATE alerts SET active = ? WHERE id = ?", (active, alert_id))
        conn.commit()
        updated = _db.query_one(
            conn,
            "SELECT id, filter_json, active, created_at, last_sent_at FROM alerts WHERE id = ?",
            (alert_id,),
        )
        return jsonify(dict(updated)), 200
    finally:
        conn.close()


@app.route("/api/alerts/<int:alert_id>/unsubscribe", methods=["GET"])
def alerts_unsubscribe(alert_id):
    """Baixa sense login via token signat. GET /api/alerts/<id>/unsubscribe?token=<tok>"""
    import db as _db
    from flask import redirect
    raw_token = request.args.get("token", "")
    if not raw_token:
        return jsonify({"error": "Token invàlid"}), 400
    stored_token = f"alert_{alert_id}_{raw_token}"
    conn = _db.get_db()
    try:
        row = _db.query_one(
            conn,
            "SELECT id, user_id FROM tokens WHERE token = ? AND type = 'alert_unsubscribe' "
            "AND expires_at > datetime('now')",
            (stored_token,),
        )
        if not row:
            return jsonify({"error": "Token invàlid o caducat"}), 400
        conn.execute("UPDATE alerts SET active = 0 WHERE id = ?", (alert_id,))
        conn.execute("DELETE FROM tokens WHERE token = ?", (stored_token,))
        conn.commit()
    finally:
        conn.close()
    return redirect("/?unsubscribed=1")


# ---------------------------------------------------------------------------
# Seguiment de centres — /api/centres-watch  (F4)
# ---------------------------------------------------------------------------


@app.route("/api/centres-watch", methods=["GET"])
def centres_watch_get():
    """Retorna tots els seguiments (actius i inactius) de l'usuari autenticat."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    conn = _db.get_db()
    try:
        rows = _db.query_all(
            conn,
            "SELECT id, oferta_key, oferta_denom, provincia_filter, active, created_at, "
            "last_sent_at, last_new_count "
            "FROM centres_watch WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,),
        )
        return jsonify([dict(r) for r in rows]), 200
    finally:
        conn.close()


@app.route("/api/centres-watch", methods=["POST"])
def centres_watch_create():
    """
    Crea un seguiment.
    Body: {"oferta_key": "ADGG0408", "oferta_denom": "Gestió Administrativa",
           "provincia_filter": "BARCELONA"}   (provincia_filter és opcional)
    oferta_key és el ref del grau (Pla 076); un id antic (només dígits) es tradueix al ref vigent.
    """
    import db as _db
    import json as _json
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = {}
    oferta_key, oferta_denom = data.get("oferta_key", ""), data.get("oferta_denom", "")
    provincia_filter = data.get("provincia_filter") or None
    if not isinstance(oferta_key, str) or not isinstance(oferta_denom, str) or (
            provincia_filter is not None and not isinstance(provincia_filter, str)):
        return jsonify({"error": "oferta_key, oferta_denom i provincia_filter han de ser text"}), 400
    oferta_key, oferta_denom = oferta_key.strip(), oferta_denom.strip()
    if provincia_filter:
        provincia_filter = provincia_filter.strip().upper() or None
    if not oferta_key or not oferta_denom:
        return jsonify({"error": "oferta_key i oferta_denom són obligatoris"}), 400
    # Pla 117: bounded lengths. Refs follow oferta_ref.REF_RE (up to 160; D refs are slugs of ~85
    # characters today); the longest grau name is ~230.
    if len(oferta_key) > 160 or len(oferta_denom) > 300 or len(provincia_filter or "") > 60:
        return jsonify({"error": "oferta_key, oferta_denom o provincia_filter massa llargs"}), 400
    if oferta_key.isascii() and oferta_key.isdigit():
        rec = _resolve_oferta(oferta_id=int(oferta_key))
        oferta_key = rec["ref"] if rec else oferta_key

    # Snapshot inicial: centres actuals per a aquesta oferta (heretats inclosos)
    try:
        initial_ids = list(_get_effective_oferta_centres().get(oferta_key, []))
    except Exception:
        initial_ids = []
    snapshot_json = _json.dumps(initial_ids)

    conn = _db.get_db()
    try:
        count = _db.query_one(
            conn,
            "SELECT COUNT(*) FROM centres_watch WHERE user_id = ?",   # Pla 117: paused ones count too
            (user_id,),
        )[0]
        if count >= CENTRES_WATCH_MAX_PER_USER:
            return jsonify({"error": "Màxim 10 seguiments per usuari"}), 429
        try:
            conn.execute(
                "INSERT INTO centres_watch (user_id, oferta_key, oferta_denom, provincia_filter, snapshot_json) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, oferta_key, oferta_denom, provincia_filter, snapshot_json),
            )
            conn.commit()
        except Exception as exc:
            if "UNIQUE" in str(exc):
                return jsonify({"error": "Ja segueixes aquest ensenyament"}), 409
            raise
        watch_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        row = _db.query_one(
            conn,
            "SELECT id, oferta_key, oferta_denom, provincia_filter, active, created_at, last_sent_at "
            "FROM centres_watch WHERE id = ?",
            (watch_id,),
        )
        return jsonify(dict(row)), 201
    finally:
        conn.close()


@app.route("/api/centres-watch/<int:watch_id>", methods=["DELETE"])
def centres_watch_delete(watch_id):
    """Elimina un seguiment de l'usuari autenticat."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    conn = _db.get_db()
    try:
        row = _db.query_one(
            conn, "SELECT id FROM centres_watch WHERE id = ? AND user_id = ?", (watch_id, user_id)
        )
        if not row:
            return jsonify({"error": "Seguiment no trobat"}), 404
        conn.execute("DELETE FROM centres_watch WHERE id = ?", (watch_id,))
        prefix = f"cw_{watch_id}_"  # substr i no LIKE (vegeu alerts_delete)
        conn.execute(
            "DELETE FROM tokens WHERE user_id = ? AND type = 'centres_watch_unsubscribe' "
            "AND substr(token, 1, ?) = ?",
            (user_id, len(prefix), prefix),
        )
        conn.commit()
        return "", 204
    finally:
        conn.close()


@app.route("/api/centres-watch/<int:watch_id>", methods=["PATCH"])
def centres_watch_toggle(watch_id):
    """Activa o desactiva un seguiment. Body: {"active": true/false}."""
    import db as _db
    user_id = _get_session_user(request)
    if not user_id:
        return jsonify({"error": "No autenticat"}), 401
    data = request.get_json(silent=True) or {}
    if "active" not in data:
        return jsonify({"error": "Cal el camp active"}), 400
    active = 1 if data["active"] else 0
    conn = _db.get_db()
    try:
        row = _db.query_one(
            conn, "SELECT id, active FROM centres_watch WHERE id = ? AND user_id = ?", (watch_id, user_id)
        )
        if not row:
            return jsonify({"error": "Seguiment no trobat"}), 404
        # El límit de creació també s'ha de complir en reactivar (vegeu alerts_toggle).
        if active and not row["active"]:
            count = _db.query_one(
                conn, "SELECT COUNT(*) FROM centres_watch WHERE user_id = ? AND active = 1", (user_id,)
            )[0]
            if count >= CENTRES_WATCH_MAX_PER_USER:
                return jsonify({"error": "Màxim 10 seguiments actius per usuari"}), 429
        conn.execute("UPDATE centres_watch SET active = ? WHERE id = ?", (active, watch_id))
        conn.commit()
        updated = _db.query_one(
            conn,
            "SELECT id, oferta_key, oferta_denom, provincia_filter, active, created_at, last_sent_at "
            "FROM centres_watch WHERE id = ?",
            (watch_id,),
        )
        return jsonify(dict(updated)), 200
    finally:
        conn.close()


@app.route("/api/centres-watch/<int:watch_id>/unsubscribe", methods=["GET"])
def centres_watch_unsubscribe(watch_id):
    """Baixa sense login via token a l'URL de l'email."""
    import db as _db
    token_param = request.args.get("token", "")
    if not token_param:
        return jsonify({"error": "Token requerit"}), 400
    stored_token = f"cw_{watch_id}_{token_param}"
    conn = _db.get_db()
    try:
        row = _db.query_one(
            conn,
            "SELECT user_id FROM tokens WHERE token = ? AND type = 'centres_watch_unsubscribe' "
            "AND expires_at > datetime('now')",
            (stored_token,),
        )
        if not row:
            return jsonify({"error": "Token invàlid o caducat"}), 404
        conn.execute(
            "UPDATE centres_watch SET active = 0 WHERE id = ? AND user_id = ?",
            (watch_id, row["user_id"]),
        )
        conn.commit()
        return jsonify({"ok": True, "message": "Seguiment desactivat correctament"}), 200
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Comentaris d'usuaris (Pla 069)
# ---------------------------------------------------------------------------

_FEEDBACK_KINDS = {"error", "idea", "data", "other"}
_FEEDBACK_KIND_LABELS = {"error": "Error", "idea": "Idea", "data": "Dades incorrectes", "other": "Altre"}
_FEEDBACK_MAX_CHARS = 2000
_FEEDBACK_CONTEXT_KEYS = ("path", "query", "lang")
_FEEDBACK_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_FEEDBACK_ANON_LIMIT = 5        # comentaris anònims...
_FEEDBACK_ANON_WINDOW = 3600    # ...per IP i hora

# Límit en memòria: gunicorn corre amb 1 worker (pla 004), així no cal desar IPs a la BD.
_feedback_hits: dict = {}
_feedback_lock = threading.Lock()


def _feedback_now() -> float:
    return time.time()


def _run_in_background(fn) -> None:
    threading.Thread(target=fn, daemon=True).start()


def _client_ip(req) -> str:
    """IP del client. Les capçaleres de nginx només es creuen si la petició ve de loopback."""
    peer = req.remote_addr or ""
    if peer in ("127.0.0.1", "::1"):
        real = req.headers.get("X-Real-IP", "").strip()
        if real:
            return real
        forwarded = req.headers.get("X-Forwarded-For", "")
        if forwarded:
            return forwarded.split(",")[-1].strip()
    return peer


def _feedback_rate_ok(ip: str) -> bool:
    """Registra un intent anònim i diu si és dins del límit."""
    now = _feedback_now()
    with _feedback_lock:
        recent = [t for t in _feedback_hits.get(ip, []) if now - t < _FEEDBACK_ANON_WINDOW]
        if len(recent) >= _FEEDBACK_ANON_LIMIT:
            _feedback_hits[ip] = recent
            return False
        recent.append(now)
        _feedback_hits[ip] = recent
        return True


def _sanitize_feedback_context(raw) -> dict:
    if not isinstance(raw, dict):
        return {}
    return {k: raw[k][:500] for k in _FEEDBACK_CONTEXT_KEYS if isinstance(raw.get(k), str)}


def _feedback_oferta(ref) -> dict | None:
    """Pla 089: el grau d'un comentari ({denominacion, grado, url}), o None si el ref no és
    vàlid o ja no és al catàleg."""
    if not isinstance(ref, str) or not oferta_ref.REF_RE.match(ref):
        return None
    rec = _resolve_oferta(ref=ref)
    if not rec:
        return None
    return {"denominacion": rec.get("denominacion"), "grado": rec.get("grado"),
            "url": grau_page.grau_path(rec["ref"])}


def _feedback_espec(codi) -> dict | None:
    """Pla 098: l'especialitat d'un comentari ({codi, titol}), o None si el codi no és a
    l'índex SEPE ni al del SOC. El títol, amb la correcció del panell si n'hi ha."""
    if not isinstance(codi, str) or not _ESPEC_CODI_RE.match(codi):
        return None
    originals = _titols_originals(codi)
    if not originals:
        return None
    titol = _titol_corregit(codi, originals)
    return {"codi": codi, "titol": titol.get("ca") or titol.get("es") or codi}


def _notify_feedback(email: str, kind: str, message: str, context: dict, oferta: dict | None = None,
                     espec: dict | None = None) -> None:
    """Avís opcional al propietari. Mai bloqueja ni fa fallar el comentari."""
    notify_to = os.environ.get("FEEDBACK_NOTIFY_EMAIL", "").strip()
    if not notify_to:
        return
    page = (context.get("path", "") + context.get("query", "")) or "—"
    grau = (f"Grau: {oferta['denominacion']} (Grado {oferta['grado']})\n{SITE_URL}{oferta['url']}\n"
            if oferta else "")
    if espec:
        grau += f"Especialitat: {espec['codi']} · {espec['titol']}\n"
    body = (f"{email} ha deixat un comentari ({_FEEDBACK_KIND_LABELS.get(kind, kind)}).\n"
            f"Pàgina: {page}\n{grau}\n{message}\n")

    def send():
        try:
            import email_service
            email_service.send_email(notify_to, "Nou comentari a GrausFP", body)
        except Exception as exc:
            logger.warning("No s'ha pogut enviar l'avís de comentari: %s", exc)

    _run_in_background(send)


@app.route("/api/feedback", methods=["POST"])
def feedback_create():
    """Desa un comentari. Anònims: email obligatori, honeypot i límit per IP."""
    import db as _db
    data = request.get_json(silent=True) or {}
    if data.get("website"):  # honeypot: un humà no veu aquest camp
        return jsonify({"ok": True}), 201

    kind = data.get("kind")
    if kind not in _FEEDBACK_KINDS:
        return jsonify({"error": "Tipus de comentari no vàlid"}), 400
    message = data.get("message").strip() if isinstance(data.get("message"), str) else ""
    if not message:
        return jsonify({"error": "Escriu un comentari"}), 400
    if len(message) > _FEEDBACK_MAX_CHARS:
        return jsonify({"error": f"El comentari és massa llarg (màxim {_FEEDBACK_MAX_CHARS} caràcters)"}), 400
    context = _sanitize_feedback_context(data.get("context"))
    # Pla 089: grau sobre el qual es comenta. Un ref invàlid s'ignora; no és motiu per rebutjar res.
    oferta = _feedback_oferta(data.get("ref"))
    ref = data["ref"] if oferta else None
    # Pla 098: o sobre una especialitat (SEPE/SOC). Un codi invàlid també s'ignora.
    espec = _feedback_espec(data.get("espec"))

    user_id = _get_session_user(request)
    conn = _db.get_db()
    try:
        if user_id:
            email = _db.query_one(conn, "SELECT email FROM users WHERE id = ?", (user_id,))["email"]
        else:
            email = (data.get("email") or "").strip().lower() if isinstance(data.get("email"), str) else ""
            if not email or len(email) > 254 or not _FEEDBACK_EMAIL_RE.match(email):
                return jsonify({"error": "Cal un email vàlid"}), 400
            if not _feedback_rate_ok(_client_ip(request)):
                return jsonify({"error": "Massa comentaris. Torna-ho a provar d'aquí a una estona."}), 429
        cur = conn.execute(
            "INSERT INTO feedback (user_id, email, kind, message, context, oferta_ref, espec_codi) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user_id, email, kind, message, json.dumps(context, ensure_ascii=False), ref,
             espec["codi"] if espec else None),
        )
        conn.commit()
        feedback_id = cur.lastrowid
    finally:
        conn.close()

    _notify_feedback(email, kind, message, context, oferta, espec)
    return jsonify({"id": feedback_id}), 201


_FEEDBACK_STATUSES = {"new", "in_progress", "done", "discarded"}
_FEEDBACK_NOTE_MAX_CHARS = 1000
_FEEDBACK_ADMIN_COLUMNS = ("id, user_id, email, kind, message, context, status, admin_note, created_at, "
                           "updated_at, oferta_ref, espec_codi")


def _feedback_row(row) -> dict:
    item = dict(row)
    try:
        item["context"] = json.loads(item["context"] or "{}")
    except ValueError:
        item["context"] = {}
    item["oferta"] = _feedback_oferta(item.get("oferta_ref"))   # Pla 089: grau del comentari, si en té
    item["espec"] = _feedback_espec(item.get("espec_codi"))     # Pla 098: o especialitat
    return item


@app.route("/api/admin/feedback", methods=["GET"])
def admin_feedback_list():
    """Comentaris dels usuaris, més nous primer (màx. 500)."""
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    import db as _db
    conn = _db.get_db()
    try:
        rows = _db.query_all(
            conn,
            f"SELECT {_FEEDBACK_ADMIN_COLUMNS} FROM feedback ORDER BY created_at DESC, id DESC LIMIT 500",
        )
        return jsonify([_feedback_row(r) for r in rows]), 200
    finally:
        conn.close()


@app.route("/api/admin/feedback/<int:feedback_id>", methods=["PATCH"])
def admin_feedback_update(feedback_id):
    """Canvia l'estat i/o la nota interna d'un comentari."""
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    import db as _db
    body = request.get_json(silent=True) or {}
    updates = {}
    if "status" in body:
        if body["status"] not in _FEEDBACK_STATUSES:
            return jsonify({"error": "Estat no vàlid"}), 400
        updates["status"] = body["status"]
    if "admin_note" in body:
        note = body["admin_note"]
        if note is not None and not isinstance(note, str):
            return jsonify({"error": "Nota no vàlida"}), 400
        note = (note or "").strip()
        if len(note) > _FEEDBACK_NOTE_MAX_CHARS:
            return jsonify({"error": f"La nota és massa llarga (màxim {_FEEDBACK_NOTE_MAX_CHARS} caràcters)"}), 400
        updates["admin_note"] = note or None
    conn = _db.get_db()
    try:
        sets = "".join(f"{col} = ?, " for col in updates)  # columnes fixes, no entrada d'usuari
        conn.execute(
            f"UPDATE feedback SET {sets}updated_at = datetime('now') WHERE id = ?",
            (*updates.values(), feedback_id),
        )
        conn.commit()
        row = _db.query_one(conn, f"SELECT {_FEEDBACK_ADMIN_COLUMNS} FROM feedback WHERE id = ?", (feedback_id,))
        if not row:
            return jsonify({"error": "Comentari no trobat"}), 404
        return jsonify(_feedback_row(row)), 200
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Pla 098 — correccions de títol i equivalències de cerca des del panell;
# cerques sense resultat (agregades i anònimes)
# ---------------------------------------------------------------------------

_ESPEC_CODI_RE = re.compile(r"^[A-Za-z0-9]{2,20}$")
_SEARCH_TERM_CA_MAX = 40
_SEARCH_TERM_ES_MAX = 60
_SEARCH_MISS_MAX_CHARS = 80
_SEARCH_MISS_MIN_CHARS = 4
_SEARCH_MISS_RATE_LIMIT = 30       # per IP i hora (en memòria, amb _auth_rate_ok)
_SEARCH_MISS_RATE_WINDOW = 3600
_SEARCH_MISS_MAX_ROWS = 5000       # sostre de la taula: una cerca nova no hi entra si és plena
_SEARCH_MISS_LIST_LIMIT = 200


def _plain_text(value, max_chars: int):
    """(text, error). Text pla d'una línia: espais col·lapsats, sense caràcters de control.
    None (o buit) → (None, None)."""
    if value is None:
        return None, None
    if not isinstance(value, str):
        return None, "Ha de ser text"
    text = " ".join(value.split())
    if any(ord(c) < 32 or ord(c) == 127 for c in text):
        return None, "Caràcters no vàlids"
    if len(text) > max_chars:
        return None, f"Massa llarg (màxim {max_chars} caràcters)"
    return (text or None), None


def _admin_actor(req) -> str:
    """Qui fa el canvi: l'email de l'admin amb sessió o, per a scripts, el token."""
    import db as _db
    user_id = _get_session_user(req)
    if not user_id:
        return "ADMIN_TOKEN"
    conn = _db.get_db()
    try:
        row = _db.query_one(conn, "SELECT email FROM users WHERE id = ?", (user_id,))
        return row["email"] if row else "ADMIN_TOKEN"
    finally:
        conn.close()


def _title_override_row(row) -> dict:
    item = dict(row)
    actual = _titols_originals(item["codi"])
    item["actual_ca"] = actual["ca"] if actual else None
    item["actual_es"] = actual["es"] if actual else None
    item["al_cataleg"] = actual is not None
    # «Ja no cal»: cada idioma corregit ja coincideix amb el que dona la font. No s'esborra sola.
    camps = [(item["titol_ca"], item["actual_ca"]), (item["titol_es"], item["actual_es"])]
    item["ja_no_cal"] = bool(actual) and all(t == a for t, a in camps if t)
    return item


def _bump_title_overrides():
    global _title_overrides_version
    _title_overrides_version += 1


def _bump_search_terms():
    global _search_terms_version
    _search_terms_version += 1


@app.route("/api/admin/title-overrides", methods=["GET"])
def admin_title_overrides_list():
    """Correccions de títol, més recents primer, amb el títol actual de la font."""
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    import db as _db
    conn = _db.get_db()
    try:
        rows = _db.query_all(conn, "SELECT * FROM title_overrides ORDER BY updated_at DESC, codi")
    finally:
        conn.close()
    return jsonify([_title_override_row(r) for r in rows]), 200


@app.route("/api/admin/title-overrides/<codi>", methods=["GET"])
def admin_title_override_get(codi):
    """Títols originals d'una especialitat i la correcció que tingui (per al quadre d'edició)."""
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    import db as _db
    originals = _titols_originals(codi) if _ESPEC_CODI_RE.match(codi) else None
    if not originals:
        return jsonify({"error": "Especialitat no trobada"}), 404
    conn = _db.get_db()
    try:
        row = _db.query_one(conn, "SELECT * FROM title_overrides WHERE codi = ?", (codi,))
    finally:
        conn.close()
    return jsonify({"codi": codi, "original_ca": originals["ca"], "original_es": originals["es"],
                    "override": _title_override_row(row) if row else None}), 200


@app.route("/api/admin/title-overrides/<codi>", methods=["PUT"])
def admin_title_override_put(codi):
    """Desa (o canvia) la correcció d'una especialitat del SEPE o del SOC."""
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    import db as _db
    originals = _titols_originals(codi) if _ESPEC_CODI_RE.match(codi) else None
    if not originals:
        return jsonify({"error": "Especialitat no trobada"}), 404
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "Cos JSON no vàlid"}), 400
    titol_ca, err_ca = _plain_text(body.get("titol_ca"), _TITLE_OVERRIDE_MAX_CHARS)
    titol_es, err_es = _plain_text(body.get("titol_es"), _TITLE_OVERRIDE_MAX_CHARS)
    if err_ca or err_es:
        return jsonify({"error": err_ca or err_es}), 400
    if not titol_ca and not titol_es:
        return jsonify({"error": "Cal un títol en català o en castellà"}), 400
    actor = _admin_actor(request)
    conn = _db.get_db()
    try:
        conn.execute(
            """INSERT INTO title_overrides (codi, titol_ca, titol_es, original_ca, original_es, updated_at, updated_by)
               VALUES (?, ?, ?, ?, ?, datetime('now'), ?)
               ON CONFLICT(codi) DO UPDATE SET titol_ca = excluded.titol_ca, titol_es = excluded.titol_es,
                 original_ca = excluded.original_ca, original_es = excluded.original_es,
                 updated_at = excluded.updated_at, updated_by = excluded.updated_by""",
            (codi, titol_ca, titol_es, originals["ca"] or None, originals["es"] or None, actor),
        )
        conn.commit()
        row = _db.query_one(conn, "SELECT * FROM title_overrides WHERE codi = ?", (codi,))
    finally:
        conn.close()
    _bump_title_overrides()
    return jsonify(_title_override_row(row)), 200


@app.route("/api/admin/title-overrides/<codi>", methods=["DELETE"])
def admin_title_override_delete(codi):
    """Desfà una correcció: torna el títol de la font."""
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    import db as _db
    conn = _db.get_db()
    try:
        deleted = conn.execute("DELETE FROM title_overrides WHERE codi = ?", (codi,)).rowcount
        conn.commit()
    finally:
        conn.close()
    if not deleted:
        return jsonify({"error": "Correcció no trobada"}), 404
    _bump_title_overrides()
    return jsonify({"ok": True}), 200


@app.route("/api/admin/search-terms", methods=["GET"])
def admin_search_terms_list():
    """Equivalències de cerca català → castellà, per ordre alfabètic."""
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    import db as _db
    conn = _db.get_db()
    try:
        rows = _db.query_all(conn, "SELECT ca, es, updated_at FROM search_terms ORDER BY ca")
    finally:
        conn.close()
    return jsonify([dict(r) for r in rows]), 200


@app.route("/api/admin/search-terms/<path:ca>", methods=["PUT"])
def admin_search_term_put(ca):
    """Afegeix o canvia una equivalència. Les dues formes es normalitzen com la cerca
    (minúscules, sense accents); la catalana ha de ser una sola paraula."""
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    import db as _db
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "Cos JSON no vàlid"}), 400
    ca_raw, err_ca = _plain_text(ca, _SEARCH_TERM_CA_MAX)
    es_raw, err_es = _plain_text(body.get("es"), _SEARCH_TERM_ES_MAX)
    if err_ca or err_es:
        return jsonify({"error": err_ca or err_es}), 400
    ca_norm, es_norm = _norm_ocup(ca_raw or ""), _norm_ocup(es_raw or "")
    if len(ca_norm) < 2 or " " in ca_norm:
        return jsonify({"error": "La paraula en català ha de ser una sola paraula (mínim 2 lletres)"}), 400
    if not es_norm:
        return jsonify({"error": "Cal l'equivalència en castellà"}), 400
    conn = _db.get_db()
    try:
        conn.execute(
            """INSERT INTO search_terms (ca, es, updated_at) VALUES (?, ?, datetime('now'))
               ON CONFLICT(ca) DO UPDATE SET es = excluded.es, updated_at = excluded.updated_at""",
            (ca_norm, es_norm),
        )
        conn.commit()
        row = _db.query_one(conn, "SELECT ca, es, updated_at FROM search_terms WHERE ca = ?", (ca_norm,))
    finally:
        conn.close()
    _bump_search_terms()
    return jsonify(dict(row)), 200


@app.route("/api/admin/search-terms/<path:ca>", methods=["DELETE"])
def admin_search_term_delete(ca):
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    import db as _db
    conn = _db.get_db()
    try:
        deleted = conn.execute("DELETE FROM search_terms WHERE ca = ?", (_norm_ocup(ca),)).rowcount
        conn.commit()
    finally:
        conn.close()
    if not deleted:
        return jsonify({"error": "Equivalència no trobada"}), 404
    _bump_search_terms()
    return jsonify({"ok": True}), 200


@app.route("/api/search-miss", methods=["POST"])
def search_miss():
    """Pública: una cerca que no ha donat cap resultat. Només es desa el text normalitzat i
    un comptador (sense IP, usuari ni sessió). El límit per IP és en memòria."""
    import db as _db
    if not _auth_rate_ok("search_miss", _client_ip(request),
                         limit=_SEARCH_MISS_RATE_LIMIT, window=_SEARCH_MISS_RATE_WINDOW):
        return jsonify({"error": "massa_peticions"}), 429
    data = request.get_json(silent=True)
    raw = data.get("q") if isinstance(data, dict) else None
    if not isinstance(raw, str):
        return jsonify({"error": "Falta la cerca"}), 400
    q = _norm_ocup(raw[:500])[:_SEARCH_MISS_MAX_CHARS].strip()
    if len(q) < _SEARCH_MISS_MIN_CHARS or any(ord(c) < 32 or ord(c) == 127 for c in q):
        return jsonify({"error": "Cerca no vàlida"}), 400
    conn = _db.get_db()
    try:
        known = _db.query_one(conn, "SELECT 1 FROM empty_searches WHERE q = ?", (q,))
        if known or _db.query_one(conn, "SELECT COUNT(*) AS n FROM empty_searches")["n"] < _SEARCH_MISS_MAX_ROWS:
            # Només el dia, no l'hora: n'hi ha prou per saber si una cerca és recent.
            conn.execute(
                """INSERT INTO empty_searches (q, n, last_seen) VALUES (?, 1, date('now'))
                   ON CONFLICT(q) DO UPDATE SET n = n + 1, last_seen = excluded.last_seen""",
                (q,),
            )
            conn.commit()
    finally:
        conn.close()
    return "", 204


@app.route("/api/admin/empty-searches", methods=["GET"])
def admin_empty_searches_list():
    """Cerques sense resultat, les més freqüents primer."""
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    import db as _db
    conn = _db.get_db()
    try:
        rows = _db.query_all(
            conn, "SELECT q, n, last_seen FROM empty_searches ORDER BY n DESC, last_seen DESC, q LIMIT ?",
            (_SEARCH_MISS_LIST_LIMIT,))
    finally:
        conn.close()
    return jsonify([dict(r) for r in rows]), 200


@app.route("/api/admin/baixes-sense-equivalencia", methods=["GET"])
def admin_baixes_sense_equivalencia():
    """Pla 115: Grau C retirats del catàleg sense cap equivalència oficial trobada ni revisats."""
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    import baixes_equivalencia
    return jsonify(baixes_equivalencia.list_pending(os.path.dirname(DATA_PATH))), 200


@app.route("/api/admin/baixes-sense-equivalencia/<codi>/revisada", methods=["POST"])
def admin_baixa_revisada(codi):
    """Marca una baixa com a revisada: deixa d'avisar (cap norma no en diu l'equivalència)."""
    if not _check_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    import baixes_equivalencia
    data_dir = os.path.dirname(DATA_PATH)
    if codi not in {p["codi"] for p in baixes_equivalencia.list_pending(data_dir)}:
        return jsonify({"error": "Aquesta baixa no és a la llista."}), 404
    baixes_equivalencia.mark_revisada(data_dir, codi, date.today().isoformat())
    return "", 204


# ---------------------------------------------------------------------------
# Punt d'entrada
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # Debug NOMÉS en desenvolupament explícit: FLASK_DEBUG=1 python app.py
    app.run(debug=os.environ.get("FLASK_DEBUG", "0") == "1", port=5001)
