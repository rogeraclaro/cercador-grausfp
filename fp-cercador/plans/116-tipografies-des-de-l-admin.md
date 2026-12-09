# Pla 116 — Canviar les tipografies des del panell d'administració

Prioritat P3 · Mida M · Depèn de: — · Origen: el propietari, 2026-12-09 (un detector de «slop» marca les
tipografies com a molt vistes; vol provar-ne d'altres enganxant URLs de Google Fonts). Executable per un
agent sense context.

## El problema

El web fa servir tres tipografies de Google Fonts, escrites a mà a cada pàgina:

| Paper | Ara | Ús real (text visible, 13 pàgines, 2026-12-09) |
|---|---|---|
| Cos (`sans`) | DM Sans | 88,8 % |
| Mono (`mono`) | Geist Mono | 8,5 % |
| Títols (`serif`) | DM Serif Display | 2,6 % |

- ~120 declaracions `font-family` literals repartides entre `frontend/site.css` (8) i el `<style>` de 23
  pàgines: `'DM Serif Display', serif` (52), `'Geist Mono', monospace` / `ui-monospace` (46, amb i sense
  espais), `'DM Sans', -apple-system, BlinkMacSystemFont, sans-serif` (23).
- 21 pàgines carreguen el seu propi `<link>` a `fonts.googleapis.com`, amb pesos diferents segons la pàgina
  (p. ex. `index.html` porta DM Sans 400–700 + itàlica 400 i Geist Mono 400; altres porten 300–700 i Mono
  400;500).

Canviar una tipografia avui vol dir tocar 23 fitxers. El propietari vol provar-ne des de l'admin.

## Decisions del propietari

- Tres camps a l'admin (cos, títols, mono); a cada un s'hi enganxa **l'URL de Google Fonts** d'una família.
- **Previsualització només per a ell** i després **«Publica»** per a tothom. Botó per tornar a les originals.

## Regles del projecte

- Cap dependència nova; cap llibreria frontend nova. Codi, comentaris i commits en anglès (convencionals,
  **sense cap línia d'atribució d'IA**). Textos de l'admin en català, com la resta del panell.
- Tests des de `backend/`: `python3 -m pytest -q --ignore-glob='tests/*scraper*' --ignore=tests/test_pipeline.py`
  (fora del sandbox). Els tests no escriuen a `backend/data/` real (usar `tmp_path`).
- Pàgina HTML tocada → `tests/test_static_seo.py` ha de seguir passant.
- Desplegament: push a `cercador-grausfp/master`, `git pull --ff-only` al VPS i `systemctl reload fp-cercador`
  (pla 114), només amb el vistiplau del propietari i fora de les franges de refresc de `deploy/DEPLOY.md`.
- Bump de `site.css?v=` a totes les pàgines en canviar `site.css`.

## Estat comprovat (2026-12-09)

- Admin: `_check_admin(req)` a `backend/app.py` (~l. 369) accepta Bearer `ADMIN_TOKEN` o sessió amb
  `is_admin=1`. Les seccions de `frontend/admin.html` són `<section class="section" id="section-…">`.
- `topbar.js` és a totes les pàgines menys `manteniment.html` (503 estàtica) i `ocupacions.html` (redirect).
- No hi ha cap taula de configuració a la BD; el backend ja desa estat en JSON a `backend/data/`.
- Al VPS el servei corre com a `root` i `backend/data` és escrivible.
- `/api/*` el serveix el backend darrere nginx; l'HTML va amb `Cache-Control: no-cache`.

## Disseny

Un sol CSS dinàmic, **`/api/fonts.css`**, que substitueix tots els `<link>` de Google Fonts:

```css
@import url("https://fonts.googleapis.com/css2?family=…&display=swap");   /* un per paper */
:root {
  --font-sans:  'DM Sans', -apple-system, BlinkMacSystemFont, sans-serif;
  --font-serif: 'DM Serif Display', serif;
  --font-mono:  'Geist Mono', ui-monospace, monospace;
}
```

- Respon `Cache-Control: no-cache` + `ETag` (revalidació barata, 304), perquè «Publica» es vegi de seguida.
- **Previsualització:** si la petició porta sessió d'admin **i** la galeta `gfp_font_preview=1`, serveix
  l'esborrany amb `Cache-Control: private, no-store` i `Vary: Cookie`. Ningú més la veu.
- `site.css` defineix les mateixes tres variables amb els valors originals i fallbacks de sistema: si
  `/api/fonts.css` falla (backend aturat), el web es veu amb tipografies de sistema, no trencat.

Estat a `backend/data/fonts.json` (fitxer nou, **no** versionat; afegir-lo a `.gitignore` si cal):

```json
{"published": {"sans": "<url>", "serif": "<url>", "mono": "<url>"},
 "draft":     {"sans": "<url>", "serif": "<url>", "mono": "<url>"},
 "updated_at": "…"}
```

Si el fitxer no existeix → valors per defecte (els actuals) definits com a constant al mòdul.

## Passos

### 0. Mesura de referència
Abans de tocar res, captura a 390 px i 1280 px de `index.html` (amb una cerca), `itinerari.html` i
`com-funciona.html`, per comparar al pas 2 que el refactor no canvia res visualment.

### 1. Refactor a variables (cap canvi visual)
- `site.css`: `:root { --font-sans: …; --font-serif: …; --font-mono: …; }` amb els valors actuals.
- Substituir **totes** les declaracions literals de `site.css` i del `<style>` de cada pàgina per
  `var(--font-sans|serif|mono)`. Les `inherit` no es toquen. Comprovar amb
  `rg "font-family:\s*'?(DM|Geist)" frontend -g '*.html' -g '*.css'` → 0 resultats.
- Fora d'abast (deixar com estan i llistar-les a l'informe): `system-ui` (observatori), `Georgia` (2),
  l'`Arial` que surt a l'historial.
