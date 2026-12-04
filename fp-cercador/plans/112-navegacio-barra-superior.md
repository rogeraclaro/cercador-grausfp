# Pla 112 — Navegació a la barra superior

Prioritat P2 · Mida M · Depèn de: res · Origen: conversa amb el propietari del 2026-12-04 (les pàgines enllaçades
només al peu reben molt poques visites). Executable per un agent sense context.

**Objectiu:** que «Com funciona», «Observatori» i «Per què GrausFP?» siguin a la barra superior de totes les
pàgines, que la resta de pàgines del peu s'hi arribi per enllaços en context, que el selector d'idioma sigui un
desplegable i que l'administrador tingui un desplegable amb les seccions del panell.

## Regles del projecte

- Codi, comentaris i commits en anglès (convencionals, sense atribució d'IA). Interfície en català i castellà a
  `frontend/i18n.js`. Cap literal dins `x-text`. `x-if` amb una sola arrel.
- Cap dependència nova: HTML/CSS/JS vanilla. Alpine només on ja n'hi ha; `topbar.js` no en depèn.
- Si es toquen textos o scripts compartits: pujar `?v=` a totes les pàgines que els carreguen, `I18N_VERSION` a
  `backend/grau_page.py` i l'assert de `backend/tests/test_grau_page.py`. `site.css` passa de `?v=6` a `?v=7`
  (i `SITE_CSS_VERSION` a `grau_page.py`).
- Tests des de `backend/`:
  `python3 -m pytest -q --ignore-glob='tests/*scraper*' --ignore=tests/test_pipeline.py` (fora del sandbox).
  JS: `node --test scripts/test_*.js`.
- Desplegament només amb el vistiplau del propietari.
- Dades oficials: cap text nou no afirma res sobre les fonts que no digui ja la pàgina enllaçada.

## Estat comprovat (2026-12-04)

- La barra és marcatge copiat a 21 pàgines de `frontend/` i a `backend/grau_page.py` (~línia 277, pàgines
  `/grau/<ref>` i `/especialitat/<codi>`). Estils a `frontend/site.css` (`.topbar`, `.auth-btn`, `.lang-selector`,
  `.lang-btn`; bloc mòbil `@media (max-width: 768px)`).
- Contingut actual a `index.html` (~4753): logo, «Centres» (`.topbar-centres`, amb `:href="centresAppHref(getLang())"`
  a `index.html` i `data-lang-href` a `grau_page.py`), «Què em falta?» (`.topbar-gap`), `#auth-widget`,
  `.lang-selector` amb dos botons `.lang-btn` (`onclick="setLang('ca'|'es')"`).
- `i18n.js` (~3008) marca l'idioma actiu amb `.lang-btn--active` sobre tots els `.lang-btn`.
- `auth.js` pinta `#auth-widget`: amb sessió, salutació + enllaç «Admin» (només `data.is_admin`) + «El meu perfil»
  + «Sortir»; sense sessió, «Entrar» + «Registrar-se».
- Variants: `admin.html` (barra pròpia «GrausFP — Administració», en català només) i `com-funciona.html` (barra
  amb `.topbar-spacer`). Les pàgines d'accés (`login`, `register`, `forgot-password`, `reset-password`) tenen la
  barra estàndard.
- `footer.js` és el patró a seguir: llista `LINKS`, `window.t` amb alternativa en català, `aria-current`,
  repintat a l'esdeveniment `langchange`.
- Seccions d'`admin.html` (ids estàtics, l'àncora `#id` ja funciona): `section-refresh`, `section-centres`,
  `section-fpo`, `section-sepe-programes`, `section-scheduler`, `section-users`, `section-feedback`,
  `section-corrections`, `section-terms`, `section-misses`.

## Drift check

Abans de tocar res:

```
rg -c 'class="topbar"' frontend/*.html backend/grau_page.py
rg -n 'id="section-' frontend/admin.html
rg -n "site\.css\?v=|i18n\.js\?v=|auth\.js\?v=" frontend/index.html
```

Si el nombre de pàgines amb barra o els ids de l'admin no coincideixen amb l'apartat anterior, actualitzar les
llistes d'aquest pla abans de continuar (no és motiu d'aturada).

## Scope

