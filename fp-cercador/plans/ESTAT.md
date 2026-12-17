# Estat del projecte — per reprendre des d'un altre ordinador

Última actualització: 2026-12-15. Producció: https://grausfp.es (VPS `contabo`) a `9ae855f`
(fonts FPO externes arreglades el 2026-12-13). Abans: 2026-11-14 a `3f2c303`
(auditoria en dues passades i pla 081 desplegats el 2026-11-14; `sepe_especs.json` copiat des de local).

## Com reprendre

1. `git clone https://github.com/rogeraclaro/cercador-grausfp.git`. El projecte és a `fp-cercador/`; l'arrel
   del git és la carpeta pare.
2. Les dades (`fp-cercador/backend/data/*.json`) **no són al git**. Cal copiar-les del VPS:
   `scp contabo:/home/masellas-grausfp/htdocs/grausfp.masellas.info/fp-cercador/backend/data/{ofertes,c_modulos,d_modulos,bc_lomloe}.json fp-cercador/backend/data/`
3. El `.env` tampoc no és al git (ADMIN_TOKEN, SMTP, Google OAuth…): copiar-lo a mà del VPS.
4. Tests: `cd fp-cercador/backend && python3 -m pytest tests -q --deselect tests/test_pipeline.py::test_ce_acces_falla_conserva_fitxer_anterior`
   (785 verds el 2026-11-15 amb `--ignore=tests/test_pipeline.py`, que fa peticions de xarxa i es penja
   sense connexió).
5. Local: `python3 app.py` (port 5001) i `python3 -m http.server 8765` dins `frontend/`.

## Deploy (sempre amb l'aprovació explícita del propietari)

`git push cercador-grausfp master`, i després
`ssh contabo 'cd /home/masellas-grausfp/htdocs/grausfp.masellas.info && git pull --ff-only'`.
- Si toca el backend: `systemctl restart fp-cercador`. **Mai diumenge 11:10–11:45**, que és quan corre el
  refresc setmanal.
- Si es canvien textos o `auth.js`/`alertes.js`: apujar la versió `?v=` a totes les pàgines i a
  `I18N_VERSION` de `backend/grau_page.py` (ara `20261115e`; `site.css?v=6`, `footer.js?v=3`, `feedback.js?v=5`).
- Commits: conventional commits, sense atribució d'IA.

## Fet els darrers dies (tot desplegat)

| Què | Commits | Detall |
|---|---|---|
| Botó "Compartir" a cada fila desplegada del cercador | — | `index.html`; sempre al final de la línia |
| Pla 078 — tots els mòduls dels C LOMLOE (també els sense Grau B) | 0525eb9…ee4dda4 | `c_modulos.json`, notes art. 58.3 / neutra / altra família, recompte C→D |
| Pla 079 — 11 mòduls que 10 fitxes todofp ometen, completats amb el BOE | 0ed38f2…a09712c | `_C_MODULOS_BOE_AFEGITS`, `_C_MODULOS_NO_AL_DECRET` (IMA_C_001_4B 0266) |
| Pla 080 — els 400 C auditats contra el seu decret del BOE | f63b5f1…ebf76dc | `--discover` (sumari diari del BOE), RD individuals i de títol; nota `uc_sense_b` |

Detall i proves: `plans/078-*.md`, `plans/079-*.md`, `plans/080-*.md` i `plans/outputs/audit_c_modulos_boe.md`.
Tornar a fer l'auditoria: `python3 scripts/audit_c_modulos_boe.py [--discover] --cache DIR --data DIR`.
La primera vegada, `--discover` triga ~20 min; després va de la memòria cau.

## Pendent

### Preguntar i buscar a les entitats SEPE (2026-12-17) — 119 desplegat, 120 descartat

- Decisió del propietari: el correu de les entitats s'obre als usuaris registrats; cadascú escriu des del seu compte.
- Pla 119 (correu): **fet i desplegat el 2026-12-17** (prod `d150895`). Per treure l'adreça d'una entitat: llista JSON d'adreces a
  `backend/data/sepe_email_exclosos.json` del VPS (no cal reiniciar).
  Selector Gmail / Outlook / programa (el `mailto:` sovint no obre res a l'ordinador). Outlook web: les adreces es
  copien, no van a l'enllaç (no consta que hi accepti `bcc`).
- **Pla 120 descartat pel propietari (2026-12-17)**; pas 1 fet, porta no passada (2 de 5 cursos). `plans/outputs/cerca-webs-entitats-porta-2026-12-17.md`.
- Pla 120 (cerca a les webs, DeepSeek) després i amb porta. Prova feta amb SSCE22:
  `plans/outputs/cerca-webs-entitats-2026-12-17.md` (7 de 62 webs tenen el curs).

### Fonts FPO externes (2026-12-13) — desplegat, queden 3 punts

Fet (prod `9ae855f`; refresc FPO manual el 2026-12-13 a les 22:52: pimec 289, cecot 74, ccoo 16, foment 10):
- Cecot ara publica a **ifep.cat**: `cecot_scraper.py` llegeix `https://ifep.cat/wp-json/ew-ifep/v1/crm/courses`
  (els mateixos codis del CRM, els idCurs no canvien); fitxa `https://ifep.cat/curs/?codi=<codi>`.
- CCOO (Fundació Paco Puerto): l'API REST de WP dona 401 i la web s'ha migrat (els id de WP han canviat).
  La llista surt de `/shop/page/N/`, cada fitxa es baixa amb `/?product=<slug>` (les URL amb `%c2%b7`
  entren en un bucle de redireccions) i l'idCurs és el codi final de l'slug (`CCOO:91533`).
- Foment: la baixada a 10 cursos era real. `ext_cursos.is_plausible` ara només compta els cursos anteriors
  que encara no s'han acabat.
- `fonts.html`, `com-funciona.html` i `i18n.js` posats al dia; `i18n.js?v=20261226`, `I18N_VERSION` igual.

Pendent:
1. ~~Nom del centre Cecot → IFEP~~: **fet i desplegat el 2026-12-16** (prod `4ed72af`). UI i `centre.nom` diuen «IFEP», amb el
   tooltip «abans Cecot» (`.tip` a `site.css`). La clau interna `cecot` i els idCurs `CECOT:` no canvien (favorits).
   Refresc FPO manual el mateix dia: pimec 288, cecot 175, ccoo 48, foment 25 (programació de 2027), cap correu d'alerta.
   Còpies: `/root/{ext,soc}_cursos.json.bak-20261216`.
2. ~~Alertes de CCOO~~: **comprovat el 2026-12-15, no se'n va enviar cap** (cap de les 10 alertes té `last_sent_at`).
   Els logs no serveixen per veure-ho: gunicorn escriu a `/var/log/fp-cercador/error.log` i els `logger.info` no hi surten.
3. **Diumenge 2026-12-20**: comprovar que el refresc setmanal no envia cap correu de fallada de
   Foment/Cecot/CCOO (`data/soc_refresh_history.json`: les entrades `ok: true` de les quatre fonts).

### Llista numerada (2026-12-02) — el propietari hi dona ordres pel número

1. Diumenge 2026-12-06, després del refresc: `c_ecp.json` porta els C nous (cerca per UC, pla 106) i els
   títols SEPE surten amb minúscula després de «: » (bf2bcd8). **Programat al cron de root del VPS** per a les
   14:05 (`scripts/check_weekly_refresh.py --wait 4 --email`, correu a `ADMIN_ALERT_EMAIL`, log a
   `/home/masellas-grausfp/logs/check_weekly_refresh.log`). Còpia del crontab: `/root/crontab.bak-20261203`;
   la línia es pot esborrar després del dia 6.
2. Pla 033 — Observatori: gràfics addicionals. **Fet i desplegat el 2026-12-03** (prod `bad78d0`).
3. ~~Pla 064 — Pantalles de l'FPO de PIMEC i Foment~~: **ja fet** (2026-09-25, `aa3a160`..`6d9f014`, i Cecot/CCOO amb el
   066); verificat a producció el 2026-12-03. Era una nota antiga de la memòria.
