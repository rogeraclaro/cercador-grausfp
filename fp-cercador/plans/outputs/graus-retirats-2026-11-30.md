# Graus retirats del catàleg — informe del pas 0 del pla 108 (2026-11-30)

Fonts de dades: `ofertes.json.bak-20261108` (Mac) contra `ofertes.json` del VPS (refresc del 29-11) i
`refresh_history.json` del VPS. Normes: XML oficial del BOE (`boe.es/diario_boe/xml.php?id=…`), llegit
directament; les cites són literals.

## 1. Recompte i datació

Diferència per `ref` entre el 08-11 i el 29-11: **2 C, 31 B i 40 A retirats**; **1 C, 4 B i 29 A nous**.
(El pla deia ~70 A retirats i ~34 nous: eren estimacions; els números bons són aquests.)

La data **sí que se sap**: `refresh_history.json` del VPS guarda, per refresc, les denominacions que
desapareixen i les noves. Hi ha dues tandes:

| Tanda | Vist per últim cop | Absent des de | Què |
|---|---|---|---|
| 1 | 2026-11-08 | 2026-11-15 | 24 B + 27 A: mòduls i unitats de certificats LOE **derogats abans del 08-11** (el C ja no hi era; el ministeri hi havia deixat els B i A orfes) |
| 2 | 2026-11-26 | 2026-11-29 | 2 C (`SSCS0108`, `SSCS0208`) + 7 B + 13 A |

Altes: `SSC_C_004_4B`, `SSC_B_1877`–`1880` i 29 A `SSC_A_1877_*`–`1880_*`, al refresc del **2026-11-26**
(3 dies abans que marxessin els SSCS). Entremig hi ha el refresc del 18-11 sense canvis; no n'hi ha cap del 22-11.

→ Per al sembrat (pas 1) es poden fer servir aquestes dates exactes en lloc de «08-11 / 29-11».

Detall: tres dels B de la tanda 1 (`MF1877_2`, `MF1878_2`, `MF2011_2`) convivien al catàleg amb un B
LOMLOE **de denominació idèntica** (`IMA_B_1790`, `IMA_B_1791`, `SSC_B_1692`). Per això el diff de
denominacions de l'historial en compta 21 i no 24.

## 2. Normes trobades (tots els C afectats en tenen)

Totes tenen la mateixa estructura: disposició addicional d'**equivalència** («se considera equivalente a
todos los efectos, profesionales y de acceso a empleos públicos y privados»), disposició transitòria i
derogatòria. Cap parla dels mòduls (B) ni de les unitats formatives (A) un per un.

| Certificat derogat | Norma | On | Equivalent segons la norma | Al catàleg |
|---|---|---|---|---|
| `SSCS0108` Atención sociosanitaria a personas en el domicilio | RD 1012/2026, de 19-11 (BOE-A-2026-24616, BOE 24-11-2026) | DA 4a, 1.b); deroga el RD 1379/2008 (derogatòria única) | `SSC_C_004_4B` | sí |
| `SSCS0208` Atención sociosanitaria a personas dependientes en instituciones sociales | RD 1012/2026 (íd.) | DA 4a, 1.c) | `SSC_C_004_4B` | sí |
| `SSCE0110` Docencia de la formación profesional para el empleo | RD 86/2026, d'11-02 (BOE-A-2026-3210) | DA 4a, 1 | `SSC_C_017_5B` | sí |
| `IMAQ0110` Instalación y mantenimiento de ascensores… | RD 85/2026, d'11-02 (BOE-A-2026-3209) | DA 4a, 1 | `IMA_C_010_4B` | sí |
| `SSCI0312` Atención al cliente y organización de actos de protocolo en servicios funerarios | RD 533/2025, de 24-06 (BOE-A-2025-14086) | DA 5a, 1.a) | `SSC_C_001_4B` | sí |
| `SSCI0412` Operaciones en servicios funerarios | RD 533/2025 (íd.) | DA 5a, 1.b) | `SSC_C_002_4B` | sí |
| `SEAG0110` Servicios para el control de plagas | RD 1157/2024, de 19-11 (BOE-A-2024-24102) | DA 5a, 1.a) | `SEA_C_001_4B` | sí |
| `SEAG0212` Mantenimiento higiénico-sanitario de instalaciones susceptibles de proliferación de microorganismos nocivos… | RD 1157/2024 (íd.) | DA 5a, 1.b) | `SEA_C_002_4B` | sí |
| `FMEC0110` Soldadura con electrodo revestido y TIG | RD 569/2023, DA única afegida pel RD 143/2024, de 06-02 (BOE-A-2024-3537) | DA única (taula) | `FMEC0219_2` (soldeo «TIG») | sí |
| `FMEC0210` Soldadura oxigás y soldadura MIG/MAG | RD 569/2023 / RD 143/2024 (íd.) | DA única (taula) | `FMEC0119_2` (soldeo «MIG/MAG») | sí |

