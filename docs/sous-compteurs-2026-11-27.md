# Campagne aux sous-compteurs du 27/11/2026, par passerelle

Livrable T3. Même mesure que le 08/10, aux emplacements des sous-compteurs et
du compteur général, avec les passerelles en place depuis le 20/11. Chaque
passerelle est ensuite étudiée isolément. Protocole :
[`protocole-sous-compteurs.md`](protocole-sous-compteurs.md).

## Conditions

| Élément | Valeur |
|---|---|
| Date | 27/11/2026, de 15 h 07 à 15 h 41 |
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
| SC3 | 0/15 | 15/15, -109 dBm, 2,9 dB, marge 10,4 dB | 12/15, -101 dBm, 8,3 dB, marge 15,8 dB | 2 | Validé, e70 en limite |
| SC4 | 14/15, -103 dBm, 1,3 dB, marge 8,8 dB | 0/15 | 14/15, -107 dBm, 7,6 dB, marge 15,1 dB | 2 | Validé |
| CG | 0/19 | 1/19 | 17/19, -104 dBm, 8,2 dB, marge 15,7 dB | **1** | Une seule passerelle |

Trames reçues par aucune passerelle : 2 sur 79, toutes deux au CG (trames 36
et 50). Aux quatre sous-compteurs, chaque trame émise a été reçue.

## Chaque passerelle isolée

Les points qu'elle couvrirait de façon fiable si elle était la seule.

| Passerelle | Points couverts | Ce qu'elle apporte |
|---|---|---|
| **e70 (toit)** | **5/5** : SC1, SC2, SC3, SC4, CG | Couvre tout seule l'ensemble des points. Seule à couvrir le CG |
| e6b (307) | 2/5 : SC1, SC3 | Le S3, le S4 et l'annexe. Ne reçoit rien au SC2 ni au SC4 |
| e67 (A04-A) | 2/5 : SC2, SC4 | Le côté du SC2 et de Maupertuis. Ne reçoit rien ailleurs |

La e6b et la e67 se partagent le bâtiment sans se chevaucher : chacune couvre
deux sous-compteurs, et à elles deux elles couvrent les quatre. La e70 vient
par-dessus et double chaque point.

## Perte d'une passerelle

Passerelles fiables restantes à chaque point si l'une tombe.

| Point | Sans e67 | Sans e6b | Sans e70 |
|---|---|---|---|
| SC1 | 2 | 1 | 1 |
| SC2 | 1 (e70 en limite) | 2 | 1 |
| SC3 | 2 | 1 (e70 en limite) | 1 |
| SC4 | 1 | 2 | 1 |
| CG | 1 | 1 | **0** |

- **Les quatre sous-compteurs restent couverts quelle que soit la passerelle
  qui tombe.**
- **Le CG est perdu si la e70 tombe.**
- Si la e67 tombe, le SC2 ne tient plus qu'à la e70 à -119 dBm, en limite.

## Comparaison avec le 08/10

| Point | 08/10 (SF9) | 27/11 (SF7) | Ce qui a changé |
|---|---|---|---|
| SC1 | 1 passerelle fiable, non validé | 2, validé | La e70 sur le toit passe de -113 à -97 dBm ; la e6b apporte la deuxième |
| SC2 | 2 | 2 | La e67 au A04-A passe de -104 à -68 dBm ; la e70 baisse de -113 à -119 dBm |
| SC3 | 2 | 2 | La e67 ne le reçoit plus (-80 dBm le 08/10, depuis la DSI) ; la e6b la remplace |
| SC4 | 2 | 2 | Nouvel emplacement, après les toilettes : pas directement comparable |
| CG | non mesuré | 1 | Première mesure |

Le 08/10, les deux passerelles utiles (e67 et e70) étaient côte à côte à la
DSI et ne se complétaient pas. Les trois emplacements actuels sont répartis,
et le seul point qui n'était pas validé l'est maintenant.

## Points à creuser

1. **La e70 au SC3.** Elle perd les trames 15, 16 et 17, puis la 19, soit
   presque toute la troisième salve, alors qu'elle reçoit tout le reste à
   -101 dBm. Des pertes groupées sur une minute évoquent un événement ponctuel
   (personne ou porte près du testeur) plutôt que la portée. La trame 19 a été
   émise pendant cette salve mais étiquetée `trajet` ; si on la rattache au
   SC3, la e70 tombe à 12/16, soit 75 %, sous le seuil. **Une nouvelle mesure
   de 5 minutes au SC3 tranchera.** Le point reste couvert dans tous les cas
   par la e6b (16 trames sur 16, marge de 10 dB).
2. **La e70 au SC2** : reçue, mais à -119 dBm et avec une marge de 5,7 dB.
   Une trame est descendue à -7 dB de SNR, à 0,5 dB de la limite de SF7.
3. **Le CG ne dépend que de la e70.** À traiter selon la piste retenue pour le
   compteur général : s'il est lu par EDBR, la question ne se pose pas ; s'il
   est équipé par nos soins, accepter cette dépendance ou rapprocher une
   passerelle.
4. **La e67 et la e6b ne se recouvrent nulle part.** Ce n'est pas un défaut
   tant que la e70 fonctionne, mais aucun point n'a de redondance sans elle.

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
