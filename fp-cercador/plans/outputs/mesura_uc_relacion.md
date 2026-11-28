# Mesura: apartat «Relación de unidades de competencia» dels annexos (pla 107, pas 1)

Data: 2026-11-28. Només lectura: `c_loe_estructura.json` no es regenera. Generat per `scripts/measure_uc_relacion.py`.

Apartat = des de «Relación de unidades de competencia que configuran el certificado» fins a «Competencia general» (o «Entorno profesional»). Hi compten els codis `UC…` tal com s'imprimeixen; «estricte» vol dir exactament `UC####_N`.

## Annexos

| Estat | Certificats |
|---|---|
| apartat | 484 |
| apartat amb el títol il·legible | 82 |
| sense segment (escanejat) | 9 |
| sense PDF | 5 |
| **Total** | 580 |

- Certificats amb algun codi estricte a l'apartat: **565**. Codis estrictes: 2241.
- Codis no estrictes a l'apartat: 1: TCPF0912 `UC1517-3` → `UC1517_3`.

## Parells de `bc_loe.json` (deduïts)

| Què | Parells |
|---|---|
| Total | 2328 |
| Confirmats per l'apartat (codi estricte idèntic) | 2238 |
| Confirmats per l'apartat només corregint una errada evident | 1 |
| Confirmats per la frase de cada mòdul (lector actual) | 1793 |
| Confirmats per l'apartat o per la frase | 2248 |
| **No confirmats per cap de les dues** | **80** |

- Codis estrictes de l'apartat que `bc_loe.json` no té: 3: MAPN0310 `UC0010_1`, QUIE0108 `UC0048_2`, TMVI0112 `UC1467_2`.
- Certificats amb totes dues lectures: 502; l'apartat hi afegeix UC que la frase no captura en 159; **contradiccions** (la frase dona un codi que l'apartat no porta): 21: ADGN0110 (apartat — / frase UC0233_2); ARGA0211 (apartat — / frase UC1352_3); ARGG0212 (apartat UC2229_3, UC2232_3, UC2234_3 / frase UC2234_2); ARGT0411 (apartat — / frase UC0200_2, UC1343_2); ARTG0512 (apartat UC2118_3, UC2127_3 / frase UC0217_3); ELEQ0208 (apartat UC1274_3 / frase UC1274_2); ELES0311 (apartat UC1580_3 / frase UC1564_2); EOCO0112 (apartat UC1360_2 / frase UC1360_3); EOCO0212 (apartat UC1360_2, UC2145_3 / frase UC1360_3); HOTR0109 (apartat UC1333_1, UC1334_1 / frase UC7033_1, UC7034_1); HOTU0109 (apartat UC0711_2, UC1042_2 / frase UC0142_2); IEXD0409 (apartat UC1360_2 / frase UC1360_3); IEXM0109 (apartat UC0857_1 / frase UC0857_0); IMAI0110 (apartat UC1881_2 / frase UC1882_2); IMAQ0208 (apartat UC1283_3 / frase UC1287_3); INAD0110 (apartat UC0763_2 / frase UC0763_3); MAMB0210 (apartat UC1360_2 / frase UC1360_3); SEAD0311 (apartat — / frase UC1751_3); TCPF0912 (apartat UC1519_3, UC1520_3, UC1521_3 / frase UC1517_3); TMVI0112 (apartat UC1466_2 / frase UC1462_2); VICI0109 (apartat UC0643_1, UC0644_1, UC0645_1 / frase UC0647_1, UC0648_1).

## Efecte sobre les convalidacions

| UC que es fan servir | Arestes C→D | Amb algun mòdul convalidat | Mòduls convalidats |
|---|---|---|---|
| Ara (deduïdes) | 1067 | 677 | 1341 |
| Frase de cada mòdul (pas 0) | 865 | 502 | 911 |
| Només l'apartat (estrictes) | 1018 | 649 | 1281 |
| Apartat + frase | 1029 | 654 | 1288 |

## Parells no confirmats

