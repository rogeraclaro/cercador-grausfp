# Pla 113 — Cercar per codis antics: equivalències oficials dels certificats derogats

Prioritat P1 · Mida M · Depèn de: 106 (cerca per UC: patró de resultats amb nota), 108 (graus retirats),
109 (decret de cada C, `scripts/boe_ocupaciones.py`) · Origen: el propietari, 2026-12-04. Executable per un
agent sense context.

## El problema

Cercar `SSCE0110` no troba res. És el certificat «Docencia de la formación profesional para el empleo»,
que el RD 86/2026 (BOE-A-2026-3210) va derogar. El mateix decret crea `SSC_C_017_5B` «Habilitación para la
docencia en grados A, B y C del Sistema de Formación Profesional» i diu (disposició addicional 4a, 1):

> El certificado de profesionalidad «Docencia de la formación profesional para el empleo», con código
> SSCE0110, regulado en el Real Decreto 1697/2011, de 18 de noviembre, […] se considera equivalente a
> todos los efectos, profesionales y de acceso a empleos públicos y privados, al certificado profesional
> SSC_C_017_5B Habilitación para la docencia en grados A, B y C del Sistema de Formación Profesional
> establecido en este real decreto.

Hi ha molta gent que té un certificat antic, o que l'està cursant (la disposició transitòria permet
impartir-lo fins que s'acabi l'oferta ja autoritzada), i el busca pel codi que coneix.

Per què avui no surt:

- El cercador (`index.html`, `filteredRecords`) només busca a `/api/ofertes`, el catàleg vigent.
- El registre de retirats del pla 108 (`backend/graus_retirats.py`, `/api/graus-retirats`) només coneix
  els graus que hem vist **desaparèixer** des del 08-11-2026. `SSCE0110`, `IMAQ0110`, `SSCI0312/0412`,
  `SEAG0110/0212` i `FMEC0110/0210` ja no hi eren
  (`plans/outputs/graus-retirats-2026-11-30.md`, §2 i nota final).
- El cas no és «el mateix grau amb un altre codi»: `SSC_C_017_5B` té 8 mòduls i `SSCE0110` en tenia 5.
  La norma diu «equivalente a todos los efectos», i el cercador ho ha de dir amb aquestes paraules.

## Regles del projecte

- **Zero invents o inferències** (regla del propietari). Una equivalència només existeix si una norma la
  diu. Es desa amb la cita literal, la norma, el BOE i la disposició. Mai no es dedueix pel nom, per la
  família ni pels mòduls.
- Codi, comentaris i commits en anglès (convencionals, **sense cap línia d'atribució d'IA**). Interfície
  en català i castellà a `frontend/i18n.js`; cap literal dins `x-text`. Si es toquen textos: pujar `?v=`
  a totes les pàgines, `I18N_VERSION` a `backend/grau_page.py` i l'assert de `test_grau_page.py`.
- Cap dependència nova. Tests des de `backend/`:
  `python3 -m pytest -q --ignore-glob='tests/*scraper*' --ignore=tests/test_pipeline.py` (fora del
  sandbox). JS: `node --test scripts/test_*.js`. Els tests no escriuen mai a `backend/data/` ni fan
  peticions de xarxa: fan servir fixtures.
- Desplegament només amb el vistiplau del propietari. Mai reiniciar durant un refresc
  (`curl -s localhost:8033/api/refresh-status`).

## Estat comprovat (2026-12-04)

- `backend/data/boe_xml/` té 31 XML de decrets de C (els baixa `scripts/boe_ocupaciones.py`, que els
  troba amb `audit_c_modulos_boe.py`, `plans/outputs/boe_certificados_individuales.json` i els sumaris
  diaris del BOE des de `DISCOVER_FROM`). `generate_ocupaciones.py` els fa servir cada mes.
