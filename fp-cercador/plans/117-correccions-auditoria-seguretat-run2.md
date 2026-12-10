# Pla 117 — Correccions de l'auditoria de seguretat run-2

Prioritat P1 · Mida M · Depèn de: — · Origen: auditoria de seguretat run-2 (2026-12-09, commit `5df8512`).
Executable per un agent sense context.

Informes complets (fora del repo):
`~/security-audit-skill/cercador-grausfp/run-2/REPORT.md`, `NEEDS-VALIDATION.md` i `findings.json`.
Cada apartat cita el `fingerprint` del registre de `findings.json`. Hi trobareu la traça, la reproducció
i el canvi mínim proposat. Les línies són les del commit `5df8512`. Abans de tocar res, comproveu-les.

## Ja fet (no tocar)

- 2026-12-09: s'ha comentat `set_real_ip_from 0.0.0.0/0` a `/etc/nginx/nginx.conf` del VPS. Còpia de
  seguretat: `/root/nginx.conf.bak-20261209-realip`. Abans, qualsevol client podia triar la IP que veia
  l'app enviant `X-Real-IP`. Està verificat: una capçalera falsa ja no canvia la IP del log.

## Regles del projecte

- Codi, comentaris i commits en anglès (commits convencionals, **sense cap línia d'atribució d'IA**). Textos
  d'interfície en català i castellà (`i18n.js`). Un commit per apartat.
- Cap dependència nova. Tests des de `backend/` (fora del sandbox):
  `python3 -m pytest -q --ignore-glob='tests/*scraper*' --ignore=tests/test_pipeline.py`.
  Cada apartat porta el seu test de regressió. Els tests no fan xarxa ni envien correus (patch de
  `email_service.send_*`).
- JS: `node scripts/test_ics.js` i `node scripts/test_search_tools.js`.
- Quan canvieu un `.js` o `site.css`, pugeu el `?v=` a **totes** les pàgines que el carreguen.
- Desplegament: push a `cercador-grausfp/master`, `git pull --ff-only` al VPS i `systemctl reload fp-cercador`.
  Cal el vistiplau del propietari i s'ha de fer fora de les franges de refresc de `deploy/DEPLOY.md`. La
  migració nova (apartat 3) s'aplica sola en arrencar.

## 1. Pre-registre: la verificació activa la contrasenya d'un altre

`backend/app.py:auth_verify:preregistered-password-activated-on-owner-verify` (low)

Un atacant registra l'email de la víctima amb la seva pròpia contrasenya i no el verifica. Més tard la
víctima es registra o rep l'enllaç i el clica. El compte queda verificat amb la contrasenya de
l'atacant (`auth_register` ~3594-3601, `auth_verify` ~3670-3689).

- A la branca «ja existeix i no verificat» d'`auth_register`, desa el `pw_hash` del nou registre, esborra
  els `email_verify` anteriors i emet un token nou. L'últim que es registra és qui fixa la contrasenya, i
  els enllaços antics deixen de valer.
- A `auth_verify`, quan el compte passa de 0 a 1, esborra totes les sessions i els altres tokens de
  l'usuari. És el mateix que ja fa `google_callback` (~3862-3867).
- **Queda obert** (no ho feu, decisió del propietari): si la víctima clica l'enllaç de l'atacant *sense*
  haver-se registrat, l'atacant continua dins fins que la víctima faci «He oblidat la contrasenya». Per
  tancar-ho del tot cal que verificar sigui també fixar la contrasenya (pàgina nova).
- Test: registra A/pwA, registra A/pwB i verifica amb el token del segon. Login amb pwA → 401, amb pwB → 200.
  Verificar amb el token del primer → 400.

## 2. Temps de resposta del login

`backend/app.py:auth_login:missing-user-skips-password-hash-timing` (low)

