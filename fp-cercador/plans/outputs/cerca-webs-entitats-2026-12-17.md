# Prova: buscar un curs a les webs de les entitats SEPE (2026-12-17)

Cas: SSCE22, 72 entitats autoritzades en teleformació, 62 webs diferents (63 URL; adams.es hi és dues vegades).
Script: `cerca-webs-entitats-spike.py` (llegeix `ents.json`: nom, provincia, web). Sense cap LLM: regles, i els textos
llegits a mà. Respecta robots.txt, màxim una petició cada 0,7 s per web. Segona passada: dominis principals dels campus
i webs que havien fallat, amb més temps.

## Resultat: 7 webs tenen el curs exacte

| Web | Què hi diu | Estat |
|---|---|---|
| grupoaspasia.com (Catalunya, Cantàbria) | «Inscripciones abiertas», gratuït, sense dates | a confirmar |
| autoocupacio.org (Barcelona) | «Inscripciones abiertas», 100% subvencionat, sense dates | a confirmar |
| adams.es | «Plazas agotadas», llista d'espera (gratuït); 150 € (privat, 50 h) | privat a la venda |
| atperson.com | «Desde 100€», en línia, 60 h | privat a la venda |
| abutarque.com | Curs privat, teleformació, sense preu ni dates | a confirmar |
| formacionypersonas.com | «PLAZAS AGOTADAS» | esgotat |
| alpeformacion.es | Edicions de 2025 | passat |

- Autoocupació té també una pàgina d'una edició acabada (02/06–30/07/2026) que encara porta «¡Inscríbete Ahora!».
- Unes 12 webs no es van poder llegir: 4 ho prohibeixen a robots.txt; la resta, caigudes, bloquejades o buides.
- Diverses «webs» del SEPE són un campus Moodle amb login. Provar el domini principal va trobar Atperson.
- 4 webs van donar fals positiu: pàgines «cap resultat per a…» que repeteixen la cerca.
- Dues cerques web generals del mateix curs no van trobar cap d'aquestes 7 webs.

## Límits
Un sol curs. No s'han revisat a mà les webs sense resultat: en pot faltar algun. No s'ha provat DeepSeek.
«Inscripcions obertes» és text de la web, no una convocatòria verificada.