- Prova ràpida amb una regex estreta («código X … se considera equivalente … certificado profesional
  Y»): troba **2** parelles (`SSCE0110 → SSC_C_017_5B`, `IMAQ0110 → IMA_C_010_4B`). La revisió manual del
  pla 108 en va trobar **10**, amb redaccions diferents: apartats a)/b)/c) dins la mateixa disposició
  (RD 533/2025, RD 1157/2024, RD 1012/2026) i una **taula** afegida per un altre decret (RD 143/2024
  sobre el RD 569/2023, `FMEC0110 → FMEC0219_2`). L'equivalent pot ser un C LOMLOE (`SSC_C_004_4B`) o
  un certificat del pla antic encara vigent (`FMEC0219_2`).
- La cerca per UC (pla 106) ja afegeix resultats que no coincideixen pel nom i hi posa una nota
  (`ucHits`, `ucNotes` a `filteredRecords`, ~línia 3215 d'`index.html`). És el patró a seguir.

## Pas 0 — Investigació (s'atura amb un informe)

Informe a `plans/outputs/equivalencies-certificats-<data>.md`:

1. Per a cada XML de `backend/data/boe_xml/` i per als decrets del pla 108 que no hi siguin (RD 1012/2026
   BOE-A-2026-24616, RD 143/2024 BOE-A-2024-3537): totes les disposicions que continguin «equivalen».
   Classificar-les: (a) certificat derogat → certificat nou, (b) altres equivalències (titulacions,
   docència, PRL…), que **no** entren al pla.
2. Per a les del tipus (a): codi antic, denominació antiga tal com la cita la norma, ref nova, norma,
   disposició i apartat, i la cita literal. Indicar quines redaccions hi ha.
3. Comprovar que surten les 10 de l'informe del pla 108 (§2). Si en falta alguna, explicar per què.
4. Comprovar quants codis antics **encara són** al catàleg (`ofertes.json`, `plan_antiguo`) i quants no.

**STOP:** ensenyar l'informe al propietari abans del pas 1.

## Pas 1 — Lector d'equivalències (`scripts/boe_equivalencies.py`)

- Funcions pures (sense xarxa ni fitxers), com `boe_ocupaciones.py`: `equivalences_in(xml) -> list[dict]`,
  amb `{old_code, old_name, new_ref, norma, boe_id, on, cita}`. `cita` és el paràgraf literal sense
  etiquetes HTML; cap altra reescriptura.
- Reutilitzar `boe_ocupaciones.fetch_xml`, `paragraphs` i la descoberta de decrets; no duplicar-les.
- Una parella només s'accepta si al mateix paràgraf hi ha el codi antic, una forma de «equivalente» i
  una ref que existeix al catàleg vigent. Si no és així, va a una llista de «no resolts» de l'informe,
  mai al fitxer.
- Sortida: `backend/data/c_equivalencies.json`, `{old_code: [{ref, old_name, norma, boe_id, on, cita}]}`
  (llista: un codi antic pot equivaler a més d'un grau nou). Escriptura atòmica i el llindar compartit
  del pla 111 (no substituir el fitxer per un de buit o amb menys de la meitat d'entrades).
- Executar-lo dins `generate_ocupaciones.py` (job mensual i `POST /api/admin/refresh-ocupaciones`), que
  ja té els decrets a la mà. Comprovar abans que el job no es torna sensiblement més lent.
- Tests amb fixtures (fragments reals dels XML) de cada redacció trobada al pas 0, inclosa la taula del
  RD 143/2024. Un test que fixi les 10 parelles del pla 108.

## Pas 2 — API

- `GET /api/equivalencies`: el fitxer tal com és, amb cache per `mtime` (com `_get_graus_substituts`) i
  `{}` si no hi és. Afegir-lo a les capçaleres de cache de `test_grau_page.py::test_cache_control` si
  segueix el mateix patró.

## Pas 3 — Cercador (`index.html`)

- Carregar `/api/equivalencies` en mandra, només quan la cerca té forma de codi de certificat antic
  (`^[a-z]{4}\d{4}$`, i també `^[a-z]{4}\d{4}_\d$` per als del pla antic com `FMEC0219_2`) o quan
  coincideix amb una denominació antiga. Mateix patró que `loadUcIndex()`.
- Si la cerca coincideix amb un codi antic o una denominació antiga, els graus nous equivalents surten
  com a resultat, amb una nota (patró `ucNotes`):
  - CA: «Abans: SSCE0110 *Docencia de la formación profesional para el empleo*. Segons el Real Decreto
    86/2026 (disposició addicional 4a, 1), hi equival a tots els efectes.»
  - ES: «Antes: SSCE0110 *Docencia de la formación profesional para el empleo*. Según el Real Decreto
    86/2026 (disposición adicional 4.ª, 1), equivale a todos los efectos.»
  - El nom del decret enllaça a `https://www.boe.es/buscar/act.php?id=<boe_id>`. La denominació antiga
    va en castellà, tal com la cita la norma.
- Si el codi antic encara és al catàleg (`plan_antiguo`), surt com ara i, a més, l'equivalent amb la nota.
- Cap resultat no es marca com a «el mateix grau» ni «nou codi».
- Si la cerca coincideix amb un codi antic que no té cap equivalència al fitxer, no s'inventa res:
  surt el «sense resultats» de sempre.

## Pas 4 — Pàgina del grau nou (`/grau/<ref>`, `grau_page.py`)

- Secció curta «Certificados anteriores equivalentes»: el codi i la denominació antics, la norma
  enllaçada al BOE i la cita literal (en un `<blockquote>`). Ajuda qui busca «ssce0110» a Google a
  arribar a la pàgina bona.
- Test a `test_grau_page.py` amb una entrada de fixture.

## Pas 5 — Integració amb el pla 108

- `graus_retirats.info()` fa servir `graus_substituts.json` (manual) per als retirats que coneix. Si un
  retirat del registre té entrada a `c_equivalencies.json`, comprovar que el resultat coincideix amb el
  manual. Si no coincideix, **no** sobreescriure el manual: avisar-ho a l'informe i al resum final.
- No canviar res més del pla 108.

## Verificació

1. `python3 scripts/boe_equivalencies.py` des de l'arrel: imprimeix les parelles i els «no resolts»;
   hi surten les 10 del pla 108.
2. Al navegador, en CA i ES: `ssce0110`, `SSCE0110`, `imaq0110`, `sscs0108`, `fmec0110` i
   «docencia de la formación profesional para el empleo» troben el grau equivalent amb la nota i
   l'enllaç al BOE. `xxxx0000` dona «sense resultats».
3. `/grau/SSC_C_017_5B` mostra SSCE0110 com a certificat anterior equivalent, amb la cita.
4. Tests de backend i de JS en verd.

## STOP conditions

- Alguna de les 10 equivalències del pla 108 no es pot llegir sense escriure una regla específica per a
  aquell decret: informar-ne i esperar.
- Una disposició és ambigua (no es pot saber a quin certificat nou equival): mai triar-ne un.
- Calen més decrets dels que ja descobreix `boe_ocupaciones.py` i això obliga a canviar-ne la descoberta.

## Fora d'abast

- Equivalències de mòduls (B) i unitats (A): les normes no les donen una per una (informe del pla 108, §3).
- Títols de grau D derogats o renovats.
- Canviar el registre de retirats o `graus_substituts.json`.

## Execució (2026-12-05)

- Pas 0: informe a `plans/outputs/equivalencies-certificats-2026-12-05.md`. 11 equivalències (les 10 del pla 108 i
  «Auxiliar de ayuda a domicilio», sense codi). Decisió del propietari: **incloure també les que no tenen codi**
  (es troben per la denominació antiga).
- Per això el fitxer és una **llista** (`[{old_code|null, old_name, old_norma, ref, norma, boe_id, on, cita}]`) i no
  un diccionari per codi antic.
- `EXTRA_DECREES = ('BOE-A-2024-3537',)`: el RD 143/2024 (taula de soldadura) no estableix cap C del pla nou i el
  lector d'ocupacions no el baixa mai.
- El cercador carrega `/api/equivalencies` un cop en arrencar (unes desenes d'entrades, ~3 KB), no en mandra: cal
  per trobar les denominacions antigues.
- Pas 5: les 10 entrades de `graus_substituts.json` coincideixen amb les llegides del BOE (mateix equivalent i
  decret). No s'hi ha tocat res.
