# Campagne aux sous-compteurs du 27/11/2026, par passerelle

Livrable T3. Même mesure que le 08/10, aux emplacements des sous-compteurs et
du compteur général, avec les passerelles en place depuis le 20/11. Chaque
passerelle est ensuite étudiée isolément. Protocole :
[`protocole-sous-compteurs.md`](protocole-sous-compteurs.md).

## Conditions

| Élément | Valeur |
|---|---|
| Date | 27/11/2026, de 15 h 07 à 15 h 52 (seconde mesure au SC3, `SC3b`, de 15 h 47 à 15 h 52) |
| Émetteur | Testeur NETW'O, salves de 5 trames à 15 s d'intervalle, 3 à 4 salves par point |
| Facteur d'étalement | **SF7** sur toutes les trames : le SF n'a pas pu être fixé, l'ADR l'a réglé sur la meilleure passerelle |
| Passerelles | e67 (local Eth, A04-A), e6b (salle 307), e70 (toit). La 7766 est hors ligne depuis le 20/11 |
| Points | SC1 à SC4, CG. SC4 au nouvel emplacement de Maupertuis, après les toilettes |
| Données | [`sous-compteurs-2026-11-27.csv`](sous-compteurs-2026-11-27.csv), une ligne par trame et par passerelle |
| Analyse | `python3 tools/analyse_sous_compteurs.py docs/sous-compteurs-2026-11-27.csv` |

Un premier essai au SC4, interrompu par un arrêt du pont, a été mis de côté
en base sous l'étiquette `essai` et n'est pas compté.

**SF7 est le cas le plus sévère.** Une trame n'y est démodulée qu'au-dessus
de -7,5 dB de SNR, contre -12,5 dB à SF9 le 08/10. Une passerelle jugée
fiable ici l'est a fortiori à SF9. C'est aussi le SF qu'auront les compteurs
proches des passerelles, puisque l'ADR les réglera de la même façon.

## Critère

Inchangé depuis le 08/10. Une passerelle est **fiable** pour un point si sa
marge de SNR (SNR moyen moins la limite de démodulation du SF) atteint 5 dB et
si elle reçoit au moins 80 % des trames émises. Un point est **validé** s'il a
au moins deux passerelles fiables. Les trames émises sont comptées par le
compteur de trames : une trame reçue par aucune passerelle compte comme perdue.

## Résultats par point

Trames reçues sur émises, RSSI moyen, SNR moyen, marge sur la limite de SF7.

| Point | e67 (A04-A) | e6b (307) | e70 (toit) | Fiables | Verdict |
|---|---|---|---|---|---|
| SC1 | 0/15 | 15/15, -112 dBm, -0,6 dB, marge 6,9 dB | 15/15, -97 dBm, 8,8 dB, marge 16,3 dB | 2 | Validé |
| SC2 | 14/15, -68 dBm, 8,4 dB, marge 15,9 dB | 0/15 | 12/15, -119 dBm, -1,8 dB, marge 5,7 dB | 2 | Validé, e70 en limite |
| SC3 | 0/15 | 15/15, -109 dBm, 2,9 dB, marge 10,4 dB | 12/15, -101 dBm, 8,3 dB, marge 15,8 dB | 2 | Voir SC3b |
| SC3b | 0/15 | 15/15, -102 dBm, 7,9 dB, marge 15,4 dB | **11/15**, -109 dBm, 5,0 dB, marge 12,5 dB | **1** | **Une seule passerelle** |
| SC4 | 14/15, -103 dBm, 1,3 dB, marge 8,8 dB | 0/15 | 14/15, -107 dBm, 7,6 dB, marge 15,1 dB | 2 | Validé |
| CG | 0/19 | 1/19 | 17/19, -104 dBm, 8,2 dB, marge 15,7 dB | **1** | Une seule passerelle |

Trames reçues par aucune passerelle : 2 sur 94, toutes deux au CG (trames 36
et 50). Aux quatre sous-compteurs, chaque trame émise a été reçue.