4. Pla 053 — Preferències d'email. **Fet i desplegat el 2026-12-03** (prod `fd21b15`; migració 019 aplicada, 14 usuaris amb avisos activats; còpia BD `/root/fp_cercador.db.bak-20261203-pre053`).
5. Pla 104 — Cursos fora de Catalunya (Fundae): investigat (`plans/outputs/fundae-teleformacio-2026-12-03.md`,
   teleformació oberta a tot l'Estat). **Pla d'implementació escrit: `plans/110-cursos-subvencionats-fundae.md`**
   (versió prudent: només dades de fet + enllaç a Fundae; sense alertes). **Executat i desplegat el 2026-12-03**
   (prod `cf0d524`; `fundae_cursos.json` escrit al VPS com a root, que és l'usuari del servei) (998 cursos, 705 en línia, 865 especialitats del catàleg). Fundae ja envia la cadena del certificat;
   el lector porta igualment l'intermedi TIPO2 G2R i l'arrel G2R creuada de la FNMT (la creuada caduca el
   2029-12-16). Provat des del VPS: funciona.
6. ~~Política de privacitat «provisional»~~: ja era completa des del 2026-10-26 (`8e34857`). El 2026-12-03 s'hi
   afegeixen les alertes d'entitats SEPE i la casella de Perfil › Compte.
7. ~~`grausfp-launch/` i `pt.log`~~: **fet el 2026-12-03**. `pt.log` (buit) esborrat; `grausfp-launch/` es queda
   en local i ara és al `.gitignore` de l'arrel (té un `.env`).
8. ~~Google Cloud `redirect_uri`~~: **comprovat el 2026-12-03**. En començar l'inici de sessió des de
   grausfp.es, Google mostra la pantalla d'inici de sessió (no `redirect_uri_mismatch`): l'adreça
   `https://grausfp.es/api/auth/google/callback` està autoritzada.
9. Pla 111 — Punts oberts de l'auditoria del 2026-11-14 (comprovats el 2026-12-03, tots quatre continuen oberts):
   Tab als modals i controls sense nom d'`index.html`, llindars dels lectors secundaris i fitxers de centres a
   mitges, `canonical`/`hreflang`/`noindex` de les pàgines estàtiques, purga de sessions i tokens caducats.
   **Escrit: `plans/111-punts-oberts-auditoria-20261114.md`.** **Executat i desplegat el 2026-12-03** (prod `02bbb5f`;
   vegeu «Execució» al pla). Còpia BD: `/root/fp_cercador.db.bak-20261203-pre111`. La purga en arrencar va esborrar
   20 sessions i 7 tokens caducats. `REFRESH_ALLOW_DROP=1` desbloqueja també els llindars nous. Sitemap reenviat a
   Search Console el 2026-12-03.

10. Pla 070 — El registre ja no revela quins emails tenen compte (opció A). **Executat i desplegat el 2026-12-03**
   (prod `5cb00b0`).
11. Pla 112 — Navegació a la barra superior: «Com funciona», «Observatori» i «Per què GrausFP?» a la barra de
   totes les pàgines (`topbar.js` compartit), menú a mòbil, idioma i seccions de l'admin en desplegables, i
   enllaços en context a Historial, Fonts i Com funciona. **Escrit el 2026-12-04:
   `plans/112-navegacio-barra-superior.md`. Executat i desplegat el 2026-12-04** (prod `feaec3b`, amb l'amplada
   de les pàgines de text; servei reiniciat). `favicon.svg` (esborrat per error a `040dd3e`, 14-11) restaurat i desplegat el
   2026-12-04 (`0ee7ab1`).
12. Pla 113 — Cercar per codis antics: equivalències oficials dels certificats derogats (cas: `SSCE0110` →
   `SSC_C_017_5B`, RD 86/2026, DA 4a). **Escrit el 2026-12-04: `plans/113-codis-antics-equivalencies.md`.
   Executat i desplegat el 2026-12-05** (prod `759ecc4`; `c_equivalencies.json` generat al VPS: 11 equivalències,
   cap sense resoldre). Informe del pas 0: `plans/outputs/equivalencies-certificats-2026-12-05.md`.
13. Pla 114 — Reinici sense tall (`systemctl reload`), pàgina de manteniment automàtica per als 502/503/504 i
   mode manteniment manual (`manteniment.on`). **Executat i desplegat el 2026-12-05.** Capa 1: 0 errors 502 en
   73 peticions durant un `reload`. Capes 2 i 3 verificades a producció (servei aturat 8 s; manteniment amb galeta i
   sense). Còpies: `/root/fp-cercador.service.bak-20261205-pre114`, `/root/grausfp.masellas.info.conf.bak-20261205-pre114`.
   La plantilla de CloudPanel s'ha posat al dia (li faltaven `/especialitat/` i `que-em-falta|com-funciona`).
   Procediment: `deploy/DEPLOY.md`.
14. Pla 115 — Equivalències automàtiques per a cada baixa de C: cerca del decret als sumaris del BOE amb un filtre
   més ample i avís a l'admin si no es troba. **Fet i desplegat el 2026-12-05** (informe `e3ec652`, codi `1b4a71b`;
   finestra de 24 mesos, decisió del propietari). A producció: `decrets_equivalencies.json` amb el RD 143/2024 i
   cap baixa pendent.
14b. Accés obert temporal (2026-12-05, `cd514c2`): fitxes oficials i cerca per ocupació sense compte; desar
   (favorits, alertes, llistes, seguiment, CSV) continua demanant-lo. Per tornar la barrera:
   `window.GFP_OPEN_ACCESS = false` a `frontend/auth.js` (i pujar `auth.js?v=`).
15. Test que falla des d'abans del pla 113: `test_sepe_programa::test_script_represa_salta_les_ja_baixades`
   **Resolt el 2026-12-05**: `--des-de` és una data local i `baixat` es desa en UTC; després de mitjanit
   (hora local) tot semblava anterior i es tornava a baixar. Ara es compara en hora local (`_dia_local`).

### Correspondència certificats ↔ cicles i error a `bc_loe.json` (plans 090–094, escrits el 2026-11-17)
- Origen: dos correus d'un usuari (docent d'FPO) que demanava enllaçar els MF dels certificats amb els
  mòduls dels cicles i poder-ho baixar en Excel. En contrastar dades amb els annexos oficials va sortir
  un error nostre.
