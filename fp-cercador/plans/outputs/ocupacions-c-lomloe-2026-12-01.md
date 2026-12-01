# Pla 109, pas 0 — Ocupacions dels C LOMLOE als reials decrets

Data: 2026-12-01. Dades: `ofertes.json` de producció (401 C del pla nou; el local en té 400, li falta
`SSC_C_004_4B`). Textos: XML del BOE (`/diario_boe/xml.php?id=…`), 32 decrets, a la memòria cau de la
sessió. El text consolidat del BOE no existeix per a aquests decrets (l'API de legislació consolidada
torna 404), així que la font és el text original publicat.

## 1. On són les ocupacions

**Els 401 C tenen ocupacions al seu decret, i sempre lligades al certificat concret.** Cap cas «enlloc».

| Tipus de decret | Decrets | C | Ocupacions | On |
|---|---|---|---|---|
| Decret de família (RD 207–213/2025, RD 86/2026) | 8 | 369 | 2.091 | Annex I, bloc de cada C, apartat «5. Entorno profesional» |
| Decret individual d'un certificat (pla 080 + RD 1012/2026) | 21 | 21 | 107 | Article «Entorno profesional», punt 2 |
| Decret de títol de grau D que ofereix C (RD 1157/2024, 533/2025, 300/2026) | 3 | 11 | 51 | Annex «Oferta de grado C», bloc de cada C, apartat «5. Entorno profesional» |
| **Total** | **32** | **401** | **2.259** (1.735 textos diferents) | |

- **Decrets de títol D**: porten dues llistes diferents, la del títol (article 7.2, per al grau D) i una
  per a cada C dins l'annex del C. Es fa servir **només la del C**; la del títol no s'hi assigna mai.
- RD 1012/2026 (`SSC_C_004_4B`, BOE-A-2026-24616) és l'únic decret de certificat nou des del pla 080:
  he repassat els sumaris del BOE del 15-6-2026 al 1-12-2026.
- Correccions d'errors: només n'hi ha una (BOE-A-2025-10206, RD 1157/2024) i no toca les ocupacions.
  RD 488/2026 modifica el RD 300/2026, però no en canvia les ocupacions.
- Per localitzar el decret de cada C es pot fer el mateix que fa `audit_c_modulos_boe.py`: busca
  «Código: X» als decrets de família i, per als altres 32, fa servir
  `plans/outputs/boe_certificados_individuales.json` (amb `SSC_C_004_4B` afegit).

## 2. Format real del text

- Capçalera: «Las ocupaciones y puestos de trabajo más relevantes son los siguientes:» (i «2. Las…» als
  decrets individuals i de títol). **7 C** fan servir el singular «La ocupación y puesto de trabajo más
  relevante es el siguiente:» (AGA_C_008_4B, ENA_C_007_5B, IFC_C_001_5B, IFC_C_004_5B, TMV_C_001_4B,
  TMV_C_002_4B, TMV_C_005_3B). El lector ha d'acceptar totes dues formes.
- **Cada ocupació és un paràgraf `<p>` propi**. No hi ha línies partides ni ocupacions separades per punt i
  coma dins d'un mateix paràgraf.
- Marcador inicial: «– » (guió llarg, 1.943), «− » (signe menys U+2212, 148) o «a) », «b) »… (168, als
  decrets individuals i de títol). La llista s'acaba al primer paràgraf que no comença amb un marcador
  («6. Espacios y equipamientos mínimos» o «CAPÍTULO III»).
- Final: 2.256 acaben en «.»; 3 no porten punt (errata del BOE: EOC_C_008_4B, IMA_C_001_3B i el cas de sota).
- Gènere: 1.768 amb barra («Técnicos/as», «Alicatadores/as-soladores/as») i 189 amb doble forma
  («Gerocultores y gerocultoras», «Educador o educadora»). Gairebé totes en **plural**.
- Etiquetes en línia: «<em>Luthieres</em>», «<strong>…</strong>». Es treuen les etiquetes i es queda el text.
- Casos especials:
  - **MAP_C_008_4B**: «– Buceadores/as profesionales de apoyo en inmersiones a intervención hasta la
    presión y profundidad máxima que permitan las normas de seguridad vigente, utilizando aire y nitrox:»
    seguida de 9 subvinyetes «● En trabajos de acuicultura.», «● En trabajos de voladura subacuática.», …
    Les subvinyetes no són ocupacions, sinó àmbits d'aquesta ocupació.
  - Dos punts dins de l'ocupació (VIC_C_001_3B «Moldeadores/as de cerámica: coladores/as, montadores/as,
    pegadores/as.», TMV_C_002_5B, SSC_C_002_5B): és una sola ocupació i es queda sencera.
  - MAM_C_001_3B repeteix al BOE «Montadores/as de envases/embalajes de madera y similares.»: es desa
    una sola vegada (el generador ja treu duplicats).
  - 44 ocupacions tenen més de 140 caràcters (la més llarga, la de MAP_C_008_4B). Es queden senceres.

