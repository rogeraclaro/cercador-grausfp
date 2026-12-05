# Pla 115 — Equivalències automàtiques per a cada baixa de certificat

Prioritat P2 · Mida M · Depèn de: 108 (registre de baixes), 113 (equivalències del BOE) · Origen: el
propietari, 2026-12-05 («a l'actualització setmanal ja sabem quins C es donen de baixa»). Executable per un
agent sense context.

## El problema

El pla 113 llegeix les equivalències «certificat derogat → certificat nou» dels decrets del BOE que hi ha a
la memòria cau (`backend/data/boe_xml/`). Aquesta memòria cau l'omple el lector d'ocupacions
(`scripts/boe_ocupaciones.py`), que només troba els decrets que **creen** certificats C nous: als sumaris
del BOE filtra els títols amb `_SUMARIO_RE = r'certificados? profesional|grados C'`
(`scripts/audit_c_modulos_boe.py`).

Hi ha equivalències en decrets d'un altre tipus. Les de soldadura (`FMEC0110`, `FMEC0210`) són en una taula
del RD 143/2024, el títol del qual diu «se establece el Curso de especialización… y se modifican el Real
Decreto 546/2023… y el Real Decreto 569/2023». Aquell filtre no l'agafa mai i s'ha hagut d'afegir a mà
(`EXTRA_DECREES` a `scripts/boe_equivalencies.py`). Una equivalència futura d'aquest tipus es perdria sense
que ningú se n'assabentés.

El que sí que sabem cada setmana: el refresc anota a `backend/data/graus_retirats.json` (pla 108) cada grau
que desapareix del catàleg, amb la data (`pipeline.write_catalog` → `graus_retirats.record_refresh`).

## Regles del projecte

- **Zero invents o inferències.** Una equivalència només existeix si una norma la diu, amb la cita literal.
  Aquest pla només amplia **on** es busquen els decrets; el lector del pla 113 (`equivalences_in`) no canvia.
- Codi, comentaris i commits en anglès (convencionals, **sense cap línia d'atribució d'IA**). Textos
  d'interfície (panell d'admin) en català, com la resta del panell.
- Cap dependència nova. Tests des de `backend/`:
  `python3 -m pytest -q --ignore-glob='tests/*scraper*' --ignore=tests/test_pipeline.py` (fora del sandbox).
  Els tests no escriuen mai a `backend/data/` ni fan peticions de xarxa: sumaris i XML amb fixtures.
- Desplegament amb `systemctl reload fp-cercador` (pla 114), només amb el vistiplau del propietari i fora de
  les franges de `deploy/DEPLOY.md`.

## Estat comprovat (2026-12-05)

- Registre de baixes a producció: 73 graus, 2 de C (`SSCS0108`, `SSCS0208`, absents des del 29-11). Tots
  dos tenen equivalència a `c_equivalencies.json`.
- `c_equivalencies.json` a producció: 11 equivalències, cap sense resoldre.
- Sumaris del BOE: `audit.fetch_sumario(day, cache_dir)` (API `datosabiertos/api/boe/sumario/AAAAMMDD`,
  memòria cau per dia, 1 s entre peticions) només torna els ítems que passen `_SUMARIO_RE`.
- Avisos a l'admin per correu: `pipeline._notify_admin_soc_failure` (correu a `ADMIN_ALERT_EMAIL`, límit
  d'un cada 24 h per font amb un fitxer de segell).

## 1. Cerca del decret d'una baixa (`scripts/boe_equivalencies.py`)

- Funció nova `find_decrees_for(codes, since, until, cache_dir)` → `{codi_antic: boe_id}`:
  - Recorre els sumaris del BOE dia a dia, de `since` a `until`.
  - Filtre de títols **més ample** que `_SUMARIO_RE`: reials decrets i ordres que parlin de formació
    professional (`r'(Real Decreto|Orden).*(certificado|profesionalidad|Formación Profesional|curso de
    especialización|título de Técnico)'`, ajustar-lo al pas 0). Afegir un paràmetre de filtre a
    `fetch_sumario` en lloc de copiar-la. La memòria cau dels sumaris ha de distingir el filtre: un sumari
    desat amb el filtre estret no serveix per a l'ample.
  - Per a cada ítem, `bo.fetch_xml` (memòria cau) i `equivalences_in`. Es queda el decret si alguna
    equivalència té `old_code` entre els codis buscats.
  - S'atura quan els ha trobat tots.
