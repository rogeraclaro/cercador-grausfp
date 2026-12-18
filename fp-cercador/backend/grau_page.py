"""
grau_page.py — Pàgines públiques per grau i família, sitemap i robots (Pla 077).

Funcions pures: reben el registre (o la llista de registres) i les dades ja
carregades i retornen text. La càrrega dels índexs i la memòria cau són a app.py.

El contingut és en castellà (decisió del propietari, 2026-10-26): és l'idioma en
què busca la gent de tot Espanya. La barra superior i el peu els tradueix
i18n.js com a la resta del web.

Seguretat: tot text que ve de les dades passa per _e() (html.escape) o, dins el
JSON-LD, per _json_ld() (sense <, > ni & literals). Les adreces es construeixen
amb quote() i també s'escapen. Mai s'hi posa el nom d'un centre (la llista viu al
cercador) ni l'enllaç directe a la fitxa oficial (només aquest té tanca de login).
"""
import html
import json
from urllib.parse import quote

# Versions dels recursos compartits: les mateixes que a les subpàgines (fonts.html).
I18N_VERSION = '20261229'   # same ?v= as the static pages
AUTH_VERSION = '20261211'   # same ?v= as the static pages' auth.js
SITE_CSS_VERSION = '7'
FOOTER_VERSION = '4'
TOPBAR_VERSION = '1'
FEEDBACK_VERSION = '8'
SHARE_VERSION = '1'

# Sister site with the accredited-centres search (same host as the topbar link).
CENTRES_URL = 'https://centres.grausfp.es'

STATIC_PAGES = ['/', '/per-que-grausfp.html', '/com-funciona.html', '/fonts.html', '/observatori.html',
                '/historial.html', '/que-em-falta.html', '/families']

GRADOS = ('A', 'B', 'C', 'D', 'E')

GRADO_NOM = {
    'A': 'Acreditación parcial de competencia',
    'B': 'Certificado de competencia',
    'C': 'Certificado profesional',
    'D': 'Ciclo formativo',
    'E': 'Curso de especialización',
}

GRADO_NOM_PLURAL = {
    'A': 'Acreditaciones parciales de competencia',
    'B': 'Certificados de competencia',
    'C': 'Certificados profesionales',
    'D': 'Ciclos formativos',
    'E': 'Cursos de especialización',
}

# Mateixa explicació que a per-que-grausfp.html (perque.grau.*) i a la Llei Orgànica 3/2022.
GRADO_TEXT = {
    'A': ('Un Grado A es una acreditación parcial de competencia: una formación corta que '
          'acredita una parte concreta de una competencia profesional. Varios Grados A forman '
          'un Grado B (certificado de competencia), así que se pueden ir sumando hasta completarlo.'),
    'B': ('Un Grado B es un certificado de competencia: acredita una competencia profesional '
          'completa. Se puede cursar de una vez o sumando los Grados A que lo forman, y a su vez '
          'forma parte de uno o varios certificados profesionales (Grado C).'),
    'C': ('Un Grado C es un certificado profesional: reúne varios certificados de competencia '
          '(Grado B) y prepara para trabajar en una ocupación concreta. Los módulos que comparte '
          'con un ciclo formativo (Grado D) se pueden convalidar si después quieres seguir estudiando.'),
    'D': ('Un Grado D es un ciclo formativo de grado básico, medio o superior. Conduce a un título '
          'oficial (Técnico Básico, Técnico o Técnico Superior) e incluye formación en empresa.'),
    'E': ('Un Grado E es un curso de especialización: complementa un ciclo formativo de grado medio '
          'o superior y profundiza en un campo concreto. Para acceder hace falta un título de '
          'Formación Profesional relacionado.'),
}

PLAN_ANTIGUO_TEXT = ('Es del plan antiguo, anterior a la Ley Orgánica 3/2022. Sigue vigente hasta '
                     'que el ministerio lo sustituya por la versión del plan nuevo.')
PLAN_ANTIGUO_TEXT_C = ('Es del plan antiguo: un antiguo certificado de profesionalidad. Sigue vigente '
                       'hasta que un nuevo real decreto lo sustituya y, mientras tanto, se ofrece '
                       'dentro del Grado C.')

NIVEL_D = {1: 'Grado básico', 2: 'Grado medio', 3: 'Grado superior'}

# Títol de les llistes de l'itinerari segons el grau de la pàgina (veïns directes).
PREVIS_TITOL = {
    'B': 'Grados A que lo forman',
    'C': 'Grados B que lo forman',
    'D': 'Certificados profesionales con módulos en común',
}
SEGUENTS_TITOL = {
    'A': 'Forma parte de',
    'B': 'Forma parte de',
    'C': 'Puedes continuar con',
    'D': 'Da acceso a',
}

PROVIDER = {'@type': 'Organization',
            'name': 'Ministerio de Educación, Formación Profesional y Deportes',
            'sameAs': 'https://www.todofp.es'}

_MINUSCULES = {'y', 'e', 'de', 'del', 'la', 'las', 'los', 'el', 'i', "d'"}


def _e(value) -> str:
    """Text escapat per a HTML (contingut i atributs)."""
    return html.escape('' if value is None else str(value), quote=True)


def _q(ref: str) -> str:
    return quote(ref, safe='~')


def grau_path(ref: str) -> str:
    return f'/grau/{_q(ref)}'


