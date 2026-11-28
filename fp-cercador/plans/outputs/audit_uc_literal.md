# Auditoria: codis UC llegits contra deduïts (pla 107, pas 0)

Data: 2026-11-28. Només lectura, dades locals de `backend/data/`. Generat per `scripts/audit_uc_literal.py`.

«Llegida» = camp `uc` de `c_loe_estructura.json` (frase «Asociado a la Unidad de Competencia» de l'annex, lector actual). «Deduïda» = `bc_loe.json` (capçalera MF amb el prefix canviat) més `uc_corr_overrides.json`, que és el que fa servir avui la web (`_get_loe_ucs`).

## Resum

| Què | Quant |
|---|---|
| Certificats del pla antic al catàleg | 580 |
| — amb estructura (`c_loe_estructura.json`) / sense | 556 / 24 |
| — amb alguna UC llegida / sense cap | 503 / 77 |
| Mòduls MF amb estructura | 2248 |
| — amb UC llegida | 1822 |
| — sense: l'annex la dona en altres mòduls del certificat | 248 |
| — sense: cap UC llegida a tot el certificat | 178 |
| Parells certificat–UC de `bc_loe.json` (deduïts) | 2328 |
| — confirmats per una UC llegida al mateix certificat | 1793 |
| Mòduls amb UC llegida d'un altre número que el MF | 28 |

## Efecte sobre les convalidacions

| Què | Ara (deduïdes) | Només llegides | Llegides sense les discrepàncies |
|---|---|---|---|
| Arestes certificat→cicle amb convalidació | 1067 | 865 | 862 |
| — amb algun mòdul convalidat (la resta només té files a mitges) | 677 | 502 | 500 |
| Certificats amb alguna aresta | 457 | 388 | 387 |
| Mòduls convalidats (suma de totes les arestes) | 1341 | 911 | 909 |
| Parells (cicle, UC de la taula, certificat) de «certificats que les inclouen» | 2168 | 1644 | — |

- Arestes que canvien (llegides contra ara): **319** — desapareixen 204, apareixen 2, canvien de mòduls 113.
- «Certificats que les inclouen»: es perden 527 parells i n'apareixen 3.
- Arestes que depenen d'una discrepància (hi són amb «només llegides» i no sense les discrepàncies, o hi canvien): 3.

### Mòduls B del pla antic a «Què em falta?» (`held_ucs`)

Avui cada mòdul `MF####_N` aporta `UC####_N`. Dels 1921 mòduls B del pla antic del catàleg:

- 1491: els annexos hi llegeixen una sola UC i és la del mateix número (el resultat no canvia);
- 22: hi llegeixen una sola UC, d'un altre número: MF0206_3 → UC0205_3, MF0302_2 → UC0027_2, MF0643_1 → UC0648_1, MF0644_1 → UC0647_1, MF0705_3 → UC0703_3, MF0763_2 → UC0763_3, MF0792_3 → UC0790_3, MF0857_1 → UC0857_0, MF1042_2 → UC0142_2, MF1117_2 → UC1116_2, MF1182_3 → UC1180_3, MF1208_1 → UC1209_1, MF1274_3 → UC1274_2, MF1283_3 → UC1287_3, MF1333_1 → UC7033_1, MF1334_1 → UC7034_1, MF1466_2 → UC1462_2, MF1580_3 → UC1564_2, MF1881_2 → UC1882_2, MF1887_3 → UC1888_3, MF2127_3 → UC0217_3, MF2234_3 → UC2234_2;
- 1: diferents annexos hi llegeixen UC diferents: MF1360_2 → UC1360_2/UC1360_3;
- 407: cap annex hi llegeix cap UC (deixarien d'aportar-ne).

## Arestes que canvien (només UC llegides contra ara)

| Certificat | Cicle | Ara | Només llegides |
|---|---|---|---|
| ADGG0108 | Técnico Superior en Asistencia a la Dirección (`administracion-gestion~asistencia-direccion`) | 4/17 (0651, 0662, 0179, 0180) derogada | 2/17 (0651, 0179) derogada |
| ADGG0108 | Técnico Superior en Documentación y Administración Sanitarias (`sanidad~documentacion-administracion-sanitarias`) | 0/17 (—) | — |
| ADGG0208 | Técnico en Gestión Administrativa (`administracion-gestion~gestion-administrativa`) | 4/16 (0437, 0438, 0440, 0444) derogada | 3/16 (0437, 0438, 0440) |
| ADGG0308 | Técnico Superior en Administración y Finanzas (`administracion-gestion~administracion-finanzas`) | 2/17 (0647, 0651) | 1/17 (0651) |
| ADGG0308 | Técnico Superior en Asistencia a la Dirección (`administracion-gestion~asistencia-direccion`) | 2/17 (0647, 0651) | 1/17 (0651) |
| ADGG0308 | Técnico Superior en Documentación y Administración Sanitarias (`sanidad~documentacion-administracion-sanitarias`) | 1/17 (0649) | 0/17 (—) |
| AFDA0111 | Técnico Superior en Acondicionamiento Físico (`actividades-fisicas-deportivas~acondicionamiento-fisico`) | 3/15 (1136, 1151, 1152) | — |
| AFDA0111 | Técnico Superior en Enseñanza y Animación Sociodeportiva (`actividades-fisicas-deportivas~ensenanza-animacion-sociodeportiva`) | 1/17 (1136) | — |
| AFDA0111 | Técnico en Guía en el Medio Natural y de Tiempo Libre (`actividades-fisicas-deportivas~guia-medio-natural-tiempo-libre`) | 0/18 (—) | — |
| AFDA0111 | Técnico Superior en Termalismo y Bienestar (`imagen-personal~termalismo-bienestar`) | 3/15 (1136, 1151, 1152) | — |
| AFDA0111 | Técnico en Operaciones Subacuáticas e Hiperbáricas (`maritimo-pesquera~oper-subacuaticas-hiperbaricas`) | 0/16 (—) | — |
| AFDA0111 | Técnico Superior en Coordinación de Emergencias y Protección Civil (`seguridad-medio-ambiente~coord-emergencias-proteccion-civil`) | 0/17 (—) | — |
| AFDA0111 | Técnico en Emergencias y Protección Civil (`seguridad-medio-ambiente~emergencias-proteccion-civil`) | 0/16 (—) | — |
| AFDA0111 | Técnico en Seguridad (`seguridad-medio-ambiente~tecnico-seguridad-gm`) | 0/15 (—) | — |
| AFDA0611 | Técnico en Guía en el Medio Natural y de Tiempo Libre (`actividades-fisicas-deportivas~guia-medio-natural-tiempo-libre`) | 3/18 (1329, 1328, 1333) | 1/18 (1329) |
| AGAC0108 | Técnico en Aprovechamiento y Conservación del Medio Natural (`agraria~aprovechamiento-conservacion-medio-natural`) | 2/17 (0409, 0479) | — |
| AGAC0108 | Técnico en Jardinería y Floristería (`agraria~jardineria-floristeria`) | 4/18 (0479, 0409, 0407, 0408) | — |
| AGAC0108 | Técnico en Producción Agroecológica (`agraria~produccion-agroecologica`) | 2/17 (0408, 0407) | — |
| AGAC0108 | Técnico en Producción Agropecuaria (`agraria~produccion-agropecuaria`) | 6/17 (0475, 0476, 0479, 0409, 0408, 0407) | — |
| AGAF0108 | Técnico en Aprovechamiento y Conservación del Medio Natural (`agraria~aprovechamiento-conservacion-medio-natural`) | 2/17 (0409, 0479) | — |
| AGAF0108 | Técnico en Jardinería y Floristería (`agraria~jardineria-floristeria`) | 4/18 (0479, 0409, 0407, 0408) | — |
| AGAF0108 | Técnico en Producción Agroecológica (`agraria~produccion-agroecologica`) | 2/17 (0408, 0407) | — |
| AGAF0108 | Técnico en Producción Agropecuaria (`agraria~produccion-agropecuaria`) | 6/17 (0475, 0476, 0479, 0409, 0408, 0407) | — |
| AGAG0108 | Técnico en Producción Agroecológica (`agraria~produccion-agroecologica`) | 1/17 (0407) | — |
| AGAG0108 | Técnico en Producción Agropecuaria (`agraria~produccion-agropecuaria`) | 1/17 (0407) | — |
| AGAG0208 | Técnico en Producción Agroecológica (`agraria~produccion-agroecologica`) | 1/17 (0407) | — |
| AGAG0208 | Técnico en Producción Agropecuaria (`agraria~produccion-agropecuaria`) | 1/17 (0407) | — |
| AGAH0108 | Técnico en Aprovechamiento y Conservación del Medio Natural (`agraria~aprovechamiento-conservacion-medio-natural`) | 2/17 (0409, 0479) | — |
| AGAH0108 | Técnico en Jardinería y Floristería (`agraria~jardineria-floristeria`) | 4/18 (0479, 0409, 0407, 0408) | — |
| AGAH0108 | Técnico en Producción Agroecológica (`agraria~produccion-agroecologica`) | 2/17 (0408, 0407) | — |
| AGAH0108 | Técnico en Producción Agropecuaria (`agraria~produccion-agropecuaria`) | 6/17 (0475, 0476, 0479, 0409, 0408, 0407) | — |
| AGAJ0108 | Título Profesional Básico en Agro-jardinería y Composiciones Florales (`agraria~agrojardineria-composiciones-florales`) | 2/14 (3054, 3057) | 1/14 (3054) |
| AGAN0108 | Técnico en Producción Agroecológica (`agraria~produccion-agroecologica`) | 3/17 (0407, 0411, 0405) | — |
| AGAN0108 | Técnico en Producción Agropecuaria (`agraria~produccion-agropecuaria`) | 1/17 (0407) | — |
| AGAO0108 | Título Profesional Básico en Agro-jardinería y Composiciones Florales (`agraria~agrojardineria-composiciones-florales`) | 3/14 (3053, 3055, 3056) | — |
| AGAO0108 | Título Profesional Básico en Aprovechamientos Forestales (`agraria~aprovechamientos-forestales`) | 2/13 (3053, 3056) | — |
| AGAO0208 | Técnico en Aprovechamiento y Conservación del Medio Natural (`agraria~aprovechamiento-conservacion-medio-natural`) | 2/17 (0409, 0479) | — |
| AGAO0208 | Técnico en Jardinería y Floristería (`agraria~jardineria-floristeria`) | 3/18 (0576, 0479, 0409) | — |
| AGAO0208 | Técnico en Producción Agropecuaria (`agraria~produccion-agropecuaria`) | 2/17 (0479, 0409) | — |
| AGAO0308 | Técnico Superior en Gestión Forestal y del Medio Natural (`agraria~gestion-forestal-medio-natural`) | 0/19 (—) | — |
| AGAO0308 | Técnico Superior en Paisajismo y Medio Rural (`agraria~paisajismo-medio-rural`) | 1/15 (0697) | — |
| AGAP0108 | Técnico en Producción Agroecológica (`agraria~produccion-agroecologica`) | 1/17 (0407) | — |
| AGAP0108 | Técnico en Producción Agropecuaria (`agraria~produccion-agropecuaria`) | 1/17 (0407) | — |
| AGAP0208 | Técnico en Producción Agroecológica (`agraria~produccion-agroecologica`) | 1/17 (0407) | — |
| AGAP0208 | Técnico en Producción Agropecuaria (`agraria~produccion-agropecuaria`) | 1/17 (0407) | — |
| AGAR0108 | Técnico en Aprovechamiento y Conservación del Medio Natural (`agraria~aprovechamiento-conservacion-medio-natural`) | 2/17 (0833, 0837) | 1/17 (0837) |
| AGAR0109 | Técnico Superior en Gestión Forestal y del Medio Natural (`agraria~gestion-forestal-medio-natural`) | 2/19 (0693, 0814) | 1/19 (0693) |
| AGAR0110 | Técnico Superior en Gestión Forestal y del Medio Natural (`agraria~gestion-forestal-medio-natural`) | 1/19 (0810) | 0/19 (—) |
| AGAU0108 | Técnico en Jardinería y Floristería (`agraria~jardineria-floristeria`) | 2/18 (0407, 0408) | — |
| AGAU0108 | Técnico en Producción Agroecológica (`agraria~produccion-agroecologica`) | 5/17 (0410, 0412, 0409, 0408, 0407) | — |
| AGAU0108 | Técnico en Producción Agropecuaria (`agraria~produccion-agropecuaria`) | 2/17 (0408, 0407) | — |
| AGAX0108 | Título Profesional Básico en Actividades Agropecuarias (`agraria~actividades-agropecuarias`) | 3/13 (3113, 3114, 3115) | — |
| AGAX0208 | Título Profesional Básico en Actividades Agropecuarias (`agraria~actividades-agropecuarias`) | 2/13 (3051, 3052) | — |
| AGAX0208 | Título Profesional Básico en Agro-jardinería y Composiciones Florales (`agraria~agrojardineria-composiciones-florales`) | 2/14 (3050, 3051) | — |
| ARGC0112 | Técnico Superior en Diseño y Edición de Publicaciones Impresas y Multimedia (`artes-graficas~diseno-edicion-public-impresas-multimedia`) | 1/16 (1417) | — |
| ARGC0112 | Técnico Superior en Diseño y Gestión de la Producción Gráfica (`artes-graficas~diseno-gestion-produccion-grafica`) | 1/15 (1417) | — |
| ARGI0112 | Técnico Superior en Diseño y Gestión de la Producción Gráfica (`artes-graficas~diseno-gestion-produccion-grafica`) | 3/15 (1417, 1539, 1540) | 1/15 (1417) |
| ARGI0309 | Título Profesional Básico en Artes Gráficas (`artes-graficas~artes-graficas`) | 1/14 (3124) | 0/14 (—) |
| ARGI0310 | Técnico en Impresión Gráfica (`artes-graficas~impresion-grafica`) | 1/14 (0882) | — |
| ARGI0310 | Técnico en Preimpresión Digital (`artes-graficas~preimpresion-digital`) | 0/15 (—) | — |
| ARGN0109 | Técnico Superior en Diseño y Edición de Publicaciones Impresas y Multimedia (`artes-graficas~diseno-edicion-public-impresas-multimedia`) | 1/16 (1481) | 0/16 (—) |
| ARGP0112 | Técnico Superior en Diseño y Edición de Publicaciones Impresas y Multimedia (`artes-graficas~diseno-edicion-public-impresas-multimedia`) | 2/16 (1417, 1478) | 0/16 (—) |
| ARGP0112 | Técnico Superior en Diseño y Gestión de la Producción Gráfica (`artes-graficas~diseno-gestion-produccion-grafica`) | 3/15 (1417, 1478, 1539) | 0/15 (—) |
| ARGT0109 | Técnico en Impresión Gráfica (`artes-graficas~impresion-grafica`) | 0/14 (—) | — |
| ARGT0109 | Técnico en Preimpresión Digital (`artes-graficas~preimpresion-digital`) | 0/15 (—) | — |
| ARGT0111 | Título Profesional Básico en Artes Gráficas (`artes-graficas~artes-graficas`) | 2/14 (3126, 3128) | — |
| ARGT0112 | Técnico Superior en Diseño y Edición de Publicaciones Impresas y Multimedia (`artes-graficas~diseno-edicion-public-impresas-multimedia`) | 1/16 (1417) | — |
| ARGT0112 | Técnico Superior en Diseño y Gestión de la Producción Gráfica (`artes-graficas~diseno-gestion-produccion-grafica`) | 1/15 (1417) | — |
| ARGT0211 | Título Profesional Básico en Artes Gráficas (`artes-graficas~artes-graficas`) | 3/14 (3123, 3126, 3127) | 2/14 (3123, 3127) |
| ARTG0512 | Técnico Superior en Realización de Proyectos Audiovisuales y Espectáculos (`imagen-sonido~realizacion-proy-audiovisuales-espectaculos`) | — | 0/16 (—) |
| COML0111 | Técnico Superior en Transporte y Logística (`comercio-marketing~transporte-logistica`) | 2/16 (0628, 0621) | 1/16 (0621) |
| COML0211 | Técnico Superior en Comercio Internacional (`comercio-marketing~comercio-internacional`) | 1/17 (0623) | — |
| COML0211 | Técnico Superior en Gestión de Ventas y Espacios Comerciales (`comercio-marketing~gestion-ventas-espacios-comerciales`) | 1/17 (0623) | — |
| COML0211 | Técnico Superior en Marketing y Publicidad (`comercio-marketing~marketing-publicidad`) | 1/17 (0623) | — |
| COML0211 | Técnico Superior en Transporte y Logística (`comercio-marketing~transporte-logistica`) | 3/16 (0624, 0621, 0623) | 1/16 (0621) |
| COMM0110 | Técnico Superior en Comercio Internacional (`comercio-marketing~comercio-internacional`) | 4/17 (0822, 0823, 0824, 0179) derogada | 3/17 (0822, 0823, 0179) derogada |
| COMM0111 | Técnico Superior en Marketing y Publicidad (`comercio-marketing~marketing-publicidad`) | 2/17 (1010, 1011) | 1/17 (1010) |
| COMM0112 | Técnico Superior en Gestión de Ventas y Espacios Comerciales (`comercio-marketing~gestion-ventas-espacios-comerciales`) | 1/17 (0930) | — |
| COMM0112 | Técnico Superior en Marketing y Publicidad (`comercio-marketing~marketing-publicidad`) | 5/17 (0930, 1007, 1008, 1009, 1109) | 4/17 (1007, 1008, 1009, 1109) |
| COMP0108 | Técnico Superior en Gestión de Ventas y Espacios Comerciales (`comercio-marketing~gestion-ventas-espacios-comerciales`) | 2/17 (0926, 0927) | — |
| COMT0210 | Técnico Superior en Comercio Internacional (`comercio-marketing~comercio-internacional`) | 4/17 (0627, 0825, 0826, 0179) derogada | 3/17 (0627, 0825, 0179) derogada |
| COMT0211 | Título Profesional Básico en Servicios Comerciales (`comercio-marketing~servicios-comerciales`) | 3/13 (3069, 3005, 3006) | 2/13 (3005, 3006) |
| COMT0411 | Técnico en Actividades Comerciales (`comercio-marketing~actividades-comerciales`) | 1/17 (1232) | — |
| COMT0411 | Técnico en Comercialización de Productos Alimentarios (`comercio-marketing~comercializacion-productos-alimentarios`) | 0/17 (—) | — |
| COMT0411 | Técnico Superior en Gestión de Ventas y Espacios Comerciales (`comercio-marketing~gestion-ventas-espacios-comerciales`) | 2/17 (0928, 0929) | — |
| COMT0411 | Técnico en Comercialización de Productos Alimentarios (`hosteleria-turismo~comercializacion-productos-alimentarios`) | 0/17 (—) | — |
| COMV0108 | Técnico en Actividades Comerciales (`comercio-marketing~actividades-comerciales`) | 2/17 (1232, 1234) | — |
| COMV0108 | Técnico en Comercialización de Productos Alimentarios (`comercio-marketing~comercializacion-productos-alimentarios`) | 1/17 (1609) | — |
| COMV0108 | Técnico Superior en Gestión de Ventas y Espacios Comerciales (`comercio-marketing~gestion-ventas-espacios-comerciales`) | 0/17 (—) | — |
| COMV0108 | Técnico Superior en Marketing y Publicidad (`comercio-marketing~marketing-publicidad`) | 0/17 (—) | — |
| COMV0108 | Técnico en Comercialización de Productos Alimentarios (`hosteleria-turismo~comercializacion-productos-alimentarios`) | 1/17 (1609) | — |
| ELEQ0111 | Título Profesional Básico en Electricidad y Electrónica (`electricidad-electronica~electricidad-electronica`) | 1/11 (3015) | 0/11 (—) |
| ELEQ0111 | Título Profesional Básico en Fabricación de Elementos Metálicos (`electricidad-electronica~fabricacion-elementos-metalicos`) | 1/12 (3015) | 0/12 (—) |
| ELEQ0111 | Título Profesional Básico en Fabricación de Elementos Metálicos (`fabricacion-mecanica~fabricacion-elementos-metalicos`) | 1/12 (3015) | 0/12 (—) |
| ELEQ0111 | Título Profesional Básico en Informática y Comunicaciones (`informatica-comunicaciones~informatica-comunicaciones`) | 1/11 (3015) | 0/11 (—) |
| ELEQ0208 | Técnico Superior en Electromedicina Clínica (`electricidad-electronica~electromedicina-clinica`) | 6/17 (1593, 1594, 1588, 1589, 1590, 1591) | 2/17 (1593, 1594) |
| ELES0311 | Técnico Superior en Sistemas de Telecomunicaciones e Informáticos (`electricidad-electronica~sistemas-telecomunicaciones-informaticos`) | 2/17 (0556, 0554) | 1/17 (0554) |
| ENAA0109 | Técnico Superior en Gestión del Agua (`energia-agua~gestion-agua`) | 5/17 (1572, 1579, 1578, 1580, 1575) | 2/17 (1572, 1579) |
| ENAA0112 | Técnico Superior en Eficiencia Energética y Energía Solar Térmica (`energia-agua~eficiencia-energetica-solar-termica`) | 1/16 (0351) | — |
| ENAC0108 | Técnico Superior en Eficiencia Energética y Energía Solar Térmica (`energia-agua~eficiencia-energetica-solar-termica`) | 4/16 (0349, 0350, 0351, 0354) | 3/16 (0350, 0351, 0354) |
| ENAE0108 | Técnico en Instalaciones Eléctricas y Automáticas (`electricidad-electronica~instalaciones-electricas-automaticas`) | 1/16 (0239) | — |
| ENAL0210 | Técnico Superior en Centrales Eléctricas (`energia-agua~centrales-electricas`) | 3/15 (0669, 0670, 0671) | 1/15 (0671) |
| ENAL0210 | Técnico Superior en Energías Renovables (`energia-agua~energias-renovables`) | 3/16 (0669, 0670, 0671) | 1/16 (0671) |
| ENAT0108 | Técnico en Redes y Estaciones de Tratamiento de Aguas (`energia-agua~redes-estaciones-trata-aguas`) | 4/18 (1562, 1563, 1567, 1568) | — |
| EOCB0109 | Título Profesional Básico en Reforma y Mantenimiento de Edificios (`edificacion-obra-civil~reforma-mantenimiento-edificios`) | 4/13 (3083, 3085, 3086, 3087) | 2/13 (3086, 3087) |
| EOCB0110 | Técnico en Obras de Interior, Decoración y Rehabilitación (`edificacion-obra-civil~obras-interior-decoracion-rehabilitacion`) | 2/17 (1198, 1199) | 1/17 (1199) |
| EOCB0111 | Técnico en Construcción (`edificacion-obra-civil~construccion`) | 1/18 (1004) | 0/18 (—) |
| EOCB0210 | Título Profesional Básico en Reforma y Mantenimiento de Edificios (`edificacion-obra-civil~reforma-mantenimiento-edificios`) | 2/13 (3083, 3086) | 1/13 (3086) |
| EOCB0310 | Técnico en Construcción (`edificacion-obra-civil~construccion`) | 2/18 (0998, 1003) | 1/18 (0998) |
| EOCB0310 | Técnico en Obras de Interior, Decoración y Rehabilitación (`edificacion-obra-civil~obras-interior-decoracion-rehabilitacion`) | 1/17 (1003) | 0/17 (—) |
| EOCB0311 | Título Profesional Básico en Reforma y Mantenimiento de Edificios (`edificacion-obra-civil~reforma-mantenimiento-edificios`) | 2/13 (3085, 3086) | 1/13 (3086) |
| EOCE0211 | Técnico en Obras de Interior, Decoración y Rehabilitación (`edificacion-obra-civil~obras-interior-decoracion-rehabilitacion`) | 0/17 (—) derogada | — |
| EOCE0211 | Técnico en Redes y Estaciones de Tratamiento de Aguas (`energia-agua~redes-estaciones-trata-aguas`) | 0/18 (—) derogada | — |
| EOCH0108 | Título Profesional Básico en Reforma y Mantenimiento de Edificios (`edificacion-obra-civil~reforma-mantenimiento-edificios`) | 1/13 (3087) | — |
| EOCO0112 | Técnico en Construcción (`edificacion-obra-civil~construccion`) | 0/18 (—) derogada | — |
| EOCO0112 | Técnico en Obras de Interior, Decoración y Rehabilitación (`edificacion-obra-civil~obras-interior-decoracion-rehabilitacion`) | 0/17 (—) derogada | — |
| EOCO0112 | Técnico en Redes y Estaciones de Tratamiento de Aguas (`energia-agua~redes-estaciones-trata-aguas`) | 0/18 (—) derogada | — |
| EOCO0212 | Técnico en Construcción (`edificacion-obra-civil~construccion`) | 0/18 (—) derogada | — |
| EOCO0212 | Técnico en Obras de Interior, Decoración y Rehabilitación (`edificacion-obra-civil~obras-interior-decoracion-rehabilitacion`) | 0/17 (—) derogada | — |
| EOCO0212 | Técnico Superior en Organización y Control de Obras de Construcción (`edificacion-obra-civil~org-control-obras-construccion`) | 2/18 (1289, 1292) | 0/18 (—) |
| EOCO0212 | Técnico en Redes y Estaciones de Tratamiento de Aguas (`energia-agua~redes-estaciones-trata-aguas`) | 0/18 (—) derogada | — |
| FMEE0108 | Título Profesional Básico en Fabricación de Elementos Metálicos (`electricidad-electronica~fabricacion-elementos-metalicos`) | 3/12 (3020, 3021, 3022) | 1/12 (3020) |
| FMEE0108 | Título Profesional Básico en Instalaciones Electrotécnicas y Mecánica (`electricidad-electronica~instalaciones-electrotecnicas-mecanica`) | 3/12 (3020, 3021, 3022) | 1/12 (3020) |
| FMEE0108 | Título Profesional Básico en Fabricación de Elementos Metálicos (`fabricacion-mecanica~fabricacion-elementos-metalicos`) | 3/12 (3020, 3021, 3022) | 1/12 (3020) |
| FMEE0108 | Título Profesional Básico en Fabricación y Montaje (`fabricacion-mecanica~fabricacion-montaje`) | 3/13 (3020, 3021, 3022) | 1/13 (3020) |
| FMEE0108 | Título Profesional Básico en Instalaciones Electrotécnicas y Mecánica (`fabricacion-mecanica~instalaciones-electrotecnicas-mecanica`) | 3/12 (3020, 3021, 3022) | 1/12 (3020) |
| FMEE0108 | Título Profesional Básico en Fabricación y Montaje (`instalacion-mantenimiento~fabricacion-montaje`) | 3/13 (3020, 3021, 3022) | 1/13 (3020) |
| FMEF0108 | Técnico en Conformado por Moldeo de Metales y Polímeros (`fabricacion-mecanica~conformado-moldeo-metales-polimeros`) | 2/14 (0722, 0724) | — |
| FMEF0208 | Técnico en Conformado por Moldeo de Metales y Polímeros (`fabricacion-mecanica~conformado-moldeo-metales-polimeros`) | 1/14 (0722) | — |
| FMEF0308 | Técnico Superior en Construcciones Metálicas (`fabricacion-mecanica~construcciones-metalicas`) | 3/15 (0248, 0249, 0163) | — |
| FMEF0308 | Técnico Superior en Programación de la Producción en Fabricación Mecánica (`fabricacion-mecanica~programacion-produccion-fab-mecanica`) | 2/16 (0162, 0164) | — |
| FMEF0308 | Técnico Superior en Programación de la Producción en Moldeo de Metales y Polímeros (`fabricacion-mecanica~programacion-produccion-moldeo-metales-polimeros`) | 2/15 (0531, 0162) | — |
| FMEH0109 | Técnico en Mecanizado (`fabricacion-mecanica~mecanizado`) | 3/14 (0001, 0005, 0004) | 2/14 (0001, 0005) |
| FMEH0409 | Técnico en Mecanizado (`fabricacion-mecanica~mecanizado`) | 2/14 (0001, 0005) | 1/14 (0005) |
| HOTA0108 | Título Profesional Básico en Alojamiento y Lavandería (`hosteleria-turismo~alojamiento-lavanderia`) | 2/14 (3130, 3131) | — |
| HOTA0208 | Técnico Superior en Gestión de Alojamientos Turísticos (`hosteleria-turismo~gestion-alojamientos-turisticos`) | 3/16 (0176, 0175, 0172) | — |
| HOTA0308 | Técnico Superior en Gestión de Alojamientos Turísticos (`hosteleria-turismo~gestion-alojamientos-turisticos`) | 5/16 (0173, 0176, 0172, 0175, 0179) derogada | — |
| HOTG0108 | Técnico Superior en Agencias de Viajes y Gestión de Eventos (`hosteleria-turismo~agencias-viajes-gestion-eventos`) | 2/16 (0172, 0397) | — |
| HOTG0108 | Técnico Superior en Gestión de Alojamientos Turísticos (`hosteleria-turismo~gestion-alojamientos-turisticos`) | 1/16 (0179) derogada | — |
| HOTG0108 | Técnico Superior en Guía, Información y Asistencias Turísticas (`hosteleria-turismo~guia-informacion-asistencias-turisticas`) | 2/16 (0172, 0385) | — |
| HOTG0208 | Técnico Superior en Agencias de Viajes y Gestión de Eventos (`hosteleria-turismo~agencias-viajes-gestion-eventos`) | 2/16 (0398, 0399) derogada | — |
| HOTG0208 | Técnico Superior en Gestión de Alojamientos Turísticos (`hosteleria-turismo~gestion-alojamientos-turisticos`) | 1/16 (0179) derogada | — |
| HOTG0208 | Técnico Superior en Guía, Información y Asistencias Turísticas (`hosteleria-turismo~guia-informacion-asistencias-turisticas`) | 1/16 (0385) | — |
| HOTI0108 | Técnico Superior en Agencias de Viajes y Gestión de Eventos (`hosteleria-turismo~agencias-viajes-gestion-eventos`) | 1/16 (0173) | — |
| HOTI0108 | Técnico Superior en Gestión de Alojamientos Turísticos (`hosteleria-turismo~gestion-alojamientos-turisticos`) | 1/16 (0179) derogada | — |
| HOTI0108 | Técnico Superior en Guía, Información y Asistencias Turísticas (`hosteleria-turismo~guia-informacion-asistencias-turisticas`) | 3/16 (0173, 0387, 0385) | — |
| HOTR0108 | Título Profesional Básico en Cocina y Restauración (`hosteleria-turismo~cocina-restauracion`) | 2/14 (3034, 3035) | — |
| HOTR0108 | Título Profesional Básico en Actividades Domésticas y Limpieza de Edificios (`servicios-socioculturales-comunidad~activ-domesticas-limpieza-edificios`) | 0/13 (—) | — |
| HOTR0109 | Título Profesional Básico en Actividades de Panadería y Pastelería (`hosteleria-turismo~actividades-panaderia-pasteleria`) | 1/12 (3017) | — |
| HOTR0109 | Título Profesional Básico en Actividades de Panadería y Pastelería (`industrias-alimentarias~actividades-panaderia-pasteleria`) | 1/12 (3017) | — |
| HOTR0110 | Técnico en Cocina y Gastronomía (`hosteleria-turismo~cocina-gastronomia`) | 1/14 (0031) | — |
| HOTR0110 | Técnico Superior en Dirección de Cocina (`hosteleria-turismo~direccion-cocina`) | 5/16 (0497, 0499, 0498, 0496, 0500) derogada | 4/16 (0497, 0499, 0498, 0496) derogada |
| HOTR0110 | Técnico en Servicios en Restauración (`hosteleria-turismo~servicios-restauracion`) | 1/15 (0031) | — |
| HOTR0110 | Técnico en Panadería, Repostería y Confitería (`industrias-alimentarias~panaderia-reposteria-confiteria`) | 1/16 (0031) | — |
| HOTR0208 | Título Profesional Básico en Cocina y Restauración (`hosteleria-turismo~cocina-restauracion`) | 2/14 (3037, 3038) | — |
| HOTR0209 | Técnico Superior en Dirección de Servicios de Restauración (`hosteleria-turismo~direccion-servicios-restauracion`) | 2/17 (0511, 0180) derogada | 0/17 (—) |
| HOTR0308 | Título Profesional Básico en Alojamiento y Lavandería (`hosteleria-turismo~alojamiento-lavanderia`) | 1/14 (3039) | — |
| HOTR0308 | Título Profesional Básico en Cocina y Restauración (`hosteleria-turismo~cocina-restauracion`) | 1/14 (3039) | — |
| HOTR0408 | Técnico en Comercialización de Productos Alimentarios (`comercio-marketing~comercializacion-productos-alimentarios`) | 1/17 (1611) | — |
| HOTR0408 | Técnico en Cocina y Gastronomía (`hosteleria-turismo~cocina-gastronomia`) | 5/14 (0045, 0046, 0047, 0048, 0031) | 1/14 (0048) |
| HOTR0408 | Técnico en Comercialización de Productos Alimentarios (`hosteleria-turismo~comercializacion-productos-alimentarios`) | 1/17 (1611) | — |
| HOTR0408 | Técnico Superior en Dirección de Cocina (`hosteleria-turismo~direccion-cocina`) | 0/16 (—) derogada | — |
| HOTR0408 | Técnico Superior en Dirección de Servicios de Restauración (`hosteleria-turismo~direccion-servicios-restauracion`) | 0/17 (—) derogada | — |
| HOTR0408 | Técnico en Servicios en Restauración (`hosteleria-turismo~servicios-restauracion`) | 2/15 (0045, 0031) | — |
| HOTR0408 | Técnico en Panadería, Repostería y Confitería (`industrias-alimentarias~panaderia-reposteria-confiteria`) | 1/16 (0031) | — |
| HOTR0509 | Técnico en Cocina y Gastronomía (`hosteleria-turismo~cocina-gastronomia`) | 4/14 (0045, 0026, 0028, 0031) | 3/14 (0045, 0028, 0031) |
| HOTR0509 | Técnico en Panadería, Repostería y Confitería (`industrias-alimentarias~panaderia-reposteria-confiteria`) | 4/16 (0026, 0030, 0028, 0031) | 3/16 (0030, 0028, 0031) |
| HOTU0109 | Técnico en Cocina y Gastronomía (`hosteleria-turismo~cocina-gastronomia`) | 1/14 (0031) | — |
| HOTU0109 | Técnico Superior en Dirección de Cocina (`hosteleria-turismo~direccion-cocina`) | 0/16 (—) derogada | — |
| HOTU0109 | Técnico Superior en Dirección de Servicios de Restauración (`hosteleria-turismo~direccion-servicios-restauracion`) | 0/17 (—) derogada | — |
| HOTU0109 | Técnico en Servicios en Restauración (`hosteleria-turismo~servicios-restauracion`) | 1/15 (0031) | — |
| HOTU0109 | Técnico en Panadería, Repostería y Confitería (`industrias-alimentarias~panaderia-reposteria-confiteria`) | 1/16 (0031) | — |
| HOTU0111 | Técnico Superior en Acondicionamiento Físico (`actividades-fisicas-deportivas~acondicionamiento-fisico`) | 0/15 (—) | — |
| HOTU0111 | Técnico Superior en Enseñanza y Animación Sociodeportiva (`actividades-fisicas-deportivas~ensenanza-animacion-sociodeportiva`) | 0/17 (—) | — |
| HOTU0111 | Técnico en Guía en el Medio Natural y de Tiempo Libre (`actividades-fisicas-deportivas~guia-medio-natural-tiempo-libre`) | 0/18 (—) | — |
| HOTU0111 | Técnico en Cocina y Gastronomía (`hosteleria-turismo~cocina-gastronomia`) | 1/14 (0031) | — |
| HOTU0111 | Técnico Superior en Dirección de Cocina (`hosteleria-turismo~direccion-cocina`) | 0/16 (—) derogada | — |
| HOTU0111 | Técnico Superior en Dirección de Servicios de Restauración (`hosteleria-turismo~direccion-servicios-restauracion`) | 0/17 (—) derogada | — |
| HOTU0111 | Técnico en Servicios en Restauración (`hosteleria-turismo~servicios-restauracion`) | 1/15 (0031) | — |
| HOTU0111 | Técnico Superior en Termalismo y Bienestar (`imagen-personal~termalismo-bienestar`) | 0/15 (—) | — |
| HOTU0111 | Técnico en Panadería, Repostería y Confitería (`industrias-alimentarias~panaderia-reposteria-confiteria`) | 1/16 (0031) | — |
| HOTU0111 | Técnico en Operaciones Subacuáticas e Hiperbáricas (`maritimo-pesquera~oper-subacuaticas-hiperbaricas`) | 0/16 (—) | — |
| HOTU0111 | Técnico Superior en Coordinación de Emergencias y Protección Civil (`seguridad-medio-ambiente~coord-emergencias-proteccion-civil`) | 0/17 (—) | — |
| HOTU0111 | Técnico en Emergencias y Protección Civil (`seguridad-medio-ambiente~emergencias-proteccion-civil`) | 0/16 (—) | — |
| HOTU0111 | Técnico en Seguridad (`seguridad-medio-ambiente~tecnico-seguridad-gm`) | 0/15 (—) | — |
| IEXD0409 | Técnico en Obras de Interior, Decoración y Rehabilitación (`edificacion-obra-civil~obras-interior-decoracion-rehabilitacion`) | 0/17 (—) derogada | — |
| IEXD0409 | Técnico en Redes y Estaciones de Tratamiento de Aguas (`energia-agua~redes-estaciones-trata-aguas`) | 0/18 (—) derogada | — |
| IFCD0111 | Técnico Superior en Administración de Sistemas Informáticos en Red (`informatica-comunicaciones~admin-sist-informaticos-red`) | 1/17 (0371) | — |
| IFCD0111 | Técnico Superior en Desarrollo de Aplicaciones Multiplataforma (`informatica-comunicaciones~des-aplicaciones-multiplataforma`) | 3/17 (0483, 0484, 0488) | 2/17 (0484, 0488) |
| IFCD0111 | Técnico Superior en Desarrollo de Aplicaciones Web (`informatica-comunicaciones~des-aplicaciones-web`) | 2/16 (0483, 0484) | 1/16 (0484) |
| IFCD0112 | Técnico Superior en Administración de Sistemas Informáticos en Red (`informatica-comunicaciones~admin-sist-informaticos-red`) | 1/17 (0371) | — |
| IFCD0112 | Técnico Superior en Desarrollo de Aplicaciones Multiplataforma (`informatica-comunicaciones~des-aplicaciones-multiplataforma`) | 4/17 (0483, 0484, 0486, 0485) | 3/17 (0484, 0486, 0485) |
| IFCD0112 | Técnico Superior en Desarrollo de Aplicaciones Web (`informatica-comunicaciones~des-aplicaciones-web`) | 2/16 (0483, 0484) | 1/16 (0484) |
| IFCT0108 | Título Profesional Básico en Informática de Oficina (`administracion-gestion~informatica-oficina`) | 3/11 (3016, 3029, 3030) | 2/11 (3016, 3030) |
| IFCT0108 | Título Profesional Básico en Informática y Comunicaciones (`informatica-comunicaciones~informatica-comunicaciones`) | 3/11 (3016, 3029, 3030) | 2/11 (3016, 3030) |
| IFCT0108 | Título Profesional Básico en Informática de Oficina (`informatica-comunicaciones~informatica-oficina`) | 3/11 (3016, 3029, 3030) | 2/11 (3016, 3030) |
| IFCT0109 | Técnico Superior en Administración de Sistemas Informáticos en Red (`informatica-comunicaciones~admin-sist-informaticos-red`) | 1/17 (0378) | 0/17 (—) |
| IFCT0509 | Técnico Superior en Administración de Sistemas Informáticos en Red (`informatica-comunicaciones~admin-sist-informaticos-red`) | 1/17 (0375) | 0/17 (—) |
| IMAI0108 | Título Profesional Básico en Fabricación y Montaje (`fabricacion-mecanica~fabricacion-montaje`) | 3/13 (3023, 3024, 3025) | 2/13 (3024, 3025) |
| IMAI0108 | Título Profesional Básico en Fabricación y Montaje (`instalacion-mantenimiento~fabricacion-montaje`) | 3/13 (3023, 3024, 3025) | 2/13 (3024, 3025) |
| IMAI0108 | Título Profesional Básico en Mantenimiento de Viviendas (`instalacion-mantenimiento~mantenimiento-viviendas`) | 3/12 (3023, 3024, 3025) | 2/12 (3024, 3025) |
| IMAQ0208 | Técnico Superior en Mecatrónica Industrial (`instalacion-mantenimiento~mecatronica-industrial`) | 4/17 (0941, 0939, 0942, 0943) | 3/17 (0941, 0939, 0943) |
| IMAQ0208 | Técnico Superior en Mantenimiento de Instalaciones Térmicas y de Fluidos (`instalacion-mantenimiento~mnto-inst-termicas-fluidos`) | — | 1/16 (0133) |
| IMAR0308 | Técnico Superior en Desarrollo de Proyectos de Instalaciones Térmicas y de Fluidos (`instalacion-mantenimiento~desarrollo-proyectos-inst-termicas-fluidos`) | 4/16 (0127, 0120, 0123, 0128) derogada | 3/16 (0120, 0123, 0128) derogada |
| IMAR0508 | Técnico Superior en Desarrollo de Proyectos de Instalaciones Térmicas y de Fluidos (`instalacion-mantenimiento~desarrollo-proyectos-inst-termicas-fluidos`) | 4/16 (0121, 0120, 0123, 0128) derogada | — |
| IMAR0509 | Técnico Superior en Mantenimiento de Instalaciones Térmicas y de Fluidos (`instalacion-mantenimiento~mnto-inst-termicas-fluidos`) | 1/16 (0133) | 0/16 (—) |
| IMPE0108 | Título Profesional Básico en Peluquería y Estética (`imagen-personal~peluqueria-estetica`) | 2/14 (3061, 3063) | 1/14 (3061) |
| IMPE0110 | Técnico Superior en Estética Integral y Bienestar (`imagen-personal~estetica-integral-bienestar`) | 2/17 (0747, 0748) | 1/17 (0748) |
| IMPE0110 | Técnico Superior en Termalismo y Bienestar (`imagen-personal~termalismo-bienestar`) | 1/15 (0747) | 0/15 (—) |
| IMPE0111 | Técnico Superior en Asesoría de Imagen Personal y Corporativa (`imagen-personal~asesoria-imagen-personal-corporativa`) | 6/17 (1182, 1183, 1185, 1186, 1187, 1188) | 5/17 (1182, 1183, 1185, 1186, 1188) |
| IMPE0211 | Técnico Superior en Caracterización y Maquillaje Profesional (`imagen-personal~caracterizacion-maquillaje-profesional`) | 5/17 (0685, 1262, 1263, 1264, 1266) | 4/17 (1262, 1263, 1264, 1266) |
| IMPP0108 | Técnico en Estética y Belleza (`imagen-personal~estetica-belleza`) | 2/18 (0637, 0636) | — |
| IMPP0108 | Técnico en Peluquería y Cosmética Capilar (`imagen-personal~peluqueria-cosmetica-capilar`) | 1/17 (0636) | — |
| IMPP0208 | Técnico Superior en Asesoría de Imagen Personal y Corporativa (`imagen-personal~asesoria-imagen-personal-corporativa`) | 0/17 (—) | — |
| IMPP0208 | Técnico en Estética y Belleza (`imagen-personal~estetica-belleza`) | 4/18 (0635, 0633, 0634, 0643) derogada | — |
| IMPP0208 | Técnico Superior en Estilismo y Dirección de Peluquería (`imagen-personal~estilismo-direccion-peluqueria`) | 0/17 (—) | — |
| IMPP0208 | Técnico en Peluquería y Cosmética Capilar (`imagen-personal~peluqueria-cosmetica-capilar`) | 1/17 (0643) | — |
| IMPP0308 | Técnico Superior en Estética Integral y Bienestar (`imagen-personal~estetica-integral-bienestar`) | 1/17 (0745) | — |
| IMPP0308 | Técnico Superior en Termalismo y Bienestar (`imagen-personal~termalismo-bienestar`) | 1/15 (0745) | — |
| IMSD0108 | Técnico Superior en Realización de Proyectos Audiovisuales y Espectáculos (`imagen-sonido~realizacion-proy-audiovisuales-espectaculos`) | 2/16 (0904, 0905) | — |
| IMSE0109 | Técnico Superior en Iluminación, Captación y Tratamiento de Imagen (`imagen-sonido~iluminacion-captacion-tratamiento-imagen`) | 1/17 (1161) | — |
| IMSE0111 | Técnico en Vídeo Disc-Jockey y Sonido (`imagen-sonido~video-discjockey-sonido`) | 3/14 (1301, 1302, 1303) | 1/14 (1301) |
| IMST0109 | Técnico en Preimpresión Digital (`artes-graficas~preimpresion-digital`) | 2/15 (0867, 0873) | — |
| IMST0109 | Técnico en Vídeo Disc-Jockey y Sonido (`imagen-sonido~video-discjockey-sonido`) | 0/14 (—) | — |
| IMSV0308 | Técnico Superior en Iluminación, Captación y Tratamiento de Imagen (`imagen-sonido~iluminacion-captacion-tratamiento-imagen`) | 3/17 (1158, 1167, 1159) | 1/17 (1158) |
| INAE0209 | Técnico en Elaboración de Productos Alimenticios (`industrias-alimentarias~elaboracion-productos-alimenticios`) | 5/16 (0030, 0142, 0144, 0031, 0143) | 1/16 (0030) |
| INAF0109 | Técnico en Panadería, Repostería y Confitería (`industrias-alimentarias~panaderia-reposteria-confiteria`) | 6/16 (0030, 0026, 0027, 0029, 0032, 0031) | 5/16 (0030, 0026, 0027, 0029, 0031) |
| INAH0209 | Técnico Superior en Vitivinicultura (`industrias-alimentarias~vitivinicultura`) | 5/17 (0077, 0078, 0083, 0081, 0080) | 2/17 (0078, 0080) |
| INAJ0110 | Técnico Superior en Procesos y Calidad en la Industria Alimentaria (`industrias-alimentarias~procesos-calidad-industria-alimentaria`) | 3/19 (0084, 0466, 0086) | — |
| INAJ0110 | Técnico Superior en Vitivinicultura (`industrias-alimentarias~vitivinicultura`) | 4/17 (0084, 0078, 0080, 0086) | — |
| INAJ0110 | Técnico Superior en Acuicultura (`maritimo-pesquera~acuicultura`) | 1/15 (1021) | — |
| INAK0109 | Técnico en Aceites de Oliva y Vinos (`industrias-alimentarias~aceites-oliva-vinos`) | 3/17 (0317, 0031, 0319) | 2/17 (0317, 0031) |
| INAQ0108 | Título Profesional Básico en Servicios Comerciales (`comercio-marketing~servicios-comerciales`) | 0/13 (—) | — |
| INAQ0108 | Técnico en Conducción de Vehículos de Transporte por Carretera (`transporte-mantenimiento-vehiculos~conduccion-vehiculos-transporte-carretera`) | 0/15 (—) | — |
| MAMB0210 | Técnico en Construcción (`edificacion-obra-civil~construccion`) | 0/18 (—) derogada | — |
| MAMB0210 | Técnico en Obras de Interior, Decoración y Rehabilitación (`edificacion-obra-civil~obras-interior-decoracion-rehabilitacion`) | 0/17 (—) derogada | — |
| MAMB0210 | Técnico en Redes y Estaciones de Tratamiento de Aguas (`energia-agua~redes-estaciones-trata-aguas`) | 0/18 (—) derogada | — |
| MAMD0209 | Técnico en Carpintería y Mueble (`madera-mueble-corcho~carpinteria-mueble`) | 0/17 (—) | — |
| MAMD0209 | Título Profesional Básico en Carpintería y Mueble (`madera-mueble-corcho~fpb-carpinteria-mueble`) | 2/13 (3074, 3075) | — |
| MAMR0108 | Técnico en Carpintería y Mueble (`madera-mueble-corcho~carpinteria-mueble`) | 2/17 (0542, 0546) | — |
| MAMR0108 | Título Profesional Básico en Carpintería y Mueble (`madera-mueble-corcho~fpb-carpinteria-mueble`) | 0/13 (—) | — |
| MAMR0108 | Técnico en Instalación y Amueblamiento (`madera-mueble-corcho~instalacion-amueblamiento`) | 1/16 (0542) | — |
| MAMR0108 | Técnico en Mantenimiento de Estructuras de Madera y Mobiliario de Embarcaciones de Recreo (`transporte-mantenimiento-vehiculos~mtmo-estructuras-mobiliario-embarcaciones-recreo`) | 2/17 (0542, 0538) | — |
| MAMR0208 | Técnico en Carpintería y Mueble (`madera-mueble-corcho~carpinteria-mueble`) | 1/17 (0547) | — |
| MAMR0208 | Título Profesional Básico en Carpintería y Mueble (`madera-mueble-corcho~fpb-carpinteria-mueble`) | 0/13 (—) | — |
| MAMR0208 | Técnico en Procesado y Transformación de la Madera (`madera-mueble-corcho~tec-procesado-transformacion-madera`) | 1/14 (1641) | — |
| MAMR0308 | Técnico en Carpintería y Mueble (`madera-mueble-corcho~carpinteria-mueble`) | 4/17 (0540, 0541, 0544, 0545) | — |
| MAMR0308 | Título Profesional Básico en Carpintería y Mueble (`madera-mueble-corcho~fpb-carpinteria-mueble`) | 1/13 (3074) | — |
| MAMR0308 | Técnico en Instalación y Amueblamiento (`madera-mueble-corcho~instalacion-amueblamiento`) | 2/16 (0540, 0541) | — |
| MAMR0308 | Técnico en Procesado y Transformación de la Madera (`madera-mueble-corcho~tec-procesado-transformacion-madera`) | 1/14 (1643) | — |
| MAMR0308 | Técnico en Mantenimiento de Estructuras de Madera y Mobiliario de Embarcaciones de Recreo (`transporte-mantenimiento-vehiculos~mtmo-estructuras-mobiliario-embarcaciones-recreo`) | 2/17 (0540, 0541) | — |
| MAMR0408 | Técnico en Instalación y Amueblamiento (`madera-mueble-corcho~instalacion-amueblamiento`) | 1/16 (0779) | — |
| MAMS0108 | Técnico en Instalación y Amueblamiento (`madera-mueble-corcho~instalacion-amueblamiento`) | 2/16 (0780, 0781) | — |
| MAPN0112 | Título Profesional Básico en Actividades Marítimo-Pesqueras (`maritimo-pesquera~actividades-maritimo-pesquera`) | 1/11 (3143) | — |
| MAPN0211 | Título Profesional Básico en Actividades Marítimo-Pesqueras (`maritimo-pesquera~actividades-maritimo-pesquera`) | 1/11 (3143) | 0/11 (—) |
| MAPN0212 | Título Profesional Básico en Actividades Marítimo-Pesqueras (`maritimo-pesquera~actividades-maritimo-pesquera`) | 1/11 (3143) | — |
| MAPN0312 | Título Profesional Básico en Actividades Marítimo-Pesqueras (`maritimo-pesquera~actividades-maritimo-pesquera`) | 1/11 (3143) | — |
| MAPN0312 | Técnico en Navegación y Pesca de Litoral (`maritimo-pesquera~navegacion-pesca-litoral`) | 0/16 (—) | — |
| MAPN0412 | Título Profesional Básico en Actividades Marítimo-Pesqueras (`maritimo-pesquera~actividades-maritimo-pesquera`) | 1/11 (3143) | — |
| MAPN0512 | Título Profesional Básico en Actividades Marítimo-Pesqueras (`maritimo-pesquera~actividades-maritimo-pesquera`) | 3/11 (3142, 3140, 3143) | 1/11 (3140) |
| MAPN0612 | Título Profesional Básico en Actividades Marítimo-Pesqueras (`maritimo-pesquera~actividades-maritimo-pesquera`) | 1/11 (3143) | — |
| MAPU0108 | Técnico en Cultivos Acuícolas (`maritimo-pesquera~cultivos-acuicolas`) | 2/14 (0709, 0704) | — |
| MAPU0112 | Técnico en Cultivos Acuícolas (`maritimo-pesquera~cultivos-acuicolas`) | 1/14 (0706) | — |
| QUIA0208 | Técnico Superior en Laboratorio de Análisis y de Control de Calidad (`quimica~lab-analisis-control-calidad`) | 4/15 (0065, 0070, 0071, 0072) | — |
| QUIA0208 | Técnico Superior en Anatomía Patológica y Citodiagnóstico (`sanidad~anatomia-patologica-citodiagnostico`) | 0/15 (—) | — |
| QUIA0208 | Técnico Superior en Laboratorio Clínico y Biomédico (`sanidad~laboratorio-clinico-biomedico`) | 0/15 (—) | — |
| QUIB0108 | Técnico Superior en Fabricación de Productos Farmacéuticos, Biotecnológicos y Afines (`quimica~fab-prod-farmaceuticos-biotec-afines`) | 1/18 (1395) | — |
| QUIB0108 | Técnico Superior en Química Industrial (`quimica~quimica-industrial`) | 7/17 (0185, 0186, 0187, 0188, 0189, 0190, 0194) | — |
| QUIE0108 | Técnico en Planta Química (`quimica~planta-quimica`) | 3/15 (0110, 0111, 0114) | 0/15 (—) |
| QUIE0111 | Técnico Superior en Fabricación de Productos Farmacéuticos, Biotecnológicos y Afines (`quimica~fab-prod-farmaceuticos-biotec-afines`) | 3/18 (1395, 1393, 1388) | 2/18 (1395, 1388) |
| QUIE0408 | Técnico en Operaciones de Laboratorio (`quimica~operaciones-laboratorio`) | 5/17 (1257, 1250, 1251, 1255, 1253) | 3/17 (1250, 1251, 1255) |
| QUIE0408 | Técnico en Planta Química (`quimica~planta-quimica`) | 0/15 (—) derogada | — |
| QUIL0108 | Técnico Superior en Laboratorio de Análisis y de Control de Calidad (`quimica~lab-analisis-control-calidad`) | 4/15 (0065, 0066, 0067, 0072) | — |
| QUIM0110 | Técnico Superior en Fabricación de Productos Farmacéuticos, Biotecnológicos y Afines (`quimica~fab-prod-farmaceuticos-biotec-afines`) | 4/18 (1387, 1392, 1394, 1389) | 3/18 (1392, 1394, 1389) |
| QUIT0409 | Técnico Superior en Programación de la Producción en Moldeo de Metales y Polímeros (`fabricacion-mecanica~programacion-produccion-moldeo-metales-polimeros`) | 3/15 (0532, 0163, 0162) | 1/15 (0162) |
| SANT0108 | Técnico en Emergencias Sanitarias (`sanidad~emergencias-sanitarias`) | 4/17 (0058, 0053, 0055, 0059) | — |
| SANT0108 | Técnico en Emergencias y Protección Civil (`seguridad-medio-ambiente~emergencias-proteccion-civil`) | 1/16 (0058) | — |
| SEAD0511 | Técnico Superior en Coordinación de Emergencias y Protección Civil (`seguridad-medio-ambiente~coord-emergencias-proteccion-civil`) | 1/17 (1510) | 0/17 (—) |
| SEAG0309 | Técnico Superior en Educación y Control Ambiental (`seguridad-medio-ambiente~educacion-control-ambiental`) | 2/17 (0792, 0786) | 0/17 (—) |
| SSCB0109 | Técnico Superior en Animación Sociocultural y Turística (`servicios-socioculturales-comunidad~animacion-sociocultural-turistica`) | 2/17 (0344, 1128) | 1/17 (1128) |
| SSCB0109 | Técnico Superior en Integración Social (`servicios-socioculturales-comunidad~integracion-social`) | 1/17 (0344) | 0/17 (—) |
| SSCB0109 | Técnico Superior en Promoción de Igualdad de Género (`servicios-socioculturales-comunidad~promocion-igualdad-genero`) | 2/17 (0344, 1128) | 1/17 (1128) |
| SSCE0112 | Técnico Superior en Integración Social (`servicios-socioculturales-comunidad~integracion-social`) | 1/17 (0341) | 0/17 (—) |
| SSCG0112 | Técnico Superior en Mediación Comunicativa (`servicios-socioculturales-comunidad~mediacion-comunicativa`) | 3/18 (1112, 1115, 1116) | 1/18 (1112) |
| SSCG0211 | Técnico Superior en Mediación Comunicativa (`servicios-socioculturales-comunidad~mediacion-comunicativa`) | 4/18 (1113, 1114, 1115, 1116) | 0/18 (—) |
| SSCI0212 | Título Profesional Básico en Agro-jardinería y Composiciones Florales (`agraria~agrojardineria-composiciones-florales`) | 1/14 (3056) | — |
| SSCI0212 | Título Profesional Básico en Aprovechamientos Forestales (`agraria~aprovechamientos-forestales`) | 1/13 (3056) | — |
| SSCS0108 | Técnico en Atención a Personas en Situación de Dependencia (`servicios-socioculturales-comunidad~atencion-personas-situacion-dependencia`) | 1/17 (0215) derogada | — |
| SSCS0208 | Técnico en Atención a Personas en Situación de Dependencia (`servicios-socioculturales-comunidad~atencion-personas-situacion-dependencia`) | 1/17 (0210) derogada | — |
| TCPC0112 | Técnico Superior en Diseño Técnico en Textil y Piel (`textil-confeccion-piel~diseno-tecnico-textil-piel`) | 0/15 (—) | — |
| TCPC0112 | Técnico Superior en Vestuario a Medida y de Espectáculos (`textil-confeccion-piel~vestuario-medida-espectaculos`) | 2/15 (0276, 0590) | 1/15 (0276) |
| TCPC0212 | Técnico en Calzado y Complementos de Moda (`textil-confeccion-piel~calzado-complementos-moda`) | 3/17 (0605, 0606, 0607) | 2/17 (0605, 0607) |
| TCPF0212 | Técnico en Confección y Moda (`textil-confeccion-piel~confeccion-moda`) | 3/16 (0265, 0268, 0271) | — |
| TCPF0212 | Técnico Superior en Vestuario a Medida y de Espectáculos (`textil-confeccion-piel~vestuario-medida-espectaculos`) | 0/15 (—) | — |
| TCPF0512 | Técnico en Calzado y Complementos de Moda (`textil-confeccion-piel~calzado-complementos-moda`) | 2/17 (0267, 0275) derogada | 0/17 (—) derogada |
| TCPF0512 | Técnico en Confección y Moda (`textil-confeccion-piel~confeccion-moda`) | 1/16 (0275) | 0/16 (—) derogada |
| TCPF0512 | Técnico en Fabricación y Ennoblecimiento de Productos Textiles (`textil-confeccion-piel~fabr-ennoblecimiento-prod-textiles`) | 0/17 (—) | — |
| TCPF0612 | Técnico en Calzado y Complementos de Moda (`textil-confeccion-piel~calzado-complementos-moda`) | 2/17 (0269, 0275) | 1/17 (0269) |
| TCPF0612 | Técnico en Confección y Moda (`textil-confeccion-piel~confeccion-moda`) | 1/16 (0275) | 0/16 (—) |
| TCPF0612 | Técnico en Fabricación y Ennoblecimiento de Productos Textiles (`textil-confeccion-piel~fabr-ennoblecimiento-prod-textiles`) | 0/17 (—) | — |
| TCPF0712 | Técnico Superior en Diseño Técnico en Textil y Piel (`textil-confeccion-piel~diseno-tecnico-textil-piel`) | 0/15 (—) | — |
| TCPF0712 | Técnico Superior en Vestuario a Medida y de Espectáculos (`textil-confeccion-piel~vestuario-medida-espectaculos`) | 2/15 (0276, 0590) | 1/15 (0276) |
| TCPF0912 | Técnico Superior en Vestuario a Medida y de Espectáculos (`textil-confeccion-piel~vestuario-medida-espectaculos`) | 2/15 (0587, 0585) | 0/15 (—) |
| TCPN0212 | Técnico en Fabricación y Ennoblecimiento de Productos Textiles (`textil-confeccion-piel~fabr-ennoblecimiento-prod-textiles`) | 2/17 (1040, 1041) | 0/17 (—) |
| TCPN0312 | Título Profesional Básico en Alojamiento y Lavandería (`hosteleria-turismo~alojamiento-lavanderia`) | 3/14 (3077, 3093, 3094) | 1/14 (3093) |
| TCPN0412 | Técnico Superior en Diseño Técnico en Textil y Piel (`textil-confeccion-piel~diseno-tecnico-textil-piel`) | 1/15 (0444) | 0/15 (—) |
| TMVB0111 | Técnico en Mantenimiento de Material Rodante Ferroviario (`transporte-mantenimiento-vehiculos~mnto-material-rodante-ferroviario`) | 5/16 (0974, 0978, 0260, 0452, 0742) | 3/16 (0260, 0452, 0742) |
| TMVG0209 | Técnico en Electromecánica de Vehículos Automóviles (`transporte-mantenimiento-vehiculos~electromecanica-vehiculos-automoviles`) | 3/15 (0456, 0457, 0458) derogada | 1/15 (0458) |
| TMVG0210 | Técnico en Electromecánica de Maquinaria (`transporte-mantenimiento-vehiculos~electromecanica-maquinaria`) | 4/16 (0714, 0715, 0716, 0717) | 3/16 (0715, 0716, 0717) |
| TMVL0509 | Técnico en Montaje de Estructuras e Instalación de Sistemas Aeronáuticos (`fabricacion-mecanica~montaje-de-estr-e-instalacion-de-sist-aeronauticos`) | 0/15 (—) | — |
| TMVL0509 | Técnico en Carrocería (`transporte-mantenimiento-vehiculos~carroceria`) | 2/14 (0257, 0259) | — |
| TMVL0509 | Técnico en Montaje de Estructuras e Instalación de Sistemas Aeronáuticos (`transporte-mantenimiento-vehiculos~montaje-de-estr-e-instalacion-de-sist-aeronaticos`) | 0/15 (—) | — |
| TMVU0111 | Técnico en Mantenimiento de Embarcaciones de Recreo (`transporte-mantenimiento-vehiculos~mtmo-embarcaciones-recreo`) | 2/17 (1621, 1622) | — |
| TMVU0211 | Técnico en Mantenimiento de Estructuras de Madera y Mobiliario de Embarcaciones de Recreo (`transporte-mantenimiento-vehiculos~mtmo-estructuras-mobiliario-embarcaciones-recreo`) | 6/17 (1630, 0540, 1631, 1633, 0541, 1632) | 3/17 (1632, 1630, 0540) |
| TMVU0312 | Técnico Superior en Organización del Mantenimiento de Maquinaria de Buques y Embarcaciones (`maritimo-pesquera~org-mnto-maquinaria-buques-embarcaciones`) | 1/16 (1311) | 0/16 (—) |
| VICF0110 | Técnico en Fabricación de Productos Cerámicos (`vidrio-ceramica~fabr-productos-ceramicos`) | 1/15 (0418) | 0/15 (—) |
| VICI0109 | Título Profesional Básico en Vidriería y Alfarería (`vidrio-ceramica~vidreria-alfareria`) | 1/14 (3110) | — |
| VICI0110 | Título Profesional Básico en Vidriería y Alfarería (`vidrio-ceramica~vidreria-alfareria`) | 2/14 (3108, 3109) | 1/14 (3108) |
| VICI0312 | Técnico Superior en Desarrollo y Fabricación de Productos Cerámicos (`vidrio-ceramica~desarrollo-fabricacion-prod-ceramicos`) | 2/16 (0163, 0165) | — |

## Mòduls on la UC llegida té un altre número que el MF

Vegeu també `plans/outputs/recompte_uc_annexos.md`: HOTU0109 i ARTG0512 s'imprimeixen `UC142_2` i `UC217_3` i el generador hi afegeix un zero.

| Certificat | MF | UC llegida |
|---|---|---|
| AGAR0108 | MF1117_2 | UC1116_2 |
| ARGG0212 | MF2234_3 | UC2234_2 |
| ARGN0109 | MF0206_3 | UC0205_3 |
| ARTG0512 | MF2127_3 | UC0217_3 |
| ELEE0310 | MF1182_3 | UC1180_3 |
| ELEQ0208 | MF1274_3 | UC1274_2 |
| ELES0311 | MF1580_3 | UC1564_2 |
| EOCO0112 | MF1360_2 | UC1360_3 |
| EOCO0212 | MF1360_2 | UC1360_3 |
| HOTR0109 | MF1333_1 | UC7033_1 |
| HOTR0109 | MF1334_1 | UC7034_1 |
| HOTU0109 | MF1042_2 | UC0142_2 |
| IEXD0409 | MF1360_2 | UC1360_3 |
| IEXM0109 | MF0857_1 | UC0857_0 |
| IFCT0108 | MF1208_1 | UC1209_1 |
| IMAI0110 | MF1881_2 | UC1882_2 |
| IMAI0210 | MF1887_3 | UC1888_3 |
| IMAQ0208 | MF1283_3 | UC1287_3 |
| IMPE0110 | MF0792_3 | UC0790_3 |
| IMSV0108 | MF0705_3 | UC0703_3 |
| INAD0110 | MF0763_2 | UC0763_3 |
| INAE0209 | MF0302_2 | UC0027_2 |
| MAMB0210 | MF1360_2 | UC1360_3 |
| QUIE0108 | MF0048_3 | UC0048_2 |
| TMVI0112 | MF1466_2 | UC1462_2 |
| TMVI0112 | MF1467_3 | UC1467_2 |
| VICI0109 | MF0643_1 | UC0648_1 |
| VICI0109 | MF0644_1 | UC0647_1 |

## Per certificat

| Certificat | Mòdul → UC llegida | Sense UC llegida (motiu) |
|---|---|---|
| ADGD0108 | MF0231_3 → UC0231_3; MF0232_3 → UC0232_3; MF0233_2 → UC0233_2 |  |
| ADGD0110 | MF1783_3 → UC1783_3; MF1784_3 → UC1784_3; MF1785_2 → UC1785_2; MF1786_3 → UC1786_3; MF1787_3 → UC1787_3; MF0233_2 → UC0233_2 |  |
| ADGD0208 | MF0237_3 → UC0237_3; MF0238_3 → UC0238_3; MF0987_3 → UC0987_3; MF0233_2 → UC0233_2 |  |
| ADGD0210 | MF1788_3 → UC1788_3; MF1789_3 → UC1789_3; MF1790_3 → —; MF1791_3 → UC1791_3; MF1792_2 → UC1792_2 | sense UC llegida: MF1790_3 (l'annex la dona en altres mòduls) |
| ADGD0308 | MF0976_2 → UC0976_2; MF0979_2 → UC0979_2; MF0980_2 → UC0980_2; MF0981_2 → UC0981_2; MF0973_1 → UC0973_1; MF0978_2 → UC0978_2; MF0233_2 → UC0233_2 |  |
| ADGG0108 | MF0982_3 → UC0982_3; MF0983_3 → —; MF0986_3 → —; MF0984_3 → UC0984_3; MF0985_2 → — | sense UC llegida: MF0983_3, MF0986_3, MF0985_2 (l'annex la dona en altres mòduls) |
| ADGG0208 | MF0975_2 → UC0975_2; MF0976_2 → UC0976_2; MF0973_1 → UC0973_1; MF0978_2 → UC0978_2; MF0977_2 → —; MF0233_2 → UC0233_2 | sense UC llegida: MF0977_2 (l'annex la dona en altres mòduls) |
| ADGG0308 | MF0982_3 → UC0982_3; MF0986_3 → —; MF0987_3 → UC0987_3; MF0988_3 → —; MF0980_2 → UC0980_2; MF0979_2 → UC0979_2 | sense UC llegida: MF0986_3, MF0988_3 (l'annex la dona en altres mòduls) |
| ADGG0408 | MF0969_1 → UC0969_1; MF0970_1 → UC0970_1; MF0971_1 → UC0971_1 |  |
| ADGG0508 | MF0973_1 → UC0973_1; MF0974_1 → UC0974_1; MF0971_1 → UC0971_1 |  |
| ADGN0108 | MF0498_3 → UC0498_3; MF0499_3 → UC0499_3; MF0500_3 → UC0500_3; MF0233_2 → UC0233_2 |  |
| ADGN0110 | MF2177_3 → —; MF1796_3 → UC1796_3; MF2178_3 → UC2178_3; MF2179_3 → UC2179_3; MF2180_2 → UC2180_2; MF2181_2 → UC2181_2; MF0991_3 → UC0991_3; MF0233_2 → UC0233_2; MF0992_3 → UC0992_3 | sense UC llegida: MF2177_3 (l'annex la dona en altres mòduls) |
| ADGN0208 | MF0989_3 → UC0989_3; MF0990_3 → UC0990_3; MF0991_3 → —; MF0992_3 → UC0992_3; MF0233_2 → UC0233_2 | sense UC llegida: MF0991_3 (l'annex la dona en altres mòduls) |
| ADGN0210 | MF1793_3 → —; MF1794_3 → —; MF1795_2 → UC1795_2; MF1796_3 → UC1796_3; MF1797_2 → UC1797_2; MF1798_3 → UC1798_3; MF1799_3 → UC1799_3; MF0991_3 → UC0991_3; MF0233_2 → UC0233_2 | sense UC llegida: MF1793_3, MF1794_3 (l'annex la dona en altres mòduls) |
| AFDA0109 | MF0353_2 → UC0353_2; MF0508_2 → UC0508_2; MF0509_2 → UC0509_2; MF0272_2 → UC0272_2 |  |
| AFDA0110 | MF0273_3 → UC0273_3; MF0515_3 → UC0515_3; MF0516_3 → UC0516_3; MF0272_2 → UC0272_2 |  |
| AFDA0111 | — | annex escanejat; bc_loe.json (deduït): UC0272_2, UC0273_3, UC1663_3, UC1664_3, UC1665_3 |
| AFDA0112 | MF1076_2 → UC1076_2; MF1077_2 → —; MF1078_2 → UC1078_2; MF0272_2 → UC0272_2 | sense UC llegida: MF1077_2 (l'annex la dona en altres mòduls) |
| AFDA0119_2 | — | annex sense PDF (404); bc_loe.json (deduït): — |
| AFDA0209 | MF1079_2 → UC1079_2; MF1080_2 → UC1080_2; MF0719_2 → UC0719_2; MF1081_2 → UC1081_2; MF0272_2 → UC0272_2 |  |
| AFDA0210 | MF0273_3 → UC0273_3; MF0274_3 → UC0274_3; MF0275_3 → UC0275_3; MF0272_2 → UC0272_2 |  |
| AFDA0211 | MF1658_3 → UC1658_3; MF1659_3 → UC1659_3; MF1095_3 → UC1095_3; MF1096_3 → UC1096_3; MF0272_2 → UC0272_2 |  |
| AFDA0212 | MF1640_2 → UC1640_2; MF1641_2 → UC1641_2; MF1642_2 → UC1642_2; MF1643_2 → UC1643_2; MF0272_2 → UC0272_2 |  |
| AFDA0310 | MF0269_2 → UC0269_2; MF1084_3 → UC1084_3; MF1085_3 → UC1085_3; MF1086_3 → UC1086_3; MF0272_2 → UC0272_2; MF0271_2 → UC0271_2 |  |
| AFDA0311 | MF2038_3 → UC2038_3; MF2039_3 → UC2039_3; MF2040_3 → UC2040_3; MF0272_2 → UC0272_2 |  |
| AFDA0411 | MF1658_3 → UC1658_3; MF1660_3 → —; MF1661_3 → —; MF1662_3 → UC1662_3; MF0272_2 → UC0272_2 | sense UC llegida: MF1660_3, MF1661_3 (l'annex la dona en altres mòduls) |
| AFDA0511 | MF1631_1 → UC1631_1; MF1632_1 → UC1632_1; MF1633_1 → UC1633_1 |  |
| AFDA0611 | MF0505_2 → UC0505_2; MF0506_2 → —; MF0507_2 → —; MF0272_2 → UC0272_2 | sense UC llegida: MF0506_2, MF0507_2 (l'annex la dona en altres mòduls) |
| AFDP0109 | MF0269_2 → UC0269_2; MF0270_2 → UC0270_2; MF0271_2 → UC0271_2; MF0272_2 → UC0272_2 |  |
| AFDP0111 | MF1634_2 → UC1634_2; MF1635_2 → UC1635_2; MF1636_2 → UC1636_2; MF0272_2 → UC0272_2 |  |
| AFDP0209 | MF0269_2 → UC0269_2; MF1082_2 → UC1082_2; MF1083_2 → UC1083_2; MF0272_2 → UC0272_2 |  |
| AFDP0211 | MF0269_2 → UC0269_2; MF1762_3 → UC1762_3; MF1763_3 → UC1763_3; MF1764_3 → —; MF0272_2 → UC0272_2 | sense UC llegida: MF1764_3 (l'annex la dona en altres mòduls) |
| AGAC0108 | MF0523_2 → —; MF0524_2 → —; MF0525_2 → —; MF0526_2 → — | sense UC llegida: MF0523_2, MF0524_2, MF0525_2, MF0526_2 (cap UC llegida al certificat) |
| AGAF0108 | MF0527_2 → —; MF0528_2 → —; MF0525_2 → —; MF0526_2 → — | sense UC llegida: MF0527_2, MF0528_2, MF0525_2, MF0526_2 (cap UC llegida al certificat) |
| AGAG0108 | MF0281_2 → —; MF0006_2 → — | sense UC llegida: MF0281_2, MF0006_2 (cap UC llegida al certificat) |
| AGAG0208 | MF0282_2 → —; MF0006_2 → — | sense UC llegida: MF0282_2, MF0006_2 (cap UC llegida al certificat) |
| AGAH0108 | MF0529_2 → —; MF0530_2 → —; MF0525_2 → —; MF0526_2 → — | sense UC llegida: MF0529_2, MF0530_2, MF0525_2, MF0526_2 (cap UC llegida al certificat) |
| AGAJ0108 | MF1112_1 → —; MF1113_1 → UC1113_1; MF1114_1 → UC1114_1; MF1115_1 → UC1115_1 | sense UC llegida: MF1112_1 (l'annex la dona en altres mòduls) |
| AGAJ0109 | MF1133_3 → UC1133_3; MF1134_3 → UC1134_3; MF1135_3 → UC1135_3; MF1119_2 → UC1119_2 |  |
| AGAJ0110 | MF1468_2 → UC1468_2; MF1469_2 → UC1469_2; MF1470_2 → UC1470_2; MF1471_2 → UC1471_2 |  |
| AGAJ0208 | MF1484_3 → UC1484_3; MF1483_3 → UC1483_3; MF1482_3 → UC1482_3; MF1485_3 → UC1485_3 |  |
| AGAJ0308 | MF0727_3 → UC0727_3; MF1127_3 → UC1127_3; MF1128_3 → UC1128_3; MF0009_3 → UC0009_3 |  |
| AGAN0108 | MF0006_2 → —; MF0725_2 → —; MF0726_2 → — | sense UC llegida: MF0006_2, MF0725_2, MF0726_2 (cap UC llegida al certificat) |
| AGAN0109 | MF0719_2 → UC0719_2; MF0720_2 → UC0720_2; MF0721_2 → UC0721_2; MF0722_2 → UC0722_2; MF0006_2 → UC0006_2 |  |
| AGAN0110 | MF1080_2 → UC1080_2; MF1122_2 → UC1122_2; MF1123_2 → UC1123_2; MF1124_2 → UC1124_2 |  |
| AGAN0111 | MF1722_2 → UC1722_2; MF1723_2 → —; MF1724_2 → UC1724_2; MF1725_2 → UC1725_2 | sense UC llegida: MF1723_2 (l'annex la dona en altres mòduls) |
| AGAN0112 | MF2132_3 → UC2132_3; MF2133_3 → UC2133_3; MF2134_3 → UC2134_3; MF2135_3 → UC2135_3; MF2136_3 → UC2136_3; MF2137_3 → UC2137_3 |  |
| AGAN0208 | MF0533_3 → UC0533_3; MF0534_3 → UC0534_3; MF0535_3 → UC0535_3; MF0536_3 → UC0536_3 |  |
| AGAN0210 | MF1136_2 → UC1136_2; MF1137_2 → UC1137_2; MF1138_3 → UC1138_3 |  |
| AGAN0211 | MF1800_2 → UC1800_2; MF1801_2 → UC1801_2; MF1802_2 → UC1802_2; MF1803_2 → UC1803_2 |  |
| AGAN0212 | MF1724_2 → UC1724_2; MF1737_3 → UC1737_3; MF1738_3 → UC1738_3; MF1739_3 → —; MF1586_3 → —; MF1740_3 → UC1740_3; MF1725_2 → UC1725_2 | sense UC llegida: MF1739_3, MF1586_3 (l'annex la dona en altres mòduls) |
| AGAN0311 | MF1495_3 → —; MF1496_3 → UC1496_3; MF1497_3 → UC1497_3; MF0536_3 → UC0536_3 | sense UC llegida: MF1495_3 (l'annex la dona en altres mòduls) |
| AGAN0312 | MF2062_2 → UC2062_2; MF2063_2 → UC2063_2; MF2064_2 → UC2064_2; MF2065_2 → UC2065_2; MF1725_2 → UC1725_2 |  |
| AGAN0411 | MF1476_2 → —; MF1477_2 → UC1477_2; MF1478_2 → UC1478_2; MF0006_2 → UC0006_2 | sense UC llegida: MF1476_2 (l'annex la dona en altres mòduls) |
| AGAN0511 | MF1489_3 → UC1489_3; MF1490_3 → UC1490_3; MF1491_3 → —; MF0536_3 → UC0536_3 | sense UC llegida: MF1491_3 (l'annex la dona en altres mòduls) |
| AGAO0108 | MF0520_1 → —; MF0521_1 → —; MF0522_1 → — | sense UC llegida: MF0520_1, MF0521_1, MF0522_1 (cap UC llegida al certificat) |
| AGAO0208 | MF0531_2 → —; MF0532_2 → —; MF0525_2 → — | sense UC llegida: MF0531_2, MF0532_2, MF0525_2 (cap UC llegida al certificat) |
| AGAO0308 | MF0007_3 → —; MF0008_3 → —; MF0009_3 → — | sense UC llegida: MF0007_3, MF0008_3, MF0009_3 (cap UC llegida al certificat) |
| AGAP0108 | MF0004_2 → —; MF0006_2 → — | sense UC llegida: MF0004_2, MF0006_2 (cap UC llegida al certificat) |
| AGAP0208 | MF0005_2 → —; MF0006_2 → — | sense UC llegida: MF0005_2, MF0006_2 (cap UC llegida al certificat) |
| AGAR0108 | MF1116_2 → UC1116_2; MF1117_2 → UC1116_2; MF1118_2 → —; MF1119_2 → UC1119_2; MF1120_2 → UC1120_2; MF1121_2 → UC1121_2 | sense UC llegida: MF1118_2 (l'annex la dona en altres mòduls) |
| AGAR0109 | MF0727_3 → UC0727_3; MF0728_3 → —; MF0729_3 → UC0729_3; MF0730_3 → UC0730_3 | sense UC llegida: MF0728_3 (l'annex la dona en altres mòduls) |
| AGAR0110 | MF1486_3 → UC1486_3; MF1487_3 → UC1487_3; MF1488_3 → —; MF0730_3 → UC0730_3 | sense UC llegida: MF1488_3 (l'annex la dona en altres mòduls) |
| AGAR0111 | MF1472_2 → UC1472_2; MF1473_2 → UC1473_2; MF1474_2 → UC1474_2; MF1475_2 → UC1475_2; MF1121_2 → UC1121_2 |  |
| AGAR0208 | MF1125_2 → UC1125_2; MF1126_2 → UC1126_2; MF1121_2 → UC1121_2 |  |
| AGAR0209 | MF1290_1 → UC1290_1; MF1291_1 → UC1291_1; MF1292_1 → UC1292_1 |  |
| AGAR0211 | MF1486_3 → —; MF1498_3 → UC1498_3; MF1499_3 → UC1499_3; MF1500_3 → UC1500_3; MF1501_3 → UC1501_3; MF0730_3 → UC0730_3 | sense UC llegida: MF1486_3 (l'annex la dona en altres mòduls) |
| AGAR0309 | MF1293_1 → UC1293_1; MF1294_1 → UC1294_1; MF1295_1 → UC1295_1 |  |
| AGAU0108 | MF0717_2 → —; MF0526_2 → —; MF0718_2 → — | sense UC llegida: MF0717_2, MF0526_2, MF0718_2 (cap UC llegida al certificat) |
| AGAU0110 | MF1479_2 → UC1479_2; MF1480_2 → UC1480_2; MF1481_2 → —; MF0525_2 → UC0525_2; MF0526_2 → UC0526_2 | sense UC llegida: MF1481_2 (l'annex la dona en altres mòduls) |
| AGAU0111 | MF1804_2 → UC1804_2; MF1805_2 → UC1805_2; MF1806_2 → UC1806_2; MF1807_2 → UC1807_2; MF1808_2 → UC1808_2; MF1809_2 → UC1809_2 |  |
| AGAU0112 | MF1810_2 → UC1810_2; MF1811_2 → UC1811_2; MF1812_2 → UC1812_2; MF1813_2 → UC1813_2; MF0525_2 → UC0525_2; MF0526_2 → UC0526_2 |  |
| AGAU0208 | MF1129_3 → UC1129_3; MF1130_3 → UC1130_3; MF1131_3 → UC1131_3; MF1132_3 → UC1132_3 |  |
| AGAU0210 | MF1492_3 → UC1492_3; MF1493_3 → UC1493_3; MF1494_3 → —; MF1132_3 → — | sense UC llegida: MF1494_3, MF1132_3 (l'annex la dona en altres mòduls) |
| AGAU0211 | MF1814_3 → UC1814_3; MF1815_3 → UC1815_3; MF1816_3 → —; MF1817_3 → UC1817_3; MF1132_3 → UC1132_3 | sense UC llegida: MF1816_3 (l'annex la dona en altres mòduls) |
| AGAX0108 | MF0712_1 → —; MF0713_1 → —; MF0714_1 → —; MF0715_1 → — | sense UC llegida: MF0712_1, MF0713_1, MF0714_1, MF0715_1 (cap UC llegida al certificat) |
| AGAX0208 | MF0517_1 → —; MF0518_1 → —; MF0519_1 → — | sense UC llegida: MF0517_1, MF0518_1, MF0519_1 (cap UC llegida al certificat) |
| ARGA0110 | MF0687_2 → UC0687_2; MF0688_2 → UC0688_2; MF0689_2 → UC0689_2; MF0690_2 → UC0690_2 |  |
| ARGA0111 | MF0687_2 → —; MF0924_2 → —; MF0925_2 → UC0925_2 | sense UC llegida: MF0687_2, MF0924_2 (l'annex la dona en altres mòduls) |
| ARGA0112 | MF2224_3 → UC2224_3; MF2225_3 → UC2225_3; MF2226_3 → UC2226_3; MF2227_3 → UC2227_3; MF2228_3 → UC2228_3; MF2229_3 → UC2229_3 |  |
| ARGA0211 | MF1352_3 → UC1352_3; MF1353_3 → —; MF1354_3 → UC1354_3; MF1355_3 → UC1355_3; MF1356_3 → UC1356_3 | sense UC llegida: MF1353_3 (l'annex la dona en altres mòduls) |
| ARGA0311 | MF0687_2 → —; MF2101_2 → UC2101_2; MF2102_2 → UC2102_2; MF2103_2 → UC2103_2 | sense UC llegida: MF0687_2 (l'annex la dona en altres mòduls) |
| ARGC0109 | MF0200_2 → UC0200_2; MF0691_2 → UC0691_2; MF0692_2 → UC0692_2; MF0693_2 → UC0693_2 |  |
| ARGC0110 | MF0200_2 → UC0200_2; MF0691_2 → UC0691_2; MF1350_2 → UC1350_2; MF1351_2 → UC1351_2 |  |
| ARGC0112 | MF1669_3 → —; MF1670_3 → —; MF1671_3 → —; MF1672_3 → —; MF1673_3 → — | sense UC llegida: MF1669_3, MF1670_3, MF1671_3, MF1672_3, MF1673_3 (cap UC llegida al certificat) |
| ARGC0209 | MF0200_2 → UC0200_2; MF0691_2 → UC0691_2; MF0926_2 → UC0926_2; MF0927_2 → UC0927_2 |  |
| ARGG0110 | MF0696_3 → UC0696_3; MF0697_3 → UC0697_3; MF0698_3 → UC0698_3; MF0699_3 → UC0699_3 |  |
| ARGG0112 | MF2220_3 → UC2220_3; MF2221_3 → UC2221_3; MF2222_3 → UC2222_3; MF2223_3 → UC2223_3 |  |
| ARGG0212 | MF2230_3 → UC2230_3; MF2231_3 → UC2231_3; MF2232_3 → —; MF2233_3 → UC2233_3; MF2234_3 → UC2234_2; MF2229_3 → — | sense UC llegida: MF2232_3, MF2229_3 (l'annex la dona en altres mòduls) |
| ARGI0109 | MF0200_2 → UC0200_2; MF0201_2 → UC0201_2; MF0202_2 → UC0202_2; MF0203_2 → UC0203_2 |  |
| ARGI0110 | MF0200_2 → UC0200_2; MF0201_2 → UC0201_2; MF1344_2 → UC1344_2; MF1345_2 → UC1345_2 |  |
| ARGI0112 | MF1669_3 → —; MF1670_3 → UC1670_3; MF1674_3 → —; MF1675_3 → —; MF1676_3 → —; MF1677_3 → — | sense UC llegida: MF1669_3, MF1674_3, MF1675_3, MF1676_3, MF1677_3 (l'annex la dona en altres mòduls) |
| ARGI0209 | MF0200_2 → —; MF0482_2 → UC0482_2; MF0483_2 → UC0483_2 | sense UC llegida: MF0200_2 (l'annex la dona en altres mòduls) |
| ARGI0210 | MF0200_2 → UC0200_2; MF0201_2 → UC0201_2; MF1346_2 → UC1346_2; MF1347_2 → UC1347_2 |  |
| ARGI0309 | MF1322_1 → —; MF1323_1 → UC1323_1; MF1324_1 → UC1324_1 | sense UC llegida: MF1322_1 (l'annex la dona en altres mòduls) |
| ARGI0310 | — | annex escanejat; bc_loe.json (deduït): UC0200_2, UC0201_2, UC1348_2, UC1349_1 |
| ARGN0109 | MF0204_3 → UC0204_3; MF0205_3 → UC0205_3; MF0206_3 → UC0205_3 |  |
| ARGN0110 | MF0935_3 → UC0935_3; MF0936_3 → UC0936_3; MF0937_3 → UC0937_3; MF0938_3 → UC0938_3 |  |
| ARGN0210 | MF0931_3 → UC0931_3; MF0932_3 → UC0932_3; MF0933_3 → UC0933_3; MF0934_3 → UC0934_3 |  |
| ARGP0110 | MF0200_2 → UC0200_2; MF0928_2 → UC0928_2; MF0929_2 → UC0929_2; MF0930_2 → UC0930_2 |  |
| ARGP0112 | MF1669_3 → UC1669_3; MF1670_3 → —; MF1674_3 → —; MF1678_3 → —; MF1679_3 → —; MF1680_3 → UC1680_3 | sense UC llegida: MF1670_3, MF1674_3, MF1678_3, MF1679_3 (l'annex la dona en altres mòduls) |
| ARGP0210 | MF0200_2 → UC0200_2; MF0920_2 → UC0920_2; MF0921_2 → UC0921_2; MF0922_2 → —; MF0923_2 → — | sense UC llegida: MF0922_2, MF0923_2 (l'annex la dona en altres mòduls) |
| ARGT0109 | MF0200_2 → —; MF0694_2 → UC0694_2; MF0695_2 → UC0695_2 | sense UC llegida: MF0200_2 (l'annex la dona en altres mòduls) |
| ARGT0111 | MF2138_1 → —; MF2139_1 → —; MF1668_1 → — | sense UC llegida: MF2138_1, MF2139_1, MF1668_1 (cap UC llegida al certificat) |
| ARGT0112 | MF1669_3 → —; MF1670_3 → —; MF1681_3 → —; MF1682_3 → —; MF1683_3 → — | sense UC llegida: MF1669_3, MF1670_3, MF1681_3, MF1682_3, MF1683_3 (cap UC llegida al certificat) |
| ARGT0211 | MF1666_1 → UC1666_1; MF1667_1 → UC1667_1; MF1668_1 → —; MF0432_1 → UC0432_1 | sense UC llegida: MF1668_1 (l'annex la dona en altres mòduls) |
| ARGT0311 | MF1335_2 → UC1335_2; MF1336_2 → UC1336_2; MF1337_2 → UC1337_2; MF1338_2 → UC1338_2 |  |
| ARGT0411 | MF0200_2 → UC0200_2; MF1335_2 → UC1335_2; MF1339_2 → UC1339_2; MF1340_2 → UC1340_2; MF1341_2 → UC1341_2; MF1342_2 → UC1342_2; MF1343_2 → UC1343_2 |  |
| ARTA0111 | MF1698_2 → —; MF1699_2 → UC1699_2; MF1700_2 → UC1700_2; MF1690_2 → UC1690_2 | sense UC llegida: MF1698_2 (l'annex la dona en altres mòduls) |
| ARTA0112 | MF2244_2 → —; MF2245_2 → —; MF2246_2 → UC2246_2; MF2247_2 → —; MF1690_2 → — | sense UC llegida: MF2244_2, MF2245_2, MF2247_2, MF1690_2 (l'annex la dona en altres mòduls) |
| ARTB0111 | MF2041_2 → —; MF2042_2 → UC2042_2; MF2043_2 → UC2043_2; MF2044_2 → UC2044_2; MF1690_2 → UC1690_2 | sense UC llegida: MF2041_2 (l'annex la dona en altres mòduls) |
| ARTB0112 | MF2115_2 → UC2115_2; MF2116_2 → UC2116_2; MF1690_2 → UC1690_2 |  |
| ARTB0211 | MF2045_2 → UC2045_2; MF2046_2 → UC2046_2; MF2047_2 → UC2047_2; MF1690_2 → UC1690_2 |  |
| ARTG0112 | MF2107_2 → UC2107_2; MF2108_2 → —; MF2112_2 → UC2112_2; MF2113_2 → UC2113_2; MF2114_2 → UC2114_2 | sense UC llegida: MF2108_2 (l'annex la dona en altres mòduls) |
| ARTG0212 | MF2107_2 → UC2107_2; MF2108_2 → UC2108_2; MF2109_2 → UC2109_2; MF2110_2 → UC2110_2; MF2111_2 → UC2111_2 |  |
| ARTG0312 | MF2122_3 → UC2122_3; MF2123_3 → UC2123_3; MF2124_3 → UC2124_3; MF2125_3 → UC2125_3; MF2126_3 → —; MF1690_2 → — | sense UC llegida: MF2126_3, MF1690_2 (l'annex la dona en altres mòduls) |
| ARTG0412 | MF2117_3 → UC2117_3; MF2118_3 → UC2118_3; MF2119_3 → UC2119_3; MF2120_3 → —; MF2121_3 → UC2121_3; MF1690_2 → — | sense UC llegida: MF2120_3, MF1690_2 (l'annex la dona en altres mòduls) |
| ARTG0512 | MF2117_3 → UC2117_3; MF2118_3 → —; MF2119_3 → UC2119_3; MF2127_3 → UC0217_3; MF2128_3 → UC2128_3; MF2129_3 → UC2129_3; MF1690_2 → UC1690_2 | sense UC llegida: MF2118_3 (l'annex la dona en altres mòduls) |
| ARTN0109 | — | sense estructura (els MF de l'annex no quadren amb bc_loe.json); bc_loe.json (deduït): UC1690_2, UC1694_2, UC1695_2, UC1696_2, UC1697_2 |
| ARTN0110 | MF1684_1 → UC1684_1; MF1685_1 → UC1685_1 |  |
| ARTN0111 | MF1715_3 → UC1715_3; MF1716_3 → UC1716_3; MF1717_2 → UC1717_2; MF1718_2 → UC1718_2 |  |
| ARTN0209 | MF1686_2 → —; MF1687_2 → UC1687_2; MF1688_2 → UC1688_2; MF1689_2 → UC1689_2; MF1690_2 → UC1690_2 | sense UC llegida: MF1686_2 (l'annex la dona en altres mòduls) |
| ARTN0210 | MF1691_2 → UC1691_2; MF1692_2 → UC1692_2; MF1693_2 → UC1693_2; MF1690_2 → UC1690_2 |  |
| ARTN0309 | MF1694_2 → —; MF1702_2 → UC1702_2; MF1703_2 → UC1703_2; MF1704_2 → UC1704_2; MF1705_2 → UC1705_2; MF1690_2 → UC1690_2 | sense UC llegida: MF1694_2 (l'annex la dona en altres mòduls) |
| ARTR0112 | MF2130_3 → UC2130_3; MF2131_3 → UC2131_3 |  |
| ARTU0110 | MF1711_3 → UC1711_3; MF1712_3 → UC1712_3; MF1713_3 → UC1713_3; MF1714_3 → UC1714_3 |  |
| ARTU0111 | MF1711_3 → —; MF1719_3 → UC1719_3; MF1720_3 → UC1720_3; MF1721_3 → UC1721_3 | sense UC llegida: MF1711_3 (l'annex la dona en altres mòduls) |
| ARTU0112 | MF1706_3 → UC1706_3; MF1707_3 → UC1707_3; MF1708_3 → UC1708_3; MF1709_3 → UC1709_3; MF1710_3 → UC1710_3 |  |
| ARTU0212 | MF2248_3 → UC2248_3; MF2249_3 → —; MF2250_3 → — | sense UC llegida: MF2249_3, MF2250_3 (l'annex la dona en altres mòduls) |
| COML0109 | MF0247_3 → UC0247_3; MF0248_3 → UC0248_3; MF1006_2 → UC1006_2 |  |
| COML0110 | MF1325_1 → UC1325_1; MF1326_1 → UC1326_1; MF0432_1 → UC0432_1 |  |
| COML0111 | MF2059_3 → —; MF2060_3 → UC2060_3; MF2061_3 → UC2061_3; MF1464_2 → UC1464_2 | sense UC llegida: MF2059_3 (l'annex la dona en altres mòduls) |
| COML0121_1 | — | annex sense PDF (404); bc_loe.json (deduït): — |
| COML0209 | MF1012_3 → UC1012_3; MF1013_3 → UC1013_3; MF1005_3 → UC1005_3; MF1006_2 → UC1006_2 |  |
| COML0210 | MF1003_3 → UC1003_3; MF1004_3 → UC1004_3; MF1005_3 → UC1005_3; MF1006_2 → UC1006_2 |  |
| COML0211 | MF2182_3 → UC2182_3; MF2183_3 → —; MF2061_3 → UC2061_3; MF2184_3 → —; MF1006_2 → UC1006_2 | sense UC llegida: MF2183_3, MF2184_3 (l'annex la dona en altres mòduls) |
| COML0309 | MF1014_3 → UC1014_3; MF1015_2 → UC1015_2; MF1005_3 → UC1005_3 |  |
| COMM0110 | MF1007_3 → UC1007_3; MF1008_3 → UC1008_3; MF1009_3 → —; MF1010_3 → UC1010_3; MF1011_3 → UC1011_3 | sense UC llegida: MF1009_3 (l'annex la dona en altres mòduls) |
| COMM0111 | MF0993_3 → UC0993_3; MF0994_3 → —; MF0995_2 → UC0995_2; MF0997_3 → UC0997_3 | sense UC llegida: MF0994_3 (l'annex la dona en altres mòduls) |
| COMM0112 | MF1007_3 → UC1007_3; MF2185_3 → —; MF2186_3 → UC2186_3; MF2187_3 → UC2187_3; MF2188_3 → UC2188_3; MF2189_3 → UC2189_3; MF1002_2 → UC1002_2 | sense UC llegida: MF2185_3 (l'annex la dona en altres mòduls) |
| COMP0108 | MF0501_3 → —; MF0502_3 → —; MF0503_3 → —; MF0504_3 → — | sense UC llegida: MF0501_3, MF0502_3, MF0503_3, MF0504_3 (cap UC llegida al certificat) |
| COMT0110 | MF0241_2 → UC0241_2; MF0245_3 → UC0245_3; MF0246_3 → UC0246_3; MF1002_2 → UC1002_2 |  |
| COMT0111 | MF0810_3 → UC0810_3; MF0811_2 → UC0811_2; MF1701_3 → —; MF1001_3 → UC1001_3; MF1002_2 → UC1002_2 | sense UC llegida: MF1701_3 (l'annex la dona en altres mòduls) |
| COMT0112 | MF2104_2 → UC2104_2; MF2105_2 → UC2105_2; MF2106_2 → UC2106_2; MF0239_2 → UC0239_2; MF1792_2 → UC1792_2 |  |
| COMT0210 | MF0242_3 → UC0242_3; MF0243_3 → UC0243_3; MF0244_3 → —; MF1010_3 → UC1010_3 | sense UC llegida: MF0244_3 (l'annex la dona en altres mòduls) |
| COMT0211 | MF1327_1 → —; MF1326_1 → UC1326_1; MF1328_1 → UC1328_1; MF1329_1 → UC1329_1 | sense UC llegida: MF1327_1 (l'annex la dona en altres mòduls) |
| COMT0311 | MF0246_3 → UC0246_3; MF0998_3 → UC0998_3; MF0999_3 → UC0999_3 |  |
| COMT0411 | — | sense estructura (els MF de l'annex no quadren amb bc_loe.json); bc_loe.json (deduït): UC0239_2, UC0503_3, UC1000_3, UC1001_3, UC1002_2 |
| COMV0108 | MF0239_2 → —; MF0240_2 → —; MF0241_2 → —; MF1002_2 → — | sense UC llegida: MF0239_2, MF0240_2, MF0241_2, MF1002_2 (cap UC llegida al certificat) |
| ELEE0108 | MF0818_1 → UC0818_1; MF0819_1 → UC0819_1 |  |
| ELEE0109 | MF0820_2 → UC0820_2; MF0821_2 → UC0821_2; MF0822_2 → UC0822_2; MF0823_2 → UC0823_2; MF0824_2 → UC0824_2; MF0825_2 → UC0825_2 |  |
| ELEE0110 | MF0829_3 → —; MF0830_3 → UC0830_3 | sense UC llegida: MF0829_3 (l'annex la dona en altres mòduls) |
| ELEE0209 | MF1177_2 → —; MF1178_2 → UC1178_2; MF1179_2 → UC1179_2 | sense UC llegida: MF1177_2 (l'annex la dona en altres mòduls) |
| ELEE0210 | MF0831_3 → UC0831_3; MF0832_3 → UC0832_3; MF0833_3 → UC0833_3; MF0834_3 → UC0834_3 |  |
| ELEE0310 | MF1180_3 → UC1180_3; MF1181_3 → UC1181_3; MF1182_3 → UC1180_3; MF1183_3 → — | sense UC llegida: MF1183_3 (l'annex la dona en altres mòduls) |
| ELEE0410 | MF1188_3 → UC1188_3; MF1189_3 → UC1189_3; MF1190_3 → UC1190_3 |  |
| ELEE0510 | MF1191_3 → UC1191_3; MF1192_3 → UC1192_3; MF1193_3 → UC1193_3 |  |
| ELEE0610 | MF1275_3 → UC1275_3; MF1276_3 → —; MF1277_3 → UC1277_3 | sense UC llegida: MF1276_3 (l'annex la dona en altres mòduls) |
| ELEM0110 | MF1568_3 → UC1568_3; MF1569_3 → UC1569_3; MF1570_3 → UC1570_3 |  |
| ELEM0111 | MF1818_2 → UC1818_2; MF1819_2 → UC1819_2 |  |
| ELEM0210 | MF1575_3 → UC1575_3; MF1576_3 → UC1576_3; MF1577_3 → UC1577_3 |  |
| ELEM0211 | MF1820_3 → UC1820_3; MF1821_3 → UC1821_3; MF1822_3 → UC1822_3 |  |
| ELEM0311 | MF1978_2 → UC1978_2; MF1979_2 → UC1979_2 |  |
| ELEM0411 | MF1975_2 → UC1975_2; MF1976_2 → UC1976_2; MF1977_2 → UC1977_2 |  |
| ELEM0511 | MF1980_3 → UC1980_3; MF1981_3 → UC1981_3; MF1982_3 → UC1982_3 |  |
| ELEQ0108 | MF1269_2 → UC1269_2; MF1270_2 → UC1270_2 |  |
| ELEQ0111 | MF1559_1 → UC1559_1; MF1560_1 → —; MF1561_1 → UC1561_1 | sense UC llegida: MF1560_1 (l'annex la dona en altres mòduls) |
| ELEQ0208 | MF1271_3 → UC1271_3; MF1272_3 → UC1272_3; MF1273_3 → UC1273_3; MF1274_3 → UC1274_2 |  |
| ELEQ0211 | MF0119_2 → UC0119_2; MF0118_2 → UC0118_2 |  |
| ELEQ0311 | MF1823_3 → UC1823_3; MF1824_3 → UC1824_3; MF1825_3 → UC1825_3; MF1826_3 → UC1826_3 |  |
| ELES0108 | MF0120_2 → UC0120_2; MF0121_2 → UC0121_2 |  |
| ELES0109 | MF0597_2 → UC0597_2; MF0598_2 → UC0598_2 |  |
| ELES0110 | MF0826_3 → UC0826_3; MF0827_3 → UC0827_3; MF0828_3 → UC0828_3 |  |
| ELES0111 | MF1562_2 → UC1562_2; MF1563_2 → UC1563_2; MF1564_2 → UC1564_2; MF1565_2 → UC1565_2 |  |
| ELES0208 | MF0816_1 → UC0816_1; MF0817_1 → UC0817_1 |  |
| ELES0209 | MF0599_2 → UC0599_2; MF0600_2 → UC0600_2 |  |
| ELES0210 | MF1184_3 → UC1184_3; MF1185_3 → UC1185_3; MF1186_3 → UC1186_3; MF1187_3 → UC1187_3 |  |
| ELES0211 | MF1566_2 → UC1566_2; MF1567_2 → UC1567_2 |  |
| ELES0311 | MF1578_3 → UC1578_3; MF1579_3 → UC1579_3; MF1580_3 → UC1564_2; MF1581_3 → UC1581_3 |  |
| ELES0411 | MF1571_3 → UC1571_3; MF1572_3 → UC1572_3; MF1573_3 → UC1573_3; MF1574_3 → UC1574_3 |  |
| ENAA0109 | MF0838_3 → UC0838_3; MF0839_3 → UC0839_3; MF0840_3 → UC0840_3; MF0841_3 → — | sense UC llegida: MF0841_3 (l'annex la dona en altres mòduls) |
| ENAA0112 | MF2204_3 → UC2204_3; MF2205_3 → UC2205_3; MF2206_3 → UC2206_3; MF2207_3 → UC2207_3; MF1196_3 → —; MF2208_3 → — | sense UC llegida: MF1196_3, MF2208_3 (l'annex la dona en altres mòduls) |
| ENAC0108 | MF1194_3 → —; MF1195_3 → UC1195_3; MF1196_3 → UC1196_3; MF0842_3 → UC0842_3; MF1197_3 → UC1197_3 | sense UC llegida: MF1194_3 (l'annex la dona en altres mòduls) |
| ENAE0108 | MF0835_2 → —; MF0836_2 → —; MF0837_2 → — | sense UC llegida: MF0835_2, MF0836_2, MF0837_2 (cap UC llegida al certificat) |
| ENAE0111 | MF0620_1 → UC0620_1; MF2050_1 → UC2050_1; MF2051_1 → UC2051_1; MF2052_1 → UC2052_1 |  |
| ENAE0208 | MF0601_2 → UC0601_2; MF0602_2 → UC0602_2; MF0603_2 → UC0603_2; MF0604_2 → UC0604_2; MF0605_2 → UC0605_2 |  |
| ENAE0308 | MF0842_3 → UC0842_3; MF0846_3 → UC0846_3; MF0847_3 → UC0847_3; MF0848_3 → UC0848_3 |  |
| ENAE0408 | MF0615_3 → UC0615_3; MF0616_3 → UC0616_3; MF0617_3 → UC0617_3; MF0618_2 → UC0618_2; MF0619_2 → UC0619_2 |  |
| ENAE0508 | MF0842_3 → UC0842_3; MF0843_3 → UC0843_3; MF0844_3 → UC0844_3; MF0845_3 → UC0845_3 |  |
| ENAL0108 | MF1198_3 → UC1198_3; MF1199_3 → UC1199_3; MF1200_3 → UC1200_3; MF1201_2 → UC1201_2 |  |
| ENAL0110 | MF1527_3 → UC1527_3; MF1528_3 → UC1528_3; MF1529_2 → UC1529_2; MF1200_3 → UC1200_3; MF1530_2 → UC1530_2 |  |
| ENAL0210 | MF1531_3 → UC1531_3; MF1532_3 → —; MF1533_2 → UC1533_2; MF1530_2 → UC1530_2 | sense UC llegida: MF1532_3 (l'annex la dona en altres mòduls) |
| ENAS0108 | MF0610_2 → UC0610_2; MF0611_2 → UC0611_2; MF0612_2 → UC0612_2; MF0613_2 → UC0613_2; MF0614_2 → UC0614_2 |  |
| ENAS0110 | MF1522_2 → UC1522_2; MF1523_2 → UC1523_2; MF1524_2 → UC1524_2; MF1525_2 → UC1525_2; MF1526_2 → UC1526_2 |  |
| ENAS0208 | MF1202_3 → UC1202_3; MF1203_3 → UC1203_3; MF1204_3 → UC1204_3; MF1205_3 → UC1205_3; MF1206_3 → UC1206_3 |  |
| ENAT0108 | MF0606_2 → —; MF0607_2 → —; MF0608_2 → —; MF0609_2 → — | sense UC llegida: MF0606_2, MF0607_2, MF0608_2, MF0609_2 (cap UC llegida al certificat) |
| EOCB0108 | MF0869_1 → UC0869_1; MF0142_1 → UC0142_1; MF0143_2 → UC0143_2; MF0141_2 → — | sense UC llegida: MF0141_2 (l'annex la dona en altres mòduls) |
| EOCB0109 | MF0276_1 → UC0276_1; MF0869_1 → UC0869_1; MF0871_1 → UC0871_1; MF0872_1 → —; MF0873_1 → — | sense UC llegida: MF0872_1, MF0873_1 (l'annex la dona en altres mòduls) |
| EOCB0110 | MF0871_1 → UC0871_1; MF0873_1 → UC0873_1; MF1933_2 → —; MF1934_2 → UC1934_2; MF1935_2 → —; MF1360_2 → UC1360_2 | sense UC llegida: MF1933_2, MF1935_2 (l'annex la dona en altres mòduls) |
| EOCB0111 | MF0869_1 → UC0869_1; MF0870_1 → UC0870_1; MF1908_2 → UC1908_2; MF1909_2 → UC1909_2; MF1910_2 → —; MF1911_2 → UC1911_2; MF1360_2 → UC1360_2 | sense UC llegida: MF1910_2 (l'annex la dona en altres mòduls) |
| EOCB0208 | MF0276_1 → UC0276_1; MF0869_1 → UC0869_1; MF0142_1 → UC0142_1; MF0870_1 → UC0870_1 |  |
| EOCB0209 | MF0276_1 → UC0276_1; MF0869_1 → UC0869_1; MF0871_1 → UC0871_1; MF1320_1 → —; MF1321_1 → — | sense UC llegida: MF1320_1, MF1321_1 (l'annex la dona en altres mòduls) |
| EOCB0210 | MF0869_1 → UC0869_1; MF0871_1 → UC0871_1; MF0872_1 → —; MF1938_2 → UC1938_2; MF1939_2 → UC1939_2; MF1940_2 → UC1940_2; MF1941_2 → UC1941_2; MF1360_2 → UC1360_2 | sense UC llegida: MF0872_1 (l'annex la dona en altres mòduls) |
| EOCB0211 | MF0869_1 → UC0869_1; MF1321_1 → —; MF1929_2 → UC1929_2; MF1930_2 → UC1930_2; MF1931_2 → UC1931_2; MF1932_2 → UC1932_2; MF1360_2 → UC1360_2 | sense UC llegida: MF1321_1 (l'annex la dona en altres mòduls) |
| EOCB0310 | MF0869_1 → UC0869_1; MF0871_1 → UC0871_1; MF1320_1 → —; MF1938_2 → UC1938_2; MF1942_2 → UC1942_2; MF1943_2 → —; MF1941_2 → UC1941_2; MF1360_2 → UC1360_2 | sense UC llegida: MF1320_1, MF1943_2 (l'annex la dona en altres mòduls) |
| EOCB0311 | MF0871_1 → UC0871_1; MF0873_1 → —; MF1936_2 → —; MF1937_2 → UC1937_2; MF1935_2 → UC1935_2; MF1360_2 → UC1360_2 | sense UC llegida: MF0873_1, MF1936_2 (l'annex la dona en altres mòduls) |
| EOCE0109 | MF0877_3 → UC0877_3; MF0878_3 → UC0878_3; MF0879_3 → UC0879_3 |  |
| EOCE0111 | MF1904_1 → UC1904_1; MF1905_2 → UC1905_2; MF0637_1 → UC0637_1; MF1906_2 → UC1906_2; MF1907_2 → —; MF1360_2 → UC1360_2 | sense UC llegida: MF1907_2 (l'annex la dona en altres mòduls) |
| EOCE0211 | MF0278_1 → UC0278_1; MF1912_2 → UC1912_2; MF1913_2 → UC1913_2; MF1914_2 → UC1914_2; MF1915_2 → UC1915_2; MF1916_2 → UC1916_2; MF1360_2 → — | sense UC llegida: MF1360_2 (l'annex la dona en altres mòduls) |
| EOCH0108 | — | annex escanejat; bc_loe.json (deduït): UC0276_1, UC0277_1, UC0278_1, UC0869_1 |
| EOCJ0109 | MF1926_1 → UC1926_1; MF1927_2 → UC1927_2; MF1928_2 → UC1928_2; MF1360_2 → UC1360_2 |  |
| EOCJ0110 | MF1903_1 → UC1903_1; MF1920_2 → UC1920_2; MF1921_2 → UC1921_2; MF1922_2 → UC1922_2; MF1923_2 → UC1923_2; MF1360_2 → UC1360_2 |  |
| EOCJ0111 | MF0869_1 → UC0869_1; MF1917_2 → UC1917_2; MF1918_2 → UC1918_2; MF1919_2 → UC1919_2; MF1911_2 → UC1911_2; MF1360_2 → UC1360_2 |  |
| EOCJ0211 | MF0871_1 → UC0871_1; MF1902_1 → UC1902_1; MF1924_2 → UC1924_2; MF1925_2 → UC1925_2; MF1360_2 → UC1360_2 |  |
| EOCJ0311 | MF0276_1 → UC0276_1; MF0871_1 → UC0871_1; MF1902_1 → UC1902_1; MF1903_1 → UC1903_1 |  |
| EOCO0108 | MF0638_3 → UC0638_3; MF0639_3 → UC0639_3; MF0640_3 → UC0640_3 |  |
| EOCO0109 | MF0874_3 → UC0874_3; MF0875_3 → UC0875_3; MF0876_3 → UC0876_3 |  |
| EOCO0112 | MF2140_3 → UC2140_3; MF2141_3 → UC2141_3; MF2147_3 → UC2147_3; MF2148_3 → UC2148_3; MF2149_3 → UC2149_3; MF2146_3 → UC2146_3; MF2150_3 → UC2150_3; MF1360_2 → UC1360_3 |  |
| EOCO0208 | MF0638_3 → UC0638_3; MF0641_3 → UC0641_3; MF0642_3 → UC0642_3 |  |
| EOCO0212 | MF2140_3 → UC2140_3; MF2141_3 → UC2141_3; MF2142_3 → UC2142_3; MF2143_3 → UC2143_3; MF2144_3 → UC2144_3; MF2145_3 → —; MF2146_3 → UC2146_3; MF1360_2 → UC1360_3 | sense UC llegida: MF2145_3 (l'annex la dona en altres mòduls) |
| FMEA0111 | MF1850_2 → UC1850_2; MF1851_2 → UC1851_2; MF1852_2 → UC1852_2 |  |
| FMEA0211 | — | sense estructura (els MF de l'annex no quadren amb bc_loe.json); bc_loe.json (deduït): UC1845_2, UC1846_2, UC1847_2, UC1848_2, UC1849_2 |
| FMEC0108 | MF1142_2 → UC1142_2; MF1143_2 → UC1143_2; MF1144_2 → UC1144_2 |  |
| FMEC0109 | MF1151_3 → UC1151_3; MF1152_3 → UC1152_3; MF1153_3 → UC1153_3; MF0592_3 → UC0592_3 |  |
| FMEC0119_2 | — | annex sense PDF (404); bc_loe.json (deduït): — |
| FMEC0208 | MF1145_3 → UC1145_3; MF1146_3 → UC1146_3; MF1147_3 → —; MF1148_3 → UC1148_3 | sense UC llegida: MF1147_3 (l'annex la dona en altres mòduls) |
| FMEC0209 | MF1149_3 → —; MF1150_3 → UC1150_3; MF1148_3 → UC1148_3 | sense UC llegida: MF1149_3 (l'annex la dona en altres mòduls) |
| FMEC0219_2 | — | annex sense PDF (404); bc_loe.json (deduït): — |
| FMEC0309 | MF0812_3 → —; MF0813_3 → UC0813_3; MF0814_3 → UC0814_3; MF0815_3 → UC0815_3 | sense UC llegida: MF0812_3 (l'annex la dona en altres mòduls) |
| FMEC0319_2 | — | annex sense PDF (404); bc_loe.json (deduït): — |
| FMEE0108 | MF0087_1 → UC0087_1; MF0088_1 → — | sense UC llegida: MF0088_1 (l'annex la dona en altres mòduls) |
| FMEE0208 | MF1263_2 → UC1263_2; MF1264_2 → UC1264_2; MF1265_2 → UC1265_2 |  |
| FMEE0308 | MF0105_3 → UC0105_3; MF0106_3 → UC0106_3; MF0107_3 → — | sense UC llegida: MF0107_3 (l'annex la dona en altres mòduls) |
| FMEF0108 | MF0586_2 → —; MF0587_2 → — | sense UC llegida: MF0586_2, MF0587_2 (cap UC llegida al certificat) |
| FMEF0208 | MF0588_2 → —; MF0587_2 → — | sense UC llegida: MF0588_2, MF0587_2 (cap UC llegida al certificat) |
| FMEF0308 | MF0589_3 → —; MF0590_3 → —; MF0591_3 → —; MF0592_3 → — | sense UC llegida: MF0589_3, MF0590_3, MF0591_3, MF0592_3 (cap UC llegida al certificat) |
| FMEH0109 | MF0089_2 → UC0089_2; MF0090_2 → UC0090_2; MF0091_2 → — | sense UC llegida: MF0091_2 (l'annex la dona en altres mòduls) |
| FMEH0110 | MF1266_2 → UC1266_2; MF0104_2 → UC0104_2 |  |
| FMEH0209 | MF0095_2 → UC0095_2; MF0096_2 → UC0096_2; MF0097_2 → UC0097_2 |  |
| FMEH0309 | — | sense estructura (els MF de l'annex no quadren amb bc_loe.json); bc_loe.json (deduït): UC0102_2, UC0103_2, UC0104_2 |
| FMEH0409 | MF0092_2 → —; MF0093_2 → UC0093_2; MF0094_2 → — | sense UC llegida: MF0092_2, MF0094_2 (l'annex la dona en altres mòduls) |
| FMEM0109 | MF1267_3 → UC1267_3; MF1268_3 → UC1268_3 |  |
| FMEM0111 | MF2159_3 → —; MF2160_3 → UC2160_3; MF2161_3 → UC2161_3; MF2162_3 → UC2162_3; MF2163_3 → UC2163_3 | sense UC llegida: MF2159_3 (l'annex la dona en altres mòduls) |
| FMEM0209 | MF0593_3 → UC0593_3; MF0594_3 → —; MF0595_3 → UC0595_3; MF0596_3 → UC0596_3; MF0591_3 → UC0591_3; MF0592_3 → UC0592_3 | sense UC llegida: MF0594_3 (l'annex la dona en altres mòduls) |
| FMEM0211 | MF2164_3 → UC2164_3; MF2165_3 → UC2165_3; MF2166_3 → —; MF2167_3 → UC2167_3 | sense UC llegida: MF2166_3 (l'annex la dona en altres mòduls) |
| FMEM0309 | MF0108_3 → UC0108_3; MF0109_3 → UC0109_3; MF0110_3 → — | sense UC llegida: MF0110_3 (l'annex la dona en altres mòduls) |
| FMEM0311 | MF2155_3 → UC2155_3; MF2156_3 → —; MF2157_3 → UC2157_3; MF2158_3 → — | sense UC llegida: MF2156_3, MF2158_3 (l'annex la dona en altres mòduls) |
| FMEM0409 | MF0111_3 → UC0111_3; MF0112_3 → UC0112_3; MF0113_3 → — | sense UC llegida: MF0113_3 (l'annex la dona en altres mòduls) |
| FMEM0411 | MF2151_3 → UC2151_3; MF2152_3 → —; MF2153_3 → UC2153_3; MF2154_3 → — | sense UC llegida: MF2152_3, MF2154_3 (l'annex la dona en altres mòduls) |
| HOTA0108 | MF0706_1 → —; MF0707_1 → —; MF0708_1 → — | sense UC llegida: MF0706_1, MF0707_1, MF0708_1 (cap UC llegida al certificat) |
| HOTA0208 | MF1067_3 → —; MF1068_3 → —; MF0265_3 → — | sense UC llegida: MF1067_3, MF1068_3, MF0265_3 (cap UC llegida al certificat) |
| HOTA0308 | MF0263_3 → —; MF0264_3 → —; MF0265_3 → —; MF1057_2 → — | sense UC llegida: MF0263_3, MF0264_3, MF0265_3, MF1057_2 (cap UC llegida al certificat) |
| HOTG0108 | MF1055_3 → —; MF1056_3 → —; MF0268_3 → —; MF1057_2 → — | sense UC llegida: MF1055_3, MF1056_3, MF0268_3, MF1057_2 (cap UC llegida al certificat) |
| HOTG0208 | MF0266_3 → —; MF0267_2 → —; MF0268_3 → —; MF1057_2 → — | sense UC llegida: MF0266_3, MF0267_2, MF0268_3, MF1057_2 (cap UC llegida al certificat) |
| HOTI0108 | MF1074_3 → —; MF1075_3 → —; MF0268_3 → —; MF1057_2 → — | sense UC llegida: MF1074_3, MF1075_3, MF0268_3, MF1057_2 (cap UC llegida al certificat) |
| HOTJ0110 | MF1769_2 → UC1769_2; MF1770_2 → UC1770_2; MF1771_2 → UC1771_2; MF1772_2 → UC1772_2; MF1773_2 → UC1773_2; MF1774_2 → UC1774_2; MF1768_1 → UC1768_1 |  |
| HOTJ0111 | MF1765_1 → UC1765_1; MF1766_1 → UC1766_1; MF1767_1 → UC1767_1; MF1768_1 → UC1768_1 |  |
| HOTR0108 | MF0255_1 → —; MF0256_1 → — | sense UC llegida: MF0255_1, MF0256_1 (cap UC llegida al certificat) |
| HOTR0109 | MF1333_1 → UC7033_1; MF1334_1 → UC7034_1 |  |
| HOTR0110 | MF1058_3 → UC1058_3; MF1059_3 → UC1059_3; MF1060_3 → UC1060_3; MF1061_3 → UC1061_3; MF1062_3 → UC1062_3; MF0711_2 → —; MF1063_3 → UC1063_3; MF1064_3 → UC1064_3; MF1065_3 → UC1065_3; MF1066_3 → — | sense UC llegida: MF0711_2, MF1066_3 (l'annex la dona en altres mòduls) |
| HOTR0208 | MF0257_1 → —; MF0258_1 → — | sense UC llegida: MF0257_1, MF0258_1 (cap UC llegida al certificat) |
| HOTR0209 | MF1106_3 → UC1106_3; MF1107_3 → —; MF1108_3 → UC1108_3; MF1109_3 → UC1109_3; MF1110_3 → UC1110_3; MF0711_2 → UC0711_2; MF1111_2 → — | sense UC llegida: MF1107_3, MF1111_2 (l'annex la dona en altres mòduls) |
| HOTR0210 | MF1775_3 → UC1775_3; MF1776_3 → UC1776_3; MF1777_3 → UC1777_3; MF1778_3 → UC1778_3; MF1779_3 → —; MF1780_3 → UC1780_3; MF1781_3 → UC1781_3; MF1782_3 → UC1782_3; MF0711_2 → UC0711_2 | sense UC llegida: MF1779_3 (l'annex la dona en altres mòduls) |
| HOTR0308 | MF1089_1 → —; MF1090_1 → — | sense UC llegida: MF1089_1, MF1090_1 (cap UC llegida al certificat) |
| HOTR0309 | MF1097_3 → UC1097_3; MF1098_3 → UC1098_3; MF1064_3 → UC1064_3; MF1099_3 → UC1099_3; MF1100_3 → UC1100_3; MF1101_3 → UC1101_3; MF1102_3 → —; MF1051_2 → UC1051_2 | sense UC llegida: MF1102_3 (l'annex la dona en altres mòduls) |
| HOTR0408 | MF0711_2 → —; MF0259_2 → —; MF0260_2 → —; MF0261_2 → —; MF0262_2 → UC0262_2 | sense UC llegida: MF0711_2, MF0259_2, MF0260_2, MF0261_2 (l'annex la dona en altres mòduls) |
| HOTR0409 | MF1098_3 → UC1098_3; MF1103_3 → UC1103_3; MF1104_3 → UC1104_3; MF1047_2 → UC1047_2; MF1048_2 → UC1048_2; MF1105_3 → UC1105_3; MF0711_2 → UC0711_2; MF1051_2 → UC1051_2 |  |
| HOTR0508 | MF1046_2 → UC1046_2; MF1047_2 → UC1047_2; MF1048_2 → UC1048_2; MF1049_2 → UC1049_2; MF1050_2 → UC1050_2; MF0711_2 → UC0711_2; MF1051_2 → UC1051_2 |  |
| HOTR0509 | MF0709_2 → UC0709_2; MF0306_2 → —; MF0710_2 → UC0710_2; MF0711_2 → UC0711_2 | sense UC llegida: MF0306_2 (l'annex la dona en altres mòduls) |
| HOTR0608 | MF1052_2 → UC1052_2; MF1048_2 → UC1048_2; MF1053_2 → UC1053_2; MF1054_2 → UC1054_2; MF0711_2 → UC0711_2; MF1051_2 → UC1051_2 |  |
| HOTT0112 | MF2195_2 → UC2195_2; MF2005_2 → UC2005_2; MF2196_2 → UC2196_2; MF2003_2 → —; MF1057_2 → UC1057_2 | sense UC llegida: MF2003_2 (l'annex la dona en altres mòduls) |
| HOTU0109 | MF1042_2 → UC0142_2; MF1043_2 → UC1043_2; MF1044_2 → UC1044_2; MF1045_2 → UC1045_2; MF0711_2 → — | sense UC llegida: MF0711_2 (l'annex la dona en altres mòduls) |
| HOTU0111 | — | annex escanejat; bc_loe.json (deduït): UC0272_2, UC0711_2, UC1043_2, UC1044_2, UC2190_2, UC2191_2, UC2192_2, UC2193_2 |
| IEXD0108 | MF0634_2 → UC0634_2; MF0635_2 → UC0635_2; MF0636_2 → UC0636_2; MF0432_1 → UC0432_1; MF0637_1 → — | sense UC llegida: MF0637_1 (l'annex la dona en altres mòduls) |
| IEXD0109 | MF0638_3 → UC0638_3; MF0865_3 → UC0865_3; MF0866_3 → UC0866_3; MF0867_3 → UC0867_3; MF0868_3 → UC0868_3 |  |
| IEXD0208 | MF0425_2 → UC0425_2; MF0426_2 → UC0426_2; MF0427_2 → UC0427_2 |  |
| IEXD0209 | MF1372_2 → UC1372_2; MF1373_2 → UC1373_2; MF1374_2 → UC1374_2 |  |
| IEXD0308 | MF0859_1 → UC0859_1; MF0860_1 → UC0860_1; MF0432_1 → UC0432_1; MF0637_1 → UC0637_1 |  |
| IEXD0309 | MF1391_3 → UC1391_3; MF1392_3 → UC1392_3; MF1393_3 → UC1393_3 |  |
| IEXD0409 | MF1375_2 → UC1375_2; MF1376_2 → UC1376_2; MF1377_2 → UC1377_2; MF0869_1 → UC0869_1; MF1360_2 → UC1360_3 |  |
| IEXM0109 | MF0854_1 → UC0854_1; MF0855_1 → UC0855_1; MF0856_1 → UC0856_1; MF0857_1 → UC0857_0; MF0858_1 → UC0858_1 |  |
| IEXM0110 | MF1381_2 → UC1381_2; MF1382_2 → UC1382_2; MF1383_2 → UC1383_2; MF0864_2 → UC0864_2 |  |
| IEXM0209 | MF0414_2 → UC0414_2; MF0415_2 → UC0415_2; MF0416_2 → UC0416_2 |  |
| IEXM0210 | MF1384_2 → UC1384_2; MF1385_2 → UC1385_2; MF1386_2 → UC1386_2; MF0858_1 → — | sense UC llegida: MF0858_1 (l'annex la dona en altres mòduls) |
| IEXM0309 | MF0421_2 → UC0421_2; MF0422_2 → UC0422_2; MF0423_2 → —; MF0424_2 → UC0424_2 | sense UC llegida: MF0423_2 (l'annex la dona en altres mòduls) |
| IEXM0310 | MF1394_3 → UC1394_3; MF1395_3 → UC1395_3; MF0864_2 → UC0864_2 |  |
| IEXM0409 | MF0417_2 → UC0417_2; MF0418_2 → UC0418_2; MF0419_2 → UC0419_2; MF0420_2 → UC0420_2 |  |
| IEXM0509 | MF0861_2 → UC0861_2; MF0862_2 → UC0862_2; MF0863_2 → UC0863_2; MF0864_2 → — | sense UC llegida: MF0864_2 (l'annex la dona en altres mòduls) |
| IEXM0609 | MF1317_1 → —; MF1318_1 → UC1318_1; MF1319_1 → UC1319_1; MF0858_1 → UC0858_1 | sense UC llegida: MF1317_1 (l'annex la dona en altres mòduls) |
| IEXM0709 | MF0116_2 → UC0116_2; MF1387_2 → UC1387_2; MF1388_2 → UC1388_2; MF1389_2 → UC1389_2; MF1390_2 → UC1390_2; MF1319_1 → UC1319_1; MF0858_1 → UC0858_1 |  |
| IEXM0809 | MF1378_2 → UC1378_2; MF1379_2 → UC1379_2; MF1380_2 → UC1380_2; MF0420_2 → UC0420_2; MF0426_2 → UC0426_2 |  |
| IFCD0110 | MF0950_2 → UC0950_2; MF0951_2 → UC0951_2; MF0952_2 → UC0952_2 |  |
| IFCD0111 | MF0223_3 → —; MF0226_3 → UC0226_3; MF0494_3 → UC0494_3 | sense UC llegida: MF0223_3 (l'annex la dona en altres mòduls) |
| IFCD0112 | MF0223_3 → —; MF0226_3 → UC0226_3; MF0227_3 → UC0227_3 | sense UC llegida: MF0223_3 (l'annex la dona en altres mòduls) |
| IFCD0210 | MF0491_3 → UC0491_3; MF0492_3 → UC0492_3; MF0493_3 → UC0493_3 |  |
| IFCD0211 | MF0966_3 → UC0966_3; MF0967_3 → UC0967_3; MF0968_3 → UC0968_3 |  |
| IFCM0110 | MF0960_2 → UC0960_2; MF0961_2 → UC0961_2; MF0956_2 → UC0956_2 |  |
| IFCM0111 | MF1221_3 → UC1221_3; MF1222_3 → UC1222_3; MF1223_3 → UC1223_3 |  |
| IFCM0210 | MF1210_2 → UC1210_2; MF1211_2 → UC1211_2; MF1212_2 → UC1212_2 |  |
| IFCM0310 | MF0228_3 → UC0228_3; MF0962_3 → UC0962_3; MF0963_3 → UC0963_3 |  |
| IFCM0410 | MF1216_3 → UC1216_3; MF1217_3 → UC1217_3; MF1218_3 → UC1218_3 |  |
| IFCT0108 | MF1207_1 → UC1207_1; MF1208_1 → UC1209_1; MF1209_1 → UC1209_1 |  |
| IFCT0109 | MF0486_3 → —; MF0487_3 → UC0487_3; MF0488_3 → UC0488_3; MF0489_3 → UC0489_3; MF0490_3 → UC0490_3 | sense UC llegida: MF0486_3 (l'annex la dona en altres mòduls) |
| IFCT0110 | MF0220_2 → UC0220_2; MF0955_2 → UC0955_2; MF0956_2 → UC0956_2 |  |
| IFCT0209 | MF0219_2 → UC0219_2; MF0220_2 → UC0220_2; MF0221_2 → UC0221_2; MF0222_2 → UC0222_2 |  |
| IFCT0210 | MF0219_2 → UC0219_2; MF0957_2 → UC0957_2; MF0958_2 → UC0958_2; MF0959_2 → UC0959_2 |  |
| IFCT0309 | MF0953_2 → UC0953_2; MF0219_2 → UC0219_2; MF0954_2 → UC0954_2 |  |
| IFCT0310 | MF0223_3 → UC0223_3; MF0224_3 → UC0224_3; MF0225_3 → UC0225_3 |  |
| IFCT0409 | MF0490_3 → UC0490_3; MF1219_3 → UC1219_3; MF1220_3 → UC1220_3 |  |
| IFCT0410 | MF0228_3 → UC0228_3; MF0229_3 → UC0229_3; MF0230_3 → UC0230_3 |  |
| IFCT0509 | MF0495_3 → —; MF0496_3 → UC0496_3; MF0497_3 → UC0497_3; MF0490_3 → UC0490_3 | sense UC llegida: MF0495_3 (l'annex la dona en altres mòduls) |
| IFCT0510 | MF0484_3 → UC0484_3; MF0485_3 → UC0485_3; MF0486_3 → UC0486_3 |  |
| IFCT0609 | MF0490_3 → UC0490_3; MF0964_3 → UC0964_3; MF0965_3 → UC0965_3 |  |
| IFCT0610 | MF1213_3 → UC1213_3; MF1214_3 → —; MF1215_3 → UC1215_3 | sense UC llegida: MF1214_3 (l'annex la dona en altres mòduls) |
| IMAI0108 | MF1154_1 → —; MF1155_1 → UC1155_1 | sense UC llegida: MF1154_1 (l'annex la dona en altres mòduls) |
| IMAI0110 | MF1879_2 → UC1879_2; MF1880_2 → UC1880_2; MF1881_2 → UC1882_2 |  |
| IMAI0208 | MF1286_3 → UC1286_3; MF1287_3 → UC1287_3; MF1288_3 → UC1288_3; MF1289_3 → UC1289_3 |  |
| IMAI0210 | MF1887_3 → UC1888_3; MF1888_3 → UC1888_3 |  |
| IMAQ0108 | MF0116_2 → UC0116_2; MF0117_2 → UC0117_2 |  |
| IMAQ0208 | MF1282_3 → UC1282_3; MF1283_3 → UC1287_3; MF1284_3 → UC1284_3; MF1285_3 → UC1285_3 |  |
| IMAQ0210 | MF1882_3 → UC1882_3; MF1883_3 → UC1883_3; MF1884_3 → UC1884_3; MF1885_3 → UC1885_3; MF1886_3 → — | sense UC llegida: MF1886_3 (l'annex la dona en altres mòduls) |
| IMAR0108 | MF0114_2 → UC0114_2; MF0115_2 → UC0115_2 |  |
| IMAR0109 | MF1164_3 → UC1164_3; MF1165_3 → UC1165_3; MF1161_3 → UC1161_3; MF1162_3 → UC1162_3; MF1166_3 → UC1166_3 |  |
| IMAR0208 | MF1158_2 → UC1158_2; MF1159_2 → UC1159_2 |  |
| IMAR0209 | MF1167_3 → UC1167_3; MF1161_3 → UC1161_3; MF1162_3 → UC1162_3; MF1168_3 → UC1168_3 |  |
| IMAR0308 | MF1278_3 → —; MF1279_3 → UC1279_3; MF1280_3 → UC1280_3; MF1281_3 → UC1281_3 | sense UC llegida: MF1278_3 (l'annex la dona en altres mòduls) |
| IMAR0309 | MF1169_3 → UC1169_3; MF1170_3 → UC1170_3; MF1175_3 → UC1175_3; MF1176_3 → UC1176_3 |  |
| IMAR0408 | MF1156_2 → UC1156_2; MF1157_2 → UC1157_2 |  |
| IMAR0409 | MF1169_3 → UC1169_3; MF1170_3 → UC1170_3; MF1173_3 → UC1173_3; MF1174_3 → UC1174_3 |  |
| IMAR0508 | — | sense estructura (els MF de l'annex no quadren amb bc_loe.json); bc_loe.json (deduït): UC1160_3, UC1161_3, UC1162_3, UC1163_3 |
| IMAR0509 | MF1169_3 → UC1169_3; MF1170_3 → —; MF1171_3 → UC1171_3; MF1172_3 → UC1172_3 | sense UC llegida: MF1170_3 (l'annex la dona en altres mòduls) |
| IMPE0108 | MF0343_1 → UC0343_1; MF0344_1 → UC0344_1; MF0345_1 → UC0345_1; MF0346_1 → — | sense UC llegida: MF0346_1 (l'annex la dona en altres mòduls) |
| IMPE0109 | MF0580_3 → UC0580_3; MF0581_3 → UC0581_3; MF0065_2 → UC0065_2; MF0067_3 → UC0067_3; MF0352_2 → UC0352_2 |  |
| IMPE0110 | MF0789_3 → UC0789_3; MF0063_3 → UC0063_3; MF0790_3 → UC0790_3; MF0791_3 → UC0791_3; MF0792_3 → UC0790_3 |  |
| IMPE0111 | MF1248_3 → UC1248_3; MF1249_3 → UC1249_3; MF1250_3 → —; MF1251_3 → UC1251_3; MF1252_3 → UC1252_3; MF1253_3 → UC1253_3 | sense UC llegida: MF1250_3 (l'annex la dona en altres mòduls) |
| IMPE0209 | MF0064_2 → UC0064_2; MF0065_2 → UC0065_2; MF0066_2 → UC0066_2; MF0067_3 → UC0067_3; MF0068_3 → UC0068_3 |  |
| IMPE0210 | MF0796_3 → UC0796_3; MF0063_3 → UC0063_3; MF0790_3 → UC0790_3; MF0797_3 → UC0797_3; MF0798_3 → UC0798_3 |  |
| IMPE0211 | MF1254_3 → UC1254_3; MF1255_3 → —; MF0066_2 → UC0066_2; MF1256_3 → UC1256_3; MF1257_3 → UC1257_3; MF1258_2 → UC1258_2; MF1259_3 → UC1259_3 | sense UC llegida: MF1255_3 (l'annex la dona en altres mòduls) |
| IMPP0108 | MF0356_2 → —; MF0357_2 → —; MF0358_2 → —; MF0359_2 → — | sense UC llegida: MF0356_2, MF0357_2, MF0358_2, MF0359_2 (cap UC llegida al certificat) |
| IMPP0208 | MF0354_2 → —; MF0355_2 → —; MF0345_1 → —; MF0065_2 → —; MF0352_2 → — | sense UC llegida: MF0354_2, MF0355_2, MF0345_1, MF0065_2, MF0352_2 (cap UC llegida al certificat) |
| IMPP0308 | MF1260_3 → —; MF0061_3 → —; MF0062_3 → —; MF0063_3 → — | sense UC llegida: MF1260_3, MF0061_3, MF0062_3, MF0063_3 (cap UC llegida al certificat) |
| IMPQ0108 | MF0058_1 → UC0058_1; MF0059_1 → UC0059_1; MF0060_1 → UC0060_1 |  |
| IMPQ0109 | MF0793_3 → UC0793_3; MF0348_2 → UC0348_2; MF0351_2 → UC0351_2; MF0794_3 → UC0794_3; MF0795_3 → UC0795_3 |  |
| IMPQ0208 | MF0347_2 → UC0347_2; MF0058_1 → UC0058_1; MF0348_2 → UC0348_2; MF0349_2 → UC0349_2; MF0350_2 → UC0350_2; MF0351_2 → UC0351_2; MF0352_2 → UC0352_2 |  |
| IMPQ0308 | MF1261_3 → UC1261_3; MF1262_3 → UC1262_3; MF0795_3 → UC0795_3; MF0352_2 → UC0352_2 |  |
| IMSD0108 | MF0216_3 → —; MF0217_3 → —; MF0218_3 → — | sense UC llegida: MF0216_3, MF0217_3, MF0218_3 (cap UC llegida al certificat) |
| IMSE0109 | MF0210_3 → —; MF0211_3 → —; MF0212_3 → — | sense UC llegida: MF0210_3, MF0211_3, MF0212_3 (cap UC llegida al certificat) |
| IMSE0111 | MF1396_2 → UC1396_2; MF1397_2 → —; MF1398_2 → — | sense UC llegida: MF1397_2, MF1398_2 (l'annex la dona en altres mòduls) |
| IMST0109 | MF1417_3 → UC1417_3; MF1418_3 → UC1418_3; MF0928_2 → —; MF1419_3 → UC1419_3 | sense UC llegida: MF0928_2 (l'annex la dona en altres mòduls) |
| IMST0110 | MF1399_2 → UC1399_2; MF1400_2 → UC1400_2; MF0928_2 → UC0928_2; MF1401_1 → UC1401_1 |  |
| IMST0210 | MF1414_3 → UC1414_3; MF1415_3 → UC1415_3; MF1416_3 → UC1416_3 |  |
| IMSV0108 | MF0703_3 → UC0703_3; MF0704_3 → UC0704_3; MF0705_3 → UC0703_3 |  |
| IMSV0109 | MF0947_3 → UC0947_3; MF0948_3 → UC0948_3; MF0949_3 → UC0949_3; MF0919_3 → UC0919_3 |  |
| IMSV0208 | MF0207_3 → UC0207_3; MF0208_3 → UC0208_3; MF0209_3 → UC0209_3 |  |
| IMSV0209 | MF0943_3 → UC0943_3; MF0944_3 → UC0944_3; MF0945_3 → UC0945_3; MF0946_3 → UC0946_3 |  |
| IMSV0308 | MF0939_3 → UC0939_3; MF0940_3 → UC0940_3; MF0941_3 → UC0941_3; MF0942_3 → — | sense UC llegida: MF0942_3 (l'annex la dona en altres mòduls) |
| IMSV0408 | MF0700_3 → UC0700_3; MF0701_3 → UC0701_3; MF0702_3 → UC0702_3 |  |
| INAD0108 | MF0543_1 → UC0543_1; MF0544_1 → UC0544_1; MF0545_1 → UC0545_1; MF0432_1 → UC0432_1 |  |
| INAD0109 | MF0299_2 → UC0299_2; MF0300_2 → UC0300_2; MF0301_2 → UC0301_2 |  |
| INAD0110 | MF0760_2 → UC0760_2; MF0763_2 → UC0763_3; MF0764_2 → UC0764_2 |  |
| INAD0210 | MF0754_2 → UC0754_2; MF0755_2 → UC0755_2; MF0756_2 → UC0756_2 |  |
| INAD0310 | MF0760_2 → UC0760_2; MF0761_2 → —; MF0762_2 → UC0762_2 | sense UC llegida: MF0761_2 (l'annex la dona en altres mòduls) |
| INAE0109 | MF0027_2 → UC0027_2; MF0028_2 → UC0028_2 |  |
| INAE0110 | MF0556_3 → UC0556_3; MF0557_3 → UC0557_3; MF0558_3 → UC0558_3; MF0571_3 → UC0571_3; MF0572_3 → UC0572_3; MF0573_3 → UC0573_3 |  |
| INAE0209 | MF0027_2 → UC0027_2; MF0302_2 → UC0027_2; MF0303_2 → UC0303_2; MF0304_2 → — | sense UC llegida: MF0304_2 (l'annex la dona en altres mòduls) |
| INAF0108 | MF0034_2 → UC0034_2; MF0035_2 → UC0035_2; MF0036_2 → UC0036_2 |  |
| INAF0109 | MF0305_2 → UC0305_2; MF0306_2 → UC0306_2; MF0307_2 → UC0307_2; MF0308_2 → UC0308_2; MF0309_2 → —; MF0310_2 → UC0310_2 | sense UC llegida: MF0309_2 (l'annex la dona en altres mòduls) |
| INAF0110 | MF0556_3 → UC0556_3; MF0557_3 → UC0557_3; MF0558_3 → UC0558_3; MF0562_3 → UC0562_3; MF0563_3 → UC0563_3; MF0564_3 → UC0564_3 |  |
| INAH0109 | MF0548_2 → UC0548_2; MF0549_2 → UC0549_2; MF0550_2 → UC0550_2; MF0551_2 → UC0551_2; MF0314_2 → UC0314_2 |  |
| INAH0110 | MF0556_3 → UC0556_3; MF0557_3 → UC0557_3; MF0558_3 → UC0558_3; MF0768_3 → UC0768_3; MF0314_2 → UC0314_2; MF0769_3 → UC0769_3 |  |
| INAH0209 | MF0037_3 → —; MF0038_3 → —; MF0039_3 → —; MF0040_3 → UC0040_3 | sense UC llegida: MF0037_3, MF0038_3, MF0039_3 (l'annex la dona en altres mòduls) |
| INAH0210 | MF0311_2 → UC0311_2; MF0312_2 → UC0312_2; MF0313_2 → UC0313_2; MF0314_2 → UC0314_2 |  |
| INAH0310 | MF0757_2 → UC0757_2; MF0758_2 → UC0758_2; MF0759_2 → UC0759_2; MF0314_2 → UC0314_2 |  |
| INAI0108 | MF0295_2 → UC0295_2; MF0296_2 → UC0296_2; MF0297_2 → UC0297_2; MF0298_2 → UC0298_2 |  |
| INAI0109 | MF0556_3 → UC0556_3; MF0557_3 → UC0557_3; MF0558_3 → UC0558_3; MF0765_3 → UC0765_3; MF0766_3 → UC0766_3; MF0767_3 → UC0767_3 |  |
| INAI0208 | MF0031_2 → UC0031_2; MF0032_2 → UC0032_2; MF0033_2 → UC0033_2 |  |
| INAJ0109 | MF0315_2 → UC0315_2; MF0316_2 → UC0316_2; MF0317_2 → UC0317_2; MF0318_2 → UC0318_2; MF0319_2 → UC0319_2 |  |
| INAJ0110 | — | annex escanejat; bc_loe.json (deduït): UC0556_3, UC0557_3, UC0558_3, UC0565_3, UC0566_3, UC0567_3 |
| INAK0109 | MF0029_2 → UC0029_2; MF0030_2 → — | sense UC llegida: MF0030_2 (l'annex la dona en altres mòduls) |
| INAK0110 | MF0556_3 → UC0556_3; MF0557_3 → UC0557_3; MF0558_3 → UC0558_3; MF0568_3 → —; MF0569_3 → UC0569_3; MF0570_3 → UC0570_3 | sense UC llegida: MF0568_3 (l'annex la dona en altres mòduls) |
| INAK0209 | MF0552_2 → UC0552_2; MF0553_2 → UC0553_2; MF0554_2 → —; MF0555_2 → UC0555_2 | sense UC llegida: MF0554_2 (l'annex la dona en altres mòduls) |
| INAQ0108 | MF0546_1 → UC0546_1; MF0547_1 → UC0547_1; MF0432_1 → — | sense UC llegida: MF0432_1 (l'annex la dona en altres mòduls) |
| INAV0109 | MF0291_2 → UC0291_2; MF0292_2 → UC0292_2; MF0293_2 → UC0293_2; MF0294_2 → UC0294_2 |  |
| INAV0110 | MF0556_3 → UC0556_3; MF0557_3 → UC0557_3; MF0558_3 → UC0558_3; MF0559_3 → UC0559_3; MF0560_3 → UC0560_3; MF0561_3 → UC0561_3 |  |
| MAMA0109 | MF0157_1 → UC0157_1; MF0158_1 → UC0158_1; MF0159_1 → — | sense UC llegida: MF0159_1 (l'annex la dona en altres mòduls) |
| MAMA0110 | MF0432_1 → UC0432_1; MF0678_2 → UC0678_2; MF0679_2 → UC0679_2; MF0680_1 → UC0680_1 |  |
| MAMA0209 | MF0169_2 → UC0169_2; MF0170_2 → UC0170_2 |  |
| MAMA0210 | MF0432_1 → UC0432_1; MF0681_2 → UC0681_2; MF0682_2 → UC0682_2; MF0683_1 → UC0683_1 |  |
| MAMA0309 | MF0675_1 → UC0675_1; MF0676_1 → UC0676_1; MF0677_1 → UC0677_1 |  |
| MAMA0310 | MF0432_1 → UC0432_1; MF0684_2 → UC0684_2; MF0685_2 → UC0685_2; MF0686_2 → UC0686_2 |  |
| MAMB0110 | MF1369_3 → UC1369_3; MF1370_3 → UC1370_3; MF1371_3 → UC1371_3 |  |
| MAMB0210 | MF1357_2 → UC1357_2; MF1358_2 → UC1358_2; MF1359_2 → UC1359_2; MF1360_2 → UC1360_3; MF0167_1 → UC0167_1 |  |
| MAMD0109 | MF0880_1 → UC0880_1; MF0167_1 → UC0167_1; MF0881_1 → UC0881_1 |  |
| MAMD0110 | MF1361_3 → UC1361_3; MF1362_3 → UC1362_3; MF1363_3 → UC1363_3; MF1364_3 → UC1364_3 |  |
| MAMD0209 | — | annex escanejat; bc_loe.json (deduït): UC0162_1, UC0173_1, UC0882_1 |
| MAMD0210 | MF1365_3 → UC1365_3; MF1366_3 → UC1366_3; MF1367_3 → UC1367_3; MF1368_3 → UC1368_3; MF1364_3 → UC1364_3 |  |
| MAMD0309 | MF0174_3 → UC0174_3; MF0175_3 → UC0175_3; MF0176_3 → UC0176_3 |  |
| MAMR0108 | MF0171_2 → —; MF0171_2 → —; MF0172_2 → —; MF0173_1 → — | sense UC llegida: MF0171_2, MF0171_2, MF0172_2, MF0173_1 (cap UC llegida al certificat) |
| MAMR0208 | — | sense estructura (els MF de l'annex no quadren amb bc_loe.json); bc_loe.json (deduït): UC0166_2, UC0167_1, UC0168_2 |
| MAMR0308 | MF0160_2 → —; MF0161_2 → —; MF0162_1 → — | sense UC llegida: MF0160_2, MF0161_2, MF0162_1 (cap UC llegida al certificat) |
| MAMR0408 | MF0163_2 → —; MF0164_2 → —; MF0165_2 → — | sense UC llegida: MF0163_2, MF0164_2, MF0165_2 (cap UC llegida al certificat) |
| MAMS0108 | MF0883_2 → —; MF0884_2 → —; MF0885_2 → —; MF0886_2 → — | sense UC llegida: MF0883_2, MF0884_2, MF0885_2, MF0886_2 (cap UC llegida al certificat) |
| MAPB0112 | MF1299_1 → UC1299_1; MF1300_1 → UC1300_1; MF1301_1 → UC1301_1 |  |
| MAPN0108 | MF0013_2 → UC0013_2; MF0014_2 → UC0014_2 |  |
| MAPN0109 | MF1296_1 → UC1296_1; MF1297_1 → UC1297_1; MF1298_1 → UC1298_1 |  |
| MAPN0110 | MF0010_1 → UC0010_1; MF0011_1 → UC0011_1; MF0734_1 → UC0734_1; MF0733_1 → UC0733_1 |  |
| MAPN0111 | MF0735_2 → UC0735_2; MF0736_2 → UC0736_2; MF0737_2 → UC0737_2; MF0738_2 → UC0738_2; MF0739_2 → UC0739_2; MF0740_1 → UC0740_1 |  |
| MAPN0112 | MF0010_1 → —; MF1889_1 → —; MF0733_1 → — | sense UC llegida: MF0010_1, MF1889_1, MF0733_1 (cap UC llegida al certificat) |
| MAPN0209 | MF0288_3 → UC0288_3; MF0289_3 → UC0289_3; MF0290_3 → UC0290_3 |  |
| MAPN0210 | MF0010_1 → UC0010_1; MF0011_1 → UC0011_1; MF0012_1 → UC0012_1; MF0733_1 → UC0733_1 |  |
| MAPN0211 | MF0010_1 → UC0010_1; MF1894_2 → UC1894_2; MF1895_2 → —; MF0733_1 → — | sense UC llegida: MF1895_2, MF0733_1 (l'annex la dona en altres mòduls) |
| MAPN0212 | MF2048_2 → —; MF2049_2 → —; MF0269_2 → UC0269_2; MF0011_1 → —; MF0733_1 → — | sense UC llegida: MF2048_2, MF2049_2, MF0011_1, MF0733_1 (l'annex la dona en altres mòduls) |
| MAPN0310 | MF0010_1 → UC0010_1; MF1308_1 → UC1308_1; MF1309_1 → UC1309_1; MF0733_1 → UC0733_1 |  |
| MAPN0312 | MF0010_1 → —; MF0015_2 → —; MF0016_2 → —; MF0733_1 → — | sense UC llegida: MF0010_1, MF0015_2, MF0016_2, MF0733_1 (cap UC llegida al certificat) |
| MAPN0410 | MF0537_2 → UC0537_2; MF0538_2 → UC0538_2; MF0539_2 → UC0539_2; MF0540_2 → UC0540_2; MF0541_1 → UC0541_1; MF0542_2 → UC0542_2 |  |
| MAPN0412 | MF1893_2 → —; MF0733_1 → — | sense UC llegida: MF1893_2, MF0733_1 (cap UC llegida al certificat) |
| MAPN0510 | MF0537_2 → UC0537_2; MF0538_2 → UC0538_2; MF0539_2 → UC0539_2; MF0540_2 → UC0540_2; MF0541_1 → UC0541_1 |  |
| MAPN0512 | MF0731_1 → —; MF0732_1 → UC0732_1; MF0733_1 → — | sense UC llegida: MF0731_1, MF0733_1 (l'annex la dona en altres mòduls) |
| MAPN0610 | MF0010_1 → UC0010_1; MF1896_3 → UC1896_3; MF1897_3 → UC1897_3; MF1898_3 → UC1898_3; MF0733_1 → UC0733_1 |  |
| MAPN0612 | MF0010_1 → —; MF1890_2 → UC1890_2; MF1891_2 → UC1891_2; MF1892_2 → UC1892_2; MF0733_1 → — | sense UC llegida: MF0010_1, MF0733_1 (l'annex la dona en altres mòduls) |
| MAPN0710 | MF0010_1 → UC0010_1; MF1899_1 → UC1899_1; MF1900_3 → UC1900_3; MF1901_3 → UC1901_3; MF0733_1 → UC0733_1 |  |
| MAPN0712 | MF1955_2 → —; MF1956_2 → UC1956_2; MF1957_2 → UC1957_2; MF0807_2 → UC0807_2 | sense UC llegida: MF1955_2 (l'annex la dona en altres mòduls) |
| MAPU0108 | — | sense estructura (els MF de l'annex no quadren amb bc_loe.json); bc_loe.json (deduït): UC0019_2, UC0020_2 |
| MAPU0109 | MF0283_2 → UC0283_2; MF0284_2 → UC0284_2 |  |
| MAPU0110 | MF0285_2 → UC0285_2; MF0286_2 → UC0286_2; MF0287_2 → UC0287_2 |  |
| MAPU0111 | MF0741_3 → UC0741_3; MF0742_3 → UC0742_3; MF0743_3 → UC0743_3 |  |
| MAPU0112 | — | annex escanejat; bc_loe.json (deduït): UC1620_2, UC1621_2, UC1622_2 |
| MAPU0209 | MF1305_1 → UC1305_1; MF1306_1 → UC1306_1; MF1307_1 → UC1307_1 |  |
| MAPU0210 | MF0744_3 → UC0744_3; MF0745_3 → —; MF0746_3 → UC0746_3 | sense UC llegida: MF0745_3 (l'annex la dona en altres mòduls) |
| MAPU0309 | MF1302_1 → UC1302_1; MF1303_1 → UC1303_1; MF1304_1 → UC1304_1 |  |
| MAPU0409 | MF0017_2 → UC0017_2; MF0018_2 → UC0018_2 |  |
| QUIA0108 | MF0052_3 → UC0052_3; MF0053_3 → UC0053_3; MF0056_3 → UC0056_3; MF0057_3 → — | sense UC llegida: MF0057_3 (l'annex la dona en altres mòduls) |
| QUIA0110 | MF0052_3 → UC0052_3; MF1545_3 → UC1545_3; MF1546_3 → UC1546_3; MF1547_3 → UC1547_3; MF1548_3 → UC1548_3; MF1549_3 → UC1549_3; MF1550_2 → UC1550_2 |  |
| QUIA0111 | MF0052_3 → UC0052_3; MF1537_3 → UC1537_3; MF1538_3 → UC1538_3; MF1539_3 → UC1539_3; MF1540_3 → UC1540_3; MF1541_3 → UC1541_3 |  |
| QUIA0112 | MF0052_3 → UC0052_3; MF2197_3 → UC2197_3; MF2198_3 → UC2198_3; MF2203_3 → UC2203_3; MF2200_3 → UC2200_3; MF2201_3 → UC2201_3; MF2202_3 → UC2202_3; MF2199_3 → UC2199_3 |  |
| QUIA0208 | — | sense estructura (els MF de l'annex no quadren amb bc_loe.json); bc_loe.json (deduït): UC0052_3, UC0053_3, UC0054_3, UC0055_3 |
| QUIB0108 | — | annex escanejat; bc_loe.json (deduït): UC0574_3, UC0575_3, UC0576_3, UC0577_3, UC0578_3, UC0579_3 |
| QUIE0108 | MF0045_2 → —; MF0046_2 → UC0046_2; MF0047_2 → UC0047_2; MF0048_3 → UC0048_2 | sense UC llegida: MF0045_2 (l'annex la dona en altres mòduls) |
| QUIE0109 | MF0574_3 → UC0574_3; MF0787_3 → UC0787_3; MF0788_3 → UC0788_3; MF0577_3 → UC0577_3; MF0579_3 → UC0579_3 |  |
| QUIE0111 | MF1557_3 → —; MF1537_3 → UC1537_3; MF0577_3 → UC0577_3; MF0578_3 → UC0578_3; MF1558_3 → UC1558_3; MF1541_3 → UC1541_3 | sense UC llegida: MF1557_3 (l'annex la dona en altres mòduls) |
| QUIE0208 | MF0320_2 → UC0320_2; MF0321_2 → UC0321_2; MF0322_2 → UC0322_2; MF0048_2 → UC0048_2 |  |
| QUIE0308 | MF1310_1 → —; MF1311_1 → UC1311_1; MF1312_1 → UC1312_1 | sense UC llegida: MF1310_1 (l'annex la dona en altres mòduls) |
| QUIE0408 | MF1534_2 → UC1534_2; MF1535_2 → —; MF1536_2 → UC1536_2; MF0048_2 → — | sense UC llegida: MF1535_2, MF0048_2 (l'annex la dona en altres mòduls) |
| QUIL0108 | MF0052_3 → —; MF0053_3 → —; MF0341_3 → —; MF0342_3 → — | sense UC llegida: MF0052_3, MF0053_3, MF0341_3, MF0342_3 (cap UC llegida al certificat) |
| QUIM0109 | MF0049_2 → UC0049_2; MF0050_2 → UC0050_2; MF0051_2 → UC0051_2 |  |
| QUIM0110 | MF0334_3 → —; MF0335_3 → UC0335_3; MF0339_3 → UC0339_3; MF0340_3 → —; MF0338_3 → UC0338_3 | sense UC llegida: MF0334_3, MF0340_3 (l'annex la dona en altres mòduls) |
| QUIM0210 | MF0334_3 → UC0334_3; MF0335_3 → UC0335_3; MF0336_3 → UC0336_3; MF0337_3 → UC0337_3; MF0338_3 → UC0338_3 |  |
| QUIM0309 | MF0050_2 → UC0050_2; MF0323_2 → UC0323_2; MF0324_2 → UC0324_2 |  |
| QUIO0109 | MF0774_2 → UC0774_2; MF0775_2 → UC0775_2; MF0043_2 → UC0043_2; MF0044_2 → UC0044_2 |  |
| QUIO0110 | MF0776_2 → UC0776_2; MF0777_2 → UC0777_2; MF0773_2 → UC0773_2; MF0044_2 → UC0044_2 |  |
| QUIO0112 | MF0770_2 → UC0770_2; MF0772_2 → UC0772_2; MF0773_2 → UC0773_2; MF0044_2 → UC0044_2 |  |
| QUIO0212 | MF0052_3 → UC0052_3; MF0053_3 → UC0053_3; MF1544_3 → UC1544_3; MF1543_3 → UC1543_3; MF1542_3 → UC1542_3 |  |
| QUIT0109 | MF0332_2 → UC0332_2; MF0326_2 → UC0326_2; MF0333_2 → UC0333_2; MF0331_2 → UC0331_2 |  |
| QUIT0110 | MF0778_3 → UC0778_3; MF0783_3 → UC0783_3; MF0784_3 → UC0784_3; MF0781_3 → UC0781_3; MF0785_3 → UC0785_3 |  |
| QUIT0209 | MF0329_2 → UC0329_2; MF0326_2 → UC0326_2; MF0330_2 → UC0330_2; MF0331_2 → UC0331_2 |  |
| QUIT0309 | MF0325_2 → UC0325_2; MF0326_2 → UC0326_2; MF0327_2 → UC0327_2; MF0328_2 → UC0328_2 |  |
| QUIT0409 | MF0778_3 → UC0778_3; MF0779_3 → —; MF0780_3 → UC0780_3; MF0781_3 → UC0781_3; MF0782_3 → UC0782_3 | sense UC llegida: MF0779_3 (l'annex la dona en altres mòduls) |
| QUIT0509 | MF0778_3 → UC0778_3; MF0786_3 → UC0786_3; MF0780_3 → UC0780_3; MF0781_3 → UC0781_3; MF0785_3 → UC0785_3 |  |
| SANP0108 | MF1605_3 → UC1605_3; MF1606_3 → UC1606_3; MF1607_2 → UC1607_2; MF1608_3 → UC1608_3; MF1609_3 → UC1609_3 |  |
| SANT0108 | — | annex escanejat; bc_loe.json (deduït): UC0072_2, UC0360_2, UC0361_2, UC0362_2 |
| SANT0208 | MF0069_1 → UC0069_1; MF0070_2 → UC0070_2; MF0071_2 → UC0071_2; MF0072_2 → UC0072_2 |  |
| SEAD0111 | MF0401_2 → UC0401_2; MF0402_2 → UC0402_2; MF0403_2 → UC0403_2; MF0404_2 → UC0404_2 |  |
| SEAD0112 | MF0080_2 → UC0080_2; MF0081_2 → UC0081_2 |  |
| SEAD0211 | MF1747_2 → UC1747_2; MF1748_2 → UC1748_2; MF1749_2 → UC1749_2; MF0272_2 → UC0272_2 |  |
| SEAD0212 | MF0080_2 → UC0080_2; MF0082_2 → UC0082_2 |  |
| SEAD0311 | MF1751_3 → UC1751_3; MF1752_3 → UC1752_3; MF1753_3 → UC1753_3; MF1754_3 → UC1754_3; MF1755_3 → UC1755_3 |  |
| SEAD0312 | MF2168_3 → UC2168_3; MF2169_3 → UC2169_3; MF2170_3 → UC2170_3; MF2171_3 → UC2171_3; MF2172_3 → UC2172_3 |  |
| SEAD0411 | MF1964_2 → UC1964_2; MF1965_2 → UC1965_2; MF1966_2 → UC1966_2; MF0272_2 → UC0272_2 |  |
| SEAD0412 | MF1741_2 → —; MF1742_2 → UC1742_2; MF1743_2 → UC1743_2; MF1744_2 → UC1744_2 | sense UC llegida: MF1741_2 (l'annex la dona en altres mòduls) |
| SEAD0511 | MF1967_3 → UC1967_3; MF1968_3 → —; MF1969_3 → UC1969_3; MF1970_2 → UC1970_2; MF0272_2 → UC0272_2 | sense UC llegida: MF1968_3 (l'annex la dona en altres mòduls) |
| SEAD0512 | MF1741_2 → —; MF1756_3 → —; MF1757_3 → UC1757_3; MF1758_3 → UC1758_3; MF1743_2 → UC1743_2; MF1744_2 → UC1744_2 | sense UC llegida: MF1741_2, MF1756_3 (l'annex la dona en altres mòduls) |
| SEAG0108 | MF0076_2 → UC0076_2; MF0077_2 → UC0077_2; MF0075_2 → UC0075_2 |  |
| SEAG0109 | MF0803_3 → UC0803_3; MF0804_3 → UC0804_3; MF0805_3 → UC0805_3; MF0806_3 → UC0806_3 |  |
| SEAG0111 | MF1613_3 → UC1613_3; MF1614_3 → UC1614_3; MF1615_3 → UC1615_3; MF1616_3 → UC1616_3 |  |
| SEAG0112 | MF1617_3 → UC1617_3; MF1618_3 → UC1618_3; MF1619_3 → UC1619_3 |  |
| SEAG0209 | MF1313_1 → UC1313_1; MF1314_1 → UC1314_1 |  |
| SEAG0210 | MF0073_2 → UC0073_2; MF0074_2 → UC0074_2; MF0075_2 → UC0075_2 |  |
| SEAG0211 | MF1971_3 → UC1971_3; MF1972_3 → UC1972_3; MF1973_3 → UC1973_3; MF1974_3 → UC1974_3 |  |
| SEAG0309 | MF0083_3 → —; MF0084_3 → UC0084_3; MF0085_3 → UC0085_3; MF0086_3 → UC0086_3 | sense UC llegida: MF0083_3 (l'annex la dona en altres mòduls) |
| SEAG0311 | MF0799_3 → UC0799_3; MF0800_3 → UC0800_3; MF0801_3 → UC0801_3; MF0802_3 → UC0802_3 |  |
| SSCB0109 | MF1020_3 → UC1020_3; MF1021_3 → UC1021_3; MF1022_3 → —; MF1023_3 → UC1023_3; MF1024_3 → —; MF1025_3 → UC1025_3; MF1026_3 → UC1026_3 | sense UC llegida: MF1022_3, MF1024_3 (l'annex la dona en altres mòduls) |
| SSCB0110 | MF1431_3 → UC1431_3; MF1432_3 → UC1432_3; MF1433_3 → UC1433_3 |  |
| SSCB0111 | MF2022_3 → UC2022_3; MF2023_3 → UC2023_3; MF2024_3 → UC2024_3; MF2025_3 → UC2025_3 |  |
| SSCB0209 | MF1866_2 → UC1866_2; MF1867_2 → UC1867_2; MF1868_2 → UC1868_2 |  |
| SSCB0211 | MF1869_3 → UC1869_3; MF1867_2 → UC1867_2; MF1868_2 → UC1868_2; MF1870_3 → UC1870_3 |  |
| SSCE0109 | MF1874_3 → UC1874_3; MF1875_3 → UC1875_3; MF1023_3 → UC1023_3; MF1876_3 → UC1876_3 |  |
| SSCE0111 | MF1448_3 → UC1448_3; MF1449_3 → UC1449_3; MF1450_3 → UC1450_3; MF1451_3 → UC1451_3; MF1452_3 → UC1452_3 |  |
| SSCE0112 | MF1426_3 → UC1426_3; MF1427_3 → —; MF1428_3 → UC1428_3; MF1429_3 → UC1429_3; MF1430_3 → UC1430_3 | sense UC llegida: MF1427_3 (l'annex la dona en altres mòduls) |
| SSCE0212 | MF1453_3 → UC1453_3; MF1454_3 → UC1454_3; MF1582_3 → UC1582_3; MF1583_3 → UC1583_3; MF1584_3 → UC1584_3 |  |
| SSCG0109 | MF1034_3 → UC1034_3; MF1035_3 → UC1035_3; MF1036_3 → UC1036_3; MF1037_3 → UC1037_3 |  |
| SSCG0111 | MF1423_2 → UC1423_2; MF1424_2 → UC1424_2; MF1425_2 → UC1425_2 |  |
| SSCG0112 | MF1437_3 → —; MF1447_3 → UC1447_3; MF1023_3 → UC1023_3 | sense UC llegida: MF1437_3 (l'annex la dona en altres mòduls) |
| SSCG0209 | MF1038_3 → UC1038_3; MF1039_3 → UC1039_3; MF1040_3 → UC1040_3; MF1041_3 → UC1041_3; MF1026_3 → UC1026_3 |  |
| SSCG0211 | MF1437_3 → —; MF1438_3 → —; MF1439_3 → —; MF1440_3 → UC1440_3; MF1441_3 → UC1441_3 | sense UC llegida: MF1437_3, MF1438_3, MF1439_3 (l'annex la dona en altres mòduls) |
| SSCI0109 | MF1330_1 → UC1330_1; MF1331_1 → UC1331_1; MF1332_1 → UC1332_1 |  |
| SSCI0112 | MF2016_3 → UC2016_3; MF1741_2 → —; MF2017_3 → —; MF2018_3 → —; MF2019_3 → —; MF2020_3 → —; MF2021_3 → — | sense UC llegida: MF1741_2, MF2017_3, MF2018_3, MF2019_3, MF2020_3, MF2021_3 (l'annex la dona en altres mòduls) |
| SSCI0209 | MF1434_3 → UC1434_3; MF1435_3 → —; MF1436_3 → — | sense UC llegida: MF1435_3, MF1436_3 (l'annex la dona en altres mòduls) |
| SSCI0212 | — | sense estructura (els MF de l'annex no quadren amb bc_loe.json); bc_loe.json (deduït): UC0522_1, UC2006_1, UC2007_1 |
| SSCM0108 | MF0972_1 → UC0972_1; MF0996_1 → UC0996_1; MF1087_1 → UC1087_1; MF1088_1 → UC1088_1 |  |
| SSCS0108 | MF0249_2 → —; MF0250_2 → —; MF0251_2 → — | sense UC llegida: MF0249_2, MF0250_2, MF0251_2 (cap UC llegida al certificat) |
| SSCS0208 | MF1016_2 → —; MF1017_2 → —; MF1018_2 → —; MF1019_2 → — | sense UC llegida: MF1016_2, MF1017_2, MF1018_2, MF1019_2 (cap UC llegida al certificat) |
| TCPC0109 | MF0438_1 → UC0438_1; MF0439_1 → UC0439_1; MF0440_1 → UC0440_1 |  |
| TCPC0112 | MF0474_3 → UC0474_3; MF0912_3 → —; MF0916_3 → UC0916_3; MF0917_3 → UC0917_3; MF0918_3 → UC0918_3 | sense UC llegida: MF0912_3 (l'annex la dona en altres mòduls) |
| TCPC0212 | MF1502_2 → UC1502_2; MF1503_2 → —; MF1504_2 → UC1504_2; MF1505_2 → UC1505_2 | sense UC llegida: MF1503_2 (l'annex la dona en altres mòduls) |
| TCPF0109 | MF1224_1 → UC1224_1; MF1225_1 → UC1225_1; MF1226_1 → UC1226_1; MF1227_1 → UC1227_1 |  |
| TCPF0110 | MF1232_1 → UC1232_1; MF1233_1 → UC1233_1 |  |
| TCPF0111 | MF1228_1 → UC1228_1; MF1229_1 → UC1229_1; MF0432_1 → UC0432_1 |  |
| TCPF0112 | MF0441_2 → —; MF0442_2 → —; MF0443_2 → —; MF0444_2 → — | sense UC llegida: MF0441_2, MF0442_2, MF0443_2, MF0444_2 (cap UC llegida al certificat) |
| TCPF0209 | MF0428_1 → UC0428_1; MF0429_1 → UC0429_1; MF0430_1 → UC0430_1 |  |
| TCPF0212 | MF1225_1 → —; MF1234_2 → —; MF1235_2 → —; MF1236_2 → —; MF1237_2 → — | sense UC llegida: MF1225_1, MF1234_2, MF1235_2, MF1236_2, MF1237_2 (cap UC llegida al certificat) |
| TCPF0309 | MF0177_1 → UC0177_1; MF0178_1 → UC0178_1; MF0179_1 → UC0179_1 |  |
| TCPF0312 | MF2056_3 → —; MF2057_3 → UC2057_3; MF2058_3 → — | sense UC llegida: MF2056_3, MF2058_3 (l'annex la dona en altres mòduls) |
| TCPF0412 | MF0474_3 → UC0474_3; MF1005_3 → UC1005_3; MF2173_3 → —; MF2174_3 → UC2174_3; MF2175_3 → —; MF2176_2 → UC2176_2 | sense UC llegida: MF2173_3, MF2175_3 (l'annex la dona en altres mòduls) |
| TCPF0512 | MF0195_2 → —; MF0198_2 → —; MF0199_2 → UC0199_2 | sense UC llegida: MF0195_2, MF0198_2 (l'annex la dona en altres mòduls) |
| TCPF0612 | MF0195_2 → —; MF0196_2 → UC0196_2; MF0197_2 → UC0197_2 | sense UC llegida: MF0195_2 (l'annex la dona en altres mòduls) |
| TCPF0712 | MF0474_3 → UC0474_3; MF0912_3 → —; MF0913_3 → UC0913_3; MF0914_3 → UC0914_3; MF0915_3 → UC0915_3 | sense UC llegida: MF0912_3 (l'annex la dona en altres mòduls) |
| TCPF0812 | MF1506_3 → UC1506_3; MF1507_3 → UC1507_3; MF1508_3 → UC1508_3; MF1509_3 → UC1509_3 |  |
| TCPF0912 | MF1517_3 → UC1517_3; MF1518_3 → UC1518_3; MF1519_3 → —; MF1520_3 → —; MF1521_3 → — | sense UC llegida: MF1519_3, MF1520_3, MF1521_3 (l'annex la dona en altres mòduls) |
| TCPN0109 | MF1230_1 → UC1230_1; MF1231_1 → UC1231_1; MF0432_1 → UC0432_1; MF0637_1 → — | sense UC llegida: MF0637_1 (l'annex la dona en altres mòduls) |
| TCPN0112 | MF0180_2 → UC0180_2; MF0188_2 → UC0188_2; MF0189_2 → UC0189_2; MF0190_2 → UC0190_2 |  |
| TCPN0212 | MF0180_2 → UC0180_2; MF0188_2 → —; MF0890_2 → UC0890_2; MF0891_2 → — | sense UC llegida: MF0188_2, MF0891_2 (l'annex la dona en altres mòduls) |
| TCPN0312 | MF0434_1 → —; MF0435_1 → UC0435_1; MF0436_1 → UC0436_1; MF0437_1 → — | sense UC llegida: MF0434_1, MF0437_1 (l'annex la dona en altres mòduls) |
| TCPN0412 | MF0453_3 → UC0453_3; MF0900_3 → UC0900_3; MF0901_3 → UC0901_3; MF0902_3 → — | sense UC llegida: MF0902_3 (l'annex la dona en altres mòduls) |
| TCPN0512 | MF0191_2 → UC0191_2; MF0887_2 → UC0887_2; MF0888_2 → UC0888_2; MF0889_2 → UC0889_2 |  |
| TCPN0612 | MF0191_2 → UC0191_2; MF0192_2 → UC0192_2; MF0193_2 → UC0193_2; MF0194_2 → UC0194_2 |  |
| TCPP0110 | MF0431_1 → UC0431_1; MF0432_1 → UC0432_1; MF0433_1 → UC0433_1 |  |
| TCPP0112 | MF0453_3 → UC0453_3; MF1242_3 → UC1242_3; MF1243_3 → UC1243_3; MF1244_3 → UC1244_3 |  |
| TCPP0212 | MF0180_2 → UC0180_2; MF0897_2 → UC0897_2; MF0898_2 → UC0898_2; MF0899_2 → UC0899_2 |  |
| TCPP0312 | MF0180_2 → UC0180_2; MF0181_2 → UC0181_2; MF0182_2 → UC0182_2 |  |
| TCPP0412 | MF1238_3 → UC1238_3; MF1239_3 → UC1239_3; MF1240_2 → —; MF1241_3 → UC1241_3 | sense UC llegida: MF1240_2 (l'annex la dona en altres mòduls) |
| TCPP0512 | MF0453_3 → UC0453_3; MF0460_3 → UC0460_3; MF0461_3 → —; MF0462_3 → UC0462_3; MF0463_3 → UC0463_3 | sense UC llegida: MF0461_3 (l'annex la dona en altres mòduls) |
| TCPP0612 | MF0180_2 → UC0180_2; MF0183_2 → UC0183_2; MF0184_2 → UC0184_2 |  |
| TCPP0712 | MF0180_2 → UC0180_2; MF0894_2 → UC0894_2; MF0895_2 → UC0895_2; MF0896_2 → UC0896_2 |  |
| TCPP0812 | MF0453_3 → UC0453_3; MF0469_3 → UC0469_3; MF0470_3 → —; MF0471_3 → UC0471_3; MF0472_3 → UC0472_3; MF0473_3 → UC0473_3 | sense UC llegida: MF0470_3 (l'annex la dona en altres mòduls) |
| TMVB0111 | MF0629_2 → UC0629_2; MF0630_2 → —; MF0631_2 → UC0631_2 | sense UC llegida: MF0630_2 (l'annex la dona en altres mòduls) |
| TMVB0211 | MF0632_2 → UC0632_2; MF0633_2 → UC0633_2 |  |
| TMVG0109 | MF0620_1 → UC0620_1; MF0623_1 → UC0623_1; MF0624_1 → UC0624_1 |  |
| TMVG0110 | MF0138_3 → UC0138_3; MF0139_3 → UC0139_3; MF0140_3 → UC0140_3; MF0137_3 → UC0137_3 |  |
| TMVG0209 | MF0626_2 → —; MF0627_2 → —; MF0628_2 → UC0628_2 | sense UC llegida: MF0626_2, MF0627_2 (l'annex la dona en altres mòduls) |
| TMVG0210 | MF0849_2 → —; MF0850_2 → UC0850_2; MF0851_2 → UC0851_2; MF0852_2 → UC0852_2 | sense UC llegida: MF0849_2 (l'annex la dona en altres mòduls) |
| TMVG0309 | MF0130_2 → UC0130_2; MF0131_2 → UC0131_2 |  |
| TMVG0310 | MF0629_2 → UC0629_2; MF0853_2 → UC0853_2 |  |
| TMVG0409 | MF0132_2 → UC0132_2; MF0133_2 → UC0133_2 |  |
| TMVI0108 | MF1461_2 → UC1461_2; MF1462_2 → UC1462_2; MF1463_2 → UC1463_2; MF1464_2 → UC1464_2 |  |
| TMVI0112 | MF1461_2 → UC1461_2; MF1466_2 → UC1462_2; MF1467_3 → UC1467_2 |  |
| TMVI0208 | MF1461_2 → UC1461_2; MF1462_2 → UC1462_2; MF1463_2 → UC1463_2; MF1465_2 → UC1465_2 |  |
| TMVL0109 | MF0620_1 → UC0620_1; MF0621_1 → UC0621_1; MF0622_1 → UC0622_1 |  |
| TMVL0209 | MF0127_2 → UC0127_2; MF0128_2 → UC0128_2; MF0129_2 → UC0129_2 |  |
| TMVL0309 | MF0124_2 → UC0124_2; MF0125_2 → UC0125_2; MF0126_2 → UC0126_2 |  |
| TMVL0409 | MF0123_2 → UC0123_2; MF0625_2 → UC0625_2 |  |
| TMVL0509 | MF0122_2 → —; MF0123_2 → — | sense UC llegida: MF0122_2, MF0123_2 (cap UC llegida al certificat) |
| TMVL0609 | MF0134_3 → UC0134_3; MF0135_3 → UC0135_3; MF0136_3 → UC0136_3; MF0137_3 → UC0137_3 |  |
| TMVO0109 | MF1315_1 → UC1315_1; MF1316_1 → — | sense UC llegida: MF1316_1 (l'annex la dona en altres mòduls) |
| TMVO0111 | MF2000_3 → UC2000_3; MF2001_3 → UC2001_3; MF2002_3 → UC2002_3; MF2003_2 → UC2003_2; MF2004_3 → UC2004_3; MF2005_2 → UC2005_2; MF0809_3 → UC0809_3 |  |
| TMVO0112 | MF2209_1 → UC2209_1; MF2210_1 → UC2210_1; MF2211_1 → UC2211_1; MF2212_1 → UC2212_1 |  |
| TMVO0212 | MF2213_2 → UC2213_2; MF2214_2 → UC2214_2; MF2215_2 → UC2215_2; MF2216_2 → —; MF2217_2 → UC2217_2 | sense UC llegida: MF2216_2 (l'annex la dona en altres mòduls) |
| TMVU0110 | MF0620_1 → UC0620_1; MF1458_1 → UC1458_1; MF1459_1 → UC1459_1; MF1460_1 → UC1460_1 |  |
| TMVU0111 | MF1841_2 → —; MF1842_2 → —; MF1843_2 → —; MF1844_2 → — | sense UC llegida: MF1841_2, MF1842_2, MF1843_2, MF1844_2 (cap UC llegida al certificat) |
| TMVU0112 | MF0132_2 → UC0132_2; MF0133_2 → UC0133_2; MF1835_2 → UC1835_2; MF1836_2 → UC1836_2; MF1837_2 → UC1837_2 |  |
| TMVU0210 | MF1455_1 → UC1455_1; MF1456_1 → UC1456_1; MF1457_1 → UC1457_1 |  |
| TMVU0211 | MF1838_2 → —; MF1839_2 → UC1839_2; MF1840_2 → — | sense UC llegida: MF1838_2, MF1840_2 (l'annex la dona en altres mòduls) |
| TMVU0212 | MF1831_2 → UC1831_2; MF1832_2 → UC1832_2; MF1833_2 → UC1833_2; MF1834_2 → UC1834_2 |  |
| TMVU0311 | MF1827_2 → —; MF1828_2 → UC1828_2; MF1829_2 → UC1829_2; MF1830_2 → UC1830_2 | sense UC llegida: MF1827_2 (l'annex la dona en altres mòduls) |
| TMVU0312 | MF1996_3 → —; MF1997_3 → —; MF1998_3 → UC1998_3; MF1999_3 → —; MF1993_3 → UC1993_3 | sense UC llegida: MF1996_3, MF1997_3, MF1999_3 (l'annex la dona en altres mòduls) |
| TMVU0412 | MF1994_3 → UC1994_3; MF1995_3 → UC1995_3; MF1993_3 → UC1993_3 |  |
| TMVU0512 | MF1990_3 → —; MF1991_3 → UC1991_3; MF1992_3 → UC1992_3; MF1993_3 → UC1993_3 | sense UC llegida: MF1990_3 (l'annex la dona en altres mòduls) |
| VICF0109 | MF0646_1 → UC0646_1; MF0647_1 → UC0647_1; MF0648_1 → UC0648_1 |  |
| VICF0110 | MF0653_2 → —; MF0654_2 → UC0654_2; MF0655_2 → UC0655_2; MF0656_2 → UC0656_2 | sense UC llegida: MF0653_2 (l'annex la dona en altres mòduls) |
| VICF0111 | MF0662_3 → UC0662_3; MF0663_3 → UC0663_3; MF0664_3 → UC0664_3; MF0665_3 → UC0665_3 |  |
| VICF0209 | MF0649_1 → UC0649_1; MF0650_1 → UC0650_1; MF0651_1 → UC0651_1; MF0652_1 → UC0652_1 |  |
| VICF0210 | MF0657_2 → UC0657_2; MF0658_2 → UC0658_2; MF0659_2 → UC0659_2; MF0660_2 → UC0660_2; MF0661_2 → UC0661_2 |  |
| VICF0211 | MF0666_3 → UC0666_3; MF0667_3 → UC0667_3; MF0668_3 → UC0668_3; MF0664_3 → UC0664_3; MF0665_3 → UC0665_3 |  |
| VICF0311 | MF0155_3 → UC0155_3; MF0156_3 → UC0156_3 |  |
| VICF0411 | MF0148_2 → UC0148_2; MF0149_2 → UC0149_2; MF0150_2 → UC0150_2 |  |
| VICI0109 | MF0643_1 → UC0648_1; MF0644_1 → UC0647_1; MF0645_1 → — | sense UC llegida: MF0645_1 (l'annex la dona en altres mòduls) |
| VICI0110 | MF0144_1 → UC0144_1; MF0145_1 → UC0145_1; MF0146_1 → —; MF0147_1 → UC0147_1 | sense UC llegida: MF0146_1 (l'annex la dona en altres mòduls) |
| VICI0112 | MF2053_2 → UC2053_2; MF2054_2 → UC2054_2; MF2055_2 → — | sense UC llegida: MF2055_2 (l'annex la dona en altres mòduls) |
| VICI0212 | MF0672_3 → UC0672_3; MF0673_3 → UC0673_3; MF0674_3 → UC0674_3; MF0664_3 → UC0664_3; MF0665_3 → UC0665_3 |  |
| VICI0312 | — | sense estructura (els MF de l'annex no quadren amb bc_loe.json); bc_loe.json (deduït): UC0664_3, UC0665_3, UC0669_3, UC0670_3, UC0671_3 |
| VICI0412 | MF0151_2 → —; MF0152_2 → —; MF0153_2 → —; MF0154_2 → — | sense UC llegida: MF0151_2, MF0152_2, MF0153_2, MF0154_2 (cap UC llegida al certificat) |