| Certificat | UC deduïda | Estat de l'annex | Codis de l'apartat |
|---|---|---|---|
| ADGN0110 | UC2177_3 | apartat amb el títol il·legible | UC1796_3, UC2178_3, UC2179_3, UC2180_2, UC2181_2, UC0991_3, UC0992_3 |
| ADGN0210 | UC1793_3 | apartat amb el títol il·legible | UC1794_3, UC1795_2, UC1796_3, UC1797_2, UC1798_3, UC1799_3, UC0991_3, UC0233_2 |
| AFDA0111 | UC0272_2 | sense segment (escanejat) | — |
| AFDA0111 | UC0273_3 | sense segment (escanejat) | — |
| AFDA0111 | UC1663_3 | sense segment (escanejat) | — |
| AFDA0111 | UC1664_3 | sense segment (escanejat) | — |
| AFDA0111 | UC1665_3 | sense segment (escanejat) | — |
| AFDA0112 | UC1077_2 | apartat amb el títol il·legible | UC1076_2, UC1078_2, UC0272_2 |
| AFDA0611 | UC0506_2 | apartat amb el títol il·legible | UC0505_2, UC0507_2, UC0272_2 |
| ARGA0111 | UC0687_2 | apartat amb el títol il·legible | UC0925_2 |
| ARGA0111 | UC0924_2 | apartat amb el títol il·legible | UC0925_2 |
| ARGA0211 | UC1353_3 | apartat amb el títol il·legible | UC1354_3, UC1355_3, UC1356_3 |
| ARGA0311 | UC0687_2 | apartat amb el títol il·legible | UC2101_2, UC2102_2, UC2103_2 |
| ARGI0310 | UC0200_2 | sense segment (escanejat) | — |
| ARGI0310 | UC0201_2 | sense segment (escanejat) | — |
| ARGI0310 | UC1348_2 | sense segment (escanejat) | — |
| ARGI0310 | UC1349_1 | sense segment (escanejat) | — |
| ARGT0111 | UC2138_1 | apartat amb el títol il·legible | UC1668_1 |
| ARGT0111 | UC2139_1 | apartat amb el títol il·legible | UC1668_1 |
| ARTA0111 | UC1698_2 | apartat amb el títol il·legible | UC1699_2, UC1700_2, UC1690_2 |
| ARTB0111 | UC2041_2 | apartat amb el títol il·legible | UC2042_2, UC2043_2, UC2044_2, UC1690_2 |
| COML0211 | UC2183_3 | apartat amb el títol il·legible | UC2182_3, UC2061_3, UC2184_3, UC1006_2 |
| COMT0111 | UC1701_3 | apartat amb el títol il·legible | UC0810_3, UC0811_2, UC1001_3, UC1002_2 |
| ENAA0112 | UC1196_3 | apartat amb el títol il·legible | UC2204_3, UC2205_3, UC2206_3, UC2207_3 |
| ENAA0112 | UC2208_3 | apartat amb el títol il·legible | UC2204_3, UC2205_3, UC2206_3, UC2207_3 |
| EOCB0110 | UC1933_2 | apartat amb el títol il·legible | UC0871_1, UC0873_1, UC1934_2, UC1935_2, UC1360_2 |
| EOCB0310 | UC1320_1 | apartat amb el títol il·legible | UC0869_1, UC0871_1, UC1938_2, UC1942_2, UC1943_2, UC1941_2, UC1360_2 |
| EOCH0108 | UC0276_1 | sense segment (escanejat) | — |
| EOCH0108 | UC0277_1 | sense segment (escanejat) | — |
| EOCH0108 | UC0278_1 | sense segment (escanejat) | — |
| EOCH0108 | UC0869_1 | sense segment (escanejat) | — |
| FMEA0211 | UC1849_2 | apartat amb el títol il·legible | UC1845_2, UC1846_2, UC1847_2, UC1848_2 |
| FMEM0111 | UC2159_3 | apartat amb el títol il·legible | UC2160_3, UC2161_3, UC2162_3, UC2163_3 |
| FMEM0211 | UC2166_3 | apartat amb el títol il·legible | UC2164_3, UC2165_3, UC2167_3 |
| FMEM0311 | UC2156_3 | apartat amb el títol il·legible | UC2155_3, UC2157_3 |
| FMEM0311 | UC2158_3 | apartat amb el títol il·legible | UC2155_3, UC2157_3 |
| FMEM0411 | UC2152_3 | apartat amb el títol il·legible | UC2151_3, UC2153_3 |
| FMEM0411 | UC2154_3 | apartat amb el títol il·legible | UC2151_3, UC2153_3 |
| HOTA0108 | UC0707_1 | apartat | UC0706_1, UC0708_1 |
| HOTU0111 | UC0272_2 | sense segment (escanejat) | — |
| HOTU0111 | UC0711_2 | sense segment (escanejat) | — |
| HOTU0111 | UC1043_2 | sense segment (escanejat) | — |
| HOTU0111 | UC1044_2 | sense segment (escanejat) | — |
| HOTU0111 | UC2190_2 | sense segment (escanejat) | — |
| HOTU0111 | UC2191_2 | sense segment (escanejat) | — |
| HOTU0111 | UC2192_2 | sense segment (escanejat) | — |
| HOTU0111 | UC2193_2 | sense segment (escanejat) | — |
| IFCD0112 | UC0223_3 | apartat amb el títol il·legible | UC0226_3, UC0227_3 |
| IMPE0211 | UC1255_3 | apartat amb el títol il·legible | UC1254_3, UC0066_2, UC1256_3, UC1257_3, UC1258_2, UC1259_3 |
| INAJ0110 | UC0556_3 | sense segment (escanejat) | — |
| INAJ0110 | UC0557_3 | sense segment (escanejat) | — |
| INAJ0110 | UC0558_3 | sense segment (escanejat) | — |
| INAJ0110 | UC0565_3 | sense segment (escanejat) | — |
| INAJ0110 | UC0566_3 | sense segment (escanejat) | — |
| INAJ0110 | UC0567_3 | sense segment (escanejat) | — |
| MAMD0209 | UC0162_1 | sense segment (escanejat) | — |
| MAMD0209 | UC0173_1 | sense segment (escanejat) | — |
| MAMD0209 | UC0882_1 | sense segment (escanejat) | — |
| MAPU0112 | UC1620_2 | sense segment (escanejat) | — |
| MAPU0112 | UC1621_2 | sense segment (escanejat) | — |
| MAPU0112 | UC1622_2 | sense segment (escanejat) | — |
| QUIB0108 | UC0574_3 | sense segment (escanejat) | — |
| QUIB0108 | UC0575_3 | sense segment (escanejat) | — |
| QUIB0108 | UC0576_3 | sense segment (escanejat) | — |
| QUIB0108 | UC0577_3 | sense segment (escanejat) | — |
| QUIB0108 | UC0578_3 | sense segment (escanejat) | — |
| QUIB0108 | UC0579_3 | sense segment (escanejat) | — |
| QUIE0108 | UC0048_3 | apartat | UC0045_2, UC0046_2, UC0047_2, UC0048_2 |
| SANT0108 | UC0072_2 | sense segment (escanejat) | — |
| SANT0108 | UC0360_2 | sense segment (escanejat) | — |
| SANT0108 | UC0361_2 | sense segment (escanejat) | — |
| SANT0108 | UC0362_2 | sense segment (escanejat) | — |
| SEAD0511 | UC1968_3 | apartat amb el títol il·legible | UC1967_3, UC1969_3, UC1970_2, UC0272_2 |
| SSCG0211 | UC1438_3 | apartat amb el títol il·legible | UC1437_3, UC1439_3, UC1440_3, UC1441_3 |
| TMVI0112 | UC1467_3 | apartat amb el títol il·legible | UC1461_2, UC1466_2, UC1467_2 |
| TMVU0111 | UC1841_2 | apartat amb el títol il·legible | UC1844_2 |
| TMVU0111 | UC1842_2 | apartat amb el títol il·legible | UC1844_2 |
| TMVU0111 | UC1843_2 | apartat amb el títol il·legible | UC1844_2 |
| TMVU0211 | UC1840_2 | apartat amb el títol il·legible | UC1838_2, UC1839_2 |
| TMVU0311 | UC1827_2 | apartat amb el títol il·legible | UC1828_2, UC1829_2, UC1830_2 |

## Certificats sense apartat llegible

AFDA0111 (sense segment (escanejat)), AFDA0119_2 (sense PDF), ARGI0310 (sense segment (escanejat)), COML0121_1 (sense PDF), EOCH0108 (sense segment (escanejat)), FMEC0119_2 (sense PDF), FMEC0219_2 (sense PDF), FMEC0319_2 (sense PDF), HOTU0111 (sense segment (escanejat)), INAJ0110 (sense segment (escanejat)), MAMD0209 (sense segment (escanejat)), MAPU0112 (sense segment (escanejat)), QUIB0108 (sense segment (escanejat)), SANT0108 (sense segment (escanejat))