def _json_ld(data: dict) -> str:
    """JSON per a <script type="application/ld+json">: sense <, > ni & que tanquin l'etiqueta."""
    return (json.dumps(data, ensure_ascii=False)
            .replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026'))


def nom_ccaa(ccaa: str) -> str:
    """'CASTILLA Y LEÓN' → 'Castilla y León'; 'CASTILLA-LA MANCHA' → 'Castilla-La Mancha'."""
    words = []
    for i, word in enumerate((ccaa or '').lower().split()):
        if i and word in _MINUSCULES:
            words.append(word)
        else:
            words.append('-'.join(p[:1].upper() + p[1:] for p in word.split('-')))
    return ' '.join(words)


def nivel_label(rec: dict) -> str | None:
    grado, nivel = rec.get('grado'), rec.get('nivel')
    if grado in ('A', 'B', 'C') and nivel in (1, 2, 3):
        return f'Nivel {nivel}'
    if grado == 'D':
        return NIVEL_D.get(nivel)
    if grado == 'E':
        den = rec.get('denominacion') or ''
        if '(Acceso GM)' in den:
            return 'Acceso desde grado medio'
        if '(Acceso GS)' in den:
            return 'Acceso desde grado superior'
    return None


# ---------------------------------------------------------------------------
# Esquelet comú (barra superior, peu, site.css, i18n.js)
# ---------------------------------------------------------------------------

_CSS = """
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: 'DM Sans', -apple-system, BlinkMacSystemFont, sans-serif;
      font-size: var(--fs-body); color: var(--dark); background: var(--bg); }
    a { color: var(--dark); text-decoration: underline; text-decoration-color: var(--warm);
      text-underline-offset: 2px; }
    a:hover { text-decoration-color: var(--dark); }
    .crumbs { padding: 16px 48px 0; font-size: var(--fs-small); color: var(--warm); }
    .crumbs a { color: var(--warm); }
    .crumbs span[aria-hidden] { margin: 0 6px; }
    .hero { border-bottom: 2px solid var(--dark); padding: 16px 48px 28px; }
    .hero .eyebrow { font-size: var(--fs-label); font-weight: 600; letter-spacing: 0.07em;
      text-transform: uppercase; color: var(--warm); margin-bottom: 8px; }
    .hero h1 { font-family: 'DM Serif Display', serif; font-size: var(--fs-display); font-weight: 400;
      line-height: 1.05; margin-bottom: 14px; overflow-wrap: anywhere; max-width: 28ch; }
    .hero .hero-sub { font-size: var(--fs-lead); color: var(--warm); }
    .tags { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
    /* Pla 118: Compartir (same look as the share button of itinerari.html) */
    .share { position: relative; display: inline-block; margin-top: 14px; }
    .share[hidden], .share-menu[hidden] { display: none; }
    .share-btn { display: inline-flex; align-items: center; gap: 6px; cursor: pointer; background: var(--white);
      color: var(--dark); border: 1px solid var(--dark); border-radius: 14px; padding: 4px 12px; font: inherit;
      font-size: var(--fs-small); font-weight: 500; min-height: 32px; }
    .share-btn:hover, .share-btn[aria-expanded="true"] { background: var(--dark); color: var(--white); }
    .share-btn svg { width: 13px; height: 13px; }
    .share-menu { position: absolute; top: calc(100% + 6px); left: 0; z-index: 50; min-width: 210px; padding: 4px 0;
      background: var(--white); border: 1px solid var(--border); border-top: 2px solid var(--dark); border-radius: 4px;
      box-shadow: 0 8px 24px rgba(28, 20, 16, 0.14); }
    .share-menu a, .share-menu button { display: flex; align-items: center; gap: 10px; width: 100%; min-height: 40px;
      padding: 0 14px; background: none; border: none; font: inherit; font-size: var(--fs-body); color: var(--dark);
      text-align: left; text-decoration: none; cursor: pointer; }
    .share-menu svg { width: 16px; height: 16px; flex-shrink: 0; }
    .share-menu a:hover, .share-menu button:hover { background: var(--warm2); }
    .share-menu .share-copied { color: var(--ok-ink); font-weight: 600; }
    .share-btn:focus-visible, .share-menu a:focus-visible, .share-menu button:focus-visible {
      outline: 2px solid var(--warm); outline-offset: 2px; }
    .sr-only { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden;
      clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0; }
    .tag { display: inline-block; font-size: var(--fs-small); padding: 2px 8px; border: 1px solid var(--border);
      border-radius: 3px; background: var(--white); color: var(--dark); text-decoration: none; }
    a.tag:hover { background: var(--warm2); }
    .tag-code { font-family: 'Geist Mono', ui-monospace, monospace; font-size: var(--fs-mono); }
    .badge-old { display: inline-block; font-size: var(--fs-label); font-weight: 700; padding: 2px 6px;
      border-radius: 3px; background: var(--amber-bg); color: var(--amber-ink); white-space: nowrap; }
    .content { padding: 32px 48px 80px; max-width: 980px; }
    .content > p, .content section > p { line-height: 1.7; max-width: 75ch; color: var(--ink-soft);
      margin-bottom: 12px; }
    .content .lead { font-size: var(--fs-lead); }
    .content h2 { font-family: 'DM Serif Display', serif; font-size: 26px; font-weight: 400;
      margin: 40px 0 12px; border-bottom: 1px solid var(--border); padding-bottom: 8px; }
    .content h3 { font-size: var(--fs-body); font-weight: 600; margin: 20px 0 8px; }
    .list { list-style: none; display: flex; flex-direction: column; gap: 6px; max-width: 75ch; }
    .list li { line-height: 1.5; color: var(--ink-soft); }
    .list .code { font-family: 'Geist Mono', ui-monospace, monospace; font-size: var(--fs-mono);
      color: var(--warm); margin-right: 6px; }
    .list .g { font-size: var(--fs-label); font-weight: 600; color: var(--warm); margin-left: 6px;
      white-space: nowrap; }
    .ocup { display: flex; flex-wrap: wrap; gap: 6px; list-style: none; max-width: 75ch; }
    .ocup li { font-size: var(--fs-small); padding: 3px 8px; border: 1px solid var(--border);
      border-radius: 3px; background: var(--white); }
    .ccaa { border-collapse: collapse; margin: 4px 0 16px; min-width: 280px; font-size: var(--fs-small);
      background: var(--white); border: 1px solid var(--border); }
    .ccaa th, .ccaa td { text-align: left; padding: 6px 12px; border-bottom: 1px solid var(--border); }
    .ccaa td.n { text-align: right; font-variant-numeric: tabular-nums; }
    .ccaa thead th { background: var(--warm2); font-size: var(--fs-label); text-transform: uppercase;
      letter-spacing: 0.07em; }
    .btns { display: flex; flex-wrap: wrap; gap: 8px; margin: 8px 0 4px; }
    .btn { display: inline-block; padding: 7px 14px; border: 2px solid var(--dark); border-radius: 4px;
      background: var(--white); color: var(--dark); font-size: var(--fs-small); font-weight: 600;
      text-decoration: none; }
    .btn:hover { background: var(--warm2); }
    .note { font-size: var(--fs-small); color: var(--warm) !important; }
    .src { margin-top: 48px; font-size: var(--fs-small); color: var(--warm) !important; }
    .fam-list { columns: 2 280px; column-gap: 32px; list-style: none; }
    .fam-list li { break-inside: avoid; padding: 4px 0; }
    .fam-list .n { color: var(--warm); font-size: var(--fs-small); margin-left: 4px; }
    .fam-list .gr { display: block; font-family: 'Geist Mono', ui-monospace, monospace;
      font-size: var(--fs-label); color: var(--warm); }
    .fam-stats { display: flex; flex-wrap: wrap; gap: 8px; list-style: none; margin: 4px 0 14px; }
    .fam-stats a { display: block; min-width: 92px; padding: 10px 14px; border: 1px solid var(--dark);
      border-radius: 2px; background: var(--white); text-decoration: none; }
    .fam-stats a:hover { background: var(--warm2); }
    .fam-stats .num { display: block; font-family: 'DM Serif Display', serif; font-size: 28px; line-height: 1; }
    .fam-stats .lbl { display: block; margin-top: 4px; font-size: var(--fs-label); color: var(--warm); }
    .news { list-style: none; max-width: 75ch; border-top: 1px solid var(--border); }
    .news li { display: grid; grid-template-columns: 96px 1fr; gap: 4px 14px; padding: 8px 0;
      border-bottom: 1px solid var(--border); line-height: 1.45; color: var(--ink-soft); }
    .news time { font-family: 'Geist Mono', ui-monospace, monospace; font-size: var(--fs-mono); color: var(--warm);
      padding-top: 2px; }
    .news .kind { font-size: var(--fs-label); font-weight: 700; padding: 1px 6px; border-radius: 3px;
      background: var(--ok-bg); color: var(--ok-ink); margin-right: 6px; white-space: nowrap; }
    .news .kind.out { background: var(--amber-bg); color: var(--amber-ink); }
    .news .g { font-size: var(--fs-label); font-weight: 600; color: var(--warm); margin: 0 6px;
      white-space: nowrap; }
    .ocup a { text-decoration: none; }
    .ocup a:hover { text-decoration: underline; }
    @media (max-width: 768px) {
      .crumbs { padding: 12px 16px 0; }
      .hero { padding: 12px 16px 20px; }
      .hero h1 { font-size: var(--fs-display-sm); }
      .content { padding: 20px 16px 48px; }
      .content h2 { font-size: 22px; margin-top: 32px; }
      .ccaa { min-width: 0; width: 100%; }
      .fam-stats li { flex: 1 1 40%; }
      .fam-stats a { min-width: 0; height: 100%; padding: 8px 12px; }
      .news li { grid-template-columns: 1fr; }
    }
    /* Literal quote of a norm (retired grades, plan 108; equivalences, plan 113) */
    .cita { margin: 8px 0 12px; padding: 10px 14px; border-left: 3px solid var(--border);
      background: var(--white); font-size: var(--fs-small); line-height: 1.6; max-width: 75ch; }
"""


def _shell(*, title: str, description: str, canonical: str | None, body: str,
           site_url: str, head_extra: str = '', noindex: bool = False) -> str:
    """Pàgina completa. title/description/canonical arriben sense escapar."""
    meta = [
        f'<title>{_e(title)}</title>',
        f'<meta name="description" content="{_e(description)}">',
    ]
    if noindex:
        meta.append('<meta name="robots" content="noindex">')
    if canonical:
        meta.append(f'<link rel="canonical" href="{_e(canonical)}">')
        meta.append(f'<meta property="og:url" content="{_e(canonical)}">')
    meta += [
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="GrausFP">',
        '<meta property="og:locale" content="es_ES">',
        f'<meta property="og:title" content="{_e(title)}">',
        f'<meta property="og:description" content="{_e(description)}">',
        f'<meta property="og:image" content="{_e(site_url)}/og-image-es-v2.png">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="330">',
        '<meta name="twitter:card" content="summary_large_image">',
    ]
    head = '\n  '.join(meta)
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <base href="/">
  {head}
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,300;0,9..40,400;0,9..40,500;0,9..40,600;0,9..40,700&family=DM+Serif+Display:ital@0;1&family=Geist+Mono:wght@400;500&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/site.css?v={SITE_CSS_VERSION}">
  <style>{_CSS}  </style>
  {head_extra}
  <script src="/i18n.js?v={I18N_VERSION}"></script>
  <script src="/auth.js?v={AUTH_VERSION}"></script>
</head>

<body>

  <header class="topbar">
    <div class="topbar-inner">
      <a href="/index.html" class="topbar-logo">GrausFP</a>
      <nav class="topbar-nav" id="topbar-nav" aria-label="Navegación principal" data-i18n-aria="nav.main"></nav>
      <div id="auth-widget"></div>
      <div class="lang-menu" id="lang-menu"></div>
    </div>
  </header>
  <script src="/topbar.js?v={TOPBAR_VERSION}"></script>

{body}

  <footer class="site-footer" id="site-footer"></footer>
  <script src="/footer.js?v={FOOTER_VERSION}"></script>
  <script src="/feedback.js?v={FEEDBACK_VERSION}"></script>

</body>
</html>
"""


def _crumbs(items) -> str:
    """items: [(text, href | None)]; l'últim sense enllaç."""
    parts = []
    for text, href in items:
        parts.append(f'<a href="{_e(href)}">{_e(text)}</a>' if href else _e(text))
    sep = ' <span aria-hidden="true">›</span> '
    return f'  <nav class="crumbs" aria-label="Ruta">{sep.join(parts)}</nav>\n'


def _fmt_date(iso: str | None) -> str:
    """'2026-10-26' → '26/10/2026'."""
    if not iso or len(iso) != 10:
        return ''
    return f'{iso[8:10]}/{iso[5:7]}/{iso[0:4]}'


def _node_li(node: dict) -> str:
    """Element de llista amb enllaç a la pàgina d'un altre grau."""
    old = ' <span class="badge-old">Plan antiguo</span>' if node.get('plan_antiguo') else ''
    return (f'<li><a href="{_e(grau_path(node["ref"]))}">{_e(node.get("denominacion"))}</a>'
            f'<span class="g">Grado {_e(node.get("grado"))}</span>{old}</li>')


def _coded_list(items) -> str:
    """[{codigo, text}] → llista amb el codi en monoespaiada."""
    lis = ''.join(f'<li><span class="code">{_e(it.get("codigo"))}</span>{_e(it.get("text"))}</li>'
                  for it in items)
    return f'<ul class="list">{lis}</ul>'


# ---------------------------------------------------------------------------
# Pàgina de grau
# ---------------------------------------------------------------------------

def _description(rec: dict, ctx: dict) -> str:
    grado = rec.get('grado')
    parts = [f'{rec.get("denominacion")}: Grado {grado} de Formación Profesional '
             f'({GRADO_NOM.get(grado, "").lower()})']
    if rec.get('familia'):
        parts[0] += f' de la familia {rec["familia"]}'
    parts[0] += '.'
    total = (ctx.get('centres') or {}).get('total') or 0
    if total:
        parts.append(f'Se imparte en {total} centros de España.')
    parts.append('Contenidos, salidas profesionales e itinerario formativo.')
    return ' '.join(parts)


def _correspondencia_html(corr: dict) -> str:
    """Pla 092: mòduls que es convaliden amb unitats de competència acreditades (taula del BOE)."""
    lis = ''
    for fila in corr['files']:
        mods = ' · '.join(f'{m["num"]} {m["name"]}' for m in fila['moduls'])
        certs = ', '.join(f'<a href="{_e(grau_path(c["ref"]))}">{_e(c["codigo"])} {_e(c.get("denominacion") or "")}</a>'
                          for c in fila['certs'])
        lis += (f'<li><strong>{_e(mods)}</strong> — con <span class="code">{_e(" + ".join(fila["uc"]))}</span>'
                + (f'. Certificados del plan antiguo que las incluyen todas: {certs}' if certs else '') + '</li>')
    boe = f'https://www.boe.es/buscar/doc.php?id={_q(corr["vigent"])}'
    return ('<h2>Convalidación por unidades de competencia</h2>'
            '<p>Módulos que se convalidan a quien tiene acreditadas estas unidades de competencia, según la '
            f'tabla de correspondencia del real decreto del título (<a href="{_e(boe)}" rel="noopener">'
            f'{_e(corr["vigent"])}</a>). Hacen falta todas las de la fila; la convalidación la resuelve la '
            f'administración educativa.</p><ul class="list">{lis}</ul>')


def _moduls_loe_html(moduls: list[dict]) -> str:
    """Pla 107: mòduls formatius d'un certificat del pla antic, amb la UC només si s'ha llegit a l'annex."""
    lis = ''
    for m in moduls:
        uc = ''
        if m.get('uc'):
            nota = f' (en el anexo: {_e(m["uc_font"])})' if m.get('uc_font') else ''
            uc = f' · <span class="code">{_e(m["uc"])}</span>{nota}'
        lis += f'<li><span class="code">{_e(m["mf"])}</span>{_e(m.get("nombre") or "")}{uc}</li>'
    return ('<h2>Módulos formativos y unidades de competencia</h2>'
            '<p>La unidad de competencia de cada módulo aparece solo cuando el anexo del certificado la '
            'escribe en el módulo y en su relación de unidades de competencia.</p>'
            f'<ul class="list">{lis}</ul>')


def _contingut_html(rec: dict, contingut: dict) -> str:
    grado = rec.get('grado')
    out = []
    if contingut.get('ra'):
        titol = 'Qué aprenderás' if grado == 'A' else 'Resultados de aprendizaje'
        out.append(f'<h2>{titol}</h2>{_coded_list(contingut["ra"])}')
    if contingut.get('ecp'):
        intro = ('<p>Estándares de competencia del Grado B del que forma parte:</p>'
                 if grado == 'A' else '')
        out.append(f'<h2>Competencias que acredita</h2>{intro}{_coded_list(contingut["ecp"])}')
    if contingut.get('moduls_loe'):
        out.append(_moduls_loe_html(contingut['moduls_loe']))
    if contingut.get('modulos'):
        lis = ''.join(f'<li>{_e(m)}</li>' for m in contingut['modulos'])
        out.append(f'<h2>Módulos profesionales</h2><ul class="list">{lis}</ul>')
    if contingut.get('correspondencia'):
        out.append(_correspondencia_html(contingut['correspondencia']))
    if contingut.get('acceso') or contingut.get('acceso_otros'):
        lis = ''.join(_node_li(n) for n in contingut.get('acceso') or [])
        lis += ''.join(f'<li>{_e(t)}</li>' for t in contingut.get('acceso_otros') or [])
        out.append('<h2>Requisitos de acceso</h2><p>Puedes acceder con alguno de estos títulos:</p>'
                   f'<ul class="list">{lis}</ul>')
    return ''.join(f'\n    <section>{s}</section>' for s in out)


def _centres_html(rec: dict, centres: dict) -> str:
    total = centres.get('total') or 0
    ref_q = _q(rec['ref'])
    h = f'<section data-centres-total="{int(total)}"><h2>Dónde se imparte</h2>'
    if not total:
        return h + '<p>Todavía no tenemos centros registrados para este grado.</p></section>'
    word = 'centro' if total == 1 else 'centros'
    h += f'<p><strong>{int(total)}</strong> {word} en toda España.</p>'
    if rec.get('grado') in ('A', 'B'):
        h += ('<p class="note">Los Grados A y B se imparten en los centros acreditados para el '
              'certificado profesional (Grado C) del que forman parte.</p>')
    rows = ''.join(f'<tr><td>{_e(nom_ccaa(c))}</td><td class="n">{int(n)}</td></tr>'
                   for c, n in centres.get('per_ccaa') or [])
    if rows:
        h += ('<table class="ccaa"><thead><tr><th scope="col">Comunidad autónoma</th>'
              f'<th scope="col">Centros</th></tr></thead><tbody>{rows}</tbody></table>')
    h += f'<div class="btns"><a class="btn" href="/index.html?ref={_e(ref_q)}">Ver los centros</a>'
    if rec.get('grado') == 'C':
        # Accredited-centres search on the sister site (fp-centres-cercador, D-07).
        # i18n.js rebuilds the href as data-lang-href + lang + data-lang-suffix.
        suffix = '/search?cert=' + ref_q
        h += ('<a class="btn" href="' + _e(CENTRES_URL + '/es' + suffix) + '" '
              'data-lang-href="' + _e(CENTRES_URL + '/') + '" '
              'data-lang-suffix="' + _e(suffix) + '" target="_blank" rel="noopener">'
              'Centros acreditados</a>')
    h += ('</div>'
          '<p class="note">La lista con el nombre y los datos de cada centro está en el buscador.</p>')
    return h + '</section>'


def _itinerari_html(rec: dict, ctx: dict) -> str:
    grado = rec.get('grado')
    previs, seguents = ctx.get('previs') or [], ctx.get('seguents') or []
    if not previs and not seguents:
        return ''
    h = '<section><h2>Itinerario formativo</h2>'
    for titol, nodes in ((PREVIS_TITOL.get(grado, 'Grados anteriores'), previs),
                         (SEGUENTS_TITOL.get(grado, 'Grados siguientes'), seguents)):
        if nodes:
            h += f'<h3>{_e(titol)}</h3><ul class="list">{"".join(_node_li(n) for n in nodes)}</ul>'
    href = f'/itinerari.html?grado={_q(grado)}&ref={_q(rec["ref"])}'
    h += f'<div class="btns"><a class="btn" href="{_e(href)}">Ver itinerario completo</a></div>'
    return h + '</section>'


def _equivalencies_html(entries: list) -> str:
    """Pla 113: certificats derogats equivalents a aquest, amb les paraules i la cita de la norma."""
    if not entries:
        return ''
    h = '\n    <section><h2>Certificados anteriores equivalentes</h2>'
    for e in entries:
        old = ' '.join(x for x in (
            f'<strong>{_e(e["old_code"])}</strong>' if e.get('old_code') else '',
            f'«{_e(e["old_name"])}»' if e.get('old_name') else '',
            f'({_e(e["old_norma"])})' if e.get('old_norma') else '') if x)
        h += (f'<p>Según {_norma_html(e["norma"], e["on"], e["boe_id"])}, el certificado de profesionalidad '
              f'derogado {old} se considera equivalente a todos los efectos a este certificado:</p>'
              f'<blockquote class="cita">«{_e(e["cita"])}»</blockquote>')
    return h + '</section>\n'


_SHARE_ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
               'stroke-linejoin="round" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/>'
               '<circle cx="18" cy="19" r="3"/><path d="M8.6 13.5l6.8 4M15.4 6.5l-6.8 4"/></svg>')