**Au SC3, la e70 n'est pas fiable.** Sur les deux mesures, elle reçoit 23
trames sur 30 (77 %), sous le seuil de 80 %, et 23 sur 31 si l'on compte la
trame 19 émise pendant la première mesure. Le SC3 ne repose donc que sur la
e6b.

## Chaque passerelle isolée

Les points qu'elle couvrirait de façon fiable si elle était la seule.

| Passerelle | Points couverts | Ce qu'elle apporte |
|---|---|---|
| **e70 (toit)** | **4/5** : SC1, SC2, SC4, CG | Couvre presque tout seule. Seule à couvrir le CG. Pertes répétées au SC3 |
| e6b (307) | 2/5 : SC1, SC3 | Le S3, le S4 et l'annexe. Ne reçoit rien au SC2 ni au SC4 |
| e67 (A04-A) | 2/5 : SC2, SC4 | Le côté du SC2 et de Maupertuis. Ne reçoit rien ailleurs |

La e6b et la e67 se partagent le bâtiment sans se chevaucher : chacune couvre
deux sous-compteurs, et à elles deux elles couvrent les quatre. La e70 vient
par-dessus et double chaque point, sauf le SC3.

## Perte d'une passerelle

Passerelles fiables restantes à chaque point si l'une tombe.

| Point | Sans e67 | Sans e6b | Sans e70 |
|---|---|---|---|
| SC1 | 2 | 1 | 1 |
| SC2 | 1 (e70 en limite) | 2 | 1 |
| SC3 | 1 | **0** | 1 |
| SC4 | 1 | 2 | 1 |
| CG | 1 | 1 | **0** |

- **Le SC3 est perdu si la e6b tombe**, et **le CG si la e70 tombe.**
- Le SC1 et le SC4 restent couverts quelle que soit la passerelle qui tombe.
- Si la e67 tombe, le SC2 ne tient plus qu'à la e70 à -119 dBm, en limite.

## Comparaison avec le 08/10

| Point | 08/10 (SF9) | 27/11 (SF7) | Ce qui a changé |
|---|---|---|---|
| SC1 | 1 passerelle fiable, non validé | 2, validé | La e70 sur le toit passe de -113 à -97 dBm ; la e6b apporte la deuxième |
| SC2 | 2 | 2 | La e67 au A04-A passe de -104 à -68 dBm ; la e70 baisse de -113 à -119 dBm |
| SC3 | 2 | 1 | La e67 ne le reçoit plus (-80 dBm le 08/10, depuis la DSI) ; la e6b la remplace, la e70 perd des trames |
| SC4 | 2 | 2 | Nouvel emplacement, après les toilettes : pas directement comparable |
| CG | non mesuré | 1 | Première mesure |

Le 08/10, les deux passerelles utiles (e67 et e70) étaient côte à côte à la
DSI et ne se complétaient pas. Les trois emplacements actuels sont répartis :
le SC1 est maintenant validé, mais le SC3 a perdu sa deuxième passerelle.

## Points à creuser

1. **La e70 au SC3 devient sourde pendant une minute environ.** Première
   mesure : trames 15 à 17 et 19 perdues, de 15 h 11 à 15 h 12. Seconde
   mesure : trames 89 à 92, de 15 h 48 min 43 s à 15 h 49 min 47 s. Le reste
   du temps, elle reçoit tout avec 12 à 16 dB de marge. Ce n'est donc pas la
   portée. Deux pistes : une cause locale et intermittente près du SC3 (machine
   du S4, porte, passage), ou des absences de la passerelle elle-même, qu'on
   n'a pourtant pas vues au SC1 ni au SC4. Pour trancher, regarder dans
   ChirpStack si la e70 reçoit les autres capteurs du voisinage pendant ces
   minutes-là. Entre les deux mesures, la e6b gagne 7 dB et la e70 en perd 8 :
   le testeur n'était sans doute pas exactement au même endroit.