Cita, `SSCS0108` (RD 1012/2026, DA 4a 1.b): «El Certificado de profesionalidad «Atención sociosanitaria a
personas en el domicilio», con código SSCS0108, regulado en el artículo 2 y anexo I del Real Decreto
1379/2008, de 1 de agosto, […] se considera equivalente a todos los efectos, profesionales y de acceso a
empleos públicos y privados, al Certificado profesional SSC_C_004_4B. Apoyos y cuidados a personas en
situación de dependencia y/o con discapacidad para la promoción de su autonomía personal, establecido en
este real decreto.» (La 1.c diu el mateix de `SSCS0208`.)

A tenir en compte per al text de la pàgina:
- El RD 1012/2026 **entra en vigor el 14-12-2026** i la transitòria permet impartir SSCS0108/0208 «hasta
  que se finalice la ejecución de toda la oferta formativa correspondiente autorizada». El ministeri els
  ha tret del catàleg abans. La pàgina ha de dir «ja no és al catàleg del ministeri», no «ja no existeix».
- `FMEC0110` inclou el mòdul d'electrode revestit (`MF0099_2`), però la taula oficial l'equipara al TIG
  (`FMEC0219_2`), no a `FMEC0319_2` (electrode revestit). Es cita tal com és.
- `SSCE0110`, `IMAQ0110`, `SSCI0312/0412`, `SEAG0110/0212` i `FMEC0110/0210` no eren al catàleg del
  08-11: queden fora d'abast com a pàgina pròpia de C, però són el certificat on pertanyien els B/A de la tanda 1.

## 3. Taula per grau retirat (C i B)

Llegenda de la columna «mòdul nou»: correspondència per **número d'estàndard**: la UC del mòdul vell
(RD antic) i l'ECP/UC del mateix número que l'annex de convalidació de la norma nova associa a un
mòdul. Són dues dades oficials encadenades per nosaltres; cap norma diu «el mòdul X substitueix l'MF Y».