_LINK_ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
              'stroke-linejoin="round" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/>'
              '<path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/></svg>')
_WA_ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
            'stroke-linejoin="round" aria-hidden="true"><path d="M21 11.5a8.4 8.4 0 0 1-12.4 7.4L3 21l2.1-5.6A8.4 8.4 0 1 1 '
            '21 11.5z"/></svg>')
_MAIL_ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
              'stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/>'
              '<path d="M3 7l9 6 9-6"/></svg>')


def share_html(canonical: str, name: str) -> str:
    """Pla 118: «Compartir» button for the hero, wired by /share.js. It shares the canonical URL
    (never location.href, which may carry tracking parameters). Hidden until the script runs."""
    return (f'    <div class="share" data-share-url="{_e(canonical)}" data-share-name="{_e(name)}" hidden>\n'
            f'      <button type="button" class="share-btn" aria-expanded="false">{_SHARE_ICON}'
            '<span data-i18n="itin.share">Compartir</span></button>\n'
            '      <div class="share-menu" role="menu" hidden>\n'
            f'        <button type="button" role="menuitem" data-share-copy>{_LINK_ICON}'
            '<span data-i18n="itin.share.copy">Copiar enlace</span></button>\n'
            f'        <a role="menuitem" data-share-wa href="https://wa.me/" target="_blank" rel="noopener">{_WA_ICON}'
            'WhatsApp</a>\n'
            f'        <a role="menuitem" data-share-mail href="mailto:">{_MAIL_ICON}'
            '<span data-i18n="itin.share.email">Correo</span></a>\n'
            '      </div>\n'
            '      <span class="sr-only" aria-live="polite"></span>\n'
            f'    </div>\n    <script src="/share.js?v={SHARE_VERSION}" defer></script>\n')


