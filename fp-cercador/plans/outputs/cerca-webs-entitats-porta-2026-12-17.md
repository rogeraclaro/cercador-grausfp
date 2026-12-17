# Pla 120, pas 1: la prova amb 5 especialitats més (2026-12-17)

Script: `cerca-webs-entitats-porta.py`. 262 webs d'entitats de teleformació, 3.757 peticions, sense cap model.
41 webs (16%) il·legibles: caigudes, bloquejades o vetades per robots.txt.

| Especialitat | Webs mirades | Webs amb alguna pàgina candidata* | Llegit a mà |
|---|---|---|---|
| SANP0008 Al·lèrgens en restauració | 93 | 10 | **Útil**: Aspasia, Konectia («matrícula abierta»), Item («octubre 2026 – enero 2027»), Centro Gastronómico (2026); de pagament Conforsa 39 € i Adams 300 € |
| ADGD135PO Gestió del temps | 128 | 22 | **Útil**: Adams gratuït (inici 14/01/2027) i de pagament 15 €; Conforsa 29 €; Formtec (només autònoms valencians) |
| IFCT095PO Python i Django | 65 | 3 | Dubtós: 2 centres l'anuncien sense dates ni preu |
| ARGG002PO Illustrator bàsic | 120 | 14 | Dubtós: 2 centres l'anuncien sense dates ni preu; la resta, altres cursos, blogs o venda a empreses |
| CTRL0028 Anglès C2 | 17 | 0 | Res |

\* Inclou blogs, llibres i cursos semblants amb un altre codi.

- **Porta (≥ 3 de 5 amb resultat útil): no es passa.** 2 de 5 amb criteri estricte; 4 de 5 si «l'anuncien» compta.
- Recall: 50 comprovacions (10 per especialitat) en 47 webs «sense resultat», fins a 60 pàgines cadascuna: cap curs
  perdut. 17 d'aquestes webs tenien menys de 4 pàgines llegibles, així que la comprovació és parcial.
- Paranys vistos: FEI diu «arrancará el próximo 9 de octubre» sense any; Smartmind ven el contingut a centres, no a alumnes;
  Alborán conserva fitxes del 2013.
- DeepSeek no s'ha provat: sense passar el primer criteri, no canvia la decisió.

## Alternativa provada: botó que obre Google limitat a les webs (`site:a OR site:b…`)

SSCE22, grups de 15 webs. **No serveix així**: a les 2 cerques que van respondre, Google va tornar pàgines de fora de les
webs demanades (cevirtualtenerife.es, Ateneo, Junta de Andalucía), o sigui que no respecta un filtre tan llarg. A la tercera va demanar
un captcha i la prova es va aturar: no s'ha pogut comptar quants dels 7 centres coneguts surten. Grups més petits, sense
provar, voldrien dir moltes pestanyes (62 webs de 5 en 5 = 13).

Comptant SSCE22, la cerca pròpia dona resultat útil a 3 de 6 cursos.
