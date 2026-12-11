"""
especialitat_page.py — Public page of a SEPE training specialty (/especialitat/<codi>, plan 101).

Pure functions, same template, language and security rules as grau_page.py: every text from the
data (the programme comes from a SEPE PDF) goes through _e(); URLs are built with quote().
Content in Spanish, like the grado pages. No schema.org Course: a specialty gives no official
title or certificate, and the markup could suggest otherwise.

The authorised entities are loaded with JavaScript when the visitor asks for them (each load is
a request to the SEPE, which must not happen on every crawler visit).
"""
from datetime import date
from urllib.parse import quote

from grau_page import _crumbs, _e, _fmt_date, _q, _shell, share_html

SEPE_SEARCH_URL = 'https://sede.sepe.gob.es/FOET_CATALOGO_EEFF_SEDE/flows/main'
VIGENCIA_AVIS_DIES = 183   # same rule as fpoVigenciaAviat in index.html

# Same texts as i18n.js (sepe.*), in Spanish.
NOTE = ('Formación en el trabajo del catálogo estatal del SEPE (Ley 3/2023 de Empleo y RD 438/2024). '
        'No es un grado de FP ni da ningún título o certificado oficial; la imparten entidades acreditadas.')
NIVEL_HELP = ('Nivel de cualificación del 1 al 5, de la escala del antiguo Catálogo Nacional de '
              'Cualificaciones. Los niveles 1 a 3 son comparables a los de los grados; el 4 y el 5 son de '
              'aquella escala antigua (el sistema actual de FP tiene tres). Indica la dificultad del '
              'contenido, no da ningún título.')
AV_HELP = ('Admite aula virtual: clases en directo por videoconferencia que se pueden seguir desde cualquier '
           'lugar. En el catálogo del SEPE no es una modalidad aparte: suele constar dentro de la presencial.')
SUFIX = {'PO': 'Para personas ocupadas', 'DCP': 'Para personas con discapacidad'}
REQUISIT = {'titulacio': 'Titulación o acreditación', 'experiencia': 'Experiencia profesional', 'altres': 'Otros'}
ENT_NOTE = ('Entidades autorizadas a impartir esta especialidad. No significa que tengan un curso abierto ahora. '
            'Es la lista que publica el SEPE: puede no incluir todas las entidades que la imparten. La provincia '
            'es la del centro inscrito, no necesariamente donde se hace el curso.')

# Plan 110: same text as i18n.js (sepe.fundae.*), in Spanish. Fixed, based on art. 5 of the call;
# nothing is deduced per course.
FUNDAE_NOTE = ('Cursos gratuitos de la formación estatal para personas ocupadas. Pueden apuntarse personas de '
               'cualquier lugar de España; según el programa, son para trabajadores de un sector, autónomos o '
               'personas desempleadas, y la entidad hace la selección. En la ficha de Fundae están el sector y '
               'a quién va dirigido cada curso.')
FUNDAE_CONVOCATORIA_URL = 'https://www.infosubvenciones.es/bdnstrans/GE/es/convocatoria/782005'
FUNDAE_MODALITAT = {'teleformacio': 'Teleformación (en línea)', 'presencial': 'Presencial', 'mixta': 'Mixta'}


def especialitat_path(codi: str) -> str:
    return f'/especialitat/{_q(codi)}'