def render_grau(rec: dict, ctx: dict, site_url: str) -> str:
    """
    HTML de la pàgina d'un grau.

    ctx: {'contingut': {ra|ecp|uc|modulos|acceso|acceso_otros}, 'ocupaciones': [str],
          'centres': {'total', 'per_ccaa': [(ccaa, n)]}, 'previs': [node], 'seguents': [node],
          'familia_prefix': str | None, 'lastmod': 'AAAA-MM-DD'}
    node: {'ref', 'grado', 'denominacion', 'plan_antiguo'} (itinerary_graph.serialize_node).
    """
    grado = rec.get('grado')
    den = rec.get('denominacion') or ''
    canonical = f'{site_url}{grau_path(rec["ref"])}'
    title = f'{den} — Grado {grado} de FP | GrausFP'
    description = _description(rec, ctx)
    prefix = ctx.get('familia_prefix')
    familia = rec.get('familia')

    crumbs = [('GrausFP', '/index.html'), ('Familias profesionales', '/families')]
    if familia:
        crumbs.append((familia, f'/familia/{_q(prefix)}' if prefix else None))

    tags = [f'<span class="tag">Grado {_e(grado)}</span>']
    nivel = nivel_label(rec)
    if nivel:
        tags.append(f'<span class="tag">{_e(nivel)}</span>')
    if familia:
        tags.append(f'<a class="tag" href="/familia/{_e(_q(prefix))}">{_e(familia)}</a>' if prefix
                    else f'<span class="tag">{_e(familia)}</span>')
    if rec.get('codigo'):
        tags.append(f'<span class="tag tag-code">{_e(rec["codigo"])}</span>')
    if rec.get('plan_antiguo'):
        tags.append('<span class="badge-old">Plan antiguo</span>')

    body = _crumbs(crumbs)
    body += (f'  <div class="hero">\n    <p class="eyebrow">Grado {_e(grado)} · {_e(GRADO_NOM.get(grado, ""))}</p>\n'
             f'    <h1>{_e(den)}</h1>\n    <div class="tags">{"".join(tags)}</div>\n'
             + share_html(canonical, den) + '  </div>\n\n')
    # Pla 089: feedback.js hi afegeix «¿Hay un error en esta ficha?» (sense JavaScript, no surt).
    body += (f'  <main class="content" lang="es" data-report-ref="{_e(rec["ref"])}" '
             f'data-report-label="{_e(den)}">\n')
    body += f'    <p class="lead">{_e(GRADO_TEXT.get(grado, ""))}</p>\n'
    if rec.get('plan_antiguo'):
        body += f'    <p>{_e(PLAN_ANTIGUO_TEXT_C if grado == "C" else PLAN_ANTIGUO_TEXT)}</p>\n'
    body += _equivalencies_html(ctx.get('equivalencies') or [])
    body += _contingut_html(rec, ctx.get('contingut') or {})
    if rec.get('observaciones'):
        body += f'\n    <section><h2>Observaciones</h2><p>{_e(rec["observaciones"])}</p></section>'
    if ctx.get('ocupaciones'):
        lis = ''.join(f'<li>{_e(o)}</li>' for o in ctx['ocupaciones'])
        body += ('\n    <section><h2>Salidas profesionales</h2>'
                 f'<p>Ocupaciones y puestos de trabajo relacionados:</p><ul class="ocup">{lis}</ul></section>')
    body += '\n    ' + _centres_html(rec, ctx.get('centres') or {})
    itin = _itinerari_html(rec, ctx)
    if itin:
        body += '\n    ' + itin
    # Pla 085: el cercador llegeix ?compara=<ref> i deixa el grau triat per comparar.
    body += ('\n    <div class="btns"><a class="btn" href="' + _e(f'/index.html?compara={_q(rec["ref"])}')
             + '">Comparar con otro grado</a></div>')
    body += ('\n    <section><h2>Ficha oficial</h2><p><a href="/register.html">Ficha oficial disponible '
             'con una cuenta gratuita</a>. Si ya tienes cuenta, <a href="/login.html">inicia sesión</a> '
             'y ábrela desde el buscador.</p></section>')
    fecha = _fmt_date(ctx.get('lastmod'))
    body += ('\n    <p class="src">Datos oficiales del Ministerio de Educación, Formación Profesional y '
             'Deportes (todofp.es)' + (f'. Catálogo actualizado el {fecha}.' if fecha else '.')
             + ' <a href="/fonts.html">Fuentes de los datos</a>.</p>')
    body += '\n  </main>'

    ld = {'@context': 'https://schema.org', '@type': 'Course', 'name': den,
          'description': description, 'url': canonical, 'inLanguage': 'es',
          'educationalCredentialAwarded': f'Grado {grado}: {GRADO_NOM.get(grado, "")}',
          'provider': PROVIDER}
    if rec.get('codigo'):
        ld['courseCode'] = rec['codigo']
    head_extra = f'<script type="application/ld+json">{_json_ld(ld)}</script>'
    return _shell(title=title, description=description, canonical=canonical, body=body,
                  site_url=site_url, head_extra=head_extra)


