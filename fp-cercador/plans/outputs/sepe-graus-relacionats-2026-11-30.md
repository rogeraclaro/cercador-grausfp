# Pla 103, part 2: «graus relacionats» de les especialitats SEPE (2026-11-30)

Generat per `scripts/measure_sepe_graus_relacionats.py` (només lectura). Creuament pel **nom
normalitzat** de l'ocupació (minúscules, sense accents, la mateixa normalització que la cerca per
ocupació): les ocupacions que el SEPE posa al programa de cada especialitat (`sepe_programes.json`)
contra les ocupacions dels graus (`ocupaciones.json`). Cap de les dues fonts porta un codi comú: el
SEPE dona codis CNO de 8 xifres, `ocupaciones.json` només noms.

## Xifres

- Especialitats del catàleg amb programa: 7557; amb alguna ocupació informada: 4713.
- Noms d'ocupació diferents del SEPE: 3004; dels graus: 4493.

| | Nom exacte | Sense terminacions de gènere («/as», «(a)») |
|---|---|---|
| Noms del SEPE que surten també als graus | 404 | 435 |
| Especialitats amb algun grau relacionat | 2067 | 2145 |
| … amb 0 graus | 2646 | 2568 |
| … amb 1 graus | 868 | 807 |
| … amb 2–5 graus | 1029 | 1145 |
| … amb 6–20 graus | 170 | 193 |
| … amb >20 graus | 0 | 0 |

La segona columna és només per veure quant depèn el resultat de la manera d'escriure el nom; la
part 1 (cerca per ocupació) fa servir la primera regla.

## 30 exemples (SSCE22 i IFCD0025 forçats, la resta a l'atzar amb llavor 103)

Per a cada especialitat: les ocupacions que casen i els graus que se'n deduirien (fins a 8).

### SSCE22 — Tutorizacion en teleformación

- Cap grau relacionat amb nom exacte.

### IFCD0025 — Fundamentos de programación con HTML, CSS y JavaScript

- Cap grau relacionat amb nom exacte.

### SSCE0053 — Educación inclusiva centrada en el transtorno de atención (tda)

- Ocupacions que casen: MONITORES DE EDUCACIÓN Y TIEMPO LIBRE
- C SSCB0209 Dinamización de actividades de tiempo libre educativo infantil y juvenil (Servicios Socioculturales y a la Comunidad)

### EOCQ0015 — PRL para trabajos de mantenimiento de maquinaria y vehículos. Parte específica

- Ocupacions que casen: MECÁNICOS-AJUSTADORES DE MOTORES DIESEL (VEHÍCULOS)
- C TMVU0112 Mantenimiento de la planta propulsora, máquinas y equipos auxiliares de embarcaciones deportivas y de recreo (Transporte y Mantenimiento de Vehículos)

### COML0049 — Mejora de gestión de stocks y beneficios en el comercio

- Ocupacions que casen: AGENTES DE COMPRAS; TÉCNICOS EN GESTIÓN DE STOCKS Y/O ALMACÉN
- C TCPF0412 Asistencia técnica en la logística de los procesos de externalización de la producción textil, piel y confección (Textil, Confección y Piel)
- C COML0210 Gestión y control del aprovisionamiento (Comercio y Marketing)

### COMT0081 — Gestión del comercio y de la venta de materiales de construcción

- Ocupacions que casen: CANTEROS DE CONSTRUCCIÓN; COLOCADORES DE PREFABRICADOS LIGEROS (CONSTRUCCIÓN); PEONES DE LA CONSTRUCCIÓN DE EDIFICIOS
- C IEXD0409 Colocación de piedra natural (Industrias Extractivas)
- C EOCJ0211 Instalación de sistemas técnicos de pavimentos, empanelados y mamparas (Edificación y Obra Civil)
- C IEXD0209 Obras de artesanía y restauración en piedra natural (Industrias Extractivas)
- C EOCB0209 Operaciones auxiliares de acabados rígidos y urbanización (Edificación y Obra Civil)
- C EOCB0208 Operaciones auxiliares de albañilería de fábricas y cubiertas (Edificación y Obra Civil)
- C EOCB0109 Operaciones auxiliares de revestimientos continuos en construcción (Edificación y Obra Civil)
- C EOCJ0311 Operaciones básicas de revestimientos ligeros y técnicos en construcción (Edificación y Obra Civil)
- C EOCH0108 Operaciones de hormigón (Edificación y Obra Civil)

### IMSV0094 — Introducción a herramientas de inteligencia artificial en el audiovisual

- Ocupacions que casen: EDITORES-MONTADORES DE IMAGEN; MONTADORES DE VÍDEO
- C IMSV0109 Montaje y postproducción de audiovisuales (Imagen y Espectáculos)