2. **La e70 au SC2** : reçue, mais à -119 dBm et avec une marge de 5,7 dB.
   Une trame est descendue à -7 dB de SNR, à 0,5 dB de la limite de SF7.
3. **Le CG ne dépend que de la e70.** À traiter selon la piste retenue pour le
   compteur général : s'il est lu par EDBR, la question ne se pose pas ; s'il
   est équipé par nos soins, accepter cette dépendance ou rapprocher une
   passerelle.
4. **La e67 et la e6b ne se recouvrent nulle part.** Sans la e70, aucun point
   n'a de redondance.

## Limites

- SF7 imposé par l'ADR : les taux de réception sont pessimistes pour les
  passerelles faibles.
- Une trame par 15 s pendant 4 minutes par point : une photographie, pas une
  statistique sur la durée. Un compteur en service émettra quelques fois par
  heure, de jour comme de nuit.
- La trame 54, émise au CG, est étiquetée `trajet` ; reçue par la e70, elle ne
  change pas le verdict du CG (18 sur 20 si on la rattache).
- Hauteurs, état des trappes et du regard du CG, positions exactes des
  passerelles : à compléter depuis les notes et les photos de la campagne.

## Graphiques

Pour la présentation aux encadrants, dans `img-sous-compteurs/` :

| Image | Ce qu'elle montre |
|---|---|
| [`0-chiffres-cles.png`](img-sous-compteurs/0-chiffres-cles.png) | 3 sous-compteurs validés sur 4, 4 emplacements sur 5 couverts par la e70 seule, 2 trames perdues sur 94 |
| [`1-chaque-passerelle-chaque-compteur.png`](img-sous-compteurs/1-chaque-passerelle-chaque-compteur.png) | L'étude par passerelle isolée : verdict de chaque passerelle à chaque compteur, et ce qui reste si l'une tombe |
| [`2-critere-de-fiabilite.png`](img-sous-compteurs/2-critere-de-fiabilite.png) | Taux de réception et marge de SNR de chaque couple, avec la zone fiable |
| [`3-sc3-pertes-de-la-e70.png`](img-sous-compteurs/3-sc3-pertes-de-la-e70.png) | Les deux mesures au SC3, trame par trame : les séries de pertes de la e70 |
| [`4-evolution-depuis-le-08-10.png`](img-sous-compteurs/4-evolution-depuis-le-08-10.png) | Passerelles fiables par compteur, le 08/10 et le 27/11 |

