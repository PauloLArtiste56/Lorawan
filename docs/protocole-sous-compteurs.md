# Campagne aux sous-compteurs avec les nouvelles passerelles

Livrable T3. On refait la campagne du 08/10, seulement aux emplacements des
sous-compteurs, avec les passerelles en place depuis le 20/11. On regarde
ensuite **chaque passerelle isolément** : quels compteurs couvrirait-elle si
elle était seule, et que devient chaque compteur si l'une d'elles tombe.

## Passerelles au 27/11

Relevé dans ChirpStack le 27/11 à 14 h 16.

| Passerelle | Nom ChirpStack | Emplacement | État |
|---|---|---|---|
| `7276ff0039090e67` | Femtocell_090E67 | Local Eth, A04-A | En ligne |
| `7276ff0039090e6b` | Femtocell_090E6B | Salle 307 | En ligne, **nouvelle** |
| `7276ff0039090e70` | Femtocell_090E70 | Toit | En ligne, **déplacée** (était à côté de la e67) |
| `7766554433221100` | GW 307 | Salle 307 | Hors ligne depuis le 20/11, 15 h 41 |
| `0011223344556677` | GW toit | Toit | Hors ligne depuis le 07/10 |

À relever sur place pour chaque passerelle en service : étage, hauteur,
antenne intérieure ou extérieure, coordonnées GPS (pour la table
`points_mesure` et la carte). Si la e6b remplace la 7766 au 307, le noter :
la comparaison avec le 08/10 en dépend.

## Pourquoi un seul passage suffit

Le pont enregistre **une ligne par trame et par passerelle**. Chaque
passerelle reçoit ou non la trame, indépendamment des autres. Les mesures de
la e67 ne changent pas selon que la e70 est allumée ou éteinte. Un seul
passage, les trois passerelles allumées, donne donc l'étude de chacune
isolément. Les éteindre l'une après l'autre triplerait le temps sur place
pour le même résultat.

**Une condition : fixer le facteur d'étalement.** Avec l'ADR, le serveur
règle le SF sur la meilleure passerelle. Si la e70 sur le toit reçoit très
bien, il peut descendre à SF7. Or à SF7 une trame n'est démodulée qu'au-dessus
de -7,5 dB de SNR, contre -12,5 dB à SF9. Une passerelle plus faible perdrait
alors des trames qu'elle recevrait si elle était seule, à un SF plus élevé :
elle paraîtrait moins bonne qu'elle ne l'est.

- Régler le NETW'O sur **SF9 fixe**, comme le 08/10, si son application le
  permet. Les résultats seront directement comparables.
- Sinon, noter le SF affiché à chaque point. Le script signale une campagne à
  plusieurs SF.

Éteindre réellement les autres passerelles n'est utile que pour le lien
descendant : l'indication du NETW'O (voyants, application) passe par la
passerelle choisie par le serveur. En option, sur un seul point (le plus
faible), si le temps le permet.

## Points de mesure

Le testeur est posé **à l'emplacement exact et à la hauteur réelle** du futur
compteur, pas à 1 m du sol comme au balayage.

| Point | Emplacement | Remarque |
|---|---|---|
| SC1 | Annexe / NE | Seul point non validé le 08/10 |
| SC2 | Ve + toilettes | |
| SC3 | S4 | |
| SC4 | Maupertuis, **nouvel emplacement après les toilettes** | Jamais mesuré à cet endroit |
| CG | Compteur général | Si l'accès est possible ; jamais mesuré |

## Sur place (à deux, environ 30 min)

Avant de partir : vérifier dans ChirpStack que les trois passerelles sont
« Online », et que le pont tourne (`systemctl status pont-lorawan`).

À chaque point :

1. Au serveur : `echo "SC1" > ~/pont-lorawan/emplacement.txt`
2. Poser le NETW'O à l'emplacement du compteur. **Au moins 12 trames**,
   soit 3 minutes à une trame toutes les 15 s. Le critère de fiabilité
   demande une dizaine de trames : 4 ne suffisent pas.
3. Noter l'heure d'arrivée et de départ, le SF affiché, et la position exacte
   (photo).
4. Avant de partir vers le point suivant : `echo "trajet" > ~/pont-lorawan/emplacement.txt`

En fin de campagne : `echo "" > ~/pont-lorawan/emplacement.txt`

## Exporter et analyser

Sur le serveur, remplacer la date. La connexion se fait avec l'utilisateur de la base, pas le compte Linux ; psql demande son mot de passe :

```bash
psql -h localhost -U lorawan -d propagation -c "\copy (SELECT horodatage, trame_id, emplacement, gateway_id, rssi, snr, sf, f_cnt FROM mesures_radio WHERE horodatage::date = '2026-11-27' AND emplacement IN ('SC1','SC2','SC3','SC4','CG') ORDER BY horodatage) TO 'sous-compteurs-2026-11-27.csv' CSV HEADER"
```

Puis, depuis le dépôt :

```bash
python3 tools/analyse_sous_compteurs.py sous-compteurs-2026-11-27.csv > docs/sous-compteurs-2026-11-27-resultats.md
```

Le script produit trois tableaux :

1. **Chaque passerelle à chaque point** : trames reçues sur émises, RSSI,
   SNR, marge de SNR sur la limite du SF, verdict.
2. **Chaque passerelle isolée** : les compteurs qu'elle couvrirait seule.
3. **Perte d'une passerelle** : le nombre de passerelles fiables qui restent
   à chaque point si l'une tombe.

Les trames émises sont comptées par le compteur de trames (`f_cnt`) : une
trame reçue par aucune passerelle n'est pas en base, mais elle laisse un trou
dans la numérotation et compte bien comme perdue.

## Critère, inchangé depuis le 08/10

Une passerelle est **fiable** pour un point si :

- son SNR moyen dépasse d'au moins 5 dB la limite de démodulation du SF
  (-12,5 dB à SF9, donc au moins -7,5 dB) ;
- elle reçoit au moins 80 % des trames émises au point.

Un point est **validé** s'il a au moins deux passerelles fiables : il reste
couvert si l'une d'elles tombe.