`auth_login` (~3718) només calcula el hash si l'usuari existeix. Feu servir la correcció del registre final
(`remediation.code_changes`): un hash fals creat a nivell de mòdul. Es comprova contra aquest hash quan no hi
ha usuari **o** quan el `password_hash` no és un hash werkzeug (els comptes només de Google desen
`'google'`).

- Test: compta les crides a `check_password_hash` amb un patch. N'hi ha d'haver 1 en els tres casos:
  correu inexistent, compte Google i contrasenya incorrecta.

## 3. Correus de verificació sense límit total

`backend/app.py:auth_register+auth_resend_verification:verify-cooldown-victim-email-flood` (low)

L'únic límit per destinatari és un interval de 2 minuts (`_AUTH_VERIFY_RESEND_COOLDOWN_MINUTES`, ~3519).

- Migració `020_verify_sends.sql`: taula `verify_sends(user_id INTEGER NOT NULL REFERENCES users(id) ON
  DELETE CASCADE, sent_at TEXT NOT NULL DEFAULT (datetime('now')))` amb un índex per `(user_id, sent_at)`.
- `_issue_verification_token` (~3553) retorna `None` si ja hi ha 3 enviaments en les últimes 24 h. Si
  n'emet un, l'anota. `register` i `resend-verification` comparteixen aquest límit.