_CSS = """
    .dades { display: grid; grid-template-columns: max-content 1fr; gap: 6px 18px; max-width: 75ch;
      margin: 4px 0 12px; }
    .dades dt { font-size: var(--fs-small); color: var(--warm); }
    .dades dd { line-height: 1.5; color: var(--ink-soft); }
    .dades dd .note { display: block; margin-top: 2px; }
    .avis { margin: 4px 0 16px; padding: 10px 14px; border-left: 3px solid var(--warm);
      background: var(--white); max-width: 75ch; line-height: 1.6; color: var(--ink-soft); }
    .badge-gone { display: inline-block; font-size: var(--fs-label); font-weight: 700; padding: 2px 6px;
      border-radius: 3px; background: var(--amber-bg); color: var(--amber-ink); white-space: nowrap; }
    .prog p { white-space: pre-line; }
    .content > .btns { margin-top: 32px; }
    .list .h { color: var(--warm); font-size: var(--fs-small); margin-left: 6px; white-space: nowrap; }
    .ent-list { list-style: none; max-width: 75ch; border-top: 1px solid var(--border); }
    .ent-list li { padding: 8px 0; border-bottom: 1px solid var(--border); line-height: 1.45;
      color: var(--ink-soft); font-size: var(--fs-small); }
    .ent-list strong { color: var(--dark); font-size: var(--fs-body); font-weight: 600; }
    .fu-list { list-style: none; max-width: 75ch; border-top: 1px solid var(--border); }
    .fu-list li { padding: 8px 0; border-bottom: 1px solid var(--border); line-height: 1.45;
      color: var(--ink-soft); font-size: var(--fs-small); }
    .fu-list strong { color: var(--dark); font-size: var(--fs-body); font-weight: 600; }
    @media (max-width: 768px) { .dades { grid-template-columns: 1fr; gap: 0 0; } .dades dd { margin-bottom: 8px; } }
"""

# Inline: one small script per page, only for the entities. Text always through textContent.
_ENT_JS = """
(function () {
  var btn = document.getElementById('ent-btn');
  if (!btn) return;
  var out = document.getElementById('ent-out');
  btn.addEventListener('click', function () {
    btn.disabled = true;
    out.textContent = 'Consultando el SEPE…';
    fetch('/api/sepe/entitats/' + encodeURIComponent(btn.dataset.codi))
      .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, status: r.status, d: d }; }); })
      .then(function (res) {
        out.textContent = '';
        if (!res.ok) {
          out.textContent = res.status === 429
            ? 'Demasiadas consultas seguidas. Espera un minuto y vuelve a intentarlo.'
            : 'No se ha podido consultar el SEPE. Vuelve a intentarlo más tarde.';
          btn.disabled = false;
          return;
        }
        var ents = res.d.entitats || [];
        var total = document.createElement('p');
        total.textContent = ents.length === 0 ? 'El SEPE no tiene ninguna entidad autorizada para esta especialidad.'
          : (ents.length === 1 ? '1 entidad autorizada' : ents.length + ' entidades autorizadas');
        out.appendChild(total);
        var ul = document.createElement('ul');
        ul.className = 'ent-list';
        ents.forEach(function (e) {
          var li = document.createElement('li');
          var nom = document.createElement('strong');
          nom.textContent = e.nom || '';
          li.appendChild(nom);
          [e.tipus, e.provincia, e.adreca, e.telefon ? 'Tel. ' + e.telefon : null].forEach(function (v) {
            if (v) { li.appendChild(document.createElement('br')); li.appendChild(document.createTextNode(v)); }
          });
          if (e.web && /^https?:\\/\\//i.test(e.web)) {
            li.appendChild(document.createElement('br'));
            var a = document.createElement('a');
            a.href = e.web; a.rel = 'noopener nofollow'; a.target = '_blank'; a.textContent = e.web;
            li.appendChild(a);
          }
          ul.appendChild(li);
        });
        out.appendChild(ul);
        btn.hidden = true;
      })
      .catch(function () {
        out.textContent = 'No se ha podido consultar el SEPE. Vuelve a intentarlo más tarde.';
        btn.disabled = false;
      });
  });
})();
"""


def _hores(h) -> str:
    if h is None:
        return ''
    return f'{int(h)} h' if float(h).is_integer() else f'{h} h'


def _description(esp: dict, ctx: dict) -> str:
    parts = [f'{esp["tm"]}: especialidad formativa del catálogo estatal del SEPE (formación en el trabajo)']
    if esp.get('h'):
        parts.append(f'{_hores(esp["h"])}')
    if esp.get('m'):
        parts.append(esp['m'].lower())
    fam = (ctx.get('familia') or {}).get('es')
    if fam:
        parts.append(f'familia {fam}')
    return ', '.join(parts) + '. No da ningún título oficial.'


