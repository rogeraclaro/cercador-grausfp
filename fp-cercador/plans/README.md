# Implementation Plans

Generats per l'skill `improve` el 2026-06-10, contra el commit `5dc92a1`.
Executa'ls en l'ordre de la taula tret que les dependències diguin una altra
cosa. Cada executor: llegeix el pla sencer abans de començar, respecta les
seves STOP conditions i actualitza la teva fila en acabar.

**Llegeix primer `plans/instructions.md`** — explica com executar cada pla,
amb quins prerequisits i quins passos manuals calen al servidor.

## Execution order & status

| Plan | Títol | Priority | Effort | Depends on | Status |
|------|-------|----------|--------|------------|--------|
| 001 | Aïllar tests de dades reals + netejar historial contaminat | P1 | S | — | DONE |
| 002 | Reparar la suite de tests (arquitectura actual) | P1 | M | 001 | DONE |
| 003 | Eliminar pdf_scraper mort i pdfplumber | P2 | S | 002 | DONE |
| 004 | gunicorn a 1 worker + threads | P1 | S | — | DONE |
| 005 | El refresh programat escriu historial (history.py) | P1 | S | 001 | DONE |
| 006 | Aprimar historial (11,5 MB → KB), gzip, cache ofertes | P2 | M | 005 | DONE |
| 007 | Debug de Flask fora per defecte | P2 | S | — | DONE |
| 008 | Eliminar 6 variants mortes del frontend | P2 | S | — | DONE |
| 009 | Escapar dades scrapejades a historial.html | P2 | S | — | DONE |
| 010 | Treure artefactes de dades del git | P2 | S | 001 (recomanat) | DONE |
| 011 | Actualitzar documentació obsoleta (cookies/UUID) | P3 | S | 007 (i millor després de 003, 004, 006, 010) | DONE |
| 012 | Vendoritzar Alpine.js (treure CDN) | P3 | S | — | DONE |
| 013 | [SPIKE opcional] Dades extra Grado C | P3 | M | — | DONE |
| 014 | [SPIKE opcional] Feed de novetats RSS/JSON | P3 | S-M | 005, 006 | DONE |
| 015 | [SPIKE] Centres per grau (fonts, estats, contacte) | P3 | M-L | — (millor després de 005/006; coordinar amb 013) | DONE |
| 016 | [SPIKE — F1] Login d'usuaris (fonament del roadmap) | P2 | M | — (millor amb 001–007 DONE) | DONE |
| 016b | [OPCIONAL] URL web dels centres | P3 | S | 016 | DONE |
| 017 | [SPIKE — F3] Alertes personalitzades de novetats | P2 | M | 016, 005, 006 | DONE |
| 018 | [SPIKE — F7] Observatori públic de l'oferta FP | P2 | S-M | 005, 006 | DONE |
| 019 | Migració a domini propi (checklist manual VPS) | P3 | S | — (quan hi hagi domini) | DONE (opció A: grausfp.es afegit al site existent; verificat 2026-11-15) |
| 020 | Enriquiment Grado C (LOE): durada, Annexe PDF, Europass, BOE | P2 | M | 001, 002, 006 | DONE |
| 021 | Construir feed de novetats RSS 2.0 i JSON Feed | P2 | S | 005, 006, 014 | DONE |
| 022 | API i frontend per a centres per oferta | P2 | M | 015, 016b | DONE |
| 023 | Login F1-A: Base de dades i model de dades | P2 | S | 016 (spike DONE) | DONE |
| 024 | Login F1-B: Backend auth (endpoints + email) | P2 | M | 023 | DONE |
| 025 | Login F1-C: Frontend auth (pàgines + auth.js) | P2 | S-M | 024 | DONE |
| 026 | Login F1-D: Hardening i documentació de desplegament | P2 | S | 024, 025 | DONE |
| 027 | Gate centres per oferta darrere del login (preview 3 per anònims) | P2 | M | 023–026 | DONE |