# ---------------------------------------------------------------------------
# Pla 108 — Grau retirat del catàleg (410)
# ---------------------------------------------------------------------------

_RETIRAT_CSS = """
    .badge-gone { display: inline-block; font-size: var(--fs-label); font-weight: 700; padding: 2px 6px;
      border-radius: 3px; background: var(--amber-bg); color: var(--amber-ink); white-space: nowrap; }
    .deduit { margin: 8px 0 16px; padding: 12px 16px; border: 1px dashed var(--warm); border-radius: 4px;
      max-width: 75ch; }
    .deduit p { line-height: 1.6; color: var(--ink-soft); margin-bottom: 8px; }
    .deduit .list { margin: 6px 0 10px; }
    .deduit .motius li { list-style: disc; margin-left: 18px; font-size: var(--fs-small); }
"""

_BOE = 'https://www.boe.es/buscar/doc.php?id='


def _retirat_node_li(node: dict) -> str:
    """Enllaç a un altre grau (vigent o també retirat)."""
    gone = ' <span class="badge-gone">Retirado</span>' if node.get('retirat') else ''
    return (f'<li><a href="{_e(grau_path(node["ref"]))}">{_e(node.get("denominacion"))}</a>'
            f'<span class="g">Grado {_e(node.get("grado"))} · {_e(node["ref"])}</span>{gone}</li>')


