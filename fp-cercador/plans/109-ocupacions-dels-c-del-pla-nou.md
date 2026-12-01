# Pla 109 — Ocupacions dels certificats C del pla nou (LOMLOE) a la cerca per ocupació

Prioritat P2 · Mida M · Depèn de: 047 (cerca per ocupació), 078/080 (decret de cada C) · Origen: pla 108, 2026-12-01.
Executable per un agent sense context.

## Context

- La cerca per ocupació llegeix `backend/data/ocupaciones.json`, que genera `scripts/generate_ocupaciones.py`
  (també `POST /api/admin/refresh-ocupaciones`). Per als C, l'única font és el buscador de certificats de
  todofp (`POST /buscadorcertificados/pdfPT`), que **només té els certificats del pla antic**.
- Resultat (índex de producció, 2026-12-01): 568 certificats C amb ocupacions i **cap dels 401 C del pla
  nou** (codis `XXX_C_NNN_NB`). Cap certificat LOMLOE surt mai a la cerca per ocupació; tampoc
  `SSC_C_004_4B`, el que substitueix SSCS0108/0208 (pla 108).
- La fitxa del buscador de graus (`/buscadorgradosfp/ficha?grado=C&id=…`) **no porta ocupacions**
  (comprovat el 2026-12-01 amb `SSC_C_004_4B` i `ADG_C_001_3B`).
- Font oficial candidata: el reial decret de cada certificat. Exemple, RD 1012/2026 (BOE-A-2026-24616),
  art. 7.2: «Las ocupaciones y puestos de trabajo más relevantes son los siguientes: a) Auxiliares de
  ayuda a domicilio. b) Cuidadores y cuidadoras de personas en situación de dependencia… c) Gerocultores y
  gerocultoras. …».
- El decret de cada C ja està localitzat: `scripts/audit_c_modulos_boe.py` (decrets de família RD
  207–213/2025 i RD 86/2026) i `plans/outputs/boe_certificados_individuales.json` (decrets individuals,
  pla 080: «sense decret 32 → 0»). Alguns C surten de reials decrets de **títols de grau D** (p. ex.
  RD 533/2025, Servicios funerarios; RD 1157/2024, Sanidad ambiental), que ofereixen C, B i A: cal
  comprovar si aquests porten ocupacions per a cada C o només per al títol.
- **Regla del propietari: zero invents o inferències.** Cada ocupació es desa tal com l'escriu el decret.
  Mai s'assigna a un C una ocupació del títol D si el decret no la hi lliga explícitament.

## Convencions

- Codi, comentaris i commits en anglès (convencionals, sense atribució d'IA). Interfície en català i
  castellà a `frontend/i18n.js` si cal text nou (pujar `?v=`, `I18N_VERSION` i l'assert de `test_grau_page.py`).
- Tests des de `backend/`: `python3 -m pytest -q --ignore-glob='tests/*scraper*' --ignore=tests/test_pipeline.py`.
  Els tests no escriuen mai a `backend/data/`.
- Cap dependència nova. No desplegar sense l'aprovació del propietari; mai reiniciar durant un refresc.

## Què s'ha de fer

0. **Investigació (s'atura amb un informe a `plans/outputs/ocupacions-c-lomloe-<data>.md`).**
   - Llista dels 401 C del pla nou amb el seu decret (BOE-A-…), reutilitzant les fonts de 078/080.
   - Per a cada decret, on són les ocupacions: article d'«Entorno profesional» del certificat (com el RD
     1012/2026), apartat del títol D, o enlloc. Comptar els tres casos.
   - En els decrets de títol D que ofereixen C: dir si hi ha ocupacions per C o només per al títol.
   - Format real del text (llistes amb lletres, punts i coma, línies partides, gènere doble «cuidadores y
     cuidadoras»): proposar com es parteix cada ocupació **sense reescriure-la**.
   - Comparar amb el format de les ocupacions LOE ja indexades (`norm`) i dir si la cerca les trobarà
     igual (p. ex. «Gerocultores y gerocultoras» vs «Gerocultor»). Si cal sinònim o normalització, proposar-ho
     com a regla de cerca, no com a canvi del text desat.
   - **Aturar-se i ensenyar l'informe al propietari.**

1. **Lector de decrets** (`scripts/` o `backend/scrapers/`, segons l'informe): per a cada C LOMLOE, llegeix
   l'XML del BOE (`https://www.boe.es/diario_boe/xml.php?id=…`, una petició per segon, amb memòria cau a
   disc) i en treu les ocupacions literals. Els C sense ocupacions al decret es llisten a part (no es
   dedueixen d'enlloc).

2. **`ocupaciones.json`**: el generador hi afegeix les entrades dels C LOMLOE amb el mateix format
   (`grado: 'C'`, `codigo`, `denominacion`, `familia`, `ficha_url: null`) i un camp nou de font
   (`font: 'BOE-A-…'`) si l'informe ho aconsella. No toca les entrades LOE.

3. **Tests**: parseig d'un decret de mostra (fixture amb el text real), un decret sense ocupacions, cap
   entrada de C LOMLOE sense font, i la cerca per ocupació trobant `SSC_C_004_4B` per «gerocultor».

4. **Fer-ho constar** a `fonts.html` (fila «Seccions "Salidas profesionales"»): els C del pla nou, del
   reial decret de cada certificat.

## En desplegar

- Regenerar `ocupaciones.json` al VPS amb el python del venv (o `POST /api/admin/refresh-ocupaciones`) i
  copiar-ne abans una còpia (`ocupaciones.json.bak-<data>`). No cal reiniciar si només canvia el fitxer
  (comprovar-ho: `_get_ocupaciones` el rellegeix per mtime).

## Fora d'abast

- Ocupacions dels B i A (cap font oficial per mòdul).
- Traduir les ocupacions al català.