- **Pla 090: fet i desplegat el 2026-11-17** (prod `1482d6c`). `bc_loe.json` regenerat en local: 140 certificats perden
  399 UC que eren d'un altre annex, 6 en guanyen 15 (EOCH0108, MAPU0112 i QUIB0108, escanejats, i QUIE0108,
  TMVI0112, FMEM0311) i 4 claus de certificats que ja no són al catàleg desapareixen. Font: annex en 516,
  llista del SEPE en 59, cap en 5 (els de sufix `_N`, sense annex). Informe: `plans/outputs/audit_bc_loe.md`.
  - Desplegat sense reiniciar (l'aplicació rellegeix `bc_loe.json` quan en canvia la data). Còpia de
    l'anterior al VPS: `/root/bc_loe.json.bak-20261117-pre090`; en local, `backend/data/bc_loe.json.bak-pre090`.
    Verificat a producció: ELEM0311 → MF1978_2 i MF1979_2; MF1975_2 → només ELEM0411; MAPU0112 → 3 mòduls.
  - No dispara correus de seguiment de centres: a producció hi ha 4 seguiments actius (comprovat el
    2026-11-17, només lectura) i cap és d'un mòdul B o A LOE.
  - Decisions preses en executar (revisables): els codis surten de les capçaleres `Código: MF####_N` i no de
    les d'UC (falten en uns 80 annexos i en d'altres porten errades); la llista del SEPE té un topall de 8
    codis per certificat i amb 8 es tracta com a possiblement tallada; `--dry-run` ja no escriu el fitxer.
  - Per al 091: en uns 19 certificats el número del MF i el de la UC de l'annex no coincideixen (ADGN0110:
    MF2180_2 amb UC1445_2). `bc_loe.json` desa el número del MF.