### SSCG0129 — Prevención del suicidio en adolescentes

- Ocupacions que casen: MONITORES DE EDUCACIÓN Y TIEMPO LIBRE
- C SSCB0209 Dinamización de actividades de tiempo libre educativo infantil y juvenil (Servicios Socioculturales y a la Comunidad)

### IMAI0014 — Operador/a en aislamiento y calorifugado

- Ocupacions que casen: INSTALADORES DE AISLAMIENTOS
- C EOCJ0111 Impermeabilización mediante membranas formadas con láminas (Edificación y Obra Civil)

### COMT0063 — Negociación comercial básica

- Ocupacions que casen: AGENTES COMERCIALES; AGENTES DE COMPRAS; COMERCIANTES PROPIETARIOS DE TIENDAS; REPRESENTANTES DE COMERCIO, EN GENERAL
- C COMT0112 Actividades de gestión del pequeño comercio (Comercio y Marketing)
- C TCPF0412 Asistencia técnica en la logística de los procesos de externalización de la producción textil, piel y confección (Textil, Confección y Piel)
- C COMT0411 Gestión comercial de ventas (Comercio y Marketing)
- C COML0210 Gestión y control del aprovisionamiento (Comercio y Marketing)

### TMVI0018 — Efectos y consecuencias del consumo de drogas y alcohol en la conducción

- Ocupacions que casen: CONDUCTORES PROPIETARIOS DE AUTOMÓVILES, TAXIS Y FURGONETAS; TAXISTAS
- C TMVI0112 Conducción profesional de vehículos turismos y furgonetas (Transporte y Mantenimiento de Vehículos)

### COML18 — Comercio exterior. Normativa internacional y aduanas

- Ocupacions que casen: AGENTES COMERCIALES; AGENTES DE COMPRAS; AGENTES DE SEGUROS; REPRESENTANTES DE COMERCIO, EN GENERAL
- C TCPF0412 Asistencia técnica en la logística de los procesos de externalización de la producción textil, piel y confección (Textil, Confección y Piel)
- C COMT0411 Gestión comercial de ventas (Comercio y Marketing)
- C COML0210 Gestión y control del aprovisionamiento (Comercio y Marketing)
- C ADGN0210 Mediación de seguros y reaseguros privados y actividades auxiliares (Administración y Gestión)

### ELEM0015 — Procesos de fabricación de vehículo eléctricos y híbridos

- Ocupacions que casen: DELINEANTES, EN GENERAL
- C FMEC0208 Diseño de calderería y estructuras metálicas (Fabricación Mecánica)
- C FMEM0409 Diseño de moldes y modelos para fundición o forja (Fabricación Mecánica)
- C FMEC0209 Diseño de tubería industrial (Fabricación Mecánica)
- C FMEM0309 Diseño de útiles de procesado de chapa (Fabricación Mecánica)
- C EOCO0108 Representación de proyectos de edificación (Edificación y Obra Civil)
- C EOCO0208 Representación de proyectos de obra civil (Edificación y Obra Civil)

### FMEC0020 — Operaciones básicas de fabricación de grúas hidráulicas (forestales y marítimas)

- Ocupacions que casen: SOLDADORES Y OXICORTADORES
- C FMEC0110 FMEC0110 ()
- C FMEC0210 FMEC0210 ()

### ADGG12 — Guión, contenido y publicidad en redes sociales

- Ocupacions que casen: AGENTES DE COMPRAS; AGENTES Y REPRESENTANTES COMERCIALES; TÉCNICOS DE LA WEB
- C TCPF0412 Asistencia técnica en la logística de los procesos de externalización de la producción textil, piel y confección (Textil, Confección y Piel)
- C IFCD0210 Desarrollo de aplicaciones con tecnologías web (Informática y Comunicaciones)
- C COML0210 Gestión y control del aprovisionamiento (Comercio y Marketing)
- E Comercio electrónico (Acceso GS) (Comercio y Marketing)

### AGAU0057 — Trazabilidad digital y etiquetado logístico en centrales hortofrutícolas de exportación (GS1/SSCC)