**In scope:** `frontend/topbar.js` (nou), `frontend/site.css`, `frontend/auth.js`, `frontend/i18n.js`, la barra de
totes les pàgines de `frontend/*.html`, `backend/grau_page.py` i el seu test, i els enllaços contextuals del bloc 5.

**Out of scope:** `footer.js` (el peu queda igual, amb els 8 enllaços), el contingut de les pàgines més enllà de
la frase de cada enllaç contextual, el backend d'autenticació, `centres.grausfp.es`.

## 1. `topbar.js`: enllaços compartits

Un script que omple un contenidor buit de la barra, carregat **just després del marcatge de la barra** (síncron,
sense `defer`) perquè no hi hagi salt visual.

- Marcatge de la barra a cada pàgina, després del canvi:

  ```html
  <header class="topbar">
    <div class="topbar-inner">
      <a class="topbar-logo" href="index.html">GrausFP</a>
      <nav class="topbar-nav" id="topbar-nav" aria-label="Principal"></nav>
      <div id="auth-widget"></div>
      <div class="lang-menu" id="lang-menu"></div>
    </div>
  </header>
  <script src="topbar.js?v=1"></script>
  ```

  Les pàgines que avui fan servir `<div class="topbar">` el poden conservar; el que compta és el contingut.
- `LINKS`, en aquest ordre:

  | href | clau | català | tipus |
  |---|---|---|---|
  | `com-funciona.html` | `footer.com` | Com funciona | text |
  | `observatori.html` | `footer.obs` | Observatori | text |
  | `per-que-grausfp.html` | `footer.perque` | Per què GrausFP? | text |
  | `https://centres.grausfp.es/` | `nav.centres` | Centres | botó (`.auth-btn`), `target="_blank" rel="noopener"` |
  | `que-em-falta.html` | `nav.gap` | Què em falta? | botó (`.auth-btn`) |

  Es reutilitzen les claus que ja existeixen; no cal cap clau nova per als enllaços.
- «Centres» depèn de l'idioma: avui ho resol `centresAppHref(getLang())` a `index.html` i `data-lang-href` a
  `grau_page.py`. Llegir com ho fan i moure aquesta lògica a `topbar.js` (un sol lloc), recalculant-la a
  `langchange`. Si `centresAppHref` es queda sense cap ús a `index.html`, **llistar-ho al resum final i preguntar
  abans d'esborrar-lo**.
- Camins: `grau_page.py` serveix sota `/grau/…` i `/especialitat/…`, així que `topbar.js` ha de generar hrefs
  absoluts des de l'arrel (`/com-funciona.html`). Comprovar que amb el servidor local (`python3 app.py`) i amb
  nginx els camins absoluts funcionen a totes les pàgines; `footer.js` ja es carrega allà com a `/footer.js`.
- `aria-current="page"` a l'enllaç de la pàgina actual. Repintar etiquetes a `langchange`. Si `window.t` no hi és
  o retorna la clau, mostrar el català (igual que `footer.js`).
- `admin.html`: conserva el seu títol «GrausFP — Administració»; hi afegeix el mateix `#topbar-nav`.
- `com-funciona.html`: substituir `.topbar-spacer` pel marcatge comú si no trenca `tour.css`/`tour.js`
  (comprovar-ho al navegador amb el recorregut sencer).

**Estils (`site.css`):** `.topbar-nav` en línia després del logo, `gap: 4px`, `margin-left: 24px`. Enllaços de
text: `color: rgba(255,255,255,.75)`, `font-size: var(--fs-small)`, `padding: 5px 10px`, sense vora; `:hover` i
`[aria-current="page"]` en blanc, l'actual amb subratllat de 2 px. Focus visible igual que `.auth-btn`.
Eliminar `.topbar-centres` i `.topbar-gap` si queden sense ús.

## 2. Mòbil: menú desplegable

Per sota de **900 px** els cinc enllaços no hi caben.

- `topbar.js` pinta, dins `#topbar-nav`, un `<details class="bar-menu bar-menu--nav">` amb
  `<summary aria-label="Menú">` (icona de tres ratlles en SVG en línia, `aria-hidden`) i a dins la mateixa llista
  d'enllaços. Per sobre de 900 px el `<details>` s'amaga i es veu la llista en línia; per sota, a l'inrevés. Una
  sola font de dades (`LINKS`), dues presentacions per CSS.