- **Pla 091: fet i desplegat el 2026-11-17** (prod `bafeff2`). `backend/data/d_uc_corr.json` (no viatja amb el git) porta
  la correspondència oficial UC ↔ mòdul de 185 dels 195 cicles D, per `ref`: 34 de 34 bàsics, 65 de 67
  mitjans i 86 de 94 superiors. Es genera amb `python3 scripts/build_d_uc_corr.py [--cache DIR]` (manual,
  fora del refresc setmanal; ~10 min sense memòria cau). Informe: `plans/outputs/audit_d_uc_corr.md`.
  - API: `GET /api/correspondencia?cicle=<ref>` i `GET /api/correspondencia?cp=<codi>` (certificat LOE).
    Regla a `backend/uc_corr.py`: una fila només convalida quan el certificat en té totes les UC.
  - 92 cicles tenen la taula vigent en un decret posterior al seu: RD 498/2024 (34 bàsics, apartat «6 bis»),
    499/2024 (27), 500/2024 (27) i els d'«actualización» del 2023 (290, 401, 403 i 404/2023; 6 cicles), que
    el pla no preveia.
  - **Decisió presa en executar (revisable):** els decrets del 2024 canvien els codis d'UC (ELEE0109 porta
    UC0820_2…UC0825_2 i la taula vigent del cicle d'Instal·lacions Elèctriques parla d'UC2340_2…UC2345_2).
    L'índex desa també la taula original a `convalida_anterior` (57 cicles) i l'API hi recorre només quan cap
    UC del certificat surt a la vigent, marcant-ho amb `derogada: true` i `substituida_per`. Afecta 12
    certificats. Decisió del propietari (2026-11-17): la web les ha de mostrar, però deixant molt evident
    que estan derogades; recollit al pla 092. L'equivalència entre UC antigues i noves no és a
    les taules (és als decrets de les qualificacions) i no s'ha tocat.
  - 10 cicles sense taula, i no en poden tenir: 5 anteriors al sistema d'UC i 5 d'aeronàutica sense UC al
    decret. Els 3 del 2007 amb l'annex com a imatge a l'XML (Mecanizado, Panadería, Educación Infantil) es
    llegeixen del PDF del BOE amb pdfplumber (només el generador; el servidor no el necessita).
  - Els números de mòdul no s'han escrit a `d_modulos.json`: l'API els omple en llegir (1.210 mòduls casen
    pel nom). Fer-ho servir a la resta de l'aplicació és una decisió a part.
  - Certificats on el número del MF i el de la UC de l'annex no coincideixen: revisats els 16 pel nom de la
    UC. En 13 és una errada de l'annex i `bc_loe.json` ja és correcte; en 3 (MAPN0310, QUIE0108, TMVI0112)
    la UC real és una altra i es corregeix a `backend/uc_corr_overrides.json`, que només fa servir
    `/api/correspondencia` (no toca `bc_loe.json` ni l'itinerari).
  - Cap fila il·legible: un codi d'UC imprès sense nivell es completa des de la resta del mateix decret.
  - Graus E fora de l'índex per decisió del pla (19 dels 38 tenen taula al decret propi).
  - Desplegat (dues passades el mateix dia) amb `git pull`, `d_uc_corr.json` copiat al VPS (cal tornar-lo a copiar si es regenera) i
    reinici del servei. Verificat a producció: `?cp=ELEE0109` → 0232, 0238, 0240, 0235, 0236 (taula
    substituïda); `?cicle=sanidad~audiologia-protesica` → taula del RD 500/2024.
- **Pla 092: fet i desplegat el 2026-11-17** (prod `56f54ed`). La correspondència del 091 surt a tres llocs:
  - **Itinerari d'un certificat del pla antic**: l'enllaç amb cada cicle porta «Convalida N de M mòduls»
    (o «falten UC») i, sota les vistes, un desplegable per cicle amb els mòduls convalidats i per quines
    UC, les files a mitges, la resta de mòduls del cicle i l'enllaç al decret. Els cicles que només venen
    de `ciclos_fp.json` es mantenen com a «sense detall».
  - **Itinerari d'un cicle i pàgina pública `/grau/<ref>`**: taula mòdul → UC que el convaliden →
    certificats del pla antic que les porten totes.
  - **«Què em falta?»**: secció nova «Convalidacions oficials», a part dels objectius (no se n'ha tocat
    ni l'ordre ni el criteri). Hi aporten UC els certificats LOE i els mòduls B del pla antic.
    «Relacionats» queda per als cicles sense taula.
  - **Taules derogades** (decisió del propietari): es mostren amb l'etiqueta «⚠ Taula derogada», vora
    vermella, avís amb el decret que la substitueix, línia puntejada vermella a l'itinerari, al final de
    la llista i en un grup a part a «Què em falta?». Si algú té UC antigues i noves alhora, surten les
    dues taules del mateix cicle, cadascuna amb la seva etiqueta.
  - Backend: arestes C→D amb `conv`, `mods` i `derogada` a `/api/itinerari/complet`; `certificats` i
    `moduls_restants` a `/api/correspondencia`; `convalidacions` a `/api/que-em-falta`.
  - Verificat al navegador (ca i es, 1280 i 375 px, teclat). Textos: `i18n.js?v=20261117a`.
  - Desplegat amb `git pull` i reinici. Verificat a producció: aresta ELEE0109 → Instal·lacions
    Elèctriques amb `conv: 5`, `derogada: true`; `/grau/fabricacion-mecanica~mecanizado` amb la secció de
    convalidació; «Què em falta?» amb ELEE0109 i MF0836_2 torna la taula vigent i la derogada.
- **Pla 093: fet i desplegat el 2026-11-17** (prod `f925907`; `c_loe_estructura.json` ja és al VPS). `GET /api/export/estructura?refs=` (CSV `;` amb BOM): certificats
  (una fila per UF amb hores i transversal; LOMLOE per A de cada B) o cicles (mòdul, UC que el convaliden,
  certificats LOE). Botons a l'itinerari i al cercador (filtre C o D, ≤50). Dades: `scripts/generate_c_loe_estructura.py`
  (necessita `pdftotext`) → `backend/data/c_loe_estructura.json` (gitignored, copiat al VPS): 556 de 580 certificats (els 24 restants, amb annex escanejat o amb MF que no quadren amb `bc_loe.json`, cauen a les UC sense hores); les hores incoherents es buiden. La comprovació local va destapar errades d'impremta als annexos (`MF0121-2`, `UF425`, `Código MF…`), ja tolerades. Codis de mòdul de cicle escrits com a `="0237"` perquè Excel no n'esborri el zero. Provat a Excel (Mac, regió en_US, separador forçat) i a producció; **no** provat amb regió ca/es. ELEE0109: 6 MF, 920 h. Pendent: provar-ho amb l'Excel.
- **Pla 094: fet i desplegat el 2026-11-18** (prod `750ad2d`; `c_loe_estructura.json` copiat al VPS, còpia anterior a `/root/c_loe_estructura.json.bak-20261118-pre094`; refresc manual fet, 20 de 20 hores corregides a producció). Informe: `plans/outputs/audit_cp_loe_20261117.md`.
  - Hores: 26 certificats on les fonts no quadren. En 17 s'equivoca el buscador de certificats; en 3
    (MAPN0210, MAPN0310, MAPN0712) hi ha un decret modificador i té raó el SEPE; en 6 ja ho teníem bé i el
    desfasat és l'annex de todofp, que és el text original sense consolidar. Corregit amb
    `backend/c_horas_overrides.json` (20 files), aplicat a `certificados_scraper.enrich_record` només mentre
    el buscador doni la xifra errònia coneguda (si canvia, avisa al registre i no corregeix). L'exportació
    prefereix ara `duracion_horas` al total de l'annex.
  - Web: `fonts.html#errors` documenta els 20 errors del buscador i els 9 annexos desfasats (ca/es). Si es
    toca la taula d'excepcions cal tocar la pàgina (ho comprova `tests/test_c_horas_overrides.py`).
  - UF: `a_loe_pares.json` és correcte (20 de 20 casos). L'error era al generador del 093, que als annexos
    a dues columnes penjava la UF del MF anterior: corregit amb `apply_uf_parents` i
    `c_loe_estructura.json` regenerat en local (27 certificats canvien); còpia de l'anterior a
    `backend/data/c_loe_estructura.json.bak-pre094`.
  - Absents: els 8 certificats de la llista del SEPE que no tenim han estat substituïts al Buscador de
    Graus pels Graus C nous, que sí que tenim. Cap acció.
- Materials de l'anàlisi (scripts de prova, llistes d'errors, instantània del SEPE):
  `plans/outputs/analisi-20261117/`. Cap codi tocat; res desplegat.
- Resposta a l'usuari enviada el 2026-11-18 (inclou la pregunta de quina IA va fer servir per a les pestanyes `MANT_*`).

### Dels plans 078–080 (C LOMLOE)
- **SEA_C_004_5B i SEA_C_006_5B, mòdul 1782.** Probablement associat a UC1970_2 (PRL en incendis
  forestals), però el decret de grup (RD 211/2025) no té taula mòdul↔UC. Mantenen la nota de l'art.
  58.3 fins que hi hagi prova. Si se'n troba, s'afegeixen a `_C_MODULOS_UC_SENSE_B` (`backend/app.py`).
- **Avisar el ministeri** (decisió del propietari):
  - les 11 fitxes todofp incompletes (taula a `plans/079-*.md`);
  - el forat del catàleg HOT_C_003_5B → HOT_B_0178;
  - els 36 "catàleg de més" (inofensius).
- **Automatitzar la detecció.** Executar `--discover` quan aparegui un C nou al catàleg; ara és manual.
  Sense aquest pas, un C nou queda sense auditar.
- **Tests:** `test_refs_api.py` i `test_grau_page.py` no aïllen `C_MODULOS_PATH` (passen igualment).
  `test_ce_acces_falla_conserva_fitxer_anterior` falla des d'abans del 078.

### Auditoria 2026-11-14 (desplegada)
- Correccions aplicades i llista del que queda per decidir: `.planning/quick/261114-ekq-*/261114-ekq-SUMMARY.md`.

### Pla 083 «Què em falta?» — fet i desplegat el 2026-11-14 (prod `8b4418a`)
- `backend/gap.py`, `POST /api/que-em-falta`, `GET/PUT /api/held`, migració `013_user_held.sql`,
  `frontend/que-em-falta.html`, `frontend/held.js`, botó «Ja el tinc» al cercador i a l'itinerari, enllaç a
  la barra i al peu. 624 tests verds.
- Vhost d'nginx: `que-em-falta` afegit a mà a l'expressió regular de pàgines del bloc `?lang=es` (línia 80).
  Còpia d'abans a `/root/grausfp.masellas.info.conf.bak-20261114`. Si CloudPanel regenera el vhost, cal
  tornar-lo a afegir.
- Decisions preses en executar (revisables):
  - Un cicle D que ja es té també cobreix els Graus B dels seus mòduls (el pla només ho deia per als C).
  - Noms de mòdul que canvien amb el nivell («Inglés profesional» 0156/0179, «Maquillaje»…) només casen
    amb el mateix nivell.
  - La nota «Incluye una fase de formación en empresa…» de `d_modulos.json` (184 cicles) no es compta com a
    mòdul; el «Módulo profesional optativo» compta al total però no casa entre cicles.
  - Convalidacions segons el RD 659/2023, art. 126 (verificat al text consolidat del BOE): el Proyecto
    intermodular i la formació en empresa no casen mai entre cicles (126.4); Inglés profesional només entre
    cicles del mateix grau; Digitalización i Sostenibilidad només dins el mateix grau i la mateixa família
    (126.3); Itinerario personal I i II casen entre qualsevol oferta (126.5).
- Sense verificar: «Tutoría» (grau bàsic) casa entre cicles pel nom; l'art. 126 no en diu res.

### Pla 084 «Mode orientador: llistes compartibles» — fet i desplegat el 2026-11-14
- Commits `33f4f8a` (favorits a part, migració `014_shared_lists.sql`), `2355294` (API) i `79392a1` (pàgines).
- `GET/POST /api/lists`, `GET/PATCH/DELETE /api/lists/<id>`, `PUT/DELETE /api/lists/<id>/items/<ref>`,
  `POST/DELETE /api/lists/<id>/share` i la pública `GET /api/llista/<token>`; `frontend/llistes.html`
  (editor), `frontend/llista.html?t=<token>` (vista de només lectura, impressió amb QR), botó «+ Llista» al
  cercador, enllaç al perfil, `frontend/vendor/qrcode-generator-2.0.4.js`. 668 tests verds.
- Desplegat amb la migració 014 aplicada; còpia de la BD d'abans a
  `/root/fp_cercador.db.bak-20261114-pre084` (al VPS). No ha calgut tocar el vhost: les dues pàgines són `noindex` i no entren al sitemap ni al bloc `?lang=es`.
- Decisions preses en executar (revisables):
  - **«+ Llista» és un botó propi** al costat de «Compartir», no una opció dins del seu menú: en pantalles
    tàctils «Compartir» obre el menú del sistema i el menú propi no surt mai, de manera que l'opció no s'hi
    hauria pogut fer servir.
  - **Límit per IP de la vista pública:** només compten els tokens que no existeixen (20 per hora); quan una
    IP el gasta, rep 429 a tot fins que passa l'hora. Amb `_auth_rate_ok` tal qual, una classe de més de 20
    alumnes darrere la IP de l'escola s'hauria quedat sense poder obrir l'enllaç.
  - **Tornada del login a la llista:** el token es desa a `sessionStorage` i `next=llista.html`; no s'ha
    tocat la validació de `next` de `login.html`. Després d'entrar cal tornar a prémer «Desa'ls».
  - La llibreria es vendoritza **sense minificar** (57 kB): el paquet d'npm no porta `.min.js` ni fitxer de
    llicència; la capçalera declara MIT i el text és a `qrcode-generator-2.0.4.LICENSE.txt`.
  - `llista.html` porta `<meta name="referrer" content="same-origin">` perquè el token no surti cap a
    altres webs; l'analítica ja exclou la cadena de cerca.
  - Superar els 30 graus d'una llista torna 429, com el límit de llistes.
- Verificat al navegador (ca i es, 1280 i 375 px): crear, afegir tres graus des del cercador, anotar,
  compartir, obrir sense sessió, imprimir, QR descodificat, desar a favorits, regenerar i enllaç antic
  caducat. Sense provar: el QR amb un mòbil de veritat i el diàleg d'impressió real (només `@media print`).

### Pla 085 «Comparador de graus» — fet i desplegat el 2026-11-15
- `backend/compare.py` (`build_comparison`), `GET /api/compara?refs=a,b,c`, `frontend/compara.html`, botó
  «Compara» i barra fixa al cercador (`index.html`), enllaç «Compara amb un altre grau» a `/grau/<ref>` i a
  `itinerari.html`. Sense migració. 690 tests verds.
- Desplegat amb reinici del servei; no ha calgut tocar el vhost (la pàgina és `noindex`).
- `_grau_context` triga ~0,1 ms per grau amb les dades de producció: no ha calgut optimitzar res.
- Decisions preses en executar (revisables):
  - **«Compara» és un botó dins la fila desplegada**, al costat de «Compartir» i «+ Llista», a totes les
    mides: una columna nova no hi cabia a les targetes del mòbil. Cal desplegar el grau per triar-lo.
  - L'API afegeix `moduls_propis` a cada grau (els no comuns), perquè la pàgina no hagi de repetir la
    normalització de noms.
  - Els mòduls comuns són per nom normalitzat, sense les regles de convalidació de l'art. 126 del pla 083:
    «Proyecto intermodular» o «Módulo profesional optativo» surten com a comuns si tots dos cicles en tenen.
    La nota «Incluye una fase de formación en empresa…» no es compta com a mòdul.
  - «Comparteix» a l'ordinador copia l'enllaç directament (sense menú de WhatsApp i correu).
  - Els graus triats es desen a `sessionStorage` amb clau pròpia (`grausfp.compareRefs`), no dins de
    `saveListState()`: així sobreviuen a qualsevol navegació de la pestanya.
- Verificat al navegador (ca i es, 1280 i 375 px): dos D de la mateixa família (6 mòduls comuns), C del pla
  nou amb el seu D (3 de 4), A + D (sense bloc de comuns), C pla antic + B, tres columnes, treure columna,
  comunitat autònoma, plegat de llistes, copiar l'enllaç, estats buit i invàlid, `?compara=`, límit de 3.
  Sense veure en dades reals: el ressaltat d'ocupacions i de «a què dona pas» comuns (cap parella provada
  en tenia); la lògica és als tests de `compare.py`.

