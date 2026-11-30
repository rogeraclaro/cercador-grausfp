# Pla 108 — Graus retirats del catàleg: pàgina pròpia en lloc del 404 i enllaç al substitut

Prioritat P2 · Mida M · Depèn de: 077 (`/grau/<ref>`) · Origen: pregunta del propietari del 2026-11-30.
Executable per un agent sense context.

## Context

- El catàleg es copia del ministeri a cada refresc setmanal (`backend/scrapers/pipeline.py`). Quan el
  ministeri treu un grau, desapareix de `ofertes.json` i de tot arreu.
- Cas real (comparant `ofertes.json` del VPS, refresc del 2026-11-29, amb una còpia local del catàleg del
  **2026-11-08**; entremig hi ha hagut els refrescos del 15-11 i del 29-11, i el del 22-11 va fallar):
  - Han desaparegut 2 C (`SSCS0108`, `SSCS0208`), 31 B (`MF0078_2`, `MF0079_2`, `MF0098_2`–`MF0101_2`,
    `MF0249_2`–`MF0251_2`, `MF1016_2`–`MF1019_2`, `MF1442_3`–`MF1446_3`, `MF1610_2`–`MF1612_2`,
    `MF1877_2`, `MF1878_2`, `MF2008_2`–`MF2015_2`) i ~70 A.
  - Han aparegut `SSC_C_004_4B` («Apoyos y cuidados a personas en situación de dependencia…»),
    `SSC_B_1877`–`SSC_B_1880` i ~34 A.
- Avui, `https://grausfp.es/grau/SSCS0108` torna un **404** genèric. Un favorit, una llista, un enllaç
  compartit o un resultat de Google hi arriben sense cap explicació.
