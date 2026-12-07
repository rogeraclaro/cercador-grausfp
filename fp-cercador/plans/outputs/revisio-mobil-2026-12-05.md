# Revisió d'interfície a mòbil (390 px) — 2026-12-05

Producció (grausfp.es), sense sessió i amb l'accés obert actiu. Captures a `.playwright-mcp/ux-*.png` (no
versionades). Pàgines: cercador (portada, resultats, fila desplegada, cerca per ocupació), itinerari
(`grado=C&ref=IFCD0210`), perfil. **El perfil amb sessió no s'ha revisat**: cal un compte.

Mesures a la cerca `?q=SSC_C_004_4B`: el camp de cerca comença a **665 px** i el primer resultat a **1.182 px**
(1,4 pantalles de 844 px). Botons de la fila desplegada: **22 px d'alt** (mínim WCAG 2.5.8: 24 px; recomanat 44 px).

## P1 — Qualitat

1. **Cercador: tot el que hi ha abans dels resultats** (ux-01, ux-04). «Per on començo?» (~280 px) i els 3 botons
   de mode a tota amplada (~160 px) continuen a sobre encara que ja hi hagi una cerca. → Amagar «Per on començo?»
   quan hi ha cerca (o plegar-lo en una línia) i fer dels 3 modes un control segmentat d'una sola fila.
2. **Filtres sempre desplegats** (ux-02, ux-04): 2 selects, 3 opcions de pla, Favorits i 3 botons apilats
   (Desa com a alerta, Exporta CSV, Esborrar filtres): ~330 px. → Botó «Filtres (n)» que obre un desplegable o
   un full inferior; alerta i CSV, en un menú «⋯» al costat del recompte de resultats.
3. **Fila desplegada amb 6 accions** (ux-05): Ja el tinc, Compartir, Compara, + Llista, «Hi ha un error…» i
   Fonts de dades, barrejades amb el títol i a 22 px d'alt. → Deixar-ne 1–2 a la vista i la resta en «⋯ Més»;
   objectius de toc de 44 px.
4. **Itinerari: 5 accions a la capçalera** (ux-08): Ja el tinc, Compara, Exporta l'estructura, Compartir i «Hi ha
   un error…», en 3 files alineades a la dreta (~170 px) abans del contingut. → «Ja el tinc» a la vista i la resta
   en un menú «Accions».
5. **La pestanya flotant «Suggeriments» tapa contingut** (ux-01, ux-08): la fletxa de «Què vol dir Grau A…» i
   el text «dona accés.» de l'itinerari. → A mòbil, enviar-la al menú o al peu, o fer-la una icona petita a baix.
6. **Perfil sense sessió: «Cal iniciar sessió» surt 4 vegades** (ux-10), una per secció. → Un sol missatge (és un
   error).

## P2 — Acabat

7. **Barra superior amb 4 controls** (Entra, Registra't gratis, CA, ☰). → A mòbil, «Entra» i l'idioma dins el menú.
8. **Targetes d'ocupació** (ux-06-ocup-a): el contenidor deixa ~48 px a cada costat (294 de 390 px) i cada targeta
   repeteix el botó «Veure al cercador». → Amplada completa i targeta sencera clicable; «Fitxa ↗» com a enllaç
   petit.
9. **Panell desplegat** (ux-05): sagnat esquerre de ~48 px i tres blocs d'enllaç separats (Fitxa a todofp.es,
   Veure itinerari formatiu complet, Pàgina del grau). → Sense sagnat a mòbil; els tres enllaços en una fila.
10. **«També al catàleg estatal del SEPE (0)»** (ux-04): ~200 px per dir que no n'hi ha cap. → Amagar-lo amb 0, o
    una sola línia.
11. **Pestanyes Grau A–E tallades** (ux-02): «Grau D» surt a mitges i «Grau E» no es veu, sense cap indicació
    que es poden desplaçar. → Degradat a la vora o pestanyes més curtes («A», «B»…).
12. **Metadades de les targetes de resultat** (ux-02): «88 centres» i «acreditació parcial de competència de:
    → ADG_B_3001» s'emboliquen amb el títol de manera diferent a cada targeta. → Ordre i línies fixos.

## P3 — Preferència

13. Itinerari: la llegenda «Convalidació oficial» queda en dues columnes estretes (ux-08).

## Veredicte

El problema principal és la **densitat de controls sempre visibles**: a mòbil, l'usuari ha de passar 1,4
pantalles de controls abans de veure el primer resultat. **El canvi que més milloraria la pàgina:** plegar tot el
que hi ha abans dels resultats quan ja hi ha una cerca, és a dir: «Per on començo?» amagat, modes en una fila i
filtres darrere d'un botó «Filtres (n)». Les accions de fila i d'itinerari en menús «⋯» (punts 3 i 4) serien el
segon pas.

## Estat (2026-12-06)

- Fets i desplegats: 1 i 2 (`a4a9cc7`).
- **12: reobert.** El redisseny de la targeta (`4158fd7`, desplegat) no convenç el propietari: la relació de
  pesos tipogràfics no funciona (meta en negreta/caixa, família, títol 500, requadre amb capçalera 600). Cal
  replantejar-ne la jerarquia abans de tocar res més de la targeta.
- 6 fet (2026-12-06).
- 10 fet (`ab7c5c8`, `d225d28`): amb 0 coincidències el bloc SEPE no surt.
- 5 fet (`77214e5`): per sota de 900 px, «Suggeriments» és al menú de la barra.
- 3 fet (2026-12-06): a mòbil, «Ja el tinc» i «Compartir» a la vista; Compara, + Llista, «Hi ha un error…» i
  Fonts de dades darrere «⋯ Més»; tots a 44 px. Escriptori sense canvis.
- 4 fet (2026-12-06): mateix patró a l'itinerari: «Ja el tinc» i «Compartir» a la vista; Compara, Exporta
  l'estructura i «Hi ha un error…» darrere «⋯ Més».
- 7 fet (2026-12-06): per sota de 769 px, «Entra» i l'idioma (Català / Castellano) són al menú ☰; a la barra
  queden «Registra't gratis» i ☰. Amb sessió no canvia.
- 8 fet (2026-12-06): targetes d'ocupació (i les SEPE del mode ocupació) a amplada completa (16 px de marge),
  tota la targeta obre el cercador, «Fitxa ↗» enllaç a part de 44 px.
- 9 fet (2026-12-06): Fitxa, itinerari i pàgina del grau en una sola fila sota el panell (també a escriptori);
  a mòbil sense el sagnat de 28 px, com a enllaços de 44 px i «Itinerari complet» com a etiqueta curta.
- 11 fet (2026-12-07): degradat a la vora on queden pestanyes amagades (esquerra, dreta o totes dues) i la
  pestanya activa (tocada o de `?grado=`) sempre sencera a la vista; etiquetes sense canvis.
- 13 fet (2026-12-08): a mòbil cada entrada de la llegenda és un paràgraf (etiqueta en línia i text a sota).
- Pendent: només el 12 (reobert).