### Pla 086 «Calendari FPO» — fet i desplegat el 2026-11-15
- Agenda: `backend/fpo_agenda.py`, `GET /api/fpo/agenda?dies=` i la vista «Comencen aviat» del mode FPO
  (`index.html?mode=fpo&vista=agenda`), amb filtres de comarca, modalitat, família i tipus.
- Calendari: `frontend/ics.js` (botó «Afegeix al calendari» a l'agenda i al detall d'una especialitat).
  Proves del format: `node --test scripts/test_ics.js` (10).
- Alertes: migració `015_fpo_alerts.sql`, `/api/fpo/alerts` (CRUD i baixa per enllaç),
  `backend/fpo_alerts_service.py`, botó «Avisa'm de cursos nous» a l'agenda i llista a `perfil.html#fpo`.
  749 tests verds.
- Desplegat amb la migració 015 aplicada; còpia de la BD d'abans a
  `/root/fp_cercador.db.bak-20261115-pre086` (al VPS). El primer correu
  d'alerta sortirà amb el refresc següent en què aparegui un curs nou per a algú amb una alerta.
- Els dos camins de refresc de l'FPO (setmanal a `pipeline.run` i manual a `app._run_fpo_refresh`) fan el
  mateix: `pipeline.fpo_snapshot` abans i `pipeline.notify_fpo_new_courses` després (55 línies noves a
  `pipeline.py`, sense reestructurar-los). Una font que falla conserva el seu snapshot i no dona cursos nous;
  una font sense snapshot anterior tampoc.
- Decisions preses en executar (revisables):
  - **El correu d'alerta és en català**, com la resta de correus (no hi ha idioma desat per usuari).
  - **Baixa amb token dolent o caducat:** redirigeix a `/?unsubscribe_error=1`, amb un avís nou a `auth.js`.
    La baixa pausa l'alerta, no l'esborra.
  - L'alerta des de l'agenda desa la comarca i la família triades i sempre inclou els cursos en línia; l'API
    també accepta `espec_codi` i `inclou_en_linia: false`, però cap botó els envia encara.
  - Amb una comarca triada, l'agenda mostra també **tots** els cursos en línia (decisió del pla): a Bages
    surten 2 cursos presencials i 50 en línia.
  - `perfil.html` ara obre la pestanya del `#` de l'adreça (`#fpo`, `#alertes`, `#seguiment`); abans no ho
    feia i l'enllaç «Gestiona les alertes» no hi hauria arribat.
  - `_get_or_create_unsubscribe_token` d'`alerts_service.py` accepta ara el tipus de token, per no duplicar-lo.
- Verificat al navegador amb dades del VPS del 2026-11-15 (228 cursos en 90 dies, 220 sense data), ca i es,
  1280 i 375 px. **Sense provar:** importar el `.ics` a un calendari de veritat (només n'he validat el format
  i el fitxer baixat) i l'enviament real d'un correu d'alerta (als tests, `send_email` sempre substituït).

### Pla 088 «Pàgines de família enriquides» — fet i desplegat el 2026-11-15
- `backend/familia_stats.py` (pur), integrat a `_get_seo_data` (`seo['familia_stats']`) i a `familia_publica`;
  `grau_page.render_familia(..., stats=)` i `render_families(..., per_grado=)`. Sense migració ni JavaScript nou.
  770 tests verds.
- `/familia/<prefix>` ara porta, abans de la llista de graus: xifres per lletra, centres i comunitats, botó
  «Buscar en esta familia», novetats, sortides professionals, centres per comunitat i cursos FPO que comencen
  en 60 dies. Cada bloc només surt si té dades. `/families` porta el desglossament «A 12 · B 12 · C 3 · D 13».
- Reconstrucció de `_get_seo_data` amb el catàleg sencer: 0,12 s (les xifres de les 28 famílies, 0,08 s).
- Desplegat amb reinici del servei; no ha calgut tocar nginx.
- Dependències toves resoltes aquí: `index.html` llegeix `?familia=<nom>` (validat contra les famílies del
  catàleg) i `?mode=ocupacio&q=…` (fa la cerca directament). El pla 087 ja no ha d'afegir `?familia=`.