- Ocupacions que casen: ALMACENEROS DE INDUSTRIAS ALIMENTARIAS; EMPLEADOS ADMINISTRATIVOS DE LOS SERVICIOS DE ALMACENAMIENTO Y RECEPCIÓN; EMPLEADOS ADMINISTRATIVOS DE LOS SERVICIOS DE TRANSPORTE, EN GENERAL; OPERADORES-GRABADORES DE DATOS EN ORDENADOR; TÉCNICOS EN CONTROL DE CALIDAD EN INDUSTRIAS ALIMENTARIAS
- C ADGG0208 Actividades administrativas en la relación con el cliente (Administración y Gestión)
- C TMVO0212 Asistencia a pasajeros, tripulaciones, aeronaves y mercancías en aeropuertos (Transporte y Mantenimiento de Vehículos)
- C INAD0210 Elaboración de productos para la alimentación animal (Industrias Alimentarias)
- C INAI0109 Industrias cárnicas (Industrias Alimentarias)
- C INAV0110 Industrias de conservas y jugos vegetales (Industrias Alimentarias)
- C INAF0110 Industrias de derivados de cereales y de dulces (Industrias Alimentarias)
- C INAJ0110 Industrias de productos de la pesca y de la acuicultura (Industrias Alimentarias)
- C INAH0110 Industrias derivadas de la uva y del vino (Industrias Alimentarias)
- … i 2 més

### FMEC01 — Carpintería de cerramientos de aluminio y PVC

- Ocupacions que casen: INSTALADORES DE AISLAMIENTOS
- C EOCJ0111 Impermeabilización mediante membranas formadas con láminas (Edificación y Obra Civil)

### COMM0132 — Publicidad eficaz en comercio

- Ocupacions que casen: TÉCNICOS EN PUBLICIDAD Y/O RELACIONES PÚBLICAS
- C COMM0112 Gestión de marketing y comunicación (Comercio y Marketing)

### COMT0108 — Negocios online y comercio electrónico

- Ocupacions que casen: TÉCNICOS EN PUBLICIDAD Y/O RELACIONES PÚBLICAS
- C COMM0112 Gestión de marketing y comunicación (Comercio y Marketing)

### IFCD0232 — Analysis & design DB2: Diseño de base de datos relacionales

- Ocupacions que casen: PROGRAMADORES DE APLICACIONES INFORMÁTICAS
- C IFCD0210 Desarrollo de aplicaciones con tecnologías web (Informática y Comunicaciones)
- C IFCD0111 Programación en lenguajes estructurados de aplicaciones de gestión (Informática y Comunicaciones)

### EOCJ0042 — Montaje y mantenimiento de muros cortina para eficiencia energética

- Ocupacions que casen: ALBAÑILES; PEONES DE LA CONSTRUCCIÓN DE EDIFICIOS
- C EOCB0108 Fábricas de albañilería (Edificación y Obra Civil)
- C EOCB0209 Operaciones auxiliares de acabados rígidos y urbanización (Edificación y Obra Civil)
- C EOCB0208 Operaciones auxiliares de albañilería de fábricas y cubiertas (Edificación y Obra Civil)
- C EOCB0109 Operaciones auxiliares de revestimientos continuos en construcción (Edificación y Obra Civil)
- C EOCJ0311 Operaciones básicas de revestimientos ligeros y técnicos en construcción (Edificación y Obra Civil)
- C EOCH0108 Operaciones de hormigón (Edificación y Obra Civil)

### QUIA0014 — Análisis instrumental ultravioleta visible (uv-vis) e infrarrojo (ir)

- Ocupacions que casen: TÉCNICOS DE LABORATORIO DE QUÍMICA INDUSTRIAL
- C TCPF0312 Control de calidad de productos en textil y piel (Textil, Confección y Piel)

### SANT0084 — Comunicación y atención a pacientes y familiares en situaciones conflictivas

- Ocupacions que casen: EMPLEADOS ADMINISTRATIVOS CON TAREAS DE ATENCIÓN AL PÚBLICO NO CLASIFICADOS BAJO OTROS EPÍGRAFES
- C ADGG0208 Actividades administrativas en la relación con el cliente (Administración y Gestión)

### FMEH0008 — CNC máquinas

- Ocupacions que casen: OPERADORES DE MÁQUINA TALADRADORA (METALES); OPERADORES-GRABADORES DE DATOS EN ORDENADOR
- C ADGG0208 Actividades administrativas en la relación con el cliente (Administración y Gestión)
- C FMEH0109 Mecanizado por arranque de viruta (Fabricación Mecánica)

### HOTT0034 — Conocimiento y presentación de vinos de galicia y el bierzo

- Ocupacions que casen: BODEGUEROS VINÍCOLA; TÉCNICOS EN VITICULTURA Y ENOTECNIA
- C INAH0109 Elaboración de vinos y licores (Industrias Alimentarias)
- C INAH0209 Enotecnia (Industrias Alimentarias)
- C INAH0110 Industrias derivadas de la uva y del vino (Industrias Alimentarias)

### COMM0014 — Neuromarketing

- Ocupacions que casen: AGENTES COMERCIALES; REPRESENTANTES DE COMERCIO, EN GENERAL; TÉCNICOS EN PUBLICIDAD Y/O RELACIONES PÚBLICAS
- C COMT0411 Gestión comercial de ventas (Comercio y Marketing)
- C COMM0112 Gestión de marketing y comunicación (Comercio y Marketing)