- Afegiu `verify_sends` a la purga diària (`db.purge_expired`) amb una finestra de 2 dies.
- Test: dels 30 enviaments simulats (envellint el token com a l'informe), només n'arriben 3.

## 4. Comptes desactivats: correus en segon pla i llistes públiques

- `backend/alerts_service.py+centres_watch_service.py:dispatch-missing-is_active-filter` (low): afegiu
  `AND u.is_active = 1` a la consulta de destinataris d'`alerts_service.dispatch_alerts` (~199) i de
  `centres_watch_service.dispatch_centres_watch` (~182). Els serveis FPO i SEPE ja el porten.
- `backend/app.py:shared_list_public-missing-owner-is_active-filter` (low): a `shared_list_public` (~4950),
  feu JOIN amb `users` i exigiu `u.is_active = 1 AND u.deleted_at IS NULL`.
- Tests: desactiveu un usuari amb el PATCH d'admin. Ja no rep cap correu de cap dels dos dispatchers, i
  `GET /api/llista/<token>` torna 404. Quan es reactiva, torna a 200.

## 5. Límits de mida i de files

- `backend/app.py:app-config:no-max-content-length-anonymous-json-buffering`: `app.config['MAX_CONTENT_LENGTH']
  = 64 * 1024` just després de `app = Flask(__name__)` (~289). Al VPS, nginx accepta fins a 64 MB.
  Comproveu que cap ruta legítima no hi arriba (la més gran és `que-em-falta`, amb 50 refs de 200 caràcters).
- `backend/app.py:per-user-rows:unbounded-cardinality-and-field-length` (low):
  - Els límits d'alertes i de seguiments de centres han de comptar **totes** les files, també les pausades.
  - `filter_json` amb una llista blanca de claus: `grado`, `familia`, `nivel`, `texto`.
  - `oferta_key` ≤ 40 i `oferta_denom` ≤ 300 caràcters.
  - Límit total per usuari i validació de format a `fpo_favorites_add`, `fpo_favorites_add_course` i
    `favorites_add_centre`. Copieu els valors del registre o, si encaixen millor amb el producte, els
    dels altres límits existents (10 i 30).
- Tests: un cos de 100 KB → 413. L'alerta número 11 (amb les 10 primeres pausades) → 400/409. Un
  `especialitat_codi` de 20 KB → 400.

## 6. Dades d'altres webs que arriben sense escapar

- `backend/notifier.py:_build_html:unescaped-feed-summary-html` (low): `html.escape` del resum abans de
  canviar `\n` per `<br>` (~42-46), i també dels altres valors que s'interpolen.
  Test: una família amb `<a href=...>` surt escapada.
- `frontend/ics.js:buildIcs:raw-fitxaUrl-URL-property-crlf` (low): afegiu `safeUri()` (només http(s), sense
  espais ni caràcters de control). Si la URL no passa, no s'emet ni `URL:` ni la línia «Fitxa». A
  `escapeText`, el `';'` ha de quedar escapat (`'\\;'`). Actualitzeu `scripts/test_ics.js`: avui comprova
  el valor sense escapar. Afegiu-hi un cas amb `\r\nBEGIN:VEVENT` a `fitxaUrl` que ha de donar exactament
  1 VEVENT. Pugeu `ics.js?v=`.
- Scrapers: `backend/scrapers:third-party-listed-url-fetched-without-host-allowlist` (lead, sense
  gravetat). Al VPS hi ha serveis interns sense autenticació a 127.0.0.1. A `foment_scraper` (~47, ~115)
  i `ccoo_scraper` (~110, ~143), accepteu només `https` i el domini propi de cada font, amb
  `allow_redirects=False` o tornant a validar el domini després de cada redirecció. Netegeu també els
  caràcters de control de `fitxaUrl` a PIMEC i Cecot en normalitzar.
  Test amb fixtures: una URL a `127.0.0.1` no es demana.

## 7. Navegador compartit: «Ja el tinc» passa d'un compte a un altre

`frontend/held.js:GFPHeld.init:cross-account-heldRefs-merge-after-logout` (low)

- `localStorage.removeItem('heldRefs')` a `logout()` (`frontend/auth.js:78`) i a `adminLogout()`
  (`frontend/admin.html:481`), abans de recarregar.
- Pugeu `auth.js?v=` a totes les pàgines.
- Opcional: desar l'id de l'usuari al costat de les refs i no fusionar-les si no coincideix.

## 8. Temps de resposta de «He oblidat la contrasenya»

`backend/app.py:auth_forgot_password:synchronous-reset-email-timing` (lead): envieu el correu amb
`_run_in_background` (~5584), com ja es fa amb les notificacions de comentaris. Així la resposta triga el
mateix tant si el compte existeix com si no.

- Test: amb `send_password_reset_email` bloquejat 0,5 s amb un patch, la resposta torna en menys de 0,2 s.

## 9. `ficha-redirect`: la reconstrucció no ha de bloquejar els altres fils

`backend/app.py:ficha_redirect:_resolve_ficha_id-rebuild-under-global-lock` (lead). A `_resolve_ficha_id`
(~1248), feu `_ficha_index_lock.acquire(blocking=False)`. Si un altre fil ja reconstrueix, serviu el
mapa que hi hagi o la redirecció de reserva i no espereu.

- Test (amb `parse_buscador_all` simulat a 2 s): 4 peticions concurrents; només 1 espera la reconstrucció
  i les altres 3 tornen en menys de 0,2 s.

## Accions del propietari (fora del codi)

- **CloudPanel, vhost de grausfp**: dins de `location /health { ... }`, afegiu
  `proxy_set_header X-Real-IP $remote_addr;`. Sense això, `/api/sepe/...%20/../../../../health` encara arriba
  al backend amb la IP que tria el client. Després actualitzeu `deploy/nginx-cloudpanel.conf`.
- **Drive**: comproveu que la carpeta `GrausFP-copies` no està compartida. Les còpies contenen sessions
  vives.
- Opcional: servei com a usuari no root, o arbre de codi de root fins a dalt. Ara l'usuari del lloc pot
  substituir el `venv` que executa root.

## Fora d'abast

- Els punts de reforç de l'informe que no són troballes: capçaleres CSP/HSTS, PKCE, tokens desats amb
  hash, rutes `/api/admin/*-status` sense autenticar que tornen el text de l'error, i orígens `localhost`
  a la llista CORS.
- La pàgina de «verificar = fixar contrasenya» (apartat 1, queda obert).

## Com desfer-ho

`git revert` dels commits de cada apartat i `systemctl reload fp-cercador`. La migració 020 només afegeix
una taula. Si es reverteix el codi, la taula queda sense ús i no fa nosa.