- Decisions preses en executar (revisables):
  - **Novetats:** només compten les altes i baixes que l'entrada de l'historial també llista per nom. L'entrada
    del 2026-06-17 porta metadades de 12.296 graus però cap nom: és la càrrega inicial i no surt. Ara mateix
    només 5 famílies tenen novetats (AGA, IMP, ELE, TMV, ART), les més recents del juliol.
  - **Sortides professionals:** `ocupaciones.json` barreja oficis amb frases de les fitxes («Tu actividad está
    regulada por…») i trossos mal tallats; es descarten els textos de més de 60 caràcters o 8 paraules i els
    que no comencen per lletra. En queden alguns que no són oficis («Almacén de Medicamentos»). Si cap ocupació
    es repeteix, el títol és «Salidas profesionales», no «…más frecuentes».
  - El bloc FPO enllaça a l'agenda sencera (`?mode=fpo&vista=agenda`): l'agenda no té paràmetre de família.
  - Les pàgines de família no tenen JSON-LD `ItemList`: no hi havia res on afegir `numberOfItems`.
- Verificat al navegador: `/familia/SAN`, `/familia/AGA`, `/familia/MSP` (1 grau) i `/families`, a 1280 i
  375 px. **Sense fer:** Lighthouse de SEO. En local Flask no serveix `site.css`; les captures s'han fet
  injectant-lo, de manera que la barra superior i el peu reals només es veuran a producció.

### Pla 087 «Cerca compartible i Volies dir…» — fet i desplegat el 2026-11-15
- Només frontend: `frontend/search-tools.js` (funcions pures), `index.html`, `i18n.js`. Proves:
  `node --test scripts/test_search_tools.js` (15).
- La cerca per nom queda a l'adreça: `q`, `grado`, `familia`, `nivel`, `pla` (`hide`/`only`), `favs=1`,
  `ordre`, `dir=desc`, `p`. S'escriu amb `replaceState` 300 ms després de l'últim canvi (no omple l'historial
  del navegador) i els valors per defecte no s'escriuen. En carregar, els valors invàlids s'ignoren.
- «Volies dir…»: fins a tres cerques semblants quan no hi ha cap resultat, la cerca té 4 lletres o més i no hi
  ha cap altre filtre. El vocabulari (5.211 paraules) es fa el primer cop que cal, en 21 ms; cada suggeriment
  triga 1–2 ms (el llindar del pla era 50 ms).
- Desplegat sense reiniciar (només frontend). El servei encara té `I18N_VERSION` `20261115c` en memòria fins al
  reinici següent; només afecta la clau de memòria cau d'`i18n.js` a les pàgines `/grau` i `/familia`.
- Decisions preses en executar (revisables):
  - Les funcions pures són en un fitxer propi (`search-tools.js`), com `ics.js`, en lloc de dins del
    `<script>` d'`index.html`: així les proves les importen sense extreure codi amb expressions regulars.
  - A la tornada de l'itinerari (`?grado=X&ref=…`) no es llegeix res de l'adreça: `grado` és el del grau que
    s'obre i la llista ve de `sessionStorage`. Un cop restaurada, l'adreça passa a reflectir-la.
  - Amb més d'una paraula mal escrita no es proposa res; un suggeriment només surt si dona resultats.
  - En canviar al mode per nom, es treuen de l'adreça `mode`, `vista` i `esp`.
  - L'enllaç del perfil (`?ref=X`) acaba amb `?ref=X&q=X`, perquè obrir els centres ja posava el codi a la cerca.
- Verificat al navegador, ca i es: adreça amb tres filtres oberta en una finestra nova, ordre i pàgina, valors
  invàlids, `favs=1` sense sessió, enllaç de l'observatori, enllaç del perfil, tornada de l'itinerari, mode FPO;
  `soldadra` → `soldadura`, `infermeria` sense suggeriment, paraula sense res semblant, filtre actiu; 375 px.