- Commit propi: `refactor(css): font families through three CSS variables`.

### 2. Endpoint i mòdul (`backend/fonts_config.py`, nou)
- `DEFAULTS` = les tres URLs actuals (unificant pesos: Sans `ital,opsz,wght@0,9..40,300..700;1,9..40,400`,
  Serif `ital@0;1`, Mono `wght@400;500`) i les seves piles de fallback per paper.
- `parse_google_url(url) -> family`:
  - Només `https://fonts.googleapis.com/css2?` (rebutjar `css?` v1, altres hosts, `http`, fragments).
  - Exactament **un** paràmetre `family` per URL; nom = part abans de `:` amb `+` → espai.
  - Nom permès: `^[A-Za-z0-9 ]{1,60}$`. Res més entra al CSS (evita injecció a `@import` i a `:root`).
  - Afegir `display=swap` si hi falta. Reconstruir l'URL a partir dels components validats; no copiar mai
    la cadena original al CSS.
- `missing_weights(role, url) -> list[str]`: avís (no bloqueja) si falten pesos que el web fa servir:
  sans 300/400/500/600/700 + itàlica 400; serif 400 + itàlica; mono 400/500. Un rang `300..700` els cobreix.
- `render_css(conf: dict) -> str` i `load()/save()` sobre `backend/data/fonts.json` (escriptura atòmica:
  fitxer temporal + `os.replace`).
- Rutes a `app.py`:
  - `GET /api/fonts.css` (pública) — publicat, o esborrany si admin + galeta de previsualització.
  - `GET /api/admin/fonts` — `{published, draft, families, warnings}`.
  - `PUT /api/admin/fonts/draft` — desa l'esborrany (valida; 400 amb missatge en català si una URL no és
    vàlida).
  - `POST /api/admin/fonts/preview` `{on: bool}` — posa/treu la galeta `gfp_font_preview` (`HttpOnly`,
    `Secure`, `SameSite=Lax`, `Path=/`).
  - `POST /api/admin/fonts/publish` — esborrany → publicat.
  - `POST /api/admin/fonts/reset` — esborrany i publicat → `DEFAULTS`.
  - Totes les `/api/admin/fonts*` darrere `_check_admin`.