def _norma_html(norma: str, on: str, font: str) -> str:
    return f'el <a href="{_e(_BOE + font)}" rel="noopener">{_e(norma)}</a>, {_e(on)}'


def render_retirat(info: dict, site_url: str, familia_prefix: str | None = None) -> str:
    """
    Pàgina d'un grau que el ministeri ha tret del catàleg (es serveix amb 410 i noindex).
    info: graus_retirats.info(). Un substitut oficial es diu amb les paraules de la norma
    («equivale a») i la cita literal; un deduït, després de dir que no hem trobat cap norma,
    com a «podría ser» amb els motius. Sense cap substitut no s'enllaça cap grau.
    """
    grado = info.get('grado')
    den = info.get('denominacion') or info['ref']
    familia = info.get('familia')
    title = f'{den} — Grado {grado} retirado del catálogo | GrausFP'
    vist, absent = _fmt_date(info.get('vist_per_ultim_cop')), _fmt_date(info.get('absent_des_de'))
    estat = 'Este grado ya no está en el catálogo oficial del ministerio.'
    if vist and absent:
        estat += f' Lo vimos en el catálogo por última vez el {vist} y ya no estaba el {absent}.'

    crumbs = [('GrausFP', '/index.html'), ('Familias profesionales', '/families')]
    if familia:
        crumbs.append((familia, f'/familia/{_q(familia_prefix)}' if familia_prefix else None))
    tags = [f'<span class="tag">Grado {_e(grado)}</span>']
    nivel = nivel_label(info)
    if nivel:
        tags.append(f'<span class="tag">{_e(nivel)}</span>')
    if familia:
        tags.append(f'<span class="tag">{_e(familia)}</span>')
    if info.get('codigo'):
        tags.append(f'<span class="tag tag-code">{_e(info["codigo"])}</span>')
    tags.append('<span class="badge-gone">Retirado del catálogo</span>')

    body = _crumbs(crumbs)
    body += (f'  <div class="hero">\n    <p class="eyebrow">Grado {_e(grado)} · {_e(GRADO_NOM.get(grado, ""))}</p>\n'
             f'    <h1>{_e(den)}</h1>\n    <div class="tags">{"".join(tags)}</div>\n  </div>\n\n')
    body += f'  <main class="content" lang="es">\n    <p class="lead">{_e(estat)}</p>\n'

    subs = ''.join(_retirat_node_li(n) for n in info.get('substituts') or [])
    if info.get('tipus') == 'oficial':
        body += ('\n    <section><h2>Grado equivalente</h2>'
                 f'<p>Según {_norma_html(info["norma"], info["on"], info["font"])}, equivale a:</p>'
                 f'<ul class="list">{subs}</ul>'
                 f'<blockquote class="cita">«{_e(info["cita"])}»</blockquote></section>')
    elif info.get('tipus') == 'deduit':
        motius = ''.join(f'<li>{_e(m["detall"])}</li>' for m in info.get('motius') or [])
        posible = 'podría ser este grado' if len(info['substituts']) == 1 else 'podría ser alguno de estos grados'
        body += ('\n    <section><h2>¿Qué grado lo sustituye?</h2><div class="deduit">'
                 '<p>No hemos encontrado ninguna norma que diga qué grado lo sustituye.</p>'
                 f'<p><strong>Deducción nuestra</strong>: {posible}</p><ul class="list">{subs}</ul>'
                 f'<p>porque:</p><ul class="motius">{motius}</ul></div></section>')

    cert = info.get('certificat')
    if cert:
        eq = cert.get('equivalent')
        eq_html = f'<ul class="list">{_retirat_node_li(eq)}</ul>' if eq else ''
        body += ('\n    <section><h2>El certificado del que formaba parte</h2>'
                 f'<p>Formaba parte del certificado de profesionalidad {_e(cert["codigo"])} '
                 f'«{_e(cert["denominacion"])}», que ya está derogado. Según '
                 f'{_norma_html(cert["norma"], cert["on"], cert["font"])}, ese certificado equivale a:</p>'
                 f'{eq_html}<blockquote class="cita">«{_e(cert["cita"])}»</blockquote></section>')

    if info.get('moduls'):
        lis = ''.join(_retirat_node_li(n) for n in info['moduls'])
        body += ('\n    <section><h2>Formaba parte de</h2>'
                 f'<ul class="list">{lis}</ul></section>')

    if info.get('tipus') == 'cap' and not cert and not info.get('moduls'):
        body += '\n    <p>No sabemos de ningún grado que lo sustituya.</p>'
    btns = []
    if familia:
        btns.append('<a class="btn" href="' + _e(f'/index.html?familia={quote(familia, safe="")}&grado={_q(grado or "")}')
                    + f'">Grados {_e(grado)} de {_e(familia)}</a>')
    btns.append('<a class="btn" href="/index.html">Ir al buscador</a>')
    body += f'\n    <div class="btns">{"".join(btns)}</div>'
    body += ('\n    <p class="src">Datos oficiales del Ministerio de Educación, Formación Profesional y '
             'Deportes (todofp.es) y del Boletín Oficial del Estado. '
             '<a href="/fonts.html#retirats">Cómo tratamos los grados retirados</a>.</p>')
    body += '\n  </main>'
    return _shell(title=title, description=estat, canonical=None, body=body, site_url=site_url,
                  head_extra=f'<style>{_RETIRAT_CSS}  </style>', noindex=True)