### Pla 089 «Reporta un error en aquesta fitxa» — fet i desplegat el 2026-11-15
- Migració `016_feedback_oferta_ref.sql` (`feedback.oferta_ref`); `POST /api/feedback` accepta `ref` (opcional;
  un `ref` invàlid o que no és al catàleg s'ignora, el comentari es desa igualment); l'avís per correu i
  `GET /api/admin/feedback` porten el grau (`oferta: {denominacion, grado, url}`). 785 tests verds.
- `feedback.js` exposa `window.grausfpFeedback.open({kind, ref, label})`: amb `ref` tria «Dades incorrectes» i
  mostra «Sobre: …», que es pot treure amb ✕. La pestanya normal continua igual.
- Enllaç «Hi ha un error en aquesta fitxa?» a la fila desplegada del cercador, a la capçalera de l'itinerari i
  al peu de `/grau/<ref>` (l'afegeix `feedback.js` a partir de `data-report-ref`; sense JavaScript no surt).
  A `admin.html`, el comentari porta l'enllaç al grau.
- Desplegat amb la migració 016 aplicada; còpia de la BD d'abans a
  `/root/fp_cercador.db.bak-20261115-pre089` (al VPS).
- **Atenció:** el refresc setmanal del 2026-11-15 va acabar a les 12:37, no a les 11:45. La franja «mai
  reiniciar diumenge 11:10–11:45» d'aquest document es queda curta; convé mirar l'hora dels fitxers de
  `backend/data/` abans de reiniciar un diumenge al migdia.
- Decisions preses en executar (revisables):
  - El `ref` s'envia com a camp propi del cos; el `context` no canvia (el backend ja el limita a `path`,
    `query` i `lang`).
  - Si el grau d'un comentari ja no és al catàleg, l'admin en veu el `ref` sense enllaç.
  - L'enllaç de la pàgina pública surt en l'idioma del visitant (com el diàleg), encara que la pàgina sigui en
    castellà.
- Verificat al navegador, ca i es, 1280 i 375 px: des de la fila, l'itinerari i la pàgina pública; teclat
  (Enter obre, Esc tanca i el focus torna a l'enllaç); treure «Sobre»; pestanya normal; sense `feedback.js`
  l'enllaç no surt; el comentari arriba a l'admin amb l'enllaç al grau. Cap correu enviat a les proves
  (`FEEDBACK_NOTIFY_EMAIL` buit). En local Flask no serveix `feedback.js`: a la pàgina pública s'ha injectat.

**Els set plans triats el 2026-11-14 (083–089) estan fets.**

### Catàleg d'Especialitats Formatives del SEPE (plans 081–082)
- 081: **fet** (commits f0a99b0, a54b18c, 7d46fee): scraper + `sepe_especs.json` + badges i filtre a l'FPO.
- 082: **fet i desplegat 2026-11-26**. Canvi de decisió: les especialitats SEPE surten al cercador principal (pestanya «Especialitats SEPE» + bloc sota els resultats), no en una pàgina a part. Proxy del PDF del programa amb cache. Docs a per-que-grausfp.html#sepe i fonts.html#sepe. Diferenciació visual: tancada pel propietari el 2026-12-05.
- **Pàgina «Com funciona» (2026-11-27)**: `frontend/com-funciona.html` + `tour.css` + `tour.js`, pública, bilingüe (claus `com.*`), enllaçada al peu i al sitemap (prod `5d2480f`). Regla nginx de `?lang=es` actualitzada a mà (còpia a `/root/grausfp.masellas.info.conf.bak-20261127`). Les xifres de la pàgina són fixes (26-nov-2026). Pendent del propietari: reenviar el sitemap a Search Console.
- **105 fet i desplegat el 2026-11-26** (`bb2f6b8`): el SEPE publica si cada especialitat admet aula virtual (3.180 de 7.557); filtre de modalitat amb 4 opcions; cercador per nom al panell d'entitats. La tutoria presencial es recull però no es mostra (significat no aclarit). Norma de l'aula virtual no trobada (TMS/368 i 369/2019 només la defineixen); la web la descriu sense citar cap article, tal com diu el pla. Tancat el 2026-12-05.
- **100 fet i desplegat el 2026-11-28**: codi a `25f6b40`; descàrrega completa al Mac del propietari del 26 al 27-11-2026 (7.557 de 7.557, 24,7 h; informe a `plans/outputs/sepe-programes-2026-11-27.md`). Plantilla moderna amb mòduls validats: 5.015 de 5.054 (99,2 %). Queden 11 PDF no llegits, 28 amb la taula de mòduls il·legible i 41 especialitats sense PDF. `sepe_programes.json` copiat al VPS sense reiniciar (no n'hi havia cap d'anterior; per desfer-ho, esborrar-lo). Verificat a producció: ADGD0003, SSCE22 i SEAD0057 amb objectiu, mòduls i ocupacions; ADGD221PO sense PDF i ELER11 amb el PDF no llegit, com diu l'informe. Per repetir-la: `caffeinate -i python3 scripts/sepe_descarrega_programes.py` des de `fp-cercador/` i tornar a copiar el fitxer.
- **095–099 fets i desplegats el 2026-11-26** (executats per agents, un per pla, revisats i desplegats un a un): 095 `c42b6cf`, 096 `b1925d7`, 097 `3bd6a5c`, 098 `5ad76bd` (migració 017; còpia BD a /root/fp_cercador.db.bak-pre098), 099 `99c99e4`. Pendents: 101 i 103 (el 100, el 102 i el 104 ja són fets). **103 fet i desplegat el 2026-11-30**: especialitats SEPE a la cerca per ocupació; els «graus relacionats» (part 2) descartats pel propietari (informe `plans/outputs/sepe-graus-relacionats-2026-11-30.md`). Resolt el mateix dia: `ocupaciones.json` portava certificats que el buscador encara llista però que ja no són al catàleg (sortien com «FMEC0110 · C»); el generador ara els salta, i el fitxer de producció s'ha filtrat a mà (5.182 → 5.126 files, 10 certificats, entre ells SSCS0108 i SSCS0208, que el catàleg ja no porta: el ministeri els ha tret en algun refresc entre el 08-11 i el 29-11). Còpia anterior: `backend/data/ocupaciones.json.bak-20261130` al VPS.
- **102 fet i desplegat el 2026-11-27** (prod `530bbe4`; migració 018 aplicada; còpia de la BD d'abans a `/root/fp_cercador.db.bak-20261127-pre102`; verificat al navegador en local, ca/es, 1280 i 375 px; sense provar el pas setmanal contra el SEPE real ni un correu de veritat): favorits (cor) i alerta de cursos a Catalunya a les files SEPE, alerta aproximada d'entitats autoritzades noves (migració 018 + pas setmanal no fatal després del SEPE) i CSV de la llista SEPE filtrada. Decisions preses (revisables): (1) el catàleg SEPE només omple el favorit quan el SOC no té el codi (`font: 'sepe'`, camp `modalitat`; al perfil enllaça a `index.html?grado=SEPE&q=`); (2) l'alerta de cursos és una `fpo_alert` només amb `espec_codi` + `inclou_en_linia`, compta dins el límit de 10 de l'FPO; (3) clau d'instantània = id d'entitat + tipus, i la instantània només creix (una entitat s'anuncia un sol cop); (4) la primera passada sense instantània no envia res, i el POST la sembra des de la cache d'entitats del panell; (5) cada passada esborra les instantànies d'especialitats sense cap fila d'alerta; (6) filtres de província/teleformació = els selects del panell (només províncies ja presents; «presencial» = qualsevol modalitat); (7) la baixa del correu pausa l'alerta, el perfil la reprèn o l'esborra; límit propi de 10 alertes d'entitats; (8) correus en català, sense comprovar opt-out (el pla 053 no existeix); (9) el pas d'entitats només corre dins `pipeline.run()`, no escriu la cache pública, pausa d'1 s entre especialitats; (10) els controls d'alerta d'entitats només al panell d'entitats de la fila SEPE; (11) CSV només a la pestanya SEPE, títol en l'idioma actual, dates ISO, fitxer `grausfp-sepe-export.csv`, ajudant compartit `csvText`.
- **Plans 095–104 escrits el 2026-11-26** (sessió de 21 idees discutides una per una amb el propietari; un pla per sessió):
  095 refresc robust (P1, el refresc del 22-nov va fallar en silenci) · 096 dades SEPE netes (P1, arregla 216 especialitats mal creuades amb el SOC) ·
  097 filtres i presentació · 098 correccions des del panell · 099 entitats per especialitat · 100 descàrrega de programes i ocupacions ·
  101 pàgina pública per especialitat · 102 favorits/alertes/CSV · 103 cerca per ocupació · 104 investigació de cursos fora de Catalunya.
  Ordre recomanat: 095, 096, 097, 098, 099, 100, 101, 102, 103, 104. Idea descartada: l'avís «Requisits E» (es va resoldre sol).
- **101 executat el 2026-12-01 i desplegat el 2026-12-02** (prod `7a4e7e5`, reinici fet; bloc `/especialitat/` afegit al vhost, còpia `/root/grausfp.masellas.info.conf.bak-20261202`; verificat: 200, 301 del codi antic, 404, `noindex` sense programa, 7.505 URL al sitemap). Sitemap reenviat a Search Console el 2026-12-02 (propietat de domini grausfp.es; abans hi constaven 13.324 pàgines). Abans: pàgina pública `/especialitat/<codi>` per a cada especialitat SEPE (vegeu «Execució» al pla). En desplegar: `git pull`, reiniciar (canvia `app.py`; mirar abans `/api/refresh-status`), afegir `location ^~ /especialitat/` al vhost amb còpia prèvia (bloc a `deploy/DEPLOY.md`), `nginx -t && systemctl reload nginx`, comprovar `/especialitat/SSCE22`, `/especialitat/FCOV0001` (301) i el sitemap; el propietari envia el sitemap a Search Console.
- **109 escrit el 2026-12-01 (TODO, P2)**: cap dels 401 C del pla nou té ocupacions a la cerca per ocupació (l'única font dels C és el buscador de certificats, només LOE; la fitxa del buscador de graus no en porta). Font candidata: l'article d'entorn professional de cada reial decret. Comença per una investigació i s'atura amb l'informe. **Executat i desplegat el 2026-12-01** (prod `4d8b3a6`, reinici fet; índex regenerat al VPS: 7.616 entrades, 401/401 C LOMLOE; còpia anterior `backend/data/ocupaciones.json.bak-20261201` al VPS) (informe `plans/outputs/ocupacions-c-lomloe-2026-12-01.md`; decisions del propietari: regla de plurals a la cerca, MAP_C_008_4B sense les subvinyetes «●», camp `font`): els 401 C tenen ocupacions al seu decret (2.264 entrades, 32 decrets); lector `scripts/boe_ocupaciones.py` (XML a `backend/data/boe_xml/`), RD 1012/2026 afegit a `boe_certificados_individuales.json`; `/api/ocupaciones` prova també plural i singular de cada paraula; fila de `fonts.html` actualitzada (i18n `20261211`). Un C nou sense decret registrat es busca sol als sumaris del BOE des del 24-11-2026 (codi al text o nom exacte del catàleg; sumaris i XML desats a `boe_xml/`); el log en diu el decret trobat, i només surt com «sense decret» si no hi és. En desplegar: `git pull`, reiniciar el servei (canvia `app.py`; mirar abans `/api/refresh-status`), còpia `ocupaciones.json.bak-<data>` i regenerar amb el python del venv (`python3 scripts/generate_ocupaciones.py`, ~4 min) o `POST /api/admin/refresh-ocupaciones`.
- **108 escrit el 2026-11-30 (TODO, P2)**: els graus que el ministeri treu del catàleg (entre el 08-11 i el 29-11: SSCS0108, SSCS0208, 31 B i ~70 A) donen 404 a `/grau/<ref>`. Pla: registre de retirats, pàgina 410 amb la data i enllaç al substitut **només** quan una norma ho diu (i se cita). Comença per una investigació i s'atura amb l'informe. Còpia del catàleg del 08-11 (l'única amb els retirats) a `backend/data/ofertes.json.bak-20261108` al Mac: no esborrar. **Executat el 2026-11-30 i desplegat el 2026-12-01** (prod `156d3f7`; registre sembrat al VPS amb 73 graus; `be44232` informe, `c3bc242` backend, `411c134` frontend): 73 retirats (2 C, 31 B, 40 A) datats amb `refresh_history.json` del VPS (51 el 15-11, 22 el 29-11); tots els certificats afectats tenen equivalència oficial al BOE; 16 B amb substitut deduït (llindar del propietari: mateix número d'estàndard dins l'annex de convalidació). En desplegar: generar el registre amb `python3 scripts/seed_graus_retirats.py backend/data/ofertes.json.bak-20261108 <ofertes del VPS> <refresh_history del VPS> graus_retirats.json`, copiar-lo a `backend/data/` del VPS (propietari `masellas-grausfp`) i reiniciar el servei (mirar abans `/api/refresh-status`).
- **106 fet i desplegat el 2026-11-29** (prod `b68dfdc`, servei reiniciat; vegeu «Execució» al pla). Comprovat a producció: `/api/uc-index` (4.192 codis, 40 KB amb gzip) i `?q=UC0493_3` amb 6 resultats i la nota de cada fila. Els C del pla nou hi entraran quan el refresc setmanal escrigui `c_ecp.json` (diumenge 2026-12-06); queda comprovar-ho aquell dia. Escrit el 2026-11-27: cerca per codi d'unitat de competència al cercador principal, i fer-ho constar a la web. Pas 0 fet (`plans/outputs/investigacio_uc_pla_nou.md`): els B porten els estàndards a `b_contingut.json` amb el prefix `ECP`. Decisions del propietari: cada codi es mostra només tal com l'escriu la seva font (zero invents o inferències; `UC` i `ECP` no es converteixen l'un en l'altre); una errada d'impremta evident de la font es mostra corregida amb una anotació; els Graus A no surten; els C del pla nou es llegeixen de la fitxa de todofp.
- **107 escrit el 2026-11-28 (TODO, P1)**: que la web només mostri codis UC llegits, no deduïts. Els «UC» de `bc_loe.json` són codis `MF…` amb el prefix canviat, i ja es mostren a l'itinerari, a «Què em falta?», a `/grau/<ref>`, al comparador i al CSV. Recompte dels annexos a `plans/outputs/recompte_uc_annexos.md`: 2.282 de 2.285 parells sí que surten escrits a l'annex, però el lector no llegeix l'apartat «Relación de unidades de competencia…». Comença per una auditoria i s'atura amb l'informe. Decisions obertes al final del pla. **Pas 0 fet el 2026-11-28** (`scripts/audit_uc_literal.py` → `plans/outputs/audit_uc_literal.md`): amb només UC llegides, les arestes C→D amb algun mòdul convalidat passen de 677 a 502 (1.067 → 865 comptant les de files a mitges); 407 mòduls B deixarien d'aportar UC a «Què em falta?». **Mesura del pas 1 feta el mateix dia** (`scripts/measure_uc_relacion.py` → `plans/outputs/mesura_uc_relacion.md`, sense regenerar res): l'apartat «Relación de unidades de competencia…» confirma 2.239 dels 2.328 parells; amb la frase dels mòduls, 2.248. En queden 80 sense confirmar (43 d'annexos escanejats, 35 d'annexos amb glifs il·legibles, 2 de reals: HOTA0108 `UC0707_1` i QUIE0108 `UC0048_3`). Només amb l'apartat, les arestes C→D amb convalidació serien 649 (ara 677). La frase dels mòduls contradiu l'apartat en 21 certificats. Decisions 1, 2, 3 i 5 preses. **Implementat el 2026-11-29, NO desplegat** (vegeu «Execució» al pla): arestes C→D amb convalidació 677 → 649; decisió 4 acceptada el mateix dia; `uc_corr_overrides.json` es conserva (el fa servir el generador). **Desplegat el 2026-11-29** (prod `f4fab9c`; `c_loe_estructura.json` i `c_loe_ucs.json` copiats al VPS, còpia anterior a `backend/data/c_loe_estructura.json.bak-pre107`). Comprovat a producció: `/grau/IFCD0210`, ELEE0109 amb l'anotació, HOTR0109 sense UC, AGAO0108, QUIE0208, «Què em falta?», CSV, comparador i `fonts.html#errors`. En desplegar cal copiar `c_loe_estructura.json` i el nou `c_loe_ucs.json`.
- **104 fet el 2026-11-27 (investigació)**: `plans/outputs/spike-cursos-fora-catalunya.md`. Recomanació: només el cercador estatal de Fundae (`agora.fundae.es`; 1.089 cursos, 750 de teleformació, 927 de 933 codis al nostre catàleg; una petició). «Fundae no respon» era el certificat de la FNMT sense intermedi, no un bloqueig. Pendent del propietari: confirmar si la teleformació admet alumnes de qualsevol província i donar el vistiplau per escriure el pla d'implementació.
- Refresc manual del 2026-11-26: OK (12.989 registres, 7.557 especialitats SEPE, 94 min). Kuma torna a estar en «correcte».
- Clau: el catàleg és formació en el treball (RD 438/2024 art. 24), no Grados A–E; els CP ja no hi són.

### Fora del git a la carpeta arrel
- Resolt el 2026-12-03: `grausfp-launch/` ignorat al `.gitignore` de l'arrel; `pt.log` (buit) esborrat.

### Pendents anteriors (de la memòria de Claude; verificar-ne l'estat abans de fer-hi res)
- Pla 033 (observatori), previst per a ~juliol.
- Canvi de domini (pla 019): **fet**, per l'opció A (grausfp.es i www.grausfp.es afegits al site existent; el
  directori del VPS conserva el nom `grausfp.masellas.info`). Verificat el 2026-11-15: `/health`,
  `/api/next-refresh` i `/api/ofertes` responen a grausfp.es; `grausfp.masellas.info` i `www.grausfp.es` fan
  301 cap a `https://grausfp.es` conservant el camí; el certificat cobreix els tres noms (caduca el
  2027-01-26); `robots.txt`, `sitemap.xml`, `canonical` i `og:url` ja diuen grausfp.es (`SITE_URL` aplicat); el
  `redirect_uri` de Google és `https://grausfp.es/api/auth/google/callback`. Sense poder comprovar des d'aquí:
  Search Console i que Google Cloud tingui aquest `redirect_uri` autoritzat. `deploy/` fa servir `DOMINI_AQUI`
  i les rutes de disc de sempre, que continuen sent vàlides.
- Pla 053: **fet i desplegat** el 2026-12-03.
- Pla 064: **fet** el 2026-09-25 i desplegat (verificat el 2026-12-03).
- Política de privacitat: completa (2026-10-26) i actualitzada el 2026-12-03.
