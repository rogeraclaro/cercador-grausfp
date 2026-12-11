# Pla 118 — Botó «Compartir» a les especialitats, als cursos i a les pàgines públiques

Prioritat P2 · Mida M · Depèn de: — · Origen: petició del propietari (2026-12-11).
Executable per un agent sense context. Les línies citades són les del commit `a3fd407`; comproveu-les abans de tocar res.

## Situació

Ara mateix el botó «Compartir» només hi és en aquests llocs:

- als graus (fila desplegada d'`index.html`, `shareRow` ~4317, marcat ~5646);
- a `itinerari.html`;
- a `compara.html`;
- a `llistes.html`.

Falta en aquests:

1. Especialitats SEPE: bloc `sepe-block` d'`index.html`, botons `detall-btns` ~6344.
2. Especialitats del mode «Cursos FPO (Catalunya)»: vista especialitat, `detall-btns` ~6623.
3. Cursos concrets de l'FPO: `fpo-curs` ~6733 dins la vista especialitat, i també les targetes de la vista
   agenda (~6833).
4. Pàgines públiques servides per Flask: `/especialitat/<codi>` (`backend/especialitat_page.py`,
   `render_especialitat`) i `/grau/<ref>` (`backend/grau_page.py`, `render_grau`).

Decisió del propietari: **tot enllaç compartit ha de ser de GrausFP**, mai la fitxa oficial externa.

## Regles del projecte

- Codi, comentaris i commits en anglès (commits convencionals, **sense cap línia d'atribució d'IA**). Textos
  d'interfície en català i castellà (`i18n.js`, les dues llengües). Un commit per apartat.
- Cap dependència nova. Frontend vanilla + Alpine (ja vendoritzat).
- Tests des de `backend/` (fora del sandbox):
  `python3 -m pytest -q --ignore-glob='tests/*scraper*' --ignore=tests/test_pipeline.py`.
  JS: `node scripts/test_ics.js` i `node scripts/test_search_tools.js`.
- Si canvieu un `.js` o `site.css`, pugeu el `?v=` a **totes** les pàgines que el carreguen, incloses les
  constants `*_VERSION` de `grau_page.py`.
- Mateix comportament que el botó existent: al mòbil (`pointer: coarse` + `navigator.share`), el menú del
  sistema; a l'ordinador, el menú propi amb «Copia l'enllaç», WhatsApp i correu. Reutilitzeu les claus
  `itin.share*` i les classes `row-share-btn` / `row-share-menu`; no en dupliqueu l'estil.
- Desplegament amb el vistiplau del propietari i fora de les franges de refresc de `deploy/DEPLOY.md`.

## 1. Especialitats SEPE (`index.html`)

- L'enllaç és la pàgina pública: `new URL('/especialitat/' + encodeURIComponent(e.c), location.href)`.
  En local, la mateixa regla que `grauUrl` (prefix `API_BASE + '/api'`).
- El text és una clau nova, `sepe.share.text` («{name} — especialitat a GrausFP»), amb el títol mostrat (`e.tm`).
- Generalitzeu `shareRow`/`copyRowLink` perquè rebin `{id, url, text}` en comptes d'una fila de grau, o bé afegiu
  una variant petita. L'estat `shareRowId` pot fer servir una clau amb prefix (`'sepe:' + e.c`) perquè no xoqui
  amb els ids dels graus.
- El botó va dins `detall-btns`, al costat de «Fitxa».

## 2. Especialitats FPO (`index.html`, vista especialitat)

- Si `esp.vinculacio === 'sepe'`, l'enllaç és `/especialitat/<codi>`, com a l'apartat 1. Si no, és
  `index.html?mode=fpo&esp=<codi>`, que ja obre l'especialitat en carregar (`_fpoOpenOnLoad`, ~3097 i ~4713).
- Comproveu que `?esp=` funciona també amb les especialitats de fonts externes (PIMEC, Foment, Cecot, CCOO),
  que mostren `—` com a codi. Si el codi intern no és estable entre refrescos, documenteu-ho i compartiu
  només les del SOC.

## 3. Curs concret (paràmetre nou `&curs=`)

- Enllaç: `index.html?mode=fpo&esp=<codi>&curs=<idCurs>`.
- En carregar, després d'obrir l'especialitat i rebre `fpoDetall[codi]`, cal fer quatre coses:
  - fer scroll fins al curs;
  - marcar-lo amb una classe `fpo-curs--focus` (vora d'accent; sense animació si
    `prefers-reduced-motion`);
  - posar-hi el focus (`tabindex="-1"`);
  - donar-li un `id` estable (`'curs-' + idCurs`).
- Si el curs ja no hi és (ha acabat o ha sortit de l'oferta), obriu l'especialitat igualment i mostreu un avís
  breu. Clau nova: `fpo.curs.gone`, «Aquest curs ja no és a l'oferta actual. Aquí tens els cursos vigents
  d'aquesta especialitat.».
- Comproveu que `idCurs` és únic dins una especialitat, també per als cursos de fonts externes. Si no ho és,
  feu servir l'identificador compost que la vista agenda ja faci servir per a les claus.
- Valideu `curs` (longitud màxima i caràcters, com `esp`) abans d'usar-lo en un selector.
  No el poseu mai a `innerHTML`.
- Text: clau nova `fpo.curs.share.text`, «{name} a {centre}, del {inici} al {fi}». Si no hi ha dates, sense
  la part de les dates.
- El botó va a la línia de botons del curs (al costat de «Fitxa» i «.ics»), tant a la vista especialitat com a
  l'agenda.
- `index.html` té `og:*` genèrics. La previsualització mostrarà la de GrausFP; no cal generar-ne una per curs.

## 4. Pàgines públiques `/especialitat/<codi>` i `/grau/<ref>`

- Són HTML generat al servidor, sense Alpine. Afegiu un botó «Compartir» a l'`hero`, sota el `<h1>`, amb un
  script petit i sense dependències. Pot ser compartit a `frontend/share.js` (fitxer nou, carregat amb `?v=`)
  o en línia com `_ENT_JS` de `especialitat_page.py`; trieu el que encaixi amb la CSP actual (`deploy/`,
  capçaleres nginx) i justifiqueu-ho al commit.
- L'enllaç és el `canonical` de la pàgina, no `location.href`, per no compartir paràmetres de seguiment.
- Les pàgines es renderitzen en castellà amb `i18n.js` per a la traducció. Feu servir les mateixes claus
  `itin.share*` amb `data-i18n`.
- No l'afegiu a `render_retirat`, `render_error` ni a les pàgines de família. Fora d'abast.
- Tests: a `backend/tests/` (els de `grau_page` i `especialitat_page`), comproveu que el botó hi és i que l'URL
  del menú és la canònica. A `test_static_seo` no cal res si no hi ha pàgina HTML nova.

## Verificació manual (navegador, 1280 px i 390 px)

1. Una especialitat SEPE i una del SOC. «Copia l'enllaç» → enganxar-lo en una pestanya nova → s'obre la mateixa
   especialitat.
2. Un curs amb dates. Obrir l'enllaç copiat → l'especialitat surt desplegada i el curs marcat i visible.
3. Un enllaç amb un `curs` inexistent → especialitat oberta i avís `fpo.curs.gone`.
4. `/especialitat/<codi>` i `/grau/<ref>`. Menú a l'ordinador; al mòbil emulat surt `navigator.share`.
5. Català i castellà; teclat (Tab, Esc tanca el menú) i lector de pantalla (`aria-expanded`, avís «copiat»).

## Fora d'abast

- Pàgina pública pròpia per a cada curs (amb `og:*` específics). Si el propietari la vol, serà un pla a part.
