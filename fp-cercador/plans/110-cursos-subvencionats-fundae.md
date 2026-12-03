# Pla 110 — Cursos subvencionats de tot l'Estat (Fundae) a les especialitats SEPE

Prioritat P2 · Mida M · Depèn de: 082 (especialitats SEPE al cercador), 101 (pàgina `/especialitat/<codi>`),
104 (investigació) · Origen: pla 104 i informe Fundae del 2026-12-03. Executable per un agent sense context.

## Context (llegir abans de començar)

- `plans/outputs/spike-cursos-fora-catalunya.md` (pla 104, 2026-11-27): la font és el cercador estatal de
  Fundae (`agora.fundae.es`), una sola petició, amb el codi d'especialitat del SEPE. 927 de 933 codis són al
  nostre catàleg (`sepe_especs.json`).
- `plans/outputs/fundae-teleformacio-2026-12-03.md`: **una persona de qualsevol província es pot inscriure**
  als cursos de teleformació (convocatòria SEPE 2024, BDNS 782005, art. 5.3). El límit és de situació laboral
  i de sector (art. 5.1 i 5.3), i la selecció la fa l'entitat (arts. 6 i 7).
- Avui (2026-12-03) el catàleg té 998 cursos (705 de teleformació, 282 presencials, 11 mixtos) de 867
  especialitats.

## Decisions del propietari (2026-12-03)

- **Versió prudent per l'avís legal de Fundae** (prohibeix reproduir els continguts del web): només desem i
  mostrem **dades de fet** (hi ha curs obert, modalitat, hores, províncies dels centres) i **enllacem a la
  fitxa de Fundae** per a tota la resta. **No** es copien objectius, descripcions, títols de Fundae, centres,
  telèfons ni correus. El títol que es mostra és el nostre (catàleg SEPE).
- **Tot l'Estat**, també per als usuaris de Catalunya, sense avís territorial.
- **A qui va dirigit**: una frase fixa basada en l'art. 5 de la convocatòria (citada), no deduïda per curs.
  El sector i els col·lectius de cada curs són a la fitxa de Fundae (enllaç).
- **Sense alertes** en aquest pla (possible pla posterior, com el 102).

## Regles del projecte

