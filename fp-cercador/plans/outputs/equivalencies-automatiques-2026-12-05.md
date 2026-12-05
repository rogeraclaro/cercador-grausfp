# Equivalències automàtiques per a les baixes — informe del pas 0 del pla 115 (2026-12-05)

Fonts: sumaris del BOE (`datosabiertos/api/boe/sumario/AAAAMMDD`) del 2024-01-01 al 2026-12-05, baixats
sencers en una memòria cau de prova (fora de `backend/data/`), i els XML dels decrets que passen el filtre,
llegits amb `boe_equivalencies.equivalences_in` sense cap canvi. Prototip de `find_decrees_for` tal com el
descriu el §1 del pla. `EXTRA_DECREES` no s'ha fet servir.

## 1. Volum i temps del filtre ample (12 mesos, 2025-12-05 → 2026-12-05)

| Filtre | Ítems en 12 mesos | Màxim per dia | Mitjana per dia amb BOE |
|---|---|---|---|
| actual (`_SUMARIO_RE`) | 21 | 6 | 0,07 |
| proposat al pla | 125 | 6 | 0,40 |
| proposat, sense distingir majúscules | 136 | 6 | 0,43 |
| **proposat i ancorat a l'inici** (`^(Real Decreto\|Orden)\b…`) | **120** | 6 | 0,38 |

- 366 dies, 315 amb BOE (els altres tornen 404). Les peticions als sumaris han trigat 109 s en total
  (0,34 s de mitjana), més 1 s de pausa per dia: **~8 min** sense memòria cau.
- Cada XML: 1,17 s de mitjana, comptant-hi la pausa de 1 s (311 baixats en 365 s). Els ~120 del filtre
  sumen **~2,5 min**.
- **Total d'una finestra de 12 mesos sense memòria cau: ~10–11 min.** El refresc setmanal ja en dura uns
  87 (5.250 s el 08-11). Només passa quan hi ha una baixa de C sense equivalència, i la segona vegada va a
  la memòria cau. Si no es troba cap decret, es recorre la finestra sencera. Si es troba, la cerca s'atura
  abans.
- El filtre del pla sense ancorar també agafa els títols on «Orden» surt al mig («Anuncio…», «Extracto…»,
  «Resolución…»). Ancorat a l'inici, passa de 125 a 120 ítems i continua trobant els 10. Sense distingir
  majúscules hi entren títols d'una altra mena (cotització a la Seguretat Social, avaluacions,
  implantació de cursos) i no hi guanya res. **Proposta: el filtre ancorat i amb majúscules tal com són.**
- Memòria cau: el sumari sencer pesa ~300 KB per dia (128 MB per 3 anys). Cal desar-ne només els ítems
  filtrats, amb el nom del filtre a la clau, tal com diu el pla.

## 2. Prova inversa (2024-01-01 → 2026-12-05, sense `EXTRA_DECREES`)

| Codi | Filtre actual | Filtre proposat (i ancorat) |
|---|---|---|
| `SEAG0110`, `SEAG0212` | BOE-A-2024-24102 (RD 1157/2024, BOE 20-11-2024) | íd. |
| `FMEC0110`, `FMEC0210` | **no el troba** | BOE-A-2024-3537 (RD 143/2024, BOE 24-02-2024) |
| `SSCI0312`, `SSCI0412` | BOE-A-2025-14086 (RD 533/2025, BOE 09-07-2025) | íd. |
| `IMAQ0110` | BOE-A-2026-3209 (RD 85/2026, BOE 12-02-2026) | íd. |
| `SSCE0110` | BOE-A-2026-3210 (RD 86/2026, BOE 12-02-2026) | íd. |
| `SSCS0108`, `SSCS0208` | BOE-A-2026-24616 (RD 1012/2026, BOE 24-11-2026) | íd. |

Amb el filtre proposat es troben **els 10**, també el RD 143/2024. Es confirma el forat que descriu el pla:
el filtre actual no troba el RD 143/2024. `equivalences_in` no ha calgut tocar-lo.

Finestra real del disparador per als SSCS (baixa del 29-11-2026, 12 mesos enrere): troba el RD 1012/2026.

## 3. Ajust del filtre i punts oberts

- Cap decret no queda fora del filtre proposat. L'únic ajust és **ancorar-lo** (`^`), per treure'n anuncis i
  extractes.
- **Dates de baixa dels altres 8 codis.** Només els SSCS tenen una data de baixa coneguda (29-11). Segons
  l'informe del pla 108, els altres 8 ja no eren al catàleg el 08-11, i l'historial de refrescos no va més
  enrere. No es pot comprovar si la finestra de 12 mesos els hauria abastat: el RD 1157/2024 (nov. 2024)
  queda a més de 12 mesos d'una baixa del 2026. No afecta el pla, perquè aquests 8 ja tenen equivalència i
  el disparador només actua sobre les baixes noves. Però si el ministeri trigués més d'un any a treure un
  certificat, la finestra no hi arribaria. Al pas 1 es pot ampliar a 24 mesos: ~20 min la primera vegada.
- Cap condició d'aturada del pla no es compleix: la prova inversa troba els 10 i `equivalences_in` no
  canvia. El cost (~10 min, un sol cop) és el punt que ha de valorar el propietari.

## Decisions per al propietari

1. Filtre ancorat `^(Real Decreto|Orden)\b.*(certificado|profesionalidad|Formación Profesional|curso de
   especialización|título de Técnico)`, amb majúscules tal com són: d'acord?
2. Finestra: 12 mesos (~10 min el primer cop) o 24 mesos (~20 min, cobreix baixes més tardanes)?