### 3. Pàgines
- A cada pàgina amb `fonts.googleapis.com`: treure el `<link>` de Google Fonts i posar, **després** de
  `site.css`, `<link rel="stylesheet" href="/api/fonts.css">`. Mantenir els `preconnect` a
  `fonts.googleapis.com` i `fonts.gstatic.com` (crossorigin).
- `backend/grau_page.py` (pàgines `/grau/<ref>`, generades al servidor): mateix tractament al seu `<style>`
  (9 declaracions) i al `<link>` de Google (~l. 270). Si la pàgina té `site.css`, les variables ja hi són;
  si no, definir-les al seu `<style>`. Pujar `I18N_VERSION` si el test de la pàgina ho demana.
- `manteniment.html` (es serveix quan el backend és aturat): no ha de dependre de `/api/fonts.css`; deixar-hi
  el `<link>` de Google amb les originals.
- Bump `site.css?v=` a totes les pàgines.

### 4. Secció a `admin.html`
`<section class="section" id="section-fonts">` «Tipografies»:
- Tres camps (Cos, Títols, Mono) amb l'URL de l'esborrany; sota cada un, la família detectada i els avisos de
  pesos.
- Botons: «Desa l'esborrany», «Previsualitza: activat/desactivat» (indica l'estat), «Publica», «Torna a les
  originals» (amb confirmació dins la pàgina, **no** `confirm()`).
- Una mostra en viu dins la secció (un títol, un paràgraf, un codi) amb les tipografies de l'esborrany.
- Quan la previsualització és activa, `topbar.js` mostra una franja petita «Previsualització de tipografies
  · Desactiva» **només** si l'usuari és admin (ja ho sap per la sessió); així el propietari no s'oblida que
  està veient un esborrany.

### 5. Tests (`backend/tests/test_fonts_config.py`)
- `parse_google_url`: accepta l'URL actual de DM Sans; rebutja altre host, `http`, `css?` v1, dues
  `family`, noms amb `'`, `;`, `}`, `)`, `\`, salts de línia.
- `render_css`: conté exactament tres `@import` i les tres variables; cap caràcter fora de la llista blanca.
- `missing_weights`: rang `300..700` sense avisos; `wght@400` per al cos → avisa de 300/500/600/700.
- Rutes: `/api/fonts.css` sense galeta → publicat; amb galeta però sense admin → publicat; admin + galeta →
  esborrany i `no-store`; `/api/admin/fonts*` sense admin → 401/403; publish i reset canvien el publicat.
- `test_static_seo.py` passa; cap pàgina amb `fonts.googleapis.com/css2` excepte `manteniment.html`.

### 6. Verificació al navegador
- Repetir les captures del pas 0 i comparar: idèntiques amb les originals.
- Posar com a esborrany una tipografia clarament diferent (p. ex. `Instrument Sans` / `Fraunces` /
  `JetBrains Mono`), activar la previsualització: canvia al navegador de l'admin; en una finestra privada,
  no canvia. Publicar: canvia a la finestra privada després de recarregar. «Torna a les originals» ho desfà.
- Mòbil 390 px amb la tipografia de prova: barra, pestanyes de graus i botons de 44 px no es trenquen
  (és el risc principal d'una tipografia més ampla).

## Desplegament i com desfer-ho

- Abans: còpia de `backend/data/fonts.json` si existeix (no existirà la primera vegada).
- Desfer el canvi de tipografies: botó «Torna a les originals», o esborrar `backend/data/fonts.json`.
- Desfer el pla: `git revert` dels commits i `systemctl reload fp-cercador`.

## Fora d'abast

- Tipografies que no siguin de Google Fonts (fitxers propis, Adobe Fonts).
- Més de tres papers tipogràfics, o canviar mides, interlineats o pesos des de l'admin.
- Les tres declaracions residuals (`system-ui`, `Georgia`, `Arial`).