- Codi, comentaris i commits en anglès (convencionals, sense atribució d'IA). Interfície en català i
  castellà a `frontend/i18n.js` (pujar `?v=` a totes les pàgines, `I18N_VERSION` a `backend/grau_page.py` i
  l'assert de `backend/tests/test_grau_page.py`). Cap literal dins `x-text`. `x-if` amb una sola arrel.
- Cap dependència nova. Tests des de `backend/`:
  `python3 -m pytest -q --ignore-glob='tests/*scraper*' --ignore=tests/test_pipeline.py`. Els tests no
  escriuen mai a `backend/data/` ni fan peticions de xarxa.
- **Zero inferències**: cap dada que no surti tal qual de Fundae o de la convocatòria.
- Desplegament només amb el vistiplau del propietari; mai reiniciar durant un refresc
  (`curl -s localhost:8033/api/refresh-status`).

## Què s'ha de fer

### 1. Lector (`backend/scrapers/fundae_scraper.py`)

- Una petició: `GET https://agora.fundae.es/Buscador/BuscarRecursosFormativosFundaeSEB?idCatalogo=3`
  (~1,5 MB). **No** fer mai el `POST /Buscador/AltaHistorialBusquedas` que fa la web.
- **Certificat:** el servidor no envia l'intermedi de la FNMT («AC SERVIDORES SEGUROS TIPO2 G2R»).
  Desar-lo a `backend/scrapers/certs/fnmt-ac-servidores-seguros-tipo2-g2r.pem`, baixat **de la web oficial
  de la FNMT** (deixar escrita la URL i l'empremta SHA-256 al comentari del fitxer), i passar a `requests`
  un paquet = `certifi` + aquest intermedi. **Mai** `verify=False`. Provar-ho des del VPS (`ssh contabo`)
  abans de seguir: si falla, ATURAR-SE i informar.
- Abans d'escriure el parser, desar una mostra real a `backend/tests/fixtures/fundae_catalogo_mostra.json`
  (retallada a ~20 cursos de modalitats diferents) i comprovar-hi els noms reals dels camps (l'informe en
  cita `codigoTitulacion`, modalitat, hores, `listaProvincias`; confirmar-los).
- Sortida per curs, **només aquests camps**: `codi` (especialitat SEPE), `modalitat` (`teleformacio` |
  `presencial` | `mixta`), `hores`, `provincies` (llista tal com ve), `url`
  (`https://experienciafundae.es/ficha-curso/oferta/<modalitat>/<codi>`, comprovar-ne el format real amb un
  curs obert al navegador).
- Agrupar per especialitat: `{codi: [{modalitat, hores, provincies, url}]}`.
- Validació abans de substituir el fitxer (com `sepe_scraper.validate_rows`): llista no buida, ≥ 300 cursos,
  cada `codi` amb el format dels codis SEPE; si falla, es conserva el fitxer anterior.

### 2. Refresc

- `pipeline.refresh_fundae_cursos(data_dir)`, al costat de `refresh_sepe_especs`: escriu
  `backend/data/fundae_cursos.json` (atòmic) amb `{actualitzat, cursos: {codi: [...]}}`. **No fatal**: si
  falla, es registra i s'avisa l'admin com el SEPE (`_notify_admin_soc_failure`, segell propi), i el refresc
  continua. Cridar-lo una vegada per refresc setmanal.

### 3. Backend

- `_fundae_index()` amb memòria cau per mtime.
- `/api/sepe/especialitats`: camp compacte nou `fu` = nombre de cursos oberts a Fundae (0 si cap) i `fut` =
  quants són de teleformació. No fer créixer més la resposta.
- `/api/sepe/especialitat/<codi>` i la pàgina `/especialitat/<codi>` (`especialitat_page.py`): llista de
  cursos (modalitat, hores, províncies dels centres, enllaç «Veure el curs a Fundae») i la data
  d'`actualitzat`.

### 4. Interfície

- Pestanya «Especialitats SEPE» (`index.html`): etiqueta «Curs subvencionat obert» a la fila si `fu > 0`
  (amb «en línia» si `fut > 0`); filtre nou «Amb curs subvencionat obert» (i, dins, «només en línia»).
- Desplegable de l'especialitat i pàgina pública: bloc «Cursos subvencionats a tot l'Estat» amb la frase
  fixa d'a qui va dirigit (vegeu sota) i els cursos; cada curs enllaça a Fundae (`rel="noopener"`).
- Frase fixa (CA/ES), amb la cita: «Cursos gratuïts de la formació estatal per a persones ocupades.
  S'hi poden apuntar persones de qualsevol lloc d'Espanya; segons el programa, són per a treballadors d'un
  sector, autònoms o persones aturades, i l'entitat fa la selecció. A la fitxa de Fundae hi ha el sector i a
  qui va dirigit cada curs.» + enllaç a la convocatòria (BDNS 782005, art. 5).
- `fonts.html`: fila nova (font, què se n'obté, on es fa servir, com es llegeix) i nota sobre l'avís legal
  (només dades de fet + enllaç). «Per què GrausFP?» (`#sepe`): un paràgraf.

### 5. Tests

- Parser amb la mostra real (camps, agrupació per codi, URL).
- Validació: llista buida o massa curta → no substitueix el fitxer.
- `/api/sepe/especialitats` porta `fu`/`fut`; especialitat sense cursos → 0.
- Pàgina `/especialitat/<codi>` amb cursos i sense; escapament HTML; cap camp que no sigui dels permesos
  (cap objectiu ni centre).
- El lector mai fa POST (simular `requests` i comprovar els mètodes cridats).

## Verificació

- Local: refresc del lector contra Fundae (una petició), comprovar recompte (~1.000 cursos, ~700 en línia),
  `ADGD0003` amb els seus cursos i l'enllaç que obre la fitxa correcta.
- Navegador: etiqueta i filtre a la pestanya SEPE, bloc al desplegable i a `/especialitat/ADGD0003`, en
  català i castellà, mòbil i escriptori.

## En desplegar

- `git pull`, reiniciar (canvia `app.py`; abans `/api/refresh-status`), executar una vegada
  `refresh_fundae_cursos` al VPS amb el python del venv (o esperar el refresc del diumenge) i comprovar
  `backend/data/fundae_cursos.json` i `/api/sepe/especialitats`.

## Fora d'abast

- Alertes de cursos nous de Fundae (com el pla 102): pla posterior si el propietari ho vol.
- Centres, dates de preinscripció i col·lectius per curs (`RecuperarDifusionesRFO`,
  `RecuperarColectivosDeDifusion`): una petició per centre i dades que l'avís legal desaconsella copiar.
- Ofertes autonòmiques (Madrid, País Basc…): vegeu l'informe del pla 104.