# ---------------------------------------------------------------------------
# Famílies
# ---------------------------------------------------------------------------

def _http(url) -> str:
    return url if isinstance(url, str) and url.startswith(('http://', 'https://')) else ''


def _familia_stats_html(familia: str, records: list, stats: dict) -> str:
    """Blocs del Pla 088 que van abans de la llista de graus. Cada bloc només surt si té dades."""
    h = ''
    # 1. Resum en xifres
    counts = ''.join(
        f'<li><a href="#grado-{g}"><span class="num">{int(n)}</span>'
        f'<span class="lbl">Grado {g} · {_e(GRADO_NOM_PLURAL[g])}</span></a></li>'
        for g, n in (stats.get('per_grado') or {}).items() if n)
    centres = stats.get('centres') or {}
    lines = []
    if centres.get('total'):
        c_word = 'centro la imparte' if centres['total'] == 1 else 'centros la imparten'
        cc_word = 'comunidad autónoma' if centres.get('n_ccaa') == 1 else 'comunidades autónomas'
        lines.append(f'<strong>{int(centres["total"])}</strong> {c_word} en '
                     f'<strong>{int(centres.get("n_ccaa") or 0)}</strong> {cc_word}.')
    fecha = _fmt_date(stats.get('lastmod'))
    if fecha:
        lines.append(f'Catálogo actualizado el {fecha}.')
    h += '\n    <section aria-label="Resumen de la familia">'
    if counts:
        h += f'<ul class="fam-stats">{counts}</ul>'
    if lines:
        h += f'<p>{" ".join(lines)}</p>'
    # 2. Cercador filtrat per aquesta família
    h += ('<div class="btns"><a class="btn" href="' + _e('/index.html?familia=' + quote(familia, safe=''))
          + '">Buscar en esta familia</a></div></section>')

    # 3. Novetats
    news = stats.get('novetats') or []
    if news:
        by_name = {(r.get('grado'), r.get('denominacion')): r for r in records}
        lis = []
        for n in news:
            rec = by_name.get((n.get('grado'), n.get('denominacio'))) if n.get('tipus') == 'alta' else None
            name = (f'<a href="{_e(grau_path(rec["ref"]))}">{_e(n.get("denominacio"))}</a>' if rec
                    else _e(n.get('denominacio')))
            kind = ('<span class="kind out">Baja</span>' if n.get('tipus') == 'baixa'
                    else '<span class="kind">Alta</span>')
            lis.append(f'<li><time datetime="{_e(n.get("data"))}">{_e(_fmt_date(n.get("data")))}</time>'
                       f'<span>{kind}<span class="g">Grado {_e(n.get("grado"))}</span> {name}</span></li>')
        h += f'\n    <section><h2>Novedades</h2><ul class="news">{"".join(lis)}</ul></section>'

    # 4. Sortides professionals més freqüents
    ocup = stats.get('ocupacions') or []
    if ocup:
        lis = ''.join('<li><a href="' + _e('/index.html?mode=ocupacio&q=' + quote(name, safe='')) + '">'
                      + _e(name) + '</a></li>' for name, _ in ocup)
        # «Más frecuentes» només si alguna es repeteix; si totes surten un cop, és una mostra.
        if ocup[0][1] > 1:
            titol, text = ('Salidas profesionales más frecuentes',
                           'Ocupaciones que más se repiten entre los grados de esta familia.')
        else:
            titol, text = 'Salidas profesionales', 'Algunas ocupaciones a las que dan acceso los grados de esta familia.'
        h += (f'\n    <section><h2>{titol}</h2><p>{text} Cada una abre el buscador por ocupación.</p>'
              f'<ul class="ocup">{lis}</ul></section>')

    # 5. Centres per comunitat autònoma
    rows = ''.join(f'<tr><td>{_e(nom_ccaa(c))}</td><td class="n">{int(n)}</td></tr>'
                   for c, n in centres.get('per_ccaa') or [])
    if rows:
        h += ('\n    <section><h2>Centros por comunidad autónoma</h2>'
              '<p>Centros distintos que imparten algún grado de esta familia.</p>'
              '<table class="ccaa"><thead><tr><th scope="col">Comunidad autónoma</th>'
              f'<th scope="col">Centros</th></tr></thead><tbody>{rows}</tbody></table></section>')

    # 6. Cursos FPO que comencen aviat (Catalunya)
    fpo = stats.get('fpo') or {}
    if fpo.get('cursos'):
        lis = []
        for c in fpo['cursos']:
            titol = (c.get('titol') or {}).get('es') or (c.get('titol') or {}).get('ca') or ''
            url = _http(c.get('fitxaUrl'))
            name = (f'<a href="{_e(url)}" target="_blank" rel="noopener">{_e(titol)}</a>' if url else _e(titol))
            lloc = nom_ccaa(c.get('municipi') or '')
            lis.append(f'<li><time datetime="{_e(c.get("dataInici"))}">{_e(_fmt_date(c.get("dataInici")))}</time>'
                       f'<span>{name}' + (f'<span class="g">{_e(lloc)}</span>' if lloc else '') + '</span></li>')
        total = int(fpo.get('total') or len(lis))
        mes = (f'<p class="note">Se muestran {len(lis)} de {total} cursos.</p>' if total > len(lis) else '')
        h += ('\n    <section><h2>Cursos FPO que empiezan pronto (Cataluña)</h2>'
              '<p>Formación para el empleo de esta familia que empieza en los próximos 60 días.</p>'
              f'<ul class="news">{"".join(lis)}</ul>{mes}'
              '<div class="btns"><a class="btn" href="/index.html?mode=fpo&amp;vista=agenda">'
              'Ver todos los cursos</a></div></section>')
    return h