- Finestra: **12 mesos** abans de la data de baixa fins avui. Exemple: el RD 86/2026 (SSCE0110) és del
  febrer i el ministeri va treure el certificat més tard; el RD 1012/2026 (SSCS0108) és del 24-11 i la baixa,
  del 29-11.
- Cost: la primera vegada, uns 250 sumaris (dies amb BOE en 12 mesos) a 1 s cadascun, més els XML del filtre.
  Comprovar-ho al pas 0. Les vegades següents van a la memòria cau.

## 2. Llista de decrets d'equivalències, sense constants a mà

- `EXTRA_DECREES` passa a ser un fitxer, `backend/data/decrets_equivalencies.json`:
  `{boe_id: {"codis": [...], "trobat": "AAAA-MM-DD"}}`.
  - Hi entra el RD 143/2024 com a primera entrada (migració).
  - `build()` llegeix la memòria cau més els decrets d'aquest fitxer.
- El fitxer és a `backend/data/` (no versionat, com la resta de dades) i s'escriu atòmicament.

## 3. Disparador setmanal

- Després del refresc setmanal, **fora** de `write_catalog` (no ha d'endarrerir ni fer fallar el catàleg):
  - C del registre de baixes sense cap entrada a `c_equivalencies.json` (ni per `old_code` ni per `ref`).
  - Si n'hi ha: `find_decrees_for` amb la finestra del punt 1, afegir els trobats a
    `decrets_equivalencies.json` i tornar a generar `c_equivalencies.json` (`build_and_write`).
- Mirar a `pipeline.run` / `scheduler_service.run_refresh_job` el lloc on encaixa, com els altres passos no
  fatals (`warnings`).
- Si la cerca falla (BOE caigut), no és fatal: s'anota a `warnings` i es torna a provar la setmana
  següent.

## 4. Avís quan no es troba

- Si després de la cerca una baixa de C continua sense equivalència:
  - Correu a l'admin amb el codi, la denominació, la data de baixa i la finestra buscada. Reutilitzar
    `_notify_admin_soc_failure` (o generalitzar-la sense duplicar-la), amb un segell propi
    (`last_equiv_alert.json`): un correu per setmana com a molt, no un per refresc.
  - Al panell d'admin, secció nova «Baixes sense equivalència» (`admin.html`, mateix patró que
    `section-misses`), amb un endpoint d'admin (`/api/admin/baixes-sense-equivalencia`, mateix control de
    sessió que la resta de `/api/admin/*`).
- Una baixa sense equivalència pot ser legítima: un certificat derogat sense substitut. El panell ho diu
  així («cap norma trobada»), sense deduir res. Es pot marcar com a revisada (fitxer de revisades) perquè
  deixi d'avisar.

## Pas 0 — Investigació (s'atura amb un informe)

Informe a `plans/outputs/equivalencies-automatiques-<data>.md`:

1. Amb el filtre ample, quants ítems per dia surten als sumaris i quant triga una finestra de 12 mesos sense
   memòria cau.
2. Prova a la inversa: els 10 codis amb equivalència i les seves dates de baixa (de l'informe del pla 108)
   → `find_decrees_for` els troba tots, incloent-hi el RD 143/2024, **sense** `EXTRA_DECREES`.
3. Si algun no surt amb el filtre proposat, quin títol té i com s'ha d'ampliar el filtre.

**STOP:** ensenyar l'informe al propietari abans del punt 1.

## Verificació

1. Tests amb fixtures: un sumari amb el RD 143/2024 (títol de curs d'especialització) i un sense cap decret
   rellevant; `find_decrees_for` troba el primer i no el segon.
2. Test del disparador: una baixa amb equivalència no fa res; una sense equivalència crida la cerca; si la
   cerca no troba res, s'avisa (correu simulat) i surt a l'endpoint d'admin.
3. A producció: el panell «Baixes sense equivalència» és buit (avui totes en tenen) i
   `decrets_equivalencies.json` conté el RD 143/2024.

## STOP conditions

- La prova inversa del pas 0 no troba algun dels 10 decrets amb cap filtre raonable.
- La finestra de 12 mesos sense memòria cau triga més d'uns minuts i el refresc setmanal se'n ressent.
- Calgués canviar `equivalences_in` (el lector del pla 113) per encaixar-hi un decret nou.

## Fora d'abast

- Baixes de graus A i B: les normes no en donen equivalències una per una (informe del pla 108, §3).
- Buscar equivalències **abans** que el ministeri doni de baixa el certificat.
