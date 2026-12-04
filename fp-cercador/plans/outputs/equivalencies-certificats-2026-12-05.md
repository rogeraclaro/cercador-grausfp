# Equivalències oficials de certificats derogats — informe del pas 0 del pla 113 (2026-12-05)

Fonts: els XML oficials del BOE de `backend/data/boe_xml/` (33 decrets: els 31 que ja hi havia, més
`BOE-A-2026-24616` copiat del VPS i `BOE-A-2024-3537` baixat amb `boe_ocupaciones.fetch_xml`). Catàleg:
`https://grausfp.es/api/ofertes` (producció, 12.967 registres, 2026-12-05). L'`ofertes.json` local és antic
i no s'ha fet servir per a les comprovacions de catàleg.

## 1. Què s'ha llegit

- Tots els paràgrafs (`boe_ocupaciones.paragraphs`) dels 33 decrets que contenen «se considera(n)
  equivalente(s)», i totes les taules que citen codis de certificat.
- Disposicions amb «equivalen» que **no** són «certificat derogat → certificat nou» (tipus b, fora del pla):
  - «Cualquier centro autorizado… queda automáticamente autorizado…» (autorització de centres);
  - «Quienes estuvieran en posesión… mantendrán la competencia…» (SSCE0110: docència);
  - accés i docència amb «titulación equivalente» (RD 300/2026, BOE-A-2026-8022, i els decrets de família);
  - formació en PRL «equivalentes a las que precisan las actividades de nivel básico».
- 24 dels 33 decrets no tenen cap equivalència de certificats: són certificats nous sense predecessor.

## 2. Equivalències trobades (tipus a): 11

| Codi antic | Denominació antiga (tal com la cita la norma) | Equival a | Norma | On | Redacció |
|---|---|---|---|---|---|
| `SEAG0110` | Servicios para el control de plagas | `SEA_C_001_4B` | RD 1157/2024 (BOE-A-2024-24102) | DA 5a, a) | paràgraf |
| `SEAG0212` | Mantenimiento higiénico-sanitario de instalaciones susceptibles de proliferación de microorganismos nocivos… | `SEA_C_002_4B` | RD 1157/2024 | DA 5a, b) | paràgraf |
| `SSCI0312` | Atención al cliente y organización de actos de protocolo en servicios funerarios | `SSC_C_001_4B` | RD 533/2025 (BOE-A-2025-14086) | DA 5a, a) | paràgraf |
| `SSCI0412` | Operaciones en servicios funerarios | `SSC_C_002_4B` | RD 533/2025 | DA 5a, b) | paràgraf |
| **cap codi** | Auxiliar de ayuda a domicilio (RD 331/1997) | `SSC_C_004_4B` | RD 1012/2026 (BOE-A-2026-24616) | DA 4a, 1.a) | paràgraf |
| `SSCS0108` | Atención sociosanitaria a personas en el domicilio | `SSC_C_004_4B` | RD 1012/2026 | DA 4a, 1.b) | paràgraf |
| `SSCS0208` | Atención sociosanitaria a personas dependientes en instituciones sociales | `SSC_C_004_4B` | RD 1012/2026 | DA 4a, 1.c) | paràgraf |
| `IMAQ0110` | Instalación y mantenimiento de ascensores y otros equipos fijos de elevación y transporte | `IMA_C_010_4B` | RD 85/2026 (BOE-A-2026-3209) | DA 4a, 1 | paràgraf |
| `SSCE0110` | Docencia de la formación profesional para el empleo | `SSC_C_017_5B` | RD 86/2026 (BOE-A-2026-3210) | DA 4a, 1 | paràgraf |
| `FMEC0110` | Soldadura con electrodo revestido y TIG | `FMEC0219_2` | RD 143/2024 (BOE-A-2024-3537), que afegeix la DA única al RD 569/2023 | DA única (taula) | taula |
| `FMEC0210` | Soldadura oxigás y soldadura MIG/MAG | `FMEC0119_2` | RD 143/2024 | DA única (taula) | taula |

Les cites literals s'extreuen del paràgraf (o de la fila de la taula més el títol de la disposició) en
executar el pas 1; aquí només n'hi ha l'inici per identificar-les.

Redaccions:

- **Paràgraf**, sempre amb «se considera equivalente a todos los efectos, profesionales y de acceso a
  empleos públicos y privados, al certificado profesional <ref>». El codi antic hi surt com «con código X»,
  «certificado profesional X, Nom,» o «certificado profesional X Nom,». L'apartat (a/b/c) és al començament
  del paràgraf; la disposició, al paràgraf de títol anterior («Disposición adicional cuarta. Equivalencia…»).
- **Taula** (RD 143/2024): capçalera «Certificados de profesionalidad que se derogan | Certificados de
  profesionalidad equivalentes»; cada fila, «Nom (CODI).» | «Nom (CODI).». L'equivalent és un certificat
  del pla antic encara vigent.

## 3. Comprovació amb el pla 108

Hi surten les **10** equivalències de l'informe del pla 108 (§2), amb la mateixa norma i el mateix
equivalent. N'apareix una **11a** que aquell informe no tenia: «Auxiliar de ayuda a domicilio» (certificat
de 1997, sense codi). No queda cap paràgraf ni taula «no resolt».

## 4. Estat al catàleg (producció)

- Cap dels 10 codis antics no és al catàleg. Avui, cercar-los no troba res.
- Els 9 graus equivalents (`SEA_C_001_4B`, `SEA_C_002_4B`, `SSC_C_001_4B`, `SSC_C_002_4B`, `SSC_C_004_4B`,
  `IMA_C_010_4B`, `SSC_C_017_5B`, `FMEC0219_2`, `FMEC0119_2`) hi són tots.

## 5. Decisió pendent del propietari

L'equivalència sense codi («Auxiliar de ayuda a domicilio» → `SSC_C_004_4B`) no encaixa amb la regla del
pla («una parella només s'accepta si al paràgraf hi ha el codi antic»). Opcions:

1. Incloure-la sense codi: només es trobaria cercant la denominació antiga, i la nota diria «Abans:
   *Auxiliar de ayuda a domicilio* (Real Decreto 331/1997)».
2. Deixar-la fora i incloure només les que tenen codi.

Nota: la llista creixerà sola. El procés mensual ja descobreix els decrets nous dels C, i cada certificat
nou que en substitueixi un d'antic portarà la seva disposició d'equivalència.
