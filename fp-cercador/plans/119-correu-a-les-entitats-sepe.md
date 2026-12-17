# Pla 119 — Preguntar per correu a les entitats SEPE des del compte de l'usuari

Prioritat P2 · Mida M · Depèn de: — · Origen: petició del propietari (2026-12-17).
Línies citades: commit `3ff9667`; comproveu-les abans de tocar res. Executeu-lo en una sessió nova.

## Situació i decisions del propietari

- El panell «Entitats que la imparteixen» (`/api/sepe/entitats/<codi>`, `app.py` ~2343) ja porta nom, tipus,
  província, telèfon i web. El correu només surt cap a l'admin (pla 099).
- **Decisió (2026-12-17): el correu de les entitats s'obre als usuaris registrats.** Els anònims no el reben,
  encara que l'accés obert (`GFP_OPEN_ACCESS`) estigui actiu.
- **GrausFP no envia res**: el missatge surt del programa de correu de l'usuari. Motiu: protegir la reputació
  del domini (verificacions i alertes) i que les respostes arribin a qui pregunta.
- Dades reals de SSCE22: 123 entitats, 101 amb correu (86 adreces diferents); en teleformació, 72, 58 i 51.

## Regles

- Codi, comentaris i commits en anglès, sense atribució d'IA. Textos d'interfície en ca i es (`i18n.js`).
- Cap dependència nova. Pugeu `?v=` de tot `.js`/`.css` canviat, i les constants `*_VERSION` de `grau_page.py`.
- Desplegament només amb el vistiplau del propietari (`deploy/DEPLOY.md`).

## 1. API

- `email` surt si `_get_session_user(request)` torna un usuari vàlid o si `_check_admin(request)`.
- Es manté `Cache-Control: private, no-store`. El NIF no surt mai.
- Límit propi per usuari per a les respostes amb correu (p. ex. 30 especialitats/hora): si es passa, la resposta
  va sense `email` i amb `emailLimit: true`. Evita que un compte descarregui tot el directori.
- Tests a `tests/test_sepe_api.py`: anònim sense `email`; registrat amb `email`; desactivat o sessió caducada
  sense; admin amb; límit.

## 2. Panell (dues còpies a `index.html`: ~6472 i ~6761)

- `toggleSepeEnt` (~3861): `credentials: 'include'` si `loggedIn || isAdmin`. En iniciar sessió, refer la càrrega.
- El correu passa a ser un enllaç; `sepe.ent.email` deixa de dir «només administració».
- Casella a cada entitat amb correu, «Selecciona les visibles» (respecta els filtres) i comptador.
- Botó «Prepara el correu (n)». Sense sessió: «Inicia sessió per escriure a les entitats».
- No dupliqueu la lògica entre les dues còpies: mètodes compartits per `codi`.

## 3. Diàleg del correu

- Assumpte i cos editables, en **castellà** per defecte (entitats de tot l'Estat) i en català si es tria.
  Contingut: nom i codi de l'especialitat, modalitat buscada, si tenen places o edició prevista, dates, preu i
  requisits. El nom del signant l'escriu l'usuari.
- Adreces sense repetir i validades (una sola adreça, sense comes, `?`, `&` ni salts de línia).
- Grups de **20 destinataris com a màxim en còpia oculta**: un botó per grup, «Obre el correu 1 de 3», i marca
  dels ja oberts. `mailto:?bcc=…&subject=…&body=…`, amb tot codificat i menys de 1.900 caràcters per enllaç;
  si no hi cap, grups més petits.
- Alternativa per a qui fa servir webmail: «Copia les adreces» i «Copia el missatge».
- Avís curt: «Posa les adreces a la còpia oculta (CCO)».
- Modal amb `trapTab`, Escape i focus de tornada, com els existents.

## 4. Textos legals

- `politica-privacitat.html`: els correus de les entitats surten del registre públic del SEPE, es mostren només a
  usuaris registrats i una entitat pot demanar que es tregui. GrausFP no desa ni envia el missatge.
- Mecanisme per treure'n una: llista `SEPE_EMAIL_EXCLOSOS` (fitxer JSON a `data/`, adreces normalitzades).

## Fet quan

- Tests del backend en verd i tests JS de la generació dels enllaços (repetits, 21 adreces → 2 grups, llargada,
  caràcters especials).
- Provat al navegador a 1280 i 390 px, ca i es, amb sessió i sense, i als dos panells.
- Cap correu a la resposta de xarxa d'un anònim.