def render_familia(familia: str, prefix: str, records: list, site_url: str, stats: dict | None = None) -> str:
    """Graus d'una família agrupats per grau (A→E). records: registres d'ofertes.json.
    `stats` (Pla 088, opcional): xifres de familia_stats, amb `lastmod` i `fpo`."""
    canonical = f'{site_url}/familia/{_q(prefix)}'
    per_grado: dict = {g: [] for g in GRADOS}
    for r in records:
        if r.get('grado') in per_grado:
            per_grado[r['grado']].append(r)
    total = len(records)
    title = f'{familia}: grados de Formación Profesional | GrausFP'
    description = (f'Los {total} grados de Formación Profesional de la familia {familia}, '
                   'del Grado A al Grado E, con datos oficiales.')
    body = _crumbs([('GrausFP', '/index.html'), ('Familias profesionales', '/families'), (familia, None)])
    body += (f'  <div class="hero">\n    <p class="eyebrow">Familia profesional</p>\n'
             f'    <h1>{_e(familia)}</h1>\n    <p class="hero-sub">{total} grados del A al E</p>\n  </div>\n\n')
    body += '  <main class="content" lang="es">'
    if stats:
        body += _familia_stats_html(familia, records, stats)
    for g in GRADOS:
        recs = sorted(per_grado[g], key=lambda r: (r.get('nivel') or 0, r.get('denominacion') or ''))
        if not recs:
            continue
        lis = []
        for r in recs:
            extra = ''
            if r.get('codigo'):
                extra += f'<span class="code">{_e(r["codigo"])}</span>'
            nivel = nivel_label(r)
            tail = f'<span class="g">{_e(nivel)}</span>' if nivel else ''
            if r.get('plan_antiguo'):
                tail += ' <span class="badge-old">Plan antiguo</span>'
            lis.append(f'<li>{extra}<a href="{_e(grau_path(r["ref"]))}">{_e(r.get("denominacion"))}</a>{tail}</li>')
        body += (f'\n    <section id="grado-{g}"><h2>Grado {g} · {_e(GRADO_NOM_PLURAL[g])} ({len(recs)})</h2>'
                 f'<ul class="list">{"".join(lis)}</ul></section>')
    body += '\n  </main>'
    return _shell(title=title, description=description, canonical=canonical, body=body,
                  site_url=site_url)


def render_families(families: list, site_url: str, per_grado: dict | None = None) -> str:
    """families: [(prefix, familia, n_graus)] ja ordenades."""
    canonical = f'{site_url}/families'
    title = 'Familias profesionales de la Formación Profesional | GrausFP'
    description = ('Todas las familias profesionales de la Formación Profesional en España, '
                   'con sus grados del A al E y datos oficiales.')
    def _breakdown(prefix):
        counts = (per_grado or {}).get(prefix) or {}
        text = ' · '.join(f'{g} {int(counts[g])}' for g in GRADOS if counts.get(g))
        return f'<span class="gr">{text}</span>' if text else ''

    lis = ''.join(f'<li><a href="/familia/{_e(_q(p))}">{_e(f)}</a><span class="n">{int(n)}</span>'
                  f'{_breakdown(p)}</li>' for p, f, n in families)
    body = _crumbs([('GrausFP', '/index.html'), ('Familias profesionales', None)])
    body += ('  <div class="hero">\n    <p class="eyebrow">Formación Profesional</p>\n'
             '    <h1>Familias profesionales</h1>\n  </div>\n\n')
    body += ('  <main class="content" lang="es">\n    <p class="lead">La Formación Profesional se '
             'organiza en familias profesionales. Cada familia reúne los grados de un mismo sector, '
             'del Grado A (acreditación parcial de competencia) al Grado E (curso de especialización).</p>\n'
             f'    <ul class="fam-list">{lis}</ul>\n  </main>')
    return _shell(title=title, description=description, canonical=canonical, body=body,
                  site_url=site_url)


# ---------------------------------------------------------------------------
# Errors, sitemap i robots
# ---------------------------------------------------------------------------

def render_error(site_url: str, *, not_found: bool = True) -> str:
    """404 (grau o família inexistent) o 503 (catàleg no disponible), sense indexar."""
    if not_found:
        title, h1 = 'Página no encontrada | GrausFP', 'No hemos encontrado esta página'
        text = ('Puede que el grado haya cambiado de nombre o ya no forme parte del catálogo oficial. '
                'Puedes buscarlo en el buscador o en la lista de familias profesionales.')
    else:
        title, h1 = 'Datos no disponibles | GrausFP', 'Los datos no están disponibles ahora mismo'
        text = 'Estamos actualizando el catálogo. Vuelve a intentarlo en unos minutos.'
    body = (f'  <div class="hero">\n    <h1>{_e(h1)}</h1>\n  </div>\n\n'
            f'  <main class="content" lang="es">\n    <p>{_e(text)}</p>\n'
            '    <div class="btns"><a class="btn" href="/index.html">Ir al buscador</a>'
            '<a class="btn" href="/families">Familias profesionales</a></div>\n  </main>')
    return _shell(title=title, description=text, canonical=None, body=body,
                  site_url=site_url, noindex=True)


def render_sitemap(entries) -> str:
    """entries: [(loc, lastmod 'AAAA-MM-DD')] → XML del protocol sitemaps.org."""
    urls = ''.join(f'<url><loc>{_e(loc)}</loc><lastmod>{_e(lastmod)}</lastmod></url>\n'
                   for loc, lastmod in entries)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f'{urls}</urlset>\n')


def render_robots(site_url: str) -> str:
    return ('User-agent: *\n'
            'Disallow: /api/\n'
            'Disallow: /admin.html\n'
            'Disallow: /perfil.html\n'
            '\n'
            f'Sitemap: {site_url}/sitemap.xml\n')