- Clau nova `nav.menu`: «Menú» / «Menú».
- A mòbil la barra queda en **una sola línia**: logo · (espai) · auth · idioma · menú. Revisar el bloc
  `@media (max-width: 768px)` que avui fa `flex-wrap: wrap`.

**Comportament comú de tots els desplegables de la barra** (`.bar-menu`, blocs 2, 3 i 4), una sola funció a
`topbar.js` exposada com `window.initBarMenu(detailsEl)` perquè `auth.js` la pugui cridar:

- `<details>`/`<summary>` natius (obrir i tancar amb teclat ja funciona).
- Es tanca amb Escape (i torna el focus al `summary`), en clicar fora i en obrir-ne un altre.
- Panell: `position: absolute`, alineat a la dreta del botó, fons `var(--dark)`, vora
  `1px solid rgba(255,255,255,.2)`, `border-radius: 4px`, `min-width: 200px`, `z-index` per sobre del contingut i
  de la barra de comparació d'`index.html`. Elements de 40 px d'alçada mínima.
- Amagar el triangle natiu del `summary` (`list-style: none` i `::-webkit-details-marker`).

## 3. Selector d'idioma desplegable

- `topbar.js` pinta dins `#lang-menu` un `<details class="bar-menu">`: `summary` amb el codi de l'idioma actual
  («CA» / «ES») i un xebró; a dins, dos botons «Català» i «Castellano» que criden `setLang('ca'|'es')`.
- Els botons conserven la classe `.lang-btn` i `data-lang` perquè `i18n.js` continuï marcant l'actiu; afegir
  `aria-current="true"` a l'actiu. El text del `summary` s'actualitza a `langchange` i en carregar.
- `summary` amb `aria-label` de la clau nova `nav.lang`: «Idioma» / «Idioma».
- `setLang` recarrega la pàgina a gairebé tot arreu; a les que no (`index.html`, `com-funciona.html`), tancar el
  desplegable després de triar.
- Treure el `.lang-selector` antic de totes les pàgines i de `grau_page.py`, i els estils que quedin sense ús.

## 4. Desplegable d'administració

A `auth.js`, quan `data.is_admin`, substituir l'enllaç «Admin» per un `<details class="bar-menu">` amb `summary`
«Admin» (`nav.admin`) i aquests enllaços (hrefs absoluts):

| href | etiqueta |
|---|---|
| `/admin.html` | Panell |
| `/admin.html#section-refresh` | Refresh manual |
| `/admin.html#section-centres` | Actualitzar centres |
| `/admin.html#section-fpo` | Cursos FPO (SOC) |
| `/admin.html#section-sepe-programes` | Programes del SEPE |
| `/admin.html#section-scheduler` | Refresh periòdic |
| `/admin.html#section-users` | Usuaris registrats |
| `/admin.html#section-feedback` | Comentaris |
| `/admin.html#section-corrections` | Correccions |
| `/admin.html#section-terms` | Equivalències de cerca |
| `/admin.html#section-misses` | Cerques sense resultat |

- Les etiquetes són literals en català, com tot `admin.html` (el panell no està traduït). Són els `<h2>` actuals:
  si el drift check en troba de diferents, fer servir els de la pàgina.
- Cridar `window.initBarMenu` si existeix; si `topbar.js` no ha carregat, el `<details>` natiu funciona igual.
- Només es pinta amb `is_admin`: no canvia cap permís (el backend ja exigeix sessió d'administrador a
  `admin.html` i a `/api/admin/*`).