### IMSV0015 — Ecualización

- Ocupacions que casen: ELECTRÓNICOS-AJUSTADORES DE EQUIPOS DE SONIDO
- C ELEQ0211 Reparación de equipos electrónicos de audio y video (Electricidad y Electrónica)

### EOCO0107 — Interpretación de planos de construcción

- Ocupacions que casen: ALBAÑILES; ALBAÑILES CARAVISTEROS; CANTEROS DE CONSTRUCCIÓN; COLOCADORES DE PREFABRICADOS LIGEROS (CONSTRUCCIÓN); ENCOFRADORES; FERRALLISTAS; FONTANEROS; INSTALADORES DE AISLAMIENTOS; INSTALADORES DE CONDUCCIONES DE AIRE ACONDICIONADO Y VENTILACIÓN; INSTALADORES DE CONDUCCIONES DE CALEFACCIÓN Y AGUA CALIENTE SANITARIA; INSTALADORES DE GAS; MONTADORES DE ANDAMIOS; TECHADORES EN CHAPAS Y PLACAS; TEJADORES
- C EOCE0111 Armaduras pasivas para hormigón (Edificación y Obra Civil)
- C IEXD0409 Colocación de piedra natural (Industrias Extractivas)
- C EOCB0111 Cubiertas inclinadas (Edificación y Obra Civil)
- C EOCE0211 Encofrados (Edificación y Obra Civil)
- C EOCB0108 Fábricas de albañilería (Edificación y Obra Civil)
- C EOCJ0111 Impermeabilización mediante membranas formadas con láminas (Edificación y Obra Civil)
- C EOCJ0211 Instalación de sistemas técnicos de pavimentos, empanelados y mamparas (Edificación y Obra Civil)
- C EOCJ0109 Montaje de andamios tubulares (Edificación y Obra Civil)
- … i 6 més

### FMEA0009 — Ensayos destructivos en piezas mecánicas

- Ocupacions que casen: TÉCNICOS EN CONTROL DE CALIDAD, EN GENERAL
- C TCPF0312 Control de calidad de productos en textil y piel (Textil, Confección y Piel)

### TCPP01 — Diseño e impresión de prototipos en 3D

- Ocupacions que casen: COMERCIANTES PROPIETARIOS DE TIENDAS
- C COMT0112 Actividades de gestión del pequeño comercio (Comercio y Marketing)

## Lectura (Claude, 2026-11-30; per decidir amb el propietari)

Valoració a ull dels 28 exemples amb relació (SSCE22 i IFCD0025 no en tenen cap):

- **Bones** (el grau és el que hi esperaries), unes 8: IMSV0094, FMEC0020, COMM0132, COMT0108,
  IFCD0232, HOTT0034, COMM0014, IMSV0015.
- **Barrejades** (algun grau encertat i d'altres que no), unes 10: COML0049, COMT0063, COML18,
  TMVI0018, IMAI0014, EOCJ0042, EOCO0107, FMEH0008, COMT0081, AGAU0057.
- **Dolentes** (cap relació real), unes 10: ELEM0015 (vehicles elèctrics → disseny de calderería),
  QUIA0014 i FMEA0009 (laboratori → control de qualitat **tèxtil**), TCPP01 (impressió 3D → petit
  comerç), FMEC01 (tancaments d'alumini → impermeabilització), SANT0084 (atenció a pacients →
  administratiu), ADGG12, SSCE0053, SSCG0129, EOCQ0015.

El motiu és estructural: el SEPE posa ocupacions molt genèriques («Técnicos en control de calidad, en
general», «Agentes comerciales», «Monitores de educación y tiempo libre») i aquestes ocupacions surten
a graus de famílies molt diferents. Afinar la normalització del nom gairebé no hi canvia res (2.067 →
2.145 especialitats amb relació). **Recomanació: no fer el bloc «Graus relacionats»** i anotar-ho a
`plans/README.md`. La cerca per ocupació (part 1) no es veu afectada: allà l'usuari tria l'ofici i veu
les ocupacions que casen.

**Troballa de passada (fora d'abast):** `ocupaciones.json` porta 8 certificats que ja no són al catàleg
(FMEC0110, FMEC0210, IMAQ0110, SEAG0110, SEAG0212, SSCE0110, SSCI0312, SSCI0412) amb el codi com a nom i
sense família. A la cerca per ocupació surten com una targeta «FMEC0110 · C». Es resol regenerant
l'índex des del panell (`/api/admin/refresh-ocupaciones`) o filtrant-los al generador; cal mirar-ho.