def _programa_html(codi: str, ctx: dict) -> str:
    prog = ctx.get('programa')
    pdf = (f'<div class="btns"><a class="btn" href="{_e("/api/sepe/programa/" + quote(codi, safe=""))}" '
           'rel="nofollow">Programa formativo (PDF)</a></div>') if ctx.get('id_sepe') else ''
    if not prog:
        return ('\n    <section><h2>Programa formativo</h2>'
                '<p>Todavía no hemos leído el programa de esta especialidad.</p>' + pdf + '</section>')
    html = '\n    <section class="prog"><h2>Programa formativo</h2>'
    if prog.get('objectiu'):
        html += f'<h3>Objetivo</h3><p>{_e(prog["objectiu"])}</p>'
    moduls = [m for m in prog.get('moduls') or [] if isinstance(m, dict) and m.get('nom')]
    if moduls:
        lis = ''.join(f'<li>{_e(m["nom"])}' + (f'<span class="h">{_e(_hores(m.get("hores")))}</span>'
                                                if m.get('hores') is not None else '') + '</li>' for m in moduls)
        html += f'<h3>Módulos</h3><ul class="list">{lis}</ul>'
    reqs = [r for r in prog.get('requisits_acces') or [] if isinstance(r, dict) and r.get('text')]
    if reqs:
        html += '<h3>Requisitos de acceso</h3>' + ''.join(
            f'<p><strong>{_e(REQUISIT.get(r.get("tipus"), "Requisito"))}.</strong> {_e(r["text"])}</p>' for r in reqs)
    extra = []
    if prog.get('hores_presencial'):
        extra.append(f'Horas presenciales: {_e(_hores(prog["hores_presencial"]))}')
    if prog.get('hores_teleformacio'):
        extra.append(f'Horas de teleformación: {_e(_hores(prog["hores_teleformacio"]))}')
    if prog.get('tutories_presencials_h'):
        extra.append(f'Tutorías presenciales en teleformación: {_e(_hores(prog["tutories_presencials_h"]))}')
    if extra:
        html += '<p>' + '<br>'.join(extra) + '</p>'
    if prog.get('vinculacions'):
        html += f'<h3>Para qué sirve</h3><p>{_e(prog["vinculacions"])}</p>'
    html += pdf
    fecha = _fmt_date((ctx.get('baixat') or '')[:10])
    if fecha:
        html += f'<p class="note">Texto del programa oficial del SEPE, consultado el {fecha}.</p>'
    return html + '</section>'


def _fundae_html(fundae: dict | None) -> str:
    """Plan 110: open subsidised courses of the specialty on Fundae (facts + link only)."""
    cursos = [c for c in (fundae or {}).get('cursos') or [] if isinstance(c, dict) and c.get('url')]
    if not cursos:
        return ''
    lis = ''
    for c in cursos:
        linia = _e(FUNDAE_MODALITAT.get(c.get('modalitat'), c.get('modalitat') or ''))
        if c.get('hores') is not None:
            linia += f' · {_e(_hores(c["hores"]))}'
        lis += f'<li><strong>{linia}</strong>'
        provs = [p for p in c.get('provincies') or [] if isinstance(p, str)]
        if provs:
            lis += f'<br>Provincias de los centros: {_e(", ".join(provs))}'
        lis += (f'<br><a href="{_e(c["url"])}" rel="noopener" target="_blank">Ver el curso en Fundae</a></li>')
    n = len(cursos)
    total = '1 curso con la inscripción abierta' if n == 1 else f'{n} cursos con la inscripción abierta'
    fecha = _fmt_date(((fundae or {}).get('actualitzat') or '')[:10])
    html = ('\n    <section><h2>Cursos subvencionados en toda España</h2>'
            f'<p>{_e(FUNDAE_NOTE)} <a href="{_e(FUNDAE_CONVOCATORIA_URL)}" rel="noopener">'
            'Convocatoria estatal del SEPE (BDNS 782005), art. 5</a>.</p>'
            f'<p>{_e(total)}:</p><ul class="fu-list">{lis}</ul>')
    if fecha:
        html += f'<p class="note">Datos del buscador de Fundae, consultado el {fecha}.</p>'
    return html + '</section>'