- Si `admin.html` no carrega `auth.js`, no afegir-l'hi: dins del panell les àncores ja són a la mateixa pàgina.
- Per sota de 1.200 px amagar `.auth-greeting` (avui només s'amaga a mòbil) perquè la barra no salti de línia.
- Pujar `?v=` d'`auth.js` a totes les pàgines que el carreguen.

## 5. Enllaços contextuals

Una frase curta a cada lloc, amb claus noves a `i18n.js` en català i castellà. Llegir primer la pàgina i posar
l'enllaç on el text ja parla del tema; si no hi ha cap lloc natural, **no forçar-lo** i dir-ho al resum.

| Pàgina | Enllaç a | On |
|---|---|---|
| `observatori.html` | `historial.html` | Sota la capçalera: el detall de cada actualització és a l'Historial |
| `historial.html` | `observatori.html` | Sota la capçalera: l'evolució agregada és a l'Observatori |
| `per-que-grausfp.html` | `fonts.html` | On parla de l'origen oficial de les dades (i a `#sepe` si hi escau) |
| `index.html`, bloc d'inici (~4814, `.g-foot`) | `com-funciona.html` | Al costat de l'enllaç que ja hi ha a Per què GrausFP? |
| `index.html`, panell de fitxa | `fonts.html` | Al costat de «Hi ha un error en aquesta fitxa?» |
| `que-em-falta.html` | `com-funciona.html` | Al text introductori |
| `itinerari.html` | `com-funciona.html` | Al text introductori o d'ajuda |
| `grau_page.py` (`/grau`, `/especialitat`) | `fonts.html` | Al peu de la fitxa, on s'indica d'on surten les dades |

- A `index.html` els textos van amb `x-text="t('…')"` (cap literal).
- Estil dels enllaços: el que ja fan servir els enllaços de text de cada pàgina; cap estil nou.

## 6. Versions i tests

- `site.css?v=7`, `topbar.js?v=1`, `i18n.js?v=` i `auth.js?v=` nous a totes les pàgines; `I18N_VERSION` i
  `SITE_CSS_VERSION` a `grau_page.py` i l'assert de `test_grau_page.py`.
- `backend/tests/test_grau_page.py`: ajustar les comprovacions de la barra al marcatge nou (el test ha de fallar
  abans del canvi de `grau_page.py` i passar després).
- `scripts/test_topbar.js` (`node --test`), si `topbar.js` es pot carregar amb un DOM mínim com la resta de tests
  de `scripts/`: comprovar l'ordre de `LINKS`, `aria-current` i l'alternativa en català quan no hi ha `window.t`.
  Si la resta de tests JS no fan servir cap DOM simulat, no afegir-ne cap (cap dependència nova) i verificar-ho
  al navegador.

## Verificació

Servidor local i navegador, en català i castellà:

1. A 1.440, 1.024, 900, 768 i 375 px la barra ocupa una sola línia a `index.html`, `observatori.html`,
   `com-funciona.html`, `login.html`, `/grau/<ref>` i `/especialitat/<codi>`, amb sessió i sense.
2. Els tres enllaços nous porten a la pàgina correcta des de totes les pàgines (també des de `/grau/…`) i la
   pàgina actual queda marcada.
3. Desplegables (menú, idioma, admin): s'obren amb clic i amb teclat, es tanquen amb Escape i clicant fora, i
   mai n'hi ha dos d'oberts.
4. Idioma: canviar-lo des del desplegable tradueix la pàgina i el botó mostra el codi nou.
5. Admin: amb un usuari administrador surt el desplegable i cada entrada porta a la secció; amb un usuari normal
   i sense sessió no surt.
6. Cada enllaç contextual del bloc 5 existeix en tots dos idiomes i porta on toca.
7. `rg -n 'lang-selector|topbar-gap|topbar-centres' frontend backend` no retorna res (o només el que s'hagi
   decidit conservar, explicat al resum).
8. Tests de backend i de JS en verd.

## STOP conditions

- `tour.js`/`tour.css` depenen de l'estructura de la barra de `com-funciona.html` i el marcatge comú els trenca.
- Els camins absoluts no funcionen en algun dels dos entorns (local o nginx) i caldria tocar el vhost.
- Algun canvi obligaria a tocar el backend d'autenticació o els permisos de l'admin.

## Done criteria

- Les 21 pàgines i `grau_page.py` comparteixen la barra a través de `topbar.js`; cap pàgina conserva enllaços de
  navegació escrits a mà.
- Els vuit punts de la verificació passen.
- Resum final amb: fitxers tocats, enllaços contextuals que no s'han pogut col·locar, i codi que ha quedat sense
  ús (per decidir si s'esborra).
- Pla marcat com a DONE a `plans/README.md` i a `plans/ESTAT.md`.