- **Regla del propietari: zero invents o inferències.** Que un certificat nou sigui de la mateixa família
  o tingui un nom semblant **no** diu que en sigui el substitut. Només s'enllaça un substitut quan una
  font oficial ho diu (p. ex. la disposició derogatòria o transitòria del reial decret que crea el
  certificat nou, o una taula d'equivalències del BOE), i la pàgina cita aquesta font.
- Recerca feta en escriure el pla (2026-11-30): **no s'ha trobat** el reial decret que crea
  `SSC_C_004_4B` ni el que deroga `SSCS0108`/`SSCS0208`. El ministeri va tenir en audiència pública
  (14-04-2026) el «Proyecto de Real Decreto por el que se establece el Certificado profesional en
  Cuidados y apoyos a personas en situación de dependencia y/o discapacidad…»
  (educacionfpydeportes.gob.es, «audiencia-informacion-publica/cerrados/2026/prd-cp-atencion-personas-dependientes»).
  Cal trobar-ne el text publicat al BOE i llegir-ne les disposicions.

## Convencions

- Codi, comentaris i commits en anglès (convencionals, sense atribució d'IA). Interfície en català i
  castellà a `frontend/i18n.js` (sense literals dins `x-text`; `x-if` amb una sola arrel).
- En tocar `i18n.js`: pujar `?v=` a totes les `frontend/*.html`, `I18N_VERSION` a
  `backend/grau_page.py` i l'assert de `backend/tests/test_grau_page.py`.
- Tests des de `backend/`: `python3 -m pytest -q --ignore-glob='tests/*scraper*' --ignore=tests/test_pipeline.py`.
  Els tests no escriuen mai a `backend/data/`.
- Cap dependència nova. No desplegar sense l'aprovació del propietari; mai reiniciar durant un refresc.

## Què s'ha de fer

0. **Investigació (s'atura amb un informe a `plans/outputs/graus-retirats-<data>.md`).**
   - **Datar la retirada:** entre el 08-11 i el 29-11 no se sap en quin refresc. Mirar si al VPS en queda
     rastre (registres del servei, `history.py` / observatori, correus d'alertes de baixa). Si no se'n
     pot saber la data, la pàgina dirà «comprovat el 29-11-2026», no una data de retirada.
   - Per a cada C i B retirat, buscar la norma que el deroga i, si n'hi ha, la que diu
     quin el substitueix. Fonts per ordre: BOE (reial decret del certificat nou: disposicions
     derogatòria, transitòries i addicionals; annexos d'equivalències), fitxa de todofp del grau nou,
     pàgina d'audiència del ministeri (només com a pista, no com a font: un projecte no és norma).
   - Taula: grau retirat · norma que el deroga (BOE-A-…, article/disposició, cita literal) · substitut
     segons la norma (o «la norma no en diu cap») · grau del catàleg actual que hi correspon (`ref`).
   - Dir també quants A retirats hi ha i si la norma en diu res (probablement no: els A van amb el B).
   - **Aturar-se i ensenyar l'informe al propietari** abans dels passos següents.

1. **Registre de graus retirats (dades).** El pipeline, en escriure un `ofertes.json` nou, compara amb
   l'anterior (ja es llegeix a `pipeline.py` per a `check_catalog_plausible`) i afegeix a
   `backend/data/graus_retirats.json` cada `ref` que desapareix:
   `{ref: {registre: <l'últim registre tal com era>, vist_per_ultim_cop: "…", absent_des_de: "…"}}`
   (data de l'últim refresc on hi era i del primer on ja no hi era). Si un `ref` torna a
   aparèixer, se'n treu. No fatal (com els altres passos del pipeline).
   - **Sembrar-lo** amb els retirats entre el 08-11 i el 29-11: el VPS ja no té el catàleg anterior, però
     el Mac del propietari en té una còpia del 2026-11-08 a `backend/data/ofertes.json.bak-20261108`
     (feta expressament el 2026-11-30; **no esborrar-la**). Script d'un sol ús
     (`scripts/seed_graus_retirats.py <ofertes_vell> <ofertes_nou>`), amb `vist_per_ultim_cop:
     2026-11-08` i `absent_des_de: 2026-11-29` si el pas 0 no en troba una data més precisa.
   - Si `check_catalog_plausible` atura el refresc, no s'hi escriu res.

2. **Substituts (fitxer versionat i curat a mà).** `backend/graus_substituts.json`:
   `[{"retirat": "SSCS0108", "substituts": ["SSC_C_004_4B"], "font": "BOE-A-…",
   "on": "disposició derogatòria única", "cita": "…text literal…"}]`. Només hi entren els casos de
   l'informe del pas 0 que el propietari aprovi. Test: cada entrada té `font`, `on` i `cita` no buits,
   i cada `substituts` existeix al catàleg (avís, no error, si un substitut desapareix).

3. **`/grau/<ref>` d'un grau retirat.** En lloc del 404, una pàgina amb codi **410 Gone** (Google la
   treu de l'índex més de pressa que un 404 i no la reintenta), `noindex`, amb:
   - el nom i el codi tal com eren, i «Aquest grau ja no és al catàleg del ministeri» amb la data
     que se'n sàpiga de debò (`absent_des_de`; si és aproximada, «comprovat el …»);
   - si hi ha substitut a `graus_substituts.json`: «Segons [norma, disposició], el substitueix:» i
     l'enllaç a `/grau/<ref nou>`, amb la cita al costat o desplegable;
   - si no n'hi ha: cap enllaç a cap grau, i un enllaç al cercador amb la família.
   - Un `ref` que no ha existit mai continua donant el 404 actual.
   - El sitemap no inclou mai graus retirats.

4. **On més surt un `ref` retirat** (revisar-los tots i decidir-ne el comportament, amb el mateix text
   curt i el mateix enllaç al substitut quan n'hi hagi):
   favorits (`perfil.html` i el filtre de favorits d'`index.html`), llistes (`llistes.html`,
   `llista.html`), alertes, «Ja el tinc» / «Què em falta?» (`que-em-falta.html`), comparador
   (`compara.html`), itinerari (`itinerari.html?ref=`). Cap d'aquests llocs ha de petar ni mostrar una
   fila buida; avui alguns potser els amaguen en silenci (comprovar-ho primer).
   - Endpoint lleuger per al frontend: `GET /api/graus-retirats` →
     `{ref: {denominacion, grado, retirat, substituts: [{ref, denominacion}], font}}`.

5. **Fer-ho constar** a `fonts.html` (secció del ministeri): els graus retirats es conserven amb la data
   de retirada; el substitut només s'indica quan una norma ho diu, i es cita.

## Tests

- Pipeline: un `ref` que desapareix entra al registre amb el registre anterior i la data; un que torna
  en surt; si el refresc s'atura per catàleg no plausible, el registre no canvia.
- `/grau/<ref>`: retirat amb substitut (410, enllaç i cita), retirat sense substitut (410, cap enllaç a
  cap grau), `ref` inexistent (404), sitemap sense retirats.
- `graus_substituts.json`: camps obligatoris; substitut inexistent → avís.
- Frontend: favorit i llista amb un `ref` retirat (navegador, ca i es, 375 px).

## En desplegar

- Copiar `graus_retirats.json` sembrat al VPS (`backend/data/`, propietari `masellas-grausfp`).
- Reiniciar el servei (rutes noves); mirar abans `/api/refresh-status`.

## Fora d'abast

- Deduir substituts per nom, família o codi (prohibit per la regla del propietari).
- Recuperar retirats anteriors al 2026-11-08: no en tenim cap còpia del catàleg.
