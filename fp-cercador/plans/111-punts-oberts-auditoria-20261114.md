# Pla 111 — Punts oberts de l'auditoria del 2026-11-14

Prioritat P2 · Mida M · Depèn de: res · Origen: auditoria completa del 2026-11-14 (`.planning/quick/261114-ekq-*`),
punts que van quedar oberts, comprovats un per un el 2026-12-03. Executable per un agent sense context.

Quatre blocs independents. Es poden fer i desplegar per separat (un commit per bloc).

## Regles del projecte

- Codi, comentaris i commits en anglès (convencionals, sense atribució d'IA). Interfície en català i castellà a
  `frontend/i18n.js`; si es toquen textos, pujar `?v=` a totes les pàgines, `I18N_VERSION` a
  `backend/grau_page.py` i l'assert de `backend/tests/test_grau_page.py`. Cap literal dins `x-text`. `x-if` amb una
  sola arrel.
- Cap dependència nova. Tests des de `backend/`:
  `python3 -m pytest -q --ignore-glob='tests/*scraper*' --ignore=tests/test_pipeline.py` (fora del sandbox: la
  recollida entra a `scrapers/certs/*.pem`). JS: `node --test scripts/test_*.js`. Els tests no escriuen mai a
  `backend/data/` ni fan peticions de xarxa.
- Desplegament només amb el vistiplau del propietari; mai reiniciar durant un refresc
  (`curl -s localhost:8033/api/refresh-status`). El servei corre com a `root` i `backend/data/` és de `root`.

## 1. Accessibilitat d'`index.html`

**Estat comprovat:** els tres modals (`alertModalVisible`, `titleFix.open`, `centresModalVisible`, línies ~6587,
~6624, ~6656) porten `role="dialog"`, `aria-modal`, Escape, focus inicial i retorn del focus. **Falta tancar el Tab**:
amb Tab el focus surt del modal cap a la pàgina de darrere.

- Una funció petita al component (`trapTab(event, container)`): si el focus és a l'últim element enfocable i es
  prem Tab, va al primer; amb Maj+Tab al primer, va a l'últim. Aplicar-la amb `@keydown.tab` al contenidor de
  cada modal (`.centres-modal`). Elements enfocables: `a[href], button:not([disabled]), input, select, textarea,
  [tabindex]:not([tabindex="-1"])`, visibles.
- Comprovar també el diàleg d'`itinerari.html` (`role="dialog"`) i aplicar-hi el mateix si cal.
- Controls sense nom accessible (només `placeholder`): afegir `:aria-label` amb la clau del placeholder que ja
  porten.
  - `x-model="ocupQuery"` (~4842) → `t('ocup.search.placeholder')`
  - `x-model="fpoFilters.text"` (~5016) → `t('fpo.filter.text')`
  - `select x-model="centresCCAA[row.id]"` (~5690) → clau nova `index.centres.ccaa.aria` («Comunitat autònoma» /
    «Comunidad autónoma»)
  - `x-model="centresSearch[row.id]"` (~5696) → `t('index.centres.placeholder')`
- Botó «✕» que tanca la llista de centres (~5708): `type="button"` i `:aria-label="t('modal.close.aria')"`
  (clau que ja existeix).

**Verificació:** al navegador, obrir cada modal i fer Tab i Maj+Tab més enllà dels extrems (el focus no en surt);
l'arbre d'accessibilitat mostra un nom per a cada control de la llista.

## 2. Llindars dels lectors secundaris i refresc de centres

**Estat comprovat:** el catàleg principal i les fonts FPO externes ja tenen llindar
(`check_catalog_plausible`, `ext_cursos.is_plausible`: mínim la meitat de l'anterior). Aquests no en tenen i
escriuen el que arribi:

| Fitxer | On s'escriu | Mida a prod (2026-12-03) |
|---|---|---|
| `d_modulos.json` | `pipeline.run`, bloc «build_d_modulos» | 195 |
| `b_contingut.json` | `pipeline.run`, bloc «build_b_contingut» | 2.913 |
| `soc_cursos.json` (+ `soc_especs`, `soc_centres`) | `pipeline.run` i `app._run_fpo_refresh` | 425 cursos |
| `ocupaciones.json` | `scripts/generate_ocupaciones.py` (job mensual i `/api/admin/refresh-ocupaciones`) | 7.616 |
| `oferta_centres.json` + `centres.json` | `scrapers/centres_scraper.py` (a demanda des del panell) | 1.213 / 17.857 |

Variació real del SOC a les últimes 11 setmanes: la caiguda més gran és del 25 % (557 → 417). Un llindar del
50 % no salta per error.

- **Regla comuna:** el fitxer nou només substitueix l'anterior si no és buit i té almenys la meitat d'entrades de
  l'anterior. Si no hi ha fitxer anterior, s'accepta qualsevol resultat no buit. Reutilitzar el criteri
  d'`ext_cursos.is_plausible` (una funció compartida, no cinc còpies).
- **`d_modulos` i `b_contingut`:** si no passa el llindar, es tracta com el cas d'error que ja hi ha
  (`_keep_previous_remapped` per a `d_modulos`; el mateix camí que ara per a `b_contingut`), amb un avís a
  `warnings`.
- **SOC:** si `cursos` no passa, no s'escriu cap dels tres fitxers, s'apunta a l'historial (`ok: False`) i s'avisa
  l'admin (`_notify_admin_soc_failure`), igual que si hagués fallat. Aplicar-ho als dos llocs que escriuen
  (`pipeline.run` i `app._run_fpo_refresh`), millor dins de `soc_scraper.write_soc_data`.
- **`ocupaciones.json`:** avui s'escriu amb `json.dump(..., open(OUT_PATH, 'w'))`, sense fitxer temporal.
  Escriure'l de manera atòmica (temporal + `os.replace`) i, si no passa el llindar, sortir amb codi ≠ 0 sense
  tocar el fitxer (el panell i el job mensual ja tracten el codi d'error).
- **Centres:** `scrape_centres` comença amb `oferta_centres = {}` i fa `_save()` cada 50 ofertes sobre els
  fitxers de producció. Durant tot el raspat (hores), les ofertes encara no llegides surten sense centres, i si una
  consulta falla tres vegades el procés s'atura amb el fitxer a mitges.
  - Els desaments intermedis van a fitxers apart (`centres.json.partial`, `oferta_centres.json.partial`), només
    per poder-hi mirar; el progrés per al panell ja va per `on_progress`.
  - Els fitxers de producció només se substitueixen al final, si el raspat acaba sense excepció i
    `oferta_centres` té almenys la meitat de refs de l'anterior. Si no, es conserven i el panell mostra l'error
    (mirar com `admin_refresh_centres` informa d'una excepció avui i mantenir-ho).
  - Comprovar si `centres_watch_service` (alertes de seguiment de centres) llegeix aquests fitxers durant el
    raspat i, si és així, que deixi de veure'n els estats intermedis.

**Tests:** per a cada fitxer, un resultat buit i un de massa curt no substitueixen l'anterior (i, on n'hi ha,
s'avisa l'admin); un de bo sí. Centres: una excepció a mig raspat deixa els fitxers de producció intactes; cap
`_save` intermedi toca els fitxers de producció.

## 3. SEO de les pàgines estàtiques

**Estat comprovat:** cap de les 22 pàgines de `frontend/` porta `rel="canonical"` ni `hreflang`. Les versions en
castellà (`/<pàgina>.html?lang=es`, servides per `backend/og_page.py` via una regla nginx) tampoc. `noindex` només
el porten `compara`, `llista` i `llistes`; `robots.txt` només bloqueja `/admin.html` i `/perfil.html`.

- **Pàgines públiques** (les del sitemap: `index`, `per-que-grausfp`, `com-funciona`, `fonts`, `observatori`,
  `historial`, `que-em-falta`, i també `itinerari`, `avis-legal` i `politica-privacitat`):
  - `<link rel="canonical" href="https://grausfp.es/<pàgina>.html">` (per a `index`, la mateixa URL que posa el
    sitemap: comprovar-la).
  - `hreflang`: `ca` → la URL sense paràmetre, `es` → `?lang=es` **només a les pàgines que són a `PAGES_ES`
    d'`og_page.py`** (són les úniques amb versió en castellà servida pel backend), i `x-default` → la catalana.
  - A `og_page.localize_es`: el `canonical` de la versió castellana apunta a la seva URL `?lang=es`
    (`site_url` + `/<pàgina>.html?lang=es`); els `hreflang` no canvien.
- **Pàgines privades o de pas:** `<meta name="robots" content="noindex">` a `login`, `register`,
  `forgot-password`, `reset-password`, `alertes`, `seguiment`, `perfil`, `admin` i `ocupacions` (redirecció). Sense
  `canonical`.
- No canviar `robots.txt` (un `Disallow` impediria que Google llegís el `noindex`).

**Tests:** un test de backend que recorre `frontend/*.html` i comprova la regla de cada grup (pàgina pública →
un `canonical` amb el domini i el nom del fitxer; privada → `noindex`), i un d'`og_page` per al `canonical` en
castellà.

## 4. Purga de sessions i tokens caducats

**Estat comprovat a prod (2026-12-03, només lectura):** `sessions` té 25 files, 20 caducades (porten IP i
navegador); `tokens` té 7 `email_verify` caducats des del juny. Els tokens de baixa (`*_unsubscribe`) caduquen el
2027. `login_attempts` ja es buida (0 files).

- `db.purge_expired(conn)`: `DELETE FROM sessions WHERE expires_at < datetime('now')` i el mateix a `tokens`.
  Retorna quantes files ha esborrat i ho registra al log.
- Cridar-la un cop al dia amb el planificador (`scheduler_service`, mateix patró que els altres jobs, fora de la
  franja del refresc del diumenge) i una vegada en arrencar.
- Comprovar el format de `expires_at` als `INSERT` (ha de ser comparable amb `datetime('now')`, UTC,
  `YYYY-MM-DD HH:MM:SS`); si algun lloc el desa amb un altre format (ISO amb `T`), la comparació de text
  fallaria: adaptar-ho.

**Tests:** amb una BD temporal, una sessió i un token caducats s'esborren i els vigents es queden.

## En desplegar

- Mirar `/api/refresh-status`, `git pull`, reiniciar (canvien `app.py` i `scheduler_service.py`).
- Bloc 4: còpia de la BD abans (`cp backend/data/fp_cercador.db /root/fp_cercador.db.bak-<data>-pre111`) i
  comprovar després que les 20 sessions i els 7 tokens caducats ja no hi són.
- Bloc 3: comprovar amb `curl` el `canonical` d'una pàgina en català i d'una en castellà (`?lang=es`), i el
  `noindex` de `login.html`. Reenviar el sitemap a Search Console (el propietari).

## Fora d'abast

- Revisar l'accessibilitat de la resta de pàgines (només `index.html` i el diàleg d'`itinerari.html`).
- Canviar els llindars del catàleg principal i de les fonts FPO externes, que ja funcionen.

## Execució (2026-12-03)

- Bloc 4 `6ab5c3b`, bloc 2 `ceab063`, blocs 1 i 3 junts (toquen els mateixos HTML).
- Canvis respecte del pla:
  - `itinerari.html` **sense `canonical` ni `hreflang`**: el contingut depèn de `?ref=` i un canonical sense
    paràmetre faria creure a Google que tots els itineraris són la mateixa pàgina (tampoc és al sitemap).
  - El diàleg d'`itinerari.html` tenia el mateix problema de Tab: arreglat amb la mateixa funció `trapTab`.
  - El `canonical` d'`index` és `https://grausfp.es/` (el del sitemap); la versió castellana és
    `/index.html?lang=es` (la regla nginx només reescriu `/<pàgina>.html?lang=es`).
  - Els blocs de `d_modulos` i `b_contingut` dins de `pipeline.run()` no tenen test propi (`test_pipeline.py` fa
    xarxa i queda exclòs); criden la mateixa `require_plausible`, que sí que està provada.
- Verificat al navegador: Tab i Maj+Tab no surten dels modals d'`index.html` i d'`itinerari.html`; els cinc
  controls tenen nom accessible; `og_page` dona el `canonical` castellà.