def render_especialitat(esp: dict, ctx: dict, site_url: str, today: date | None = None) -> str:
    """
    esp: row of /api/sepe/especialitats (c, t, tca, tm, ca, sx, f, a, n, m, h, ct, vi, vf, nc, av).
    ctx: {'familia': {'ca','es'}, 'area': {'ca','es'}, 'programa': dict | None, 'ocupacions': [{codi, nom}],
          'baixat': str | None, 'id_sepe': bool, 'graus_familia': (name, prefix) | None,
          'retirada': {'absent_des_de', 'vist_per_ultim_cop'} | None, 'indexable': bool,
          'fundae': {'actualitzat', 'cursos': [{modalitat, hores, provincies, url}]} | None}
    """
    today = today or date.today()
    codi = esp['c']
    tm = esp.get('tm') or esp.get('t') or codi
    retirada = ctx.get('retirada')
    canonical = None if retirada else f'{site_url}{especialitat_path(codi)}'
    title = f'{tm} — Especialidad formativa SEPE | GrausFP'
    description = _description(esp, ctx)
    fam = (ctx.get('familia') or {}).get('es')
    area = (ctx.get('area') or {}).get('es')

    tags = ['<span class="tag">Especialidad SEPE</span>', f'<span class="tag tag-code">{_e(codi)}</span>']
    if esp.get('ca'):
        tags.append(f'<span class="tag">Código anterior: <span class="tag-code">{_e(esp["ca"])}</span></span>')
    if esp.get('sx') in SUFIX:
        tags.append(f'<span class="tag">{_e(SUFIX[esp["sx"]])}</span>')
    if esp.get('ct'):
        tags.append(f'<span class="tag">Competencia transversal: {_e(esp["ct"])}</span>')
    if esp.get('n'):
        tags.append(f'<span class="tag">Nivel {_e(esp["n"])}</span>')
    if retirada:
        tags.append('<span class="badge-gone">Ya no está en el catálogo vigente</span>')

    crumbs = [('GrausFP', '/index.html'), ('Especialidades SEPE', '/index.html?grado=SEPE'), (tm, None)]
    body = _crumbs(crumbs)
    body += ('  <div class="hero">\n    <p class="eyebrow">Especialidad formativa · Catálogo estatal del SEPE</p>\n'
             f'    <h1>{_e(tm)}</h1>\n')
    if esp.get('tca') and esp['tca'] != tm:
        body += f'    <p class="hero-sub">En catalán: <span lang="ca">{_e(esp["tca"])}</span></p>\n'
    body += f'    <div class="tags">{"".join(tags)}</div>\n'
    if canonical:   # Pla 118: no share button on a retired speciality (it has no canonical URL)
        body += share_html(canonical, tm)
    body += '  </div>\n\n'
    body += (f'  <main class="content" lang="es" data-report-espec="{_e(codi)}" data-report-label="{_e(tm)}">\n'
             if not retirada else '  <main class="content" lang="es">\n')
    if retirada:
        vist, absent = _fmt_date(retirada.get('vist_per_ultim_cop')), _fmt_date(retirada.get('absent_des_de'))
        estat = 'Esta especialidad ya no está en el catálogo vigente del SEPE.'
        if vist and absent:
            estat += f' La vimos en el catálogo por última vez el {vist} y ya no estaba el {absent}.'
        body += f'    <p class="avis">{_e(estat)}</p>\n'
    body += f'    <p class="lead">{_e(NOTE)}</p>\n'

    dades = []
    if fam:
        dades.append(('Familia profesional', _e(fam)))
    if area:
        dades.append(('Área profesional', _e(area)))
    if esp.get('n'):
        dades.append(('Nivel', f'{_e(esp["n"])}<span class="note">{_e(NIVEL_HELP)}</span>'))
    if esp.get('h'):
        dades.append(('Duración', _e(_hores(esp['h']))))
    if esp.get('m'):
        dades.append(('Modalidad', _e(esp['m']) + (f'<span class="note">{_e(AV_HELP)}</span>' if esp.get('av') else '')))
    vi, vf = _fmt_date(esp.get('vi')), _fmt_date(esp.get('vf'))
    if vi and vf:
        vig = f'Vigente del {vi} al {vf}'
        try:
            if (date.fromisoformat(esp['vf']) - today).days < VIGENCIA_AVIS_DIES:
                vig += f'<span class="note">Atención: la vigencia acaba el {vf}.</span>'
        except ValueError:
            pass
        dades.append(('Vigencia', vig))
    if dades:
        body += ('\n    <section><h2>Datos</h2><dl class="dades">'
                 + ''.join(f'<dt>{_e(k)}</dt><dd>{v}</dd>' for k, v in dades) + '</dl></section>')

    body += _programa_html(codi, ctx)
    ocups = [o for o in ctx.get('ocupacions') or [] if isinstance(o, dict) and o.get('nom')]
    if ocups:
        lis = ''.join(f'<li>{_e(o["nom"])}</li>' for o in ocups)
        body += ('\n    <section><h2>Ocupaciones relacionadas</h2>'
                 f'<p>Según el programa del SEPE:</p><ul class="ocup">{lis}</ul></section>')

    if esp.get('nc'):
        n = esp['nc']
        txt = '1 curso en Cataluña' if n == 1 else f'{n} cursos en Cataluña'
        body += ('\n    <section><h2>Cursos en Cataluña</h2>'
                 f'<p>Ahora hay {_e(txt)} de esta especialidad (formación del SOC).</p>'
                 '<div class="btns"><a class="btn" href="'
                 + _e(f'/index.html?mode=fpo&esp={quote(codi, safe="")}') + '">Ver los cursos en Cataluña</a></div></section>')

    if not retirada:
        body += _fundae_html(ctx.get('fundae'))

    if ctx.get('id_sepe') and not retirada:
        body += ('\n    <section><h2>Entidades que la imparten</h2>'
                 f'<p class="note">{_e(ENT_NOTE)}</p>'
                 f'<div class="btns"><button type="button" class="btn" id="ent-btn" data-codi="{_e(codi)}">'
                 'Consultar las entidades en el SEPE</button></div><div id="ent-out" aria-live="polite"></div></section>')

    btns = []
    gf = ctx.get('graus_familia')
    if gf:
        btns.append('<a class="btn" href="' + _e(f'/index.html?familia={quote(gf, safe="")}')
                    + f'">Ver los grados de la familia {_e(gf)}</a>')
    btns.append(f'<a class="btn" href="{_e(SEPE_SEARCH_URL)}" rel="noopener">Buscador del SEPE</a>')
    btns.append('<a class="btn" href="/index.html?grado=SEPE">Todas las especialidades</a>')
    body += f'\n    <div class="btns">{"".join(btns)}</div>'
    src = 'Datos del Catálogo de Especialidades Formativas del Servicio Público de Empleo Estatal (SEPE)'
    if not retirada and (ctx.get('fundae') or {}).get('cursos'):
        src += ' y del buscador de formación subvencionada de Fundae'
    body += f'\n    <p class="src">{src}. <a href="/fonts.html">Fuentes de los datos</a>.</p>'
    body += '\n  </main>'

    head_extra = f'<style>{_CSS}  </style>'
    if ctx.get('id_sepe') and not retirada:
        body += f'\n  <script>{_ENT_JS}</script>'
    return _shell(title=title, description=description, canonical=canonical, body=body, site_url=site_url,
                  head_extra=head_extra, noindex=bool(retirada) or not ctx.get('indexable'))