| 028 | Backend motor d'alertes F3 (alerts_service + CRUD endpoints) | P1 | M | 017, 023–027 | DONE |
| 029 | Frontend gestió d'alertes F3 (alertes.html + alertes.js + botó index) | P1 | M | 028 | DONE |
| 030 | [F7] Migració 002 SQLite + persistència observatory_snapshots | P2 | S | 018 (spike DONE) | DONE |
| 031 | [F7] Endpoint `/api/observatory` (dades agregades per a gràfics) | P2 | S | 030 | DONE |
| 032 | [F7] Pàgina `observatori.html` — primer increment (V1 + V3 + V6) | P2 | M | 031 | DONE |
| 033 | [F7] Gràfics addicionals (V2 + V4) + SEO refinament | P3 | S | 032 + 4 setm. dades | TODO |
| 034 | [F8] Botó "Exporta CSV" al cercador | P2 | S | — | DONE |
| 035 | [F8] Selecció centres checkbox → pin + columna CSV | P2 | M | 034 MERGED | DONE |
| 036 | Panell admin — llistar, desactivar i eliminar usuaris | P2 | M | 023–026 DONE | DONE |
| 037 | Admin s'autentica via sessió normal + guard admin.html | P2 | M | 023–026 DONE | DONE |
| 038 | [F4-A] Backend seguiment de centres (BD + servei + endpoints + hook) | P2 | M | 022, 028, 037 | DONE |
| 039 | [F4-B] Frontend seguiment de centres (botó index + seguiment.html) | P2 | M | 038 | DONE |
| 040 | [F9] Multiidioma CA/ES — `i18n.js` global + selector topbar + totes les pàgines | P2 | L | — | DONE |
| 041 | [SPIKE — F5] Itineraris formatius A→B→C→D — validació de fonts | P2 | M | — | DONE |
| 042 | [F5] Itineraris formatius A→B (local) + C→D via ciclosFP | P2 | L | 041 DONE | DONE |
| 043 | [SPIKE — F5] Investigació fonts C LOMLOE→D i B→C LOE — reorientat 2026-09-06 a B LOMLOE→C LOMLOE (`plans/outputs/spike_043_results.md`: VIABLE, 99 % cobertura) | P2 | M | 042 DONE | DONE (C LOMLOE→D resolt 2026-09-06: `plans/outputs/spike_c_lomloe_d_results.md`, VIABLE 381/400) |
| 044 | [F5] Enriquir ciclos_fp.json amb ficha_url de cada cicle D | P2 | S | 043 DONE | DONE |
| 045 | [F5] B→C LOE — índex UC codes (Annexo PDF) + endpoint + UI | P2 | L | 044 DONE | DONE |
| 046 | [F5] Índex invers B→C LOE — des d'un Grado B mostrar els Certificats C | P2 | S | 045 DONE | DONE |
| 047 | [F6] Cerca per ocupació/sortida professional (MVP castellà, C+D+E) | P2 | L | — (spike `.planning/spikes/001-003` DONE) | DONE (en producció: master + `ocupaciones.json` al VPS) |
| 048 | Unificar cercador d'ocupació dins index.html (mode toggle + gating preview/mur + repr Targetes/Taula) | P2 | L | 047, 023–027 DONE | DONE |
| 049 | Renovació automàtica de l'índex d'ocupacions (endpoint admin + job mensual) | P2 | S | — | DONE |
| 050 | Cerca d'ocupació en català: sinònims CA↔ES + regles de sufix | P2 | S–M | — | DONE |
| 051 | Dashboard d'usuari centralitzat (`perfil.html`) | P2 | M | 023–029 DONE | DONE |
| 052 | Sign in with Google (OAuth 2.0) | P2 | M | 023–026 DONE | DONE |
| 053 | Preferències d'email: toggle global per a notificacions automàtiques | P2 | M | 023–026, 051 DONE | TODO |
| 054 | Verbositat processos admin + gestió de canvis de centres | P2 | M | 016 DONE | DONE |
| 055 | Centres per a Grado C LOMLOE (spike `plans/outputs/spike_centres_abc_results.md`) | P2 | S | 016 DONE | DONE (desplegat 2026-09-06: 1.213 relacions, 249/400 C-nou amb centres) |
| 056 | Centres heretats per a graus A/B LOE via certificat C pare (derivació en memòria) | P2 | S–M | 045, 055 DONE | DONE (desplegat 2026-09-06: 3.643 ofertes A/B amb centres heretats; RSS 26 MB) |
| 057 | `bc_lomloe.json` (B→C LOMLOE via fitxa todofp) + centres heretats A/B pla nou + `/api/itinerari` LOMLOE | P2 | M | 055, 056 DONE, spike 043 | DONE (desplegat 2026-09-06 d3f9d0f; bc_lomloe.json 400/400, /count 9.079 claus, RSS 26 MB) |
| 058 | C LOMLOE → D via mòduls compartits (`d_modulos.json` + derivació) + panell de detall per a C de pla nou | P2 | S–M | 057 DONE, spike `spike_c_lomloe_d_results.md` | DONE (desplegat 2026-09-06 8b75187; `d_modulos.json` 194/195 D — 1 fitxa todofp amb bucle de redirecció, saltada; 381/400 C LOMLOE amb ≥1 cicle D, 355 coberts sencers) |
| 059 | FPO (SOC Catalunya): `soc_scraper.py` (Algolia `query` paginat dels 3 índexs), pipeline no-fatal, `/api/fpo/*`, historial i avís admin | P3 | M | — | DONE (desplegat 2026-09-06; snapshot 1.035 cursos / 2.974 especialitats / 2.708 centres en ~2s; 220 especialitats amb ≥1 curs, 720 cursos són cert. prof.; l'endpoint `browse` d'Algolia dona 403 amb la clau pública → es pagina amb `query`+`page`) |
| 060 | FPO: tercer mode "Cursos FPO (Catalunya)" al cercador (filtres Família→Àrea→Especialitat + comarca→municipi), panell de detall, bloc a la fitxa dels C de pla antic, secció a `fonts.html` | P3 | M–L | 059 DONE | DONE (validat amb server local + snapshot SOC; 220 especialitats, dependents OK, panell amb cursos/centres/badges, deep-link `?mode=fpo&esp=`, bloc "També s'ofereix…" als C de pla antic amb ≥1 curs FPO, CA/ES; cap canvi de backend) |
| 061 | FPO: favorits (especialitat + cursos, migracions 009/010), pestanya "Especialitats FPO" a perfil, targeta + refresc a admin | P3 | M | 059, 060 DONE | DONE (TDD backend: migracions 009/010, `/api/fpo/favorites*` amb sessió, `POST /api/admin/refresh-fpo` async + `GET /api/admin/fpo-status`; pestanya perfil + ganxo ⭐/checkbox al cercador + targeta admin; validat amb server local + BD de test; CA/ES) |
| 062 | FPO extern: scrapers de PIMEC (endpoint AJAX, paginat fins a pàgina buida, àrea per escaneig) i Foment (sitemap sense fragments, edicions), `ext_cursos.json`, bloc no fatal al pipeline amb snapshot segur per font | P3 | M | 059 DONE | DONE (TDD, 25 tests nous sense xarxa; verificat en real 2026-09-25: PIMEC 417 cursos, Foment 142 edicions; no desplegat) |
| 063 | FPO extern: especialitats sintètiques (`fpo_ext.py`), família per àrea/codi de certificat (fallback FCO), estat `finalitzat` derivat en llegir, `/api/fpo/*`, favorits sense migració, hook a `refresh-fpo` | P3 | M | 062 | DONE (TDD, 23 tests nous, 4 commits; cobertura d'àrees verificada amb dades reals 2026-09-25; no desplegat) |
| 064 | FPO extern: insígnies de font/tipus, filtres Font i Tipus, i18n CA/ES, perfil, `fonts.html`, `historial.html`; desplegament | P3 | M | 062, 063 | DONE (sense suite de tests; verificat amb Playwright sobre dades reals 2026-09-25: Font/Tipus, files i edicions externes, perfil, fonts i historial en CA/ES, 0 errors de consola; desplegat a producció 2026-09-25/26 amb refresc d'admin) |
| 065 | SOC pla B: si Algolia falla, refrescar `soc_cursos.json` des del fitxer oficial de dades obertes (`ofertaCursos.json`), amb estat conservador i snapshot anterior com a base; avís a l'admin i etiqueta a l'historial | P3 | S–M | 062, 064 | TODO |
| 066 | FPO extern: Cecot (`/courses/list`, 25 cursos) i CCOO/Fundació Paco Puerto (API REST WordPress, 70 cursos FPO) a `ext_cursos.json`; família explícita (`familiaCodi`); insígnies, i18n i `fonts.html` | P3 | M | 062, 063, 064 | DONE (TDD, 14 tests nous + ajustos a test_ext_refresh; verificat en real 2026-09-26: Cecot 25, CCOO 70 (61 especialitats), UI i fonts/historial en CA/ES, 0 errors de consola; desplegat (verificat al VPS el 2026-11-18: Cecot 25 i CCOO 17 cursos a `ext_cursos.json`)) |
| 067 | FPO: paginar el llistat del mode «Cursos FPO» com fa la part de graus A–E (`pageSize`, `buildPagination`, controls i textos reutilitzats). Ara pinta totes les files de cop (~630; ~730 amb Cecot i CCOO). Cal revisar l'expandit de files, el `?esp=` i el reset de pàgina en filtrar | P3 | S | 064 | DONE (només frontend: `fpoPage` propi, 50 per pàgina, mateixos controls i textos que graus; verificat amb Playwright sobre 749 files en CA/ES, `?esp=` i mode graus intactes, 0 errors de consola; desplegat (verificat al VPS el 2026-11-18)) |
| 068 | Graus A: panell "En què consisteix" amb el resultat d'aprenentatge (RA) i l'estàndard de competència del B pare, extrets de les fitxes B de todofp (`b_contingut.json`, bloc no fatal al pipeline, camp `contingut` a `/api/itinerari`) | P2 | M | — | DONE (TDD, 286 tests verds; 5.858 A LOMLOE amb RA; corregit el pare dels 2.849 A LOE, l'heurística pel número n'encertava 3; verificat amb Playwright en CA/ES; desplegat (verificat al VPS el 2026-11-18: `b_contingut.json` i `a_loe_pares.json` presents i refrescats)) |
| 069 | Pestanya "Feedback" a totes les pàgines (diàleg natiu, anònims amb email obligatori, honeypot + límit per IP), taula `feedback` (migració 011), avís per email al propietari i secció "Comentaris" a l'admin | P2 | M | 023–026, 036/037 DONE | DONE (TDD, 34 tests nous; migració 011 automàtica en arrencar; verificat amb Playwright: anònim/amb sessió, honeypot, límit, admin, CA/ES, 1440/375 px; desplegat (verificat al VPS el 2026-11-18: taula `feedback` creada). `FEEDBACK_NOTIFY_EMAIL` NO és a `backend/.env` del VPS: sense ell no arriba cap avís per correu) |
| 070 | Registre: no revelar si un email ja té compte (ara respon 409 "ja registrat"). Decisió de producte pendent; opció recomanada: resposta idèntica + email "ja tens compte" | P3 | S | — | DONE (2026-12-03, opció A) |
| 071 | Itinerari: endpoint `/api/itinerari/complet` (cadena sencera ascendents+descendents com a nodes/arestes, `depth=1` per explorar) + relació inversa D→C. Spec `docs/superpowers/specs/2026-10-23-itinerari-visual-design.md` | P2 | M | — | DONE |
| 072 | Itinerari: pàgina pública `itinerari.html` (timeline A·B·C·D·E a l'ordinador, arbre desplegable al mòbil, clic recentra) + línia resum i botó al panell del cercador | P2 | M–L | 071 | DONE |
| 073 | Itinerari: pestanya "Graf" (Cytoscape.js vendoritzat, excepció al CLAUDE.md) amb arrossegar/zoom i exploració per doble clic; només ordinador | P3 | M | 071, 072 | DONE |
| 074 | Cursos E: scraper dels requisits d'accés de todofp (relació D→E: per enllaç, per nom i overrides manuals), bloc no fatal al pipeline, avís d'unmatched a l'admin i columna E a l'itinerari | P2 | M | 071 (per exposar-ho) | DONE |
| 075 | Cercador: millores UX/a11y d'una revisió externa (etiquetes de filtres traduïdes, `aria-pressed` CA/ES, Favorits amb teclat, "Suggeriments", 100 files + primera/última, "Sense centres registrats", cor visible, un sol botó d'alertes) | P2 | S–M | — | DONE (50 files: STOP de rendiment) |
| 076 | Identificadors estables (`ref`) per a favorits, enllaços compartits, avisos i fitxers de centres: els `id` es reassignen a cada refresc | P1 | M–L | — | DONE (2026-10-26) |
| 077 | Una pàgina pública per grau (`/grau/<ref>`), pàgines de família, `sitemap.xml` i `robots.txt` (SEO) | P1 | M–L | 076 | DONE (2026-10-26; falta nginx al VPS) |
| 078 | C LOMLOE: mostrar tots els mòduls del certificat (ara s'amaguen els que no tenen Grau B: PRL 1782, 1786…; 14/15 C afectats) + `c_modulos.json`; C→D opció A \| P1 | M | 057, 058 DONE | DONE |
| 079 | C LOMLOE: completar amb el BOE els 11 mòduls que 10 fitxes todofp ometen (constant a l'API, nota amb enllaç al RD) \| P2 | S | 078 DONE | DONE |
| 080 | Auditar contra el BOE els 32 C LOMLOE sense decret (RD individuals; descoberta via sumari diari del BOE) \| P2 | M | 079 DONE | DONE |
| 081 | Catàleg d'Especialitats Formatives del SEPE: dades + enriquiment de l'FPO | P2 | M | 059–061 DONE | DONE |
| 082 | Catàleg estatal d'especialitats: al cercador principal (no pàgina a part) | P3 | M | 081 | DONE |
| 083 | «Què em falta?»: de què tens a què pots arribar (B, C, D) | P1 | L | 058, 076, 078 DONE | DONE |
| 084 | Mode orientador: llistes de graus compartibles amb enllaç i QR | P1 | L | 023–026, 076 DONE | DONE |
| 085 | Comparador de fins a 3 graus en columnes | P2 | M-L | 058, 076, 077, 078 DONE | DONE |
| 086 | Calendari FPO: agenda «Comencen aviat», `.ics` i alerta de cursos nous | P2 | L | 059–063, 028 DONE | DONE |
| 087 | Cerca compartible (filtres a l'adreça) i «Volies dir…» | P2 | M | — | DONE |
| 088 | Pàgines de família enriquides (xifres, novetats, sortides, centres, FPO) | P3 | M | 077 DONE (millor després de 087 i 086) | DONE |
| 089 | «Reporta un error en aquesta fitxa» (suggeriments amb el grau identificat) | P3 | S | 069, 076 DONE | DONE |
| 090 | Corregir `bc_loe.json`: UC d'altres certificats enganxades (140 certificats LOE, 399 enllaços falsos) | P1 | S | — | DONE i desplegat el 2026-11-17 (prod `1482d6c` + `bc_loe.json` copiat al VPS) |
| 091 | Correspondència UC ↔ mòdul professional des del BOE (dades i API) | P1 | M-L | 090 | DONE i desplegat el 2026-11-17 (prod `bafeff2` + `d_uc_corr.json` copiat al VPS) |
| 092 | Correspondència certificat ↔ mòduls de cicle a la web (itinerari, fitxa, «Què em falta?») | P2 | M | 090, 091 | DONE i desplegat el 2026-11-17 (prod `56f54ed`) |
| 093 | Exportació relacional: certificat–MF–UF amb hores i cicle–mòdul–UC | P2 | M | 090 (cicles: 091) | DONE i desplegat el 2026-11-17 (prod `f925907`); pendent només provar-ho en un Excel ca/es |
| 094 | Revisions de dades dels certificats LOE: hores, UF i certificats absents | P3 | S | — (millor després de 090) | DONE i desplegat el 2026-11-18 (prod `750ad2d` + `c_loe_estructura.json` al VPS + refresc manual) |
| 095 | Refresc robust: reintents de xarxa, segon intent, fase a l'error, avisos que no marquen «caigut» a Kuma, correu en fallar i estat al panell | P1 | M | — | DONE i desplegat el 2026-11-26 (prod `c42b6cf`) |
| 096 | Dades SEPE netes: codi i codi antic separats (arregla el creuament amb el SOC de 216 especialitats), interrogants, majúscules dels títols i sufixos | P1 | M | — | DONE i desplegat el 2026-11-26 (prod `b1925d7` + sepe_especs.json copiat al VPS) |
| 097 | Filtres i presentació SEPE al cercador: nivell 1–5, modalitat, durada, família «Competències transversals», bloc SEPE visible, textos i «Volies dir…» | P2 | M | 096 | DONE i desplegat el 2026-11-26 (prod `3bd6a5c`) |
| 098 | Correccions de títols i equivalències de cerca des del panell d'administració; cerques sense resultat; «avisa d'un error» a les especialitats | P2 | M | 096 | DONE i desplegat el 2026-11-26 (prod `5ad76bd,` migració 017) |
| 099 | Entitats que imparteixen cada especialitat SEPE (a demanda, cache 7 dies; correu només per a l'administrador), també al mode FPO | P2 | M | 096 | DONE i desplegat el 2026-11-26 (prod `99c99e4`) |
| 100 | Descàrrega completa dels programes formatius i les ocupacions del SEPE (des de l'ordinador del propietari, amb validacions, informe i avís de repetició) | P2 | L | 096 | IN PROGRESS (codi desplegat `25f6b40`; descàrrega en marxa des del 2026-11-26 21:17, ~23 h; falta copiar `sepe_programes.json` al VPS) |
| 101 | Pàgina pública per especialitat SEPE (`/especialitat/<codi>`), amb `noindex` si no té programa llegit | P2 | L | 096, 099, 100 | TODO |
| 102 | Favorits, alertes (cursos a Catalunya i entitats noves) i exportació CSV per a les especialitats SEPE | P3 | M | 096 (099 per a l'alerta d'entitats) | TODO |
| 103 | Cerca per ocupació amb especialitats SEPE i prova dels «graus relacionats» (decidir amb números) | P3 | S–M | 100 | DONE 2026-11-30 (part 1 desplegada; «graus relacionats» descartats) |
| 108 | Graus retirats del catàleg: pàgina pròpia (410) en lloc del 404 i enllaç al substitut només si una norma el cita | P2 | M | 077 | TODO |
| 104 | Investigació: fonts de cursos programats fora de Catalunya (SEPE–FUNDAE, comunitats grans) | P3 | S | — | TODO |
| 105 | Aula virtual i tutoria presencial a les especialitats SEPE: dada del catàleg, filtre de modalitat de 4 opcions, etiqueta, cercador per nom al panell d'entitats | P1 | M | 096, 097, 099 | DONE i desplegat el 2026-11-26 (prod `bb2f6b8` + `sepe_especs.json` copiat al VPS) |
| 112 | Navegació a la barra superior (`topbar.js` compartit, menú a mòbil, idioma i admin en desplegables, enllaços en context) | P2 | M | — | DONE i desplegat el 2026-12-04 (prod `feaec3b`) |
| 113 | Cercar per codis antics: equivalències oficials dels certificats derogats (cerca, nota amb la norma, pàgina del grau nou) | P1 | M | 106, 108, 109 | DONE i desplegat el 2026-12-05 (prod `759ecc4`) |
| 114 | Reinici sense tall (`reload`), pàgina de manteniment per a 502/503/504 i mode manteniment manual | P1 | M | — | DONE i desplegat el 2026-12-05 |
| 115 | Equivalències automàtiques per a cada baixa de C (cerca als sumaris del BOE, avís a l'admin) | P2 | M | 108, 113 | TODO |
| 116 | Tipografies des de l'admin (variables CSS, `/api/fonts.css`, URL de Google Fonts, previsualització i publica) | P3 | M | — | TODO |
| 117 | Correccions de l'auditoria de seguretat run-2 (pre-registre, timing, límits, desactivats, escapat, ICS, held, scrapers) | P1 | M | — | TODO |
| 119 | Preguntar per correu a les entitats SEPE des del compte de l'usuari | P2 | M | — | DONE (prod d150895) |
| 120 | Buscar un curs a les webs de les entitats (amb porta: més cursos i model) | P3 | L | 119 | DESCARTAT pel propietari (2026-12-17): ens quedem amb el correu (119) |

Valors de Status: `TODO` | `IN PROGRESS` | `DONE` | `BLOCKED (motiu en una línia)` | `REJECTED (motiu en una línia)`

## Dependency notes

- **002 requereix 001**: sense l'aïllament, cada execució de la suite torna
  a contaminar `refresh_history.json`.
- **003 requereix 002**: cal una suite verda abans d'esborrar codi, perquè
  la suite és la xarxa de seguretat del refactor.
- **005 requereix 001**: el pla 005 modifica la fixture `isolate_history`
  que crea el pla 001.
- **006 requereix 005**: 006 reescriu `history.append`, que 005 acaba de
  crear; fer-los en ordre invers duplicaria feina.
- **011 després de 007** (tots dos editen `README.md`) i idealment l'últim
  dels P1–P3: així documenta l'estat final.
- **014 requereix 005 i 006**: dissenya sobre el format d'historial
  resultant.
- **015 i 013 es coordinen**: tots dos toquen centres per als Grados C (el
  buscadorcertificados del 013 també en llista). Si s'executen tots dos, el
  segon ha de llegir l'output del primer a `plans/outputs/`. El 015
  recomana l'estratègia de snapshots de 005/006 per al cicle de vida dels
  centres — millor fer-lo quan aquells dos estiguin DONE.
- **016 → 017**: el spike d'alertes llegeix l'output del spike de login
  (esquema de BD i decisió d'email). No executar el 017 abans.
- **Roadmap de features (F1–F10)**: la visió completa, la taula de
  referència i l'ordre per onades són a
  `plans/futures/ROADMAP-FEATURES.md`. Els spikes 016/017/018 cobreixen
  F1/F3/F7 (onades 1–3); la resta de features (F2, F4, F5, F6, F8, F9,
  F10) tenen els spikes pendents de generar quan la seva onada s'acosti.
- 004, 007, 008, 009, 010, 012 són independents entre si i es poden fer en
  qualsevol moment i en paral·lel (no toquen els mateixos fitxers), amb una
  excepció: 010 i 011 toquen tots dos `deploy/DEPLOY.md` — no els executeu
  simultàniament.

## Plans que requereixen acció manual al servidor (VPS)

L'execució local deixa els fitxers llestos, però el canvi no és efectiu fins
que es desplega. Vegeu el detall a `plans/instructions.md`:

- **001**: executar l'script de neteja d'historial TAMBÉ al VPS si s'hi han executat tests mai.
- **004**: copiar el `.service` + `systemctl daemon-reload && systemctl restart fp-cercador`.
- **006**: executar la migració d'historial al VPS + recarregar nginx amb el conf nou.
- **010**: cap acció (el `git pull` ja ho resol), però verificar que les dades del servidor queden intactes.

## Findings considered and rejected

(Registrats perquè ningú els re-auditi.)

- **CORS wildcard (`CORS(app)` a app.py:59)**: acceptable — l'API de lectura
  és pública per disseny i els endpoints admin van per Bearer token; el CORS
  no és la barrera de seguretat aquí.
- **Shim de compatibilitat `parse_grado()` a buscador_scraper.py:140-142**:
  codi quasi-mort però innocu (3 línies); no val un pla. Si molesta,
  esborrar-lo de passada en algun canvi futur del fitxer.
- **Reescriure la història de git per treure el blob de 9,8 MB**: descartat
  al pla 010 — risc de coordinació entre clones > benefici.
- **Migrar el frontend fora d'Alpine per complir la constraint literal**:
  descartat — el cost de reescriure index.html supera el benefici; en lloc
  d'això, el pla 012 documenta l'excepció i elimina el risc real (el CDN).
- **«Graus relacionats» de les especialitats SEPE (pla 103, part 2)**: descartat pel
  propietari el 2026-11-30. Creuant pel nom de l'ocupació, de 28 exemples només ~8 relacions eren
  bones: el SEPE posa ocupacions molt genèriques que surten a graus de famílies diferents. Informe a
  `plans/outputs/sepe-graus-relacionats-2026-11-30.md`.
- **`pip-audit` / CVEs de dependències**: NO es va auditar (sense xarxa
  fiable per a l'audit al moment); les dependències són mainstream i poques.
  Queda com a tasca menor si es vol completar.
