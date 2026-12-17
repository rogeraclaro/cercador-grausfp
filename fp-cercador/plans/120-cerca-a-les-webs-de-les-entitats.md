# Pla 120 — Buscar un curs a les webs de les entitats

Prioritat P3 · Mida L · Depèn de: 119 · Origen: petició del propietari (2026-12-17).
Executeu-lo en una sessió nova. **Té una porta al pas 1: si no es passa, s'atura i es pregunta.**

## Base

Prova del 2026-12-17: `plans/outputs/cerca-webs-entitats-2026-12-17.md` i `…-spike.py`. SSCE22: 62 webs, 7 amb el
curs exacte, 5 de possible utilitat, ~12 il·legibles, 4 falsos positius. Les pàgines es troben amb regles; el model
només caldria per **classificar** el text trobat.

## 1. Porta: més cursos i model

- Repetiu la prova amb 5 especialitats de famílies diferents i reviseu a mà 10 webs «sense resultat» de cadascuna
  (mesura dels que es perden).
- Classifiqueu les pàgines trobades amb regles i amb DeepSeek; compareu-ho amb la classificació a mà. Comproveu
  a la documentació oficial el nom del model, el preu i les condicions d'ús de dades del moment.
- La clau és `DEEPSEEK_API_KEY` al `.env`, la posa el propietari; mai al repositori ni als logs.
- Continueu només si: ≥ 3 de 5 especialitats donen algun resultat útil, cap pàgina acabada o esgotada surt com a
  «oberta», i el model millora clarament les regles. Si no les millora, la funció es fa **sense model**.
- Porteu els números al propietari abans del pas 2.

## 2. Motor (segon pla)

- Una cerca per especialitat, compartida entre usuaris i desada 7 dies. Una sola cerca alhora; cua amb estat.
- Límit per usuari (3 cerques noves/dia) i límit global diari de cost. Només usuaris registrats.
- Gunicorn pot recarregar-se a mitja feina: una cerca interrompuda ha de quedar com a fallada, mai «en curs».
- Només entitats de teleformació, o totes si la persona ho demana.
- **SSRF**: les webs venen de tercers i el VPS té serveis interns. Només http/https als ports 80/443; totes les IP
  resoltes han de ser públiques i la connexió s'ha de fer a la IP validada (contra el DNS rebinding); cada
  redirecció es torna a validar; límit de mida, temps i pàgines per web. Vegeu `scrapers/own_url.py`, que no
  serveix tal com és perquè exigeix un host fix.
- Respecteu robots.txt, una petició per segon i web, i User-Agent identificable sense dades personals.
- Descarteu les pàgines de cerca que només repeteixen la consulta. Proveu el domini principal si la web és un
  campus.

## 3. Model

- Rep només el text públic de la pàgina: **cap dada de l'usuari**.
- El text de la pàgina és contingut no fiable: el model no té eines i torna JSON amb camps tancats (`estat`,
  `dataInici`, `preu`, `frase`).
- `frase` ha de ser literal: si no es troba dins del text de la pàgina, es descarta el resultat.
- Una data d'inici passada, calculada pel codi, mana sobre el que digui el model.

## 4. Pantalla

- Tres grups: «Ho anuncien», «Esgotat o passat», «No ho hem trobat» (inclou les webs il·legibles, dites així).
- Cada resultat: frase literal, enllaç i «llegit el …». Mai «no el fan» ni «places disponibles» com a fet nostre.
- Avís: «Llegit automàticament de la web de l'entitat. Confirma-ho amb ella.»
- Els grups alimenten la selecció del pla 119: pregunta diferent per als que l'anuncien i per als que no.
- Avisar quan acabi: a la pantalla; correu només si la persona ho demana.

## Fet quan

Tests amb pàgines desades (sense xarxa), tests d'SSRF (IP privada, redirecció interna, rebinding), i prova completa
en local amb SSCE22 comparada amb l'informe. Política de privacitat i `fonts.html` al dia.
