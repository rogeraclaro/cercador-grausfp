"""
pipeline.py — Orquestrador del pipeline complet: scraping → escriptura atòmica.

Exposa:
  run() -> dict  -- executa el pipeline i retorna un resum estructurat

Decisions aplicades:
  D-01: Fail fast — si qualsevol Grado falla, l'excepció es propaga
  D-02: Tot o res — ofertes.json NO s'escriu si qualsevol Grado falla
  D-08: run() retorna dict estructurat per a la Fase 4 (/api/refresh-status)
  D-09: app.py NO s'ha de tocar; aquest mòdul és independent de Flask

Grados A, B, C: API REST del Buscador de Graus FP (buscador_scraper.py).
  Cookies obtingudes automàticament via bootstrap GET (sense captcha ni config).
Grados D, E: scraping HTML de todofp.es (html_scraper.py).
"""
import json
import logging
import os
import tempfile
import time
from datetime import date

from dotenv import load_dotenv

from oferta_ref import assign_refs
from scrapers.buscador_scraper import parse_buscador_all
from scrapers.families import FAMILY_ALIASES, PREFIX_MAP
from scrapers.plausibility import require_plausible
from scrapers.html_scraper import (
    parse_grado_d_basico,
    parse_grado_d_medio,
    parse_grado_d_superior,
    parse_grado_e,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

HTML_URLS = {
    'D_BASICO':   os.getenv('URL_GRADO_D_BASICO',   'https://www.todofp.es/que-estudiar/grados-d/fp-grado-basico.html'),
    'D_MEDIO':    os.getenv('URL_GRADO_D_MEDIO',    'https://www.todofp.es/que-estudiar/grados-d/grado-medio.html'),
    'D_SUPERIOR': os.getenv('URL_GRADO_D_SUPERIOR', 'https://www.todofp.es/que-estudiar/grados-d/grado-superior.html'),
    'E':          os.getenv('URL_GRADO_E',          'https://www.todofp.es/que-estudiar/grados-e/curso-especializacion.html'),
}

# Path absolut de la sortida — relatiu a la ubicació d'aquest fitxer per funcionar des de qualsevol cwd
DATA_PATH = os.path.normpath(
    os.path.join(os.path.dirname(__file__), '..', 'data', 'ofertes.json')
)


# ---------------------------------------------------------------------------
# Funcions privades
# ---------------------------------------------------------------------------


def _write_atomic(data: list, output_path: str) -> None:
    """
    Escriu JSON de manera atòmica: fitxer temporal al mateix directori + os.replace().

    os.replace() és una operació POSIX rename — atòmica en sistemes Unix.
    Si el disc és ple, NamedTemporaryFile elevarà OSError i el fitxer original roman intacte
    (T-02-06 del threat model).
    """
    dir_path = os.path.dirname(output_path)
    with tempfile.NamedTemporaryFile(
        mode='w', encoding='utf-8', suffix='.json',
        dir=dir_path, delete=False
    ) as tmp:
        json.dump(data, tmp, ensure_ascii=False, indent=2)
        tmp_path = tmp.name
    os.replace(tmp_path, output_path)


class ImplausibleCatalogError(RuntimeError):
    """El catàleg nou ha perdut massa registres d'algun grau: no es publica."""


MIN_GRADO_RATIO = 0.5  # un grau no pot quedar per sota de la meitat del refresc anterior


def check_catalog_plausible(previous_records: list, new_records: list) -> None:
    """
    Atura el refresc si algun grau queda a 0 o perd més de la meitat dels registres.

    Un canvi de marcatge a todofp fa que un scraper retorni [] sense cap error; sense
    aquest control se sobreescriuria ofertes.json i sortirien correus de baixes.
    Sense catàleg anterior (primer refresc) no hi ha res a comparar.
    REFRESH_ALLOW_DROP=1 al .env el desactiva per a un canvi real del ministeri.
    """
    if os.environ.get('REFRESH_ALLOW_DROP') == '1':
        return
    before: dict = {}
    after: dict = {}
    for counts, records in ((before, previous_records), (after, new_records)):
        for record in records:
            counts[record.get('grado')] = counts.get(record.get('grado'), 0) + 1
    dropped = [
        f"{grado}: {n_before} → {after.get(grado, 0)}"
        for grado, n_before in sorted(before.items(), key=lambda kv: str(kv[0]))
        if after.get(grado, 0) < n_before * MIN_GRADO_RATIO
    ]
    if dropped:
        raise ImplausibleCatalogError(
            "Catàleg no plausible, es conserva l'anterior (" + "; ".join(dropped) + ")"
        )


def publish_catalog(previous_records: list, new_records: list, previous_date: str | None,
                    today: str) -> str | None:
    """
    Escriu ofertes.json si el catàleg és plausible (si no, ImplausibleCatalogError i no
    s'escriu res, tampoc el registre de retirats). Després, Pla 108: anota a
    graus_retirats.json els ref que han desaparegut i treu els que han tornat. Aquest
    pas no és fatal: torna el text de l'avís per a l'admin si falla, None si no.
    """
    check_catalog_plausible(previous_records, new_records)
    _write_atomic(new_records, DATA_PATH)
    if not previous_records:
        return None
    try:
        import graus_retirats
        path = os.path.join(os.path.dirname(DATA_PATH), 'graus_retirats.json')
        n_nous, n_tornats = graus_retirats.record_refresh(
            previous_records, new_records, previous_date or today, today, path=path)
        logger.info("pipeline: graus_retirats.json (%d retirats nous, %d tornats)", n_nous, n_tornats)
    except Exception as exc:
        logger.warning("pipeline: graus_retirats.json no actualitzat (no fatal): %s", exc)
        return f"graus_retirats.json no actualitzat: {exc}"
    return None


# d_modulos.json i ce_acces.json van per id de registre, i els id es reassignen a cada refresc.
# Si el seu scraper falla, el fitxer anterior es conserva traduint-ne els id per ficha_url
# (única per a cada D i E); si no, els id vells apuntarien a uns altres cicles.

def id_remap_by_ficha(old_records: list, new_records: list) -> dict:
    """id vell → id nou dels registres D i E, lligats per ficha_url."""
    new_by_url = {r['ficha_url']: r['id'] for r in new_records
                  if r.get('grado') in ('D', 'E') and r.get('ficha_url')}
    return {r['id']: new_by_url[r['ficha_url']] for r in old_records
            if r.get('grado') in ('D', 'E') and r.get('ficha_url') in new_by_url}


def remap_d_modulos(index: dict, remap: dict) -> dict:
    return {str(remap[int(k)]): v for k, v in index.items() if int(k) in remap}


def remap_ce_acces(index: dict, remap: dict) -> dict:
    return {str(remap[int(k)]): {**v, 'd_ids': [remap[d] for d in v['d_ids'] if d in remap]}
            for k, v in index.items() if int(k) in remap}


def _keep_previous_remapped(path: str, remap_fn, remap: dict) -> str:
    """Reescriu el fitxer anterior amb els id nous. Retorna el text de l'avís per a l'admin."""
    name = os.path.basename(path)
    try:
        with open(path, encoding='utf-8') as fh:
            old_index = json.load(fh)
    except (OSError, ValueError):
        return f"{name} no actualitzat i sense versió anterior utilitzable"
    new_index = remap_fn(old_index, remap)
    _write_atomic(new_index, path)
    return (f"{name} no actualitzat: es conserva l'anterior amb els id d'aquest refresc "
            f"({len(new_index)} de {len(old_index)} entrades)")


# ---------------------------------------------------------------------------
# Pla 059 — historial i avís d'admin del snapshot FPO (SOC)
# ---------------------------------------------------------------------------

_SOC_ALERT_INTERVAL = 24 * 3600  # 1 avís per dia com a màxim


def _read_json_or(path: str, default):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return default


def _soc_diff_entry(prev_cursos: list, curr_cursos: list, *, ok: bool,
                    error: str | None = None, font: str = 'soc') -> dict:
    prev_ids = {c.get('idCurs') for c in (prev_cursos or []) if isinstance(c, dict)}
    curr_ids = {c.get('idCurs') for c in (curr_cursos or []) if isinstance(c, dict)}
    return {
        'ts': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'font': font,
        'ok': ok,
        'error': error,
        'n_cursos': len(curr_cursos or []),
        'n_afegits': len(curr_ids - prev_ids) if ok else 0,
        'n_retirats': len(prev_ids - curr_ids) if ok else 0,
    }


def _soc_history_append(data_dir: str, entry: dict) -> None:
    """Insereix una entrada a data/soc_refresh_history.json (fail-soft)."""
    path = os.path.join(data_dir, 'soc_refresh_history.json')
    hist = _read_json_or(path, [])
    if not isinstance(hist, list):
        hist = []
    hist.insert(0, entry)
    try:
        _write_atomic(hist, path)
    except OSError as exc:
        logger.warning("pipeline: no s'ha pogut escriure soc_refresh_history.json: %s", exc)


def notify_admin(data_dir: str, subject: str, body: str, *, stamp_name: str,
                 interval: float = _SOC_ALERT_INTERVAL) -> None:
    """Correu a l'admin, com a molt un cada `interval` segons per segell (fitxer `stamp_name`)."""
    stamp_path = os.path.join(data_dir, stamp_name)
    last = _read_json_or(stamp_path, {}) or {}
    if time.time() - float(last.get('ts', 0)) < interval:
        return
    try:
        import email_service
        to = os.environ.get('ADMIN_ALERT_EMAIL') or os.environ.get('EMAIL_FROM', 'noreply@grausfp.es')
        email_service.send_email(to, subject, body)
    except Exception as send_exc:  # no bloquejar el pipeline si l'email falla
        logger.warning("pipeline: no s'ha pogut avisar l'admin (%s): %s", subject, send_exc)
    try:
        _write_atomic({'ts': time.time()}, stamp_path)
    except OSError:
        pass


def _notify_admin_soc_failure(data_dir: str, exc: Exception, *, source: str = 'SOC',
                              stamp_name: str = 'last_soc_alert.json') -> None:
    """Avisa l'admin per email que el snapshot FPO ha fallat (rate-limit 24 h per font)."""
    notify_admin(
        data_dir,
        f'Snapshot FPO ({source}) ha fallat',
        f"El snapshot de cursos FPO ({source}) ha fallat.\n\n{exc!r}\n\n"
        f"Hora (UTC): {time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())}",
        stamp_name=stamp_name,
    )


def refresh_ext_cursos(data_dir: str) -> dict:
    """PIMEC, Foment, Cecot i CCOO -> ext_cursos.json (Plans 062, 066).

    Cada font és independent i no fatal: si falla o cau a menys de la meitat, es
    conserva el snapshot anterior d'aquesta font, s'anota l'error a l'historial i
    s'avisa l'admin. Retorna {font: n_cursos del snapshot resultant}.
    """
    from scrapers import ccoo_scraper, cecot_scraper, ext_cursos, foment_scraper, pimec_scraper

    prev = _read_json_or(os.path.join(data_dir, ext_cursos.EXT_FILE), [])
    if not isinstance(prev, list):
        prev = []
    cursos = list(prev)
    fonts = (('pimec', pimec_scraper.build_pimec_cursos),
             ('foment', foment_scraper.build_foment_cursos),
             ('cecot', cecot_scraper.build_cecot_cursos),
             ('ccoo', ccoo_scraper.build_ccoo_cursos))
    for font, build in fonts:
        prev_font = [c for c in prev if c.get('font') == font]
        try:
            fresh = build()
            if not ext_cursos.is_plausible(prev_font, fresh):
                raise ValueError(f'{font}: {len(fresh)} cursos (abans {len(prev_font)}); '
                                 'es conserva el snapshot anterior')
            cursos = [c for c in cursos if c.get('font') != font] + fresh
            _soc_history_append(data_dir, _soc_diff_entry(prev_font, fresh, ok=True, font=font))
        except Exception as exc:
            logger.warning("pipeline: refresc de %s ha fallat (no fatal): %s", font, exc)
            _soc_history_append(data_dir, _soc_diff_entry([], [], ok=False, error=repr(exc), font=font))
            _notify_admin_soc_failure(data_dir, exc, source=font.upper(),
                                      stamp_name=f'last_{font}_alert.json')
    ext_cursos.write_ext(cursos, data_dir)
    return {f: sum(1 for c in cursos if c.get('font') == f) for f, _ in fonts}


# --- Pla 086: alertes de cursos FPO nous. Un sol punt d'entrada per al refresc setmanal
# (run) i per al manual (app._run_fpo_refresh): snapshot abans, avís després. ---

def fpo_snapshot(data_dir: str) -> list:
    """Tots els cursos FPO que hi ha ara als fitxers (SOC + externs)."""
    from scrapers import ext_cursos
    cursos = []
    for name in ('soc_cursos.json', ext_cursos.EXT_FILE):
        data = _read_json_or(os.path.join(data_dir, name), [])
        if isinstance(data, list):
            cursos.extend(c for c in data if isinstance(c, dict))
    return cursos


def fpo_new_courses(prev: list, curr: list) -> list:
    """Cursos de `curr` que no eren a `prev` (per idCurs), font per font.

    Una font sense cap curs a `prev` no en dona cap de nou: és el primer refresc o s'ha
    perdut el fitxer, i tots semblarien nous. Una font que ha fallat conserva el snapshot
    anterior, de manera que tampoc en dona cap.
    """
    def _font(c):
        return c.get('font') or 'soc'

    prev_ids: dict = {}
    for c in prev or []:
        prev_ids.setdefault(_font(c), set()).add(c.get('idCurs'))
    return [c for c in curr or []
            if _font(c) in prev_ids and c.get('idCurs') not in prev_ids[_font(c)]]


def notify_fpo_new_courses(data_dir: str, before: list) -> int:
    """Avisa les alertes d'FPO dels cursos apareguts des del snapshot `before`. No fatal."""
    try:
        nous = fpo_new_courses(before, fpo_snapshot(data_dir))
        if not nous:
            return 0
        import fpo_alerts_service
        families = {}
        for e in _read_json_or(os.path.join(data_dir, 'soc_especs.json'), []) or []:
            f = (e.get('familia') or {}) if isinstance(e, dict) else {}
            if f.get('codi'):
                families.setdefault(f['codi'], f.get('desc') or {'ca': f['codi'], 'es': f['codi']})
        site_url = os.environ.get('SITE_URL', 'https://grausfp.es').rstrip('/')
        sent = fpo_alerts_service.dispatch(nous, base_url=os.environ.get('BASE_URL') or site_url,
                                           families=families, site_url=site_url)
        logger.info("pipeline: %d cursos FPO nous, %d correus d'alerta enviats", len(nous), sent)
        return sent
    except Exception as exc:
        logger.warning("pipeline: les alertes de cursos FPO han fallat (no fatal): %s", exc)
        return 0


def notify_sepe_entity_alerts(data_dir: str) -> int:
    """Avisa les alertes d'entitats SEPE autoritzades noves (Pla 102). No fatal."""
    try:
        import sepe_entity_alerts_service
        site_url = os.environ.get('SITE_URL', 'https://grausfp.es').rstrip('/')
        sent = sepe_entity_alerts_service.check_new_entities(
            data_dir, base_url=os.environ.get('BASE_URL') or site_url, site_url=site_url)
        logger.info("pipeline: %d correus d'alerta d'entitats SEPE enviats", sent)
        return sent
    except Exception as exc:
        logger.warning("pipeline: les alertes d'entitats SEPE han fallat (no fatal): %s", exc)
        return 0


def _read_previous_sepe(path: str) -> tuple[list, float | None]:
    """Rows and mtime of the catalogue about to be replaced ([], None if there is none)."""
    try:
        with open(path, encoding='utf-8') as f:
            rows = json.load(f)
        return (rows if isinstance(rows, list) else []), os.path.getmtime(path)
    except (OSError, ValueError):
        return [], None


def _record_sepe_retirades(data_dir: str, old_rows: list, new_rows: list, old_mtime: float | None) -> None:
    """Pla 101: specialties that leave the catalogue keep their page for a while. Not fatal."""
    import sepe_retirades
    try:
        path = os.path.join(data_dir, sepe_retirades.REGISTRY_FILE)
        vist = date.fromtimestamp(old_mtime).isoformat() if old_mtime else None
        before = sepe_retirades.load(path)
        after = sepe_retirades.update(before, old_rows, new_rows, vist, date.today())
        if after != before:
            sepe_retirades.write(path, after)
            logger.info("pipeline: %d especialitats SEPE retirades registrades (%d noves)",
                        len(after), len(set(after) - set(before)))
    except Exception as exc:
        logger.warning("pipeline: registre d'especialitats SEPE retirades ha fallat (no fatal): %s", exc)


def refresh_sepe_especs(data_dir: str, *, max_age_days: int = 7) -> int | None:
    """Catàleg d'especialitats del SEPE -> sepe_especs.json (Pla 081).

    El catàleg canvia poc: només es refresca si el fitxer falta o té més de
    `max_age_days` dies. No fatal: si falla, es conserva el JSON anterior (el
    write valida abans de substituir) i s'avisa l'admin. Retorna el nombre
    d'especialitats escrites, o None si s'ha saltat o ha fallat.
    """
    path = os.path.join(data_dir, 'sepe_especs.json')
    try:
        if time.time() - os.path.getmtime(path) < max_age_days * 86400:
            return None
    except OSError:
        pass  # no existeix: toca refrescar
    try:
        from scrapers import sepe_scraper
        rows = sepe_scraper.build_sepe_data()
        old_rows, old_mtime = _read_previous_sepe(path)
        sepe_scraper.write_sepe_data(rows, data_dir)
        logger.info("pipeline: sepe_especs.json escrit (%d especialitats)", len(rows))
        if old_rows:
            _record_sepe_retirades(data_dir, old_rows, rows, old_mtime)
        return len(rows)
    except Exception as exc:
        logger.warning("pipeline: refresc del catàleg SEPE ha fallat (no fatal): %s", exc)
        _notify_admin_soc_failure(data_dir, exc, source='SEPE',
                                  stamp_name='last_sepe_alert.json')
        return None


def refresh_fundae_cursos(data_dir: str) -> int | None:
    """Open state-wide subsidised courses (Fundae) -> fundae_cursos.json (Pla 110).

    One GET per weekly refresh. Not fatal: if it fails, the previous file is kept (the write
    validates before replacing) and the admin is e-mailed. Returns the number of courses
    written, or None if it failed.
    """
    try:
        from scrapers import fundae_scraper
        data = fundae_scraper.build_fundae_data()
        fundae_scraper.write_fundae_data(data, data_dir)
        n = sum(len(v) for v in data['cursos'].values())
        logger.info("pipeline: fundae_cursos.json escrit (%d cursos, %d especialitats)", n, len(data['cursos']))
        return n
    except Exception as exc:
        logger.warning("pipeline: refresc dels cursos de Fundae ha fallat (no fatal): %s", exc)
        _notify_admin_soc_failure(data_dir, exc, source='Fundae',
                                  stamp_name='last_fundae_alert.json')
        return None


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------


def run(on_progress=None) -> dict:
    """
    Executa el pipeline complet per Grados A, B, C, D i E.

    on_progress(phase: str) — callback opcional cridat a l'inici de cada fase
    (Buscador A/B/C, cada bloc HTML de D/E, enriquiment de certificats). Mai
    ha de trencar el pipeline si falla, per això els errors s'ignoren.

    Comportament:
    - Grados A/B/C: crida parse_grado() de buscador_scraper (API REST, 9 crides)
    - Grados D/E: scraping HTML de todofp.es
    - Afegeix 'grado' i 'id' (seqüencial 1-based) a cada registre
    - Si qualsevol Grado falla → excepció propagada, ofertes.json NO s'escriu (D-02)
    - Si tots els Grados s'extreuen → escriu ofertes.json de forma atòmica

    Retorna dict estructurat per a la Fase 4 (/api/refresh-status):
    {
        "total": int,
        "by_grado": {"A": int, "B": int, "C": int, "D": int, "E": int},
        "errors": [],
        "warnings": [str],  # avisos no fatals (p. ex. títols E no lligats, Pla 074)
        "duration_seconds": float,
    }
    """
    # Recarrega .env a cada run perquè canvis de configuració (p. ex. URLs
    # dels Grados D/E) prenguin efecte sense reiniciar el servei.
    load_dotenv(override=True)

    start = time.time()

    def _report(phase: str) -> None:
        if on_progress:
            try:
                on_progress(phase)
            except Exception:
                pass

    all_records: list = []
    by_grado: dict = {}
    warnings: list = []  # avisos no fatals per a l'estat del refresc (admin)

    # Una sola Session compartida per A/B/C — todofp.es rota JSESSIONID a cada
    # resposta i la Session propaga les cookies actualitzades (D-Phase6 fix).
    _report('Buscador Graus A/B/C')
    buscador_data = parse_buscador_all()
    for grado_letter in ['A', 'B', 'C']:
        records = buscador_data[grado_letter]
        for r in records:
            r['grado'] = grado_letter
        by_grado[grado_letter] = len(records)
        all_records.extend(records)

    # -----------------------------------------------------------------------
    # Bloc HTML: Grados D (Basico/Medio/Superior) i E
    # Ordre D-03: IDs seqüencials A → B → C → D → E (garantit per l'ordre d'aquest
    # bloc DESPRÉS del loop PDF i ABANS de l'enumerate d'IDs).
    # Fail fast D-01: qualsevol excepció de parse_grado_* propaga i _write_atomic
    # NO es crida (ofertes.json roman intacte).
    # -----------------------------------------------------------------------
    html_parsers = [
        (HTML_URLS['D_BASICO'],   parse_grado_d_basico,   'D', 'Grau D bàsic'),
        (HTML_URLS['D_MEDIO'],    parse_grado_d_medio,    'D', 'Grau D mitjà'),
        (HTML_URLS['D_SUPERIOR'], parse_grado_d_superior, 'D', 'Grau D superior'),
        (HTML_URLS['E'],          parse_grado_e,          'E', 'Grau E'),
    ]

    html_by_grado: dict = {'D': 0, 'E': 0}
    for url, parser_fn, grado_letter, label in html_parsers:
        _report(label)
        records = parser_fn(url)  # fail fast: excepció propagada (D-01)
        for r in records:
            r['grado'] = grado_letter
        html_by_grado[grado_letter] += len(records)
        all_records.extend(records)

    by_grado['D'] = html_by_grado['D']
    by_grado['E'] = html_by_grado['E']

    # Enriquiment Grado C LOE (plan_antiguo=True) amb dades del buscador de certificats
    _report('Enriquiment certificats (Grau C pla antic)')
    try:
        from scrapers.certificados_scraper import fetch_all as fetch_certificados, enrich_record
        cert_data = fetch_certificados()
        for record in all_records:
            if record.get('grado') == 'C' and record.get('plan_antiguo'):
                enrichment = cert_data.get(record['codigo'])
                if enrichment:
                    record.update(enrich_record(record, enrichment))
        logger.info("Enriquiment Grado C: %d certificats processats", len(cert_data))

        # --- F5: Ciclos FP (C→D) ---
        try:
            from scrapers.certificados_scraper import build_ciclos_index
            ciclos_index = build_ciclos_index(cert_data, all_records=all_records)
            ciclos_path = os.path.join(os.path.dirname(DATA_PATH), 'ciclos_fp.json')
            _write_atomic(ciclos_index, ciclos_path)
            logger.info("pipeline: ciclos_fp.json escrit (%d entrades)", len(ciclos_index))
        except Exception as exc:
            logger.warning("pipeline: build_ciclos_index ha fallat (no fatal): %s", exc)

    except Exception as exc:
        logger.warning("Enriquiment Grado C fallat (continua sense dades extra): %s", exc)

    # Normalitza noms de família per garantir unicitat entre fonts (A–E).
    for record in all_records:
        record['familia'] = FAMILY_ALIASES.get(record['familia'], record['familia'])

    # Detecta famílies desconegudes (no al catàleg canònic).
    _known = set(PREFIX_MAP.values())
    _unknown = {r['familia'] for r in all_records if r['familia'] not in _known}
    for fam in sorted(_unknown):
        logger.warning("Família nova detectada al refresh: %r — afegeix-la a FAMILY_ALIASES o PREFIX_MAP", fam)

    # Afegir id seqüencial 1-based
    for i, record in enumerate(all_records, start=1):
        record['id'] = i

    # Pla 076: clau estable (favorits, enllaços, centres). Fail fast si n'hi ha de
    # repetits: ofertes.json no s'escriu.
    assign_refs(all_records)

    # Catàleg anterior: per traduir els id dels fitxers per id si el seu scraper falla.
    try:
        with open(DATA_PATH, encoding='utf-8') as fh:
            previous_records = json.load(fh)
        previous_date = date.fromtimestamp(os.path.getmtime(DATA_PATH)).isoformat()
    except (OSError, ValueError):
        previous_records, previous_date = [], None
    id_remap = id_remap_by_ficha(previous_records, all_records)

    retired_warning = publish_catalog(previous_records, all_records, previous_date,
                                      date.today().isoformat())
    if retired_warning:
        warnings.append(retired_warning)

    # --- Pla 057: relació B→C LOMLOE via fitxes todofp (no fatal) ---
    # Es fa just després d'escriure ofertes.json perquè els ficha_id acaben de
    # refrescar-se (canvien a cada refresc) i perquè triga ~10–16 min: les
    # ofertes ja són fresques encara que això falli o s'aturi.
    _report('Relació B→C LOMLOE (fitxes todofp)')
    try:
        from scrapers.bc_lomloe_scraper import (build_bc_lomloe, write_bc_lomloe, write_c_ecp,
                                                write_c_modulos)
        c_modulos: dict = {}
        c_ecp: dict = {}
        bc_lomloe = build_bc_lomloe(
            all_records,
            on_progress=lambda phase, i, n: _report(f'{phase} {i}/{n}'),
            modulos_out=c_modulos,
            ecp_out=c_ecp,
        )
        bc_lomloe_path = os.path.join(os.path.dirname(DATA_PATH), 'bc_lomloe.json')
        write_bc_lomloe(bc_lomloe, bc_lomloe_path)
        logger.info("pipeline: bc_lomloe.json escrit (%d certificats C)", len(bc_lomloe))
        # Pla 078: tots els mòduls de cada C (també els sense Grau B), mateixa passada.
        write_c_modulos(c_modulos, os.path.join(os.path.dirname(DATA_PATH), 'c_modulos.json'))
        logger.info("pipeline: c_modulos.json escrit (%d certificats C)", len(c_modulos))
        # Pla 106: estàndards de competència de cada C (cerca per UC), mateixa passada.
        write_c_ecp(c_ecp, os.path.join(os.path.dirname(DATA_PATH), 'c_ecp.json'))
        logger.info("pipeline: c_ecp.json escrit (%d certificats C)", len(c_ecp))
    except Exception as exc:
        logger.warning("pipeline: build_bc_lomloe ha fallat (no fatal): %s", exc)

    # --- Pla 058: mòduls de cada cicle D via fitxes todofp (no fatal) ---
    _report('Mòduls dels cicles D (fitxes todofp)')
    try:
        from scrapers.d_modulos_scraper import build_d_modulos, write_d_modulos
        d_modulos = build_d_modulos(
            all_records,
            on_progress=lambda phase, i, n: _report(f'{phase} {i}/{n}'),
        )
        _d_path = os.path.join(os.path.dirname(DATA_PATH), 'd_modulos.json')
        require_plausible(_d_path, len(d_modulos), 'd_modulos.json')   # Pla 111
        write_d_modulos(d_modulos, _d_path)
        logger.info("pipeline: d_modulos.json escrit (%d cicles D)", len(d_modulos))
    except Exception as exc:
        logger.warning("pipeline: build_d_modulos ha fallat (no fatal): %s", exc)
        warnings.append(_keep_previous_remapped(
            os.path.join(os.path.dirname(DATA_PATH), 'd_modulos.json'), remap_d_modulos, id_remap
        ) + f": {exc}")

    # --- Pla 068: contingut (ECP + RA) de cada fitxa B via todofp (no fatal) ---
    # Com el bloc 057, necessita els ficha_id acabats de refrescar (~15 min, 4 fils).
    _report('Contingut fitxes B (fitxes todofp)')
    try:
        from scrapers.b_contingut_scraper import build_b_contingut, write_b_contingut
        b_contingut = build_b_contingut(
            all_records,
            on_progress=lambda phase, i, n: _report(f'{phase} {i}/{n}'),
        )
        _b_path = os.path.join(os.path.dirname(DATA_PATH), 'b_contingut.json')
        require_plausible(_b_path, len(b_contingut), 'b_contingut.json')   # Pla 111
        write_b_contingut(b_contingut, _b_path)
        logger.info("pipeline: b_contingut.json escrit (%d fitxes B)", len(b_contingut))
    except Exception as exc:
        logger.warning("pipeline: build_b_contingut ha fallat (no fatal): %s", exc)
        warnings.append(f"b_contingut.json no actualitzat: es conserva l'anterior: {exc}")

    # --- Ampliació 068: pares reals dels A LOE via les seves fitxes (no fatal) ---
    # La fitxa de l'A no porta el seu codi: només és fiable amb ficha_id acabats de refrescar.
    _report('Pares dels Graus A LOE (fitxes todofp)')
    try:
        from scrapers.b_contingut_scraper import build_a_loe_pares, write_a_loe_pares
        a_loe_pares = build_a_loe_pares(
            all_records,
            on_progress=lambda phase, i, n: _report(f'{phase} {i}/{n}'),
        )
        write_a_loe_pares(a_loe_pares, os.path.join(os.path.dirname(DATA_PATH), 'a_loe_pares.json'))
        logger.info("pipeline: a_loe_pares.json escrit (%d A LOE)", len(a_loe_pares))
    except Exception as exc:
        logger.warning("pipeline: build_a_loe_pares ha fallat (no fatal): %s", exc)

    # --- Pla 074: requisits d'accés dels cursos E (relació D→E) via todofp (no fatal) ---
    # Va amb els id acabats d'assignar (ce_acces.json és per id d'E i de D).
    # Si falla, es conserva el fitxer anterior. Els títols no lligats s'avisen a l'admin.
    _report("Requisits d'accés dels cursos E (fitxes todofp)")
    try:
        from scrapers.ce_acces_scraper import build_ce_acces, unmatched_warnings, write_ce_acces
        ce_acces = build_ce_acces(
            all_records,
            on_progress=lambda phase, i, n: _report(f'{phase} {i}/{n}'),
        )
        write_ce_acces(ce_acces, os.path.join(os.path.dirname(DATA_PATH), 'ce_acces.json'))
        warnings.extend(unmatched_warnings(ce_acces, all_records))
        logger.info("pipeline: ce_acces.json escrit (%d cursos E)", len(ce_acces))
    except Exception as exc:
        logger.warning("pipeline: build_ce_acces ha fallat (no fatal): %s", exc)
        warnings.append(_keep_previous_remapped(
            os.path.join(os.path.dirname(DATA_PATH), 'ce_acces.json'), remap_ce_acces, id_remap
        ) + f": {exc}")

    # --- Pla 059: cursos FPO del SOC (Catalunya) via Algolia (no fatal) ---
    _report('Cursos FPO (SOC Catalunya)')
    _fpo_before = fpo_snapshot(os.path.dirname(DATA_PATH))
    try:
        from scrapers.soc_scraper import build_soc_data, write_soc_data
        _soc_dir = os.path.dirname(DATA_PATH)
        _prev_cursos = _read_json_or(os.path.join(_soc_dir, 'soc_cursos.json'), [])
        soc = build_soc_data()
        write_soc_data(soc, _soc_dir)
        logger.info("pipeline: soc_*.json escrit (%d cursos, %d especialitats, %d centres)",
                    len(soc['cursos']), len(soc['especs']), len(soc['centres']))
        _soc_history_append(_soc_dir, _soc_diff_entry(_prev_cursos, soc['cursos'], ok=True))
    except Exception as exc:
        logger.warning("pipeline: build_soc_data ha fallat (no fatal): %s", exc)
        _soc_dir = os.path.dirname(DATA_PATH)
        _soc_history_append(_soc_dir, _soc_diff_entry([], [], ok=False, error=repr(exc)))
        _notify_admin_soc_failure(_soc_dir, exc)

    # --- Pla 081: catàleg d'especialitats del SEPE (setmanal, no fatal) ---
    _report("Catàleg d'especialitats (SEPE)")
    refresh_sepe_especs(os.path.dirname(DATA_PATH))

    # --- Pla 110: cursos subvencionats oberts de tot l'Estat (Fundae; setmanal, no fatal) ---
    _report('Cursos subvencionats (Fundae)')
    refresh_fundae_cursos(os.path.dirname(DATA_PATH))

    # --- Pla 102: entitats SEPE noves per a les alertes (setmanal, no fatal) ---
    _report("Alertes d'entitats (SEPE)")
    notify_sepe_entity_alerts(os.path.dirname(DATA_PATH))

    # --- Pla 062: cursos FPO de PIMEC i Foment (no fatal; cada font és independent) ---
    _report('Cursos FPO (PIMEC i Foment)')
    try:
        refresh_ext_cursos(os.path.dirname(DATA_PATH))
    except Exception as exc:
        logger.warning("pipeline: refresh_ext_cursos ha fallat (no fatal): %s", exc)
    notify_fpo_new_courses(os.path.dirname(DATA_PATH), _fpo_before)

    # --- Pla 115: equivalències oficials de les baixes de C noves (BOE; no fatal) ---
    # Al final: el catàleg ja és escrit. La primera cerca pot trigar ~20 min; després, memòria cau.
    _report('Equivalències de les baixes (BOE)')
    try:
        import baixes_equivalencia
        equiv_warning = baixes_equivalencia.after_refresh(all_records, os.path.dirname(DATA_PATH),
                                                          date.today())
        if equiv_warning:
            warnings.append(equiv_warning)
    except Exception as exc:
        logger.warning("pipeline: equivalències de les baixes (no fatal): %s", exc)
        warnings.append(f"Equivalències de les baixes: {exc}")

    families = sorted({r['familia'] for r in all_records if r['familia'] != 'Desconeguda'})
    denominacions = sorted({r['denominacion'] for r in all_records if r.get('denominacion')})
    denominacions_by_grado = {
        g: sorted({r['denominacion'] for r in all_records if r.get('grado') == g and r.get('denominacion')})
        for g in ['A', 'B', 'C', 'D', 'E']
    }

    meta_by_grado = {
        g: [
            {"denominacio": r["denominacion"], "familia": r["familia"], "nivel": r["nivel"]}
            for r in all_records
            if r.get("grado") == g and r.get("denominacion")
        ]
        for g in ["A", "B", "C", "D", "E"]
    }

    return {
        "total": len(all_records),
        "by_grado": by_grado,
        "families": families,
        "denominacions": denominacions,
        "denominacions_by_grado": denominacions_by_grado,
        "meta_by_grado": meta_by_grado,           # NOU — per a F3 alertes
        "errors": [],
        "warnings": warnings,
        "unknown_families": sorted(_unknown),
        "duration_seconds": round(time.time() - start, 2),
    }