### Proposta de partició (sense reescriure)

Una ocupació per paràgraf de la llista. Al text desat només es treuen:
1. el marcador inicial («– », «− », «a) »…);
2. el punt final;
3. les etiquetes HTML.

Res més: el gènere, les barres, el plural i els dos punts es queden tal com surten al BOE. Per a
MAP_C_008_4B, el text desat és la línia principal (sense els dos punts finals), i les subvinyetes «●» no es
desen com a ocupacions. **Cal que ho decideixis tu** (vegeu la decisió 2).

## 3. Com les trobarà la cerca

Les ocupacions LOE ja indexades són sobretot **singulars i en masculí** («Técnico en fundición por
gravedad», «Operario de instalaciones eléctricas…»), i les dels D/E fan servir «Coordinador /
coordinadora». Les dels C LOMLOE són en **plural** («Cocineros/as», «Gerocultores y gerocultoras»).

`/api/ocupaciones` busca cada paraula sencera (`\bpaut\b` sobre `norm`), i per això «gerocultor» **no**
troba «gerocultores y gerocultoras» ni «cocinero» troba «cocineros/as». Simulació amb la mateixa regla
(nombre de certificats trobats):

| Cerca | LOE | LOMLOE, regla actual | LOMLOE, amb plurals | LOE, amb plurals |
|---|---|---|---|---|
| gerocultor | 0 | **0** | 1 | 0 |
| cocinero | 2 | **0** | 6 | 2 |
| electricista | 3 | **0** | 5 | 6 |
| conductor | 21 | **0** | 6 | 31 |
| programador | 17 | **0** | 12 | 17 |
| técnico de laboratorio | 13 | **0** | 12 | 15 |
| instalador | 24 | **0** | 38 | 36 |
| operario | 37 | 1 | 28 | 38 |
| vendedor | 8 | **0** | 16 | 9 |

Sense cap canvi a la cerca, els C nous quedarien indexats però gairebé no sortirien mai.

**Proposta (regla de cerca, no un canvi del text desat):** a `_expand_token`, cada variant del terme
s'amplia amb el plural i el singular castellans: `t+s`, `t+es`, `z→ces`, i en sentit invers `-es`/`-s`
→ arrel (només si l'arrel té més de 3 lletres). La regla s'aplica a tot l'índex, també als LOE (llavors
«conductor» passa de 21 a 31 certificats LOE) i al bloc SEPE, perquè fa servir els mateixos patrons. El
`norm` desat no canvia. «Cuidadora» trobarà «cuidadoras» i «gerocultor» trobarà «gerocultores».

## 4. Format de les entrades a `ocupaciones.json`

El mateix format que els C LOE (`ocupacio`, `norm`, `grado: 'C'`, `codigo`, `id`, `denominacion`,
`familia`, `ficha_url: null`) més **`font: 'BOE-A-…'`** a cada entrada LOMLOE. Ho recomano per dues coses:
el test «cap entrada de C LOMLOE sense font» té un camp per comprovar, i el frontend pot enllaçar el
decret si mai cal. El frontend ja casa els resultats pel `codigo` (`ocupMatchedRecords`), així que les
entrades noves surten sense tocar `index.html`.

Lector: a `scripts/` (al costat de `generate_ocupaciones.py`, que és qui el crida), amb l'XML del BOE
desat a disc (una petició per segon). Ara són 32 peticions, ~35 s la primera vegada.
Decret de cada C: el mapa `{codigo: BOE-A-…}` es construeix com a `audit_c_modulos_boe.py` (decrets de
família + `boe_certificados_individuales.json`). Un C nou que no hi sigui es llista com a «sense decret»
i no s'indexa (cal afegir-ne el BOE al JSON quan surti).

## Decisions per al propietari

1. **Regla de plurals a la cerca** (secció 3): s'aplica a tot l'índex, també als LOE i al SEPE.
   Sense aquesta regla, els C nous gairebé no surten.
2. **MAP_C_008_4B**: desar només la línia principal (proposta) o també cada subvinyeta «●» com a
   ocupació pròpia (seria text del BOE, però sense la línia principal no s'entén).
3. **Camp `font`** a les entrades LOMLOE (proposta: sí).