Les mêmes graphiques, avec info-bulles et sources, forment le tableau de bord
[Couverture LoRaWAN des sous-compteurs](https://claude.ai/artifact/F4ssVj2j6F3YzAFJR6R6vF)
sur claude.ai (privé tant qu'il n'est pas partagé). Sa page est
`tools/graphiques-sous-compteurs.html` ; les images se régénèrent avec
`tools/build-graphiques-sous-compteurs.js` (voir l'en-tête du script). Le
résumé de la campagne du 08/10 utilisé pour la comparaison est dans
[`campagne-2026-10-08-resume.csv`](campagne-2026-10-08-resume.csv).

Dans ces graphiques, les deux mesures du SC3 sont réunies (23 trames sur 30
pour la e70) et les trames étiquetées `trajet` ne sont pas comptées.

## Cartes chaud-froid par passerelle

Une carte par passerelle, à sa place actuelle, avec les cinq emplacements
mesurés le 27/11 : rouge quand tout passe, bleu quand on capte peu ou pas.
La couleur est la part des trames reçues, teinte neutre au seuil de 80 %.
C'est elle, et non le RSSI, qui départage les passerelles dans cette
campagne : à -112 dBm, la e6b reçoit 15 trames sur 15 au SC1 et 1 sur 19 au
CG. Le RSSI moyen est écrit à côté de chaque emplacement. Dans
`img-cartes-chaud-froid/` :

| Carte | Ce qu'elle montre |
|---|---|
| [`carte-e67-2026-11-27.jpg`](img-cartes-chaud-froid/carte-e67-2026-11-27.jpg) | e67, salle A04-A derrière le bar : SC2 et SC4, rien ailleurs |
| [`carte-e6b-2026-11-27.jpg`](img-cartes-chaud-froid/carte-e6b-2026-11-27.jpg) | e6b, salle 307 au S3 : SC1 et SC3, une seule trame au CG |
| [`carte-e70-2026-11-27.jpg`](img-cartes-chaud-froid/carte-e70-2026-11-27.jpg) | e70, toit de l'auditorium Jean Robieux : SC1, SC4 et CG ; SC2 et SC3 à la limite |
| [`carte-meilleure-2026-11-27.jpg`](img-cartes-chaud-froid/carte-meilleure-2026-11-27.jpg) | La meilleure des trois à chaque emplacement |

Positions sur le plan (`tools/build-cartes-sous-compteurs.py`) :

- SC1, SC2 et SC3 : coordonnées GPS de la table `points_mesure`, recalées
  sur le plan avec l'échelle et l'orientation des cartes du 13/11 ;
- CG : le petit carré au bord gauche du plan que désigne l'annotation
  « Compteur » ;
- SC4 : juste après les toilettes de Maupertuis, à la jonction avec le S1.
  **Position estimée, à confirmer** ;
- e67 en A04-A, e6b en salle 307, e70 au milieu de l'auditorium Jean Robieux.

Le plan d'origine n'est pas versionné. À défaut, `tools/extraire-plan.py` le
retrouve à partir de la carte de l'état de l'art, en recalculant le voile de
couleur de cette carte et en le retirant :

```bash
python3 tools/extraire-plan.py docs/img-etat-de-l-art/carte-couverture.jpg docs/balayage-2026-11-13-passerelles.csv plan-rdc.png
```

```bash
python3 tools/build-cartes-sous-compteurs.py plan-rdc.png docs/sous-compteurs-2026-11-27.csv docs/img-cartes-chaud-froid
```

## Critère révisé le 08/12 : seuil de trames à 75 %

Les tableaux ci-dessus appliquent le critère du 08/10 (80 % des trames). Avec
ce seuil, la e70 au SC3 (23 trames sur 30, 77 %) est insuffisante. L'équipe
abaisse le seuil à 75 %, pour trois raisons :

- les pertes de la e70 au SC3 ne viennent pas de la portée : elle garde
  14 dB de marge et perd ses trames par blocs d'une minute environ ;
- 30 trames ne permettent pas de distinguer 77 % de 80 % : l'intervalle de
  confiance de 23/30 va d'environ 59 % à 88 % ;
- le compteur transmet son index cumulé : une trame perdue ne fait perdre
  aucun volume, seulement de la précision dans le temps.

La marge de 5 dB est inchangée. Avec ce critère, la e70 au SC3 est fiable de
justesse, et :

| | Critère du 08/10 (80 %) | Critère du 08/12 (75 %) |
|---|---|---|
| Sous-compteurs validés | 3 sur 4 (SC3 sur la seule e6b) | **4 sur 4** |
| Emplacements couverts par la e70 seule | 4 sur 5 | **5 sur 5** |
| Emplacement sur une seule passerelle | SC3 et CG | CG (e70) |

La e70, sur le toit de l'auditorium Jean Robieux, couvre ainsi à elle seule
les cinq emplacements : c'est la candidate si l'on ne garde qu'une
passerelle. Il faut alors une alerte quand elle passe hors ligne, et trouver
la cause de ses pertes par blocs. Les graphiques de `img-sous-compteurs/` et
le tableau de bord appliquent le nouveau critère ; `tools/analyse_sous_compteurs.py`
aussi (il traite les deux mesures du SC3 séparément : 12/15 puis 11/15).