| Retirat | Tanda | Certificat on pertanyia (RD antic) | Equivalent oficial del certificat | Mòdul nou per número d'estàndard (annex) | `ref` actual |
|---|---|---|---|---|---|
| `SSCS0108` (C) | 2 | — | `SSC_C_004_4B` (oficial, DA 4a 1.b) | — | `SSC_C_004_4B` |
| `SSCS0208` (C) | 2 | — | `SSC_C_004_4B` (oficial, DA 4a 1.c) | — | `SSC_C_004_4B` |
| `MF0249_2`, `MF0250_2`, `MF0251_2` | 2 | SSCS0108 | `SSC_C_004_4B` | cap (l'annex VI només té ECP2259–2262 i ECP1018) | — |
| `MF1016_2`, `MF1017_2`, `MF1019_2` | 2 | SSCS0208 | `SSC_C_004_4B` | cap | — |
| `MF1018_2` | 2 | SSCS0208 | `SSC_C_004_4B` | UC1018_2 ↔ ECP1018_2 → mòduls **1878 i 1879** (RD 1012/2026, annex VI A) | `SSC_B_1878`, `SSC_B_1879` |
| `MF1442_3` | 1 | SSCE0110 (RD 1697/2011) | `SSC_C_017_5B` | ECP1442_3 → 1705 (RD 86/2026, annex VI A) | `SSC_B_1705` |
| `MF1443_3` | 1 | SSCE0110 | `SSC_C_017_5B` | ECP1443_3 → 1706 | `SSC_B_1706` |
| `MF1444_3` | 1 | SSCE0110 | `SSC_C_017_5B` | ECP1444_3 → 1784 | `SSC_B_1784` |
| `MF1445_3` | 1 | SSCE0110 | `SSC_C_017_5B` | ECP1445_3 → 1783 | `SSC_B_1783` |
| `MF1446_3` | 1 | SSCE0110 | `SSC_C_017_5B` | ECP1446_3 → 1707 | `SSC_B_1707` |
| `MF1877_2` | 1 | IMAQ0110 (RD 1079/2012) | `IMA_C_010_4B` | ECP1877_2 → 1790 (RD 85/2026, annex VI A) | `IMA_B_1790` |
| `MF1878_2` | 1 | IMAQ0110 | `IMA_C_010_4B` | ECP1878_2 → 1791 | `IMA_B_1791` |
| `MF2008_2` | 1 | SSCI0312 (qualif. SSC608_2) | `SSC_C_001_4B` | UC2008_2 → 1689 (RD 533/2025, annex IV A) | `SSC_B_1689` |
| `MF2009_2` | 1 | SSCI0312 | `SSC_C_001_4B` | UC2009_2 → 1686 | `SSC_B_1686` |
| `MF2010_2` | 1 | SSCI0312 | `SSC_C_001_4B` | UC2010_2 → 1687 | `SSC_B_1687` |
| `MF2011_2` | 1 | SSCI0412 (qualif. SSC609_2) | `SSC_C_002_4B` | UC2011_2 → 1692 | `SSC_B_1692` |
| `MF2012_2` | 1 | SSCI0412 | `SSC_C_002_4B` | UC2012_2 → 1736 | `SSC_B_1736` |
| `MF2013_2` | 1 | SSCI0412 | `SSC_C_002_4B` | UC2013_2 → 1688 | `SSC_B_1688` |
| `MF2014_2` | 1 | SSCI0412 | `SSC_C_002_4B` | UC2014_2 → 1690 | `SSC_B_1690` |
| `MF2015_2` | 1 | SSCI0412 | `SSC_C_002_4B` | UC2015_2 → 1690 | `SSC_B_1690` |
| `MF0078_2`, `MF0079_2` | 1 | SEAG0110 (RD 1536/2011) | `SEA_C_001_4B` | cap (l'annex usa UC25xx/26xx) | — |
| `MF1610_2`, `MF1611_2`, `MF1612_2` | 1 | SEAG0212 (RD 624/2013) | `SEA_C_002_4B` | cap | — |
| `MF0099_2`, `MF0100_2` | 1 | FMEC0110 (RD 1525/2011) | `FMEC0219_2` | cap (MF2312–2316, números nous) | — |
| `MF0098_2`, `MF0101_2` | 1 | FMEC0210 (RD 1525/2011) | `FMEC0119_2` | cap | — |

Pertinença MF → certificat: del text del RD antic al BOE (codi del certificat i MF de cada annex). Per a
SSCI0312/0412, del PDF del RD 990/2013 (l'XML no porta els annexos): annex II amb MF2008–2010 i annex III
amb MF2011–2015, cadascun «Asociado a la Unidad de Competencia» del mateix número. (Corregit en executar
els passos 1–5: abans deia que s'havia tret de les qualificacions del RD 1035/2011.)

Errata al BOE del RD 1079/2012 (IMAQ0110): el mòdul formatiu 1 diu «Código: MF1787_2 … Asociado a la
Unidad de Competencia: UC1878_2: Instalar ascensores…», mentre que la relació de l'annex diu MF1877_2 i
UC1877_2. Per això el motiu dels deduïts d'ascensors no afirma l'associació MF–UC: diu només que el
certificat IMAQ0110 inclou UC1877_2 (i UC1878_2).

## 4. Els A (40)

Cap norma en diu res. Cada UF penja d'un MF de la taula anterior (`a_loe_pares.json`): 13 dels SSCS
(tanda 2) i 27 de la tanda 1 (ascensors, plagues, soldadura, docència `UF1645/1646`, legionel·la
`UF2402/2403`). `UF1622` i `UF1640` són transversals a 3–4 MF de soldadura. Proposta: la pàgina d'un A
retirat mostra el mateix que el seu MF pare (certificat equivalent oficial i, si n'hi ha, el mòdul nou
per número), dient que és el del mòdul al qual pertanyia.

## 5. Candidats deduïts: proposta de llindar

Motius avaluats (pla, pas 0): (a) mateix número d'estàndard; (b) ocupacions compartides; (c) mateixa
família i nivell; (d) aparició en el mateix interval.

**Proposta: (a) obligatori, i que la UC/ECP surti a l'annex de convalidació de la norma nova** (no
només que coincideixi el número). Amb aquest llindar:

- **Entren (16 B):** `MF1442_3`–`MF1446_3`, `MF1877_2`, `MF1878_2`, `MF2008_2`–`MF2015_2`, `MF1018_2`
  (amb dos candidats, 1878 i 1879, perquè l'annex hi associa ECP1018_2 a tots dos). En tots, (c) també
  es compleix. Exemple: `MF1442_3` «Programación didáctica de acciones formativas para el empleo» →
  `SSC_B_1705` «Programación didáctica de los grados A, B y C…»: UC1442_3 (RD 1697/2011) i ECP1442_3
  (RD 86/2026, annex VI A, convalida el mòdul 1705).
- **No entren (15 B):** els 6 de SSCS0108/0208 sense ECP coincident, plagues, legionel·la i soldadura.
  Exemple de l'altre costat: `MF0249_2` «Higiene y atención sanitaria domiciliaria» compleix (c) i (d)
  amb els quatre `SSC_B_1877`–`1880` i (b) a nivell de C (ocupacions de SSCS0108 «Auxiliar de ayuda a
  domicilio» / RD 1012/2026 art. 7.2 «Auxiliares de ayuda a domicilio»), però res no permet triar-ne un:
  seria un invent. Aquests només mostrarien l'equivalència oficial del seu certificat.
- (b) no serveix per a B: `ocupaciones.json` només té ocupacions per C (i encara no inclou `SSC_C_004_4B`).
  (d) només es compleix als SSCS; a la tanda 1 els mòduls nous ja hi eren abans.

## 6. Decisions per al propietari

1. **Llindar dels deduïts:** el proposat a la secció 5 ((a) obligatori i dins l'annex de convalidació).
   **Decidit pel propietari el 2026-11-30: s'aplica aquest llindar.**
2. **Com qualificar la correspondència per número d'estàndard:** jo la deixaria com a **deduïda** (és un
   encadenament nostre de dues dades oficials), amb el motiu escrit amb els dos codis i la norma de
   l'annex. Alternativa: tractar-la com a oficial perquè les dues baules són BOE. No ho recomano: cap
   norma diu «substitueix».
3. **Nou camp al fitxer de substituts per a B/A:** el certificat on pertanyia i la seva equivalència
   oficial (`pertanyia_a: {certificat, equivalent, font, on, cita}`), que és oficial encara que el mòdul no
   tingui substitut. Sense aquest camp, 15 B i bona part dels A sortirien «sense substitut» tot i tenir
   una norma que parla del seu certificat. Cal decidir si s'afegeix (canvia l'esquema del pas 2).
4. **Abast del sembrat:** els 73 retirats (2 C, 31 B, 40 A) amb les dates exactes de la secció 1.

**Decisions 2–4 aprovades pel propietari el 2026-11-30:** correspondència per número = deduïda; camp
`pertanyia_a` afegit; sembrat dels 73 amb dates exactes.

## Fonts

- RD 1012/2026 — https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-24616
- RD 86/2026 — https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-3210
- RD 85/2026 — https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-3209
- RD 533/2025 — https://www.boe.es/diario_boe/txt.php?id=BOE-A-2025-14086
- RD 1157/2024 — https://www.boe.es/diario_boe/txt.php?id=BOE-A-2024-24102
- RD 143/2024 — https://www.boe.es/diario_boe/txt.php?id=BOE-A-2024-3537
- RD antics (pertinença MF): BOE-A-2008-14720 (1379/2008), BOE-A-2011-20102 (1697/2011),
  BOE-A-2012-12029 (1079/2012), BOE-A-2011-13392 (1035/2011), BOE-A-2011-19241 (1536/2011),
  BOE-A-2013-9637 (624/2013), BOE-A-2011-19356 (1525/2011)
