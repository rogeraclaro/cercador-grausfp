# Pla 114 — Reinici sense tall, pàgina de manteniment i mode manteniment manual

Prioritat P1 · Mida M · Depèn de: res · Origen: el propietari, 2026-12-04 («ara que el cercador comença a
tenir usuaris, un canvi urgent en hora punta ha de mostrar com a mínim una pantalla de manteniment»).
Executable per un agent sense context.

Tres capes independents, en aquest ordre. Cada capa és un commit i un desplegament separats.

## Regles del projecte

- Codi, comentaris i commits en anglès (convencionals, **sense cap línia d'atribució d'IA**). Textos per
  a l'usuari en català i castellà.
- Cap dependència nova.
- **Configuració del servidor** (systemd, nginx): abans de tocar-la, còpia del fitxer amb data i la
  manera de desfer-ho escrita al resum. El vhost es modifica a l'editor de vhost de CloudPanel, no a mà a
  `/etc/nginx/sites-enabled/`, perquè CloudPanel no el sobreescrigui. Sempre `nginx -t` abans de
  `systemctl reload nginx`.
- Desplegament només amb el vistiplau del propietari. Mai reiniciar ni recarregar el servei durant un
  refresc: `curl -s localhost:8033/api/refresh-status` al VPS (el refresc setmanal és el diumenge des de
  les 11:10 i pot durar més d'una hora).
- Tests des de `backend/`: `python3 -m pytest -q --ignore-glob='tests/*scraper*' --ignore=tests/test_pipeline.py`
  (fora del sandbox). JS: `node --test scripts/test_*.js`.

## Estat comprovat (2026-12-04, només lectures al VPS)

- `fp-cercador.service` (= `deploy/fp-cercador.service` del repo, idèntics): gunicorn 25.3, `--workers 1
  --threads 4`, `--bind 127.0.0.1:8033`, `--timeout 120`, `Restart=on-failure`. **Sense `ExecReload`.**
  Un sol worker a propòsit (pla 004): l'APScheduler i l'estat del refresc viuen dins el procés
  (`scheduler_service.init_scheduler()` en importar `app.py`).
- Un `systemctl restart` talla uns **4–5 s** (03-12: «Started» a les 14:06:17, primera resposta a les
  14:06:22). Mentrestant nginx retorna el **502 en cru**.
- Vhost de producció: `/etc/nginx/sites-enabled/grausfp.masellas.info.conf`.
  - `root …/fp-cercador/frontend`.
  - Les pàgines HTML les serveix nginx sense passar pel backend i continuen funcionant durant el tall.
  - Passen pel backend, i per tant fallen:
    - `location /api/` (amb `proxy_pass` propi);
    - `location /health`;
    - `location @reverse_proxy`, que és el `try_files` de `location /`;
    - els `rewrite` de `/grau/`, `/especialitat/`, `/familia/`, `/families`, `/sitemap.xml`, `/robots.txt`
      i `?lang=es` cap a `/api/…`.
  - No hi ha cap `error_page`.
- `deploy/nginx-cloudpanel.conf` és la còpia versionada del vhost, però pot no estar al dia (s'hi han
  afegit blocs a mà, plans 077 i 101). **La font de veritat és el vhost de producció.**
- El cercador (`index.html`): si `/api/ofertes` falla, `state = 'error'`, que mostra «`index.error`» i un
  botó per tornar-ho a provar (`loadCatalog()`). No ho reintenta sol.
- Uptime Kuma consulta `/health` periòdicament.

## Capa 1 — Reinici sense tall (`systemctl reload`)

Gunicorn amb `SIGHUP` arrenca un worker nou amb el codi nou i després atura el vell amb elegància. El
socket no es tanca mai, així que nginx no veu cap 502.

1. A `deploy/fp-cercador.service`, afegir `ExecReload=/bin/kill -HUP $MAINPID` i `--graceful-timeout 30`
   (explícit, el valor per defecte de gunicorn).
2. **Risc que cal comprovar abans de donar-lo per bo:** durant fins a 30 s conviuen dos workers, cadascun
   amb el seu APScheduler.
   - Si una tasca programada es dispara just en aquella finestra, es pot executar dues vegades. Mirar
     `scheduler_service.py`: quines tasques hi ha, a quina hora es disparen i si alguna té bloqueig propi
     (p. ex. el refresc).
   - Si cap tasca no té protecció contra l'execució doble, la regla operativa és suficient: no fer
     `reload` a les hores de les tasques (dilluns 03:00, el dia 1 a les 04:00, cada dia a les 04:30,
     diumenge des de les 11:10). Documentar-ho; no afegir bloquejos nous en aquest pla.
   - Un refresc en marxa es perd igual que amb `restart`. La comprovació de `refresh-status` continua sent
     obligatòria.
3. Comprovar que un `reload` agafa el codi nou: el servei no fa servir `--preload`, així que el worker nou
   torna a importar `app.py`. Verificar-ho amb un canvi trivial i visible (p. ex. una capçalera temporal
   en una ruta de prova en local; a producció, el `?v=` d'`I18N_VERSION` a una pàgina `/grau/…`).
4. Prova a producció, amb el vistiplau del propietari i fora d'hores de tasques: en una terminal,
   `while true; do curl -s -o /dev/null -w "%{http_code}\n" https://grausfp.es/api/refresh-status; sleep 0.2; done`;
   en una altra, `systemctl reload fp-cercador`. **Cap línia no ha de ser 502.**
5. Actualitzar `deploy/DEPLOY.md`: el desplegament habitual passa a ser `systemctl reload fp-cercador`;
   `restart` queda per quan canvia la unitat systemd o el `.env` (variables d'entorn). Actualitzar també
   la memòria de procediment de deploy del propietari si l'agent en té (la ruta la dirà el propietari).

**Desfer:** restaurar la unitat de la còpia, `systemctl daemon-reload`, `systemctl restart fp-cercador`.

## Capa 2 — Pàgina de manteniment automàtica (502/503/504)

Si el backend no respon (reinici, caiguda, mode manteniment de la capa 3), l'usuari veu una pàgina
pròpia en lloc de l'error de nginx.

1. `frontend/manteniment.html`, autònoma:
   - CSS en línia, **sense** dependre de `site.css`, `i18n.js` ni cap altre fitxer: ha de funcionar encara
     que sigui l'única cosa que es pugui servir.
   - Bilingüe sense JS: el text en català i a sota en castellà.
   - «Estem fent una actualització. Torna-ho a provar en uns segons.» / «Estamos haciendo una
     actualización. Vuelve a intentarlo en unos segundos.»
   - `<meta http-equiv="refresh" content="10">` per tornar a carregar la pàgina demanada.
   - `<meta name="robots" content="noindex">`.
   - Estil de la marca (fons `#fdf8f2`, text `#1c1410`, «GrausFP» en serif) i res més.
2. Al vhost, a nivell de `server`:
   ```nginx
   error_page 502 503 504 = @maintenance;
   location @maintenance {
     root …/fp-cercador/frontend;        # el mateix root
     add_header Retry-After 30 always;
     add_header Cache-Control "no-store" always;
     if ($uri ~ ^/api/) { return 503 '{"error":"maintenance"}'; }   # vegeu el punt 3
     rewrite ^ /manteniment.html break;
   }
   ```
   Això és un esbós: l'executor ha de comprovar a la documentació de nginx (versió del VPS, `nginx -v`)
   com combinar `error_page` amb `return` i el `Content-Type`. Requisits que ha de complir:
   - Pàgines (`/grau/…`, `/especialitat/…`, `?lang=es`, `@reverse_proxy`): `manteniment.html` amb
     estat **503** (no 200: que Google no l'indexi com a contingut).
   - `/api/*`: JSON `{"error":"maintenance"}` amb estat 503 i `Content-Type: application/json`.
   - `/health`: **no** s'intercepta. Ha de continuar retornant l'error real perquè Uptime Kuma avisi.
   - `proxy_intercept_errors on` **no** cal per als 502 de connexió refusada (els genera nginx), però sí
     si es vol cobrir un 503 retornat pel mateix Flask. No activar-lo a `/api/`: l'app ja retorna errors
     JSON propis que el frontend llegeix (401, 404, 429…).
3. Cercador: a `loadCatalog()` d'`index.html`, si la resposta és 502, 503 o 504, tornar-ho a provar sol
   fins a 3 cops amb espera creixent (2 s, 4 s, 8 s) abans de mostrar l'error de sempre. Mentrestant, el
   missatge de càrrega que ja hi ha. Cap altra crida de l'app no canvia.
4. Verificació en local amb nginx no és possible (en local no hi ha nginx). Verificar-ho a producció
   aturant el servei **amb el vistiplau del propietari**, fora d'hora punta:
   - `systemctl stop fp-cercador`;
   - `curl -i https://grausfp.es/grau/<una ref>` → 503 i la pàgina de manteniment;
   - `curl -i https://grausfp.es/api/ofertes` → 503 i el JSON;
   - `curl -i https://grausfp.es/health` → 502, sense interceptar;
   - `curl -i https://grausfp.es/index.html` → 200, com sempre;
   - `systemctl start fp-cercador`.
   El tall dura el que duri la prova (menys d'un minut).
5. Copiar el vhost resultant a `deploy/nginx-cloudpanel.conf` perquè el repo quedi al dia.

**Desfer:** restaurar la còpia del vhost a l'editor de CloudPanel, `nginx -t && systemctl reload nginx`.

## Capa 3 — Mode manteniment manual

Per a canvis llargs (migracions de BD, refrescos a mà, canvis de dades): tothom veu la pàgina de
manteniment excepte el propietari.

1. Al vhost, abans dels `location`:
   ```nginx
   set $grausfp_maint 0;
   if (-f $document_root/manteniment.on) { set $grausfp_maint 1; }
   if ($remote_addr = <IP del propietari>) { set $grausfp_maint 0; }
   if ($grausfp_maint = 1) { return 503; }
   ```
   El `return 503` passa per l'`error_page` de la capa 2, que posa la pàgina o el JSON segons la ruta.
   - **IP del propietari:** demanar-la-hi; no endevinar-la. Si té IP dinàmica, proposar-li una
     alternativa (una galeta secreta, `$cookie_…`) i esperar la resposta.
   - Excepcions que **no** han de quedar bloquejades:
     - `/.well-known/` (renovació del certificat de Let's Encrypt);
     - `/health` (que Uptime Kuma avisi del manteniment);
     - `manteniment.html` mateix.
   - `if` dins `server` només amb `set`/`return` (segur a nginx). Comprovar-ho amb `nginx -t`.
2. `manteniment.on` va al `.gitignore`. Mai al repo: un `git pull` no ha d'activar ni desactivar el
   manteniment.
3. Dos scripts petits a `deploy/`, executables al VPS:
   - `manteniment-on.sh`: crea el fitxer;
   - `manteniment-off.sh`: l'esborra.
   No cal recarregar nginx: `-f` es comprova a cada petició. Cada script diu què ha fet i com desfer-ho.
4. Documentar a `deploy/DEPLOY.md` el procediment d'un canvi urgent:
   1. `refresh-status`;
   2. `manteniment-on` si el canvi és llarg;
   3. `git pull`;
   4. `systemctl reload fp-cercador`, o `restart` si cal;
   5. comprovar;
   6. `manteniment-off`.
5. Verificació a producció amb el vistiplau del propietari:
   - activar el manteniment;
   - des d'una altra IP (p. ex. el mòbil sense wifi, o `curl` des del VPS cap a `https://grausfp.es`, que
     surt per la IP pública del VPS) es veu la pàgina de manteniment;
   - des de la IP del propietari, el web normal;
   - desactivar-lo.

**Desfer:** `manteniment-off.sh`; si cal, treure el bloc del vhost i recarregar nginx.

## STOP conditions

- El `reload` de la capa 1 dona cap 502 a la prova del bucle de `curl`.
- La lectura de `scheduler_service.py` mostra que una tasca executada dues vegades faria malbé dades
  (no només feina repetida): informar-ne i esperar abans de canviar res.
- Per complir els requisits de la capa 2 cal canviar com respon el backend a errors que avui el frontend
  ja tracta.
- CloudPanel no permet desar el vhost amb `error_page` o `if` a nivell de `server`.
- Qualsevol pas que toqui producció sense el vistiplau explícit del propietari en aquella mateixa sessió.

## Done criteria

- Un desplegament habitual (`systemctl reload fp-cercador`) no dona cap 502 (prova del bucle de `curl`).
- Amb el servei aturat: les pàgines del backend mostren `manteniment.html` amb 503, `/api/*` el JSON amb
  503, `/health` l'error real i les pàgines estàtiques funcionen.
- Amb `manteniment.on`: tothom veu el manteniment excepte el propietari, i Let's Encrypt i `/health`
  continuen funcionant.
- `deploy/fp-cercador.service`, `deploy/nginx-cloudpanel.conf` i `deploy/DEPLOY.md` al dia; còpies de
  seguretat al VPS amb data; procediment per desfer cada capa al resum.
- Pla marcat com a DONE a `plans/README.md` i a `plans/ESTAT.md`.
