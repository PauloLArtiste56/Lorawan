# Carte théorique RadioPlanner

Simulation de la couverture des trois passerelles de l'ECAM avec RadioPlanner
3.0, version d'essai, pour la comparer aux mesures du 27/11 (livrable T3).

**Limites de la version d'essai** : pas d'enregistrement du projet, et 30
minutes par lancement. Chaque séance repart du projet modèle
`LoRa EU 868 MHz.rp3`, que l'on adapte en suivant la liste ci-dessous (5
minutes environ) ; chaque carte calculée est exportée aussitôt (icône PNG ou
capture d'écran).

## Réglages à refaire à chaque lancement

Ouvrir `LoRa EU 868 MHz.rp3` (menu dossier, fichiers récents), puis :

1. **Carte** : fond `OpenStreetMap`, zoom 17.
2. **Réseau « LoRa EU 868 MHz »** :
   - Study radius `1` km ;
   - Mobile Unit N°1 (le compteur) : Antenna height `2,5` m, le reste
     inchangé (0,025 W, 0 dBi) ;
   - Area study type `Received Power (UL)`, 6 niveaux : `> -100`,
     `-110 à -100`, `-115 à -110`, `-120 à -115`, `-125 à -120`,
     `-137 à -125` dBm, du rouge au bleu foncé ;
   - interférences : cocher « adj-channel » puis décocher « co-channel »
     (le logiciel refuse de décocher les deux ; il n'y a pas de canal
     adjacent, donc pas d'interférence calculée).
3. **Propagation Model** : `Rec. ITU-R P.1812`, Deygout, clutter activé,
   Location `50` %, Time `50` % (valeur médiane, fade margin 0 dB).
   Geo Data : relief et clutter par défaut.
4. **Sites** : BS 001, BS 002 et BS 003 du modèle deviennent les trois
   passerelles ; BS 004 à BS 007 et Cluster 2 sont décochés.

| Site du modèle | Passerelle | Latitude | Longitude | Hauteur d'antenne |
|---|---|---|---|---|
| BS 001 | e70, toit de l'auditorium Jean Robieux | `N48,047185°` | `W1,743031°` | 12 m |
| BS 002 | e6b, salle S307 | `N48,047302°` | `W1,744065°` | 9 m |
| BS 003 | e67, A04-A | `N48,046355°` | `W1,743384°` | 1,5 m |

   Sur chaque site : **Get elevation**. Sur son « Sector 0° » : nom, Tx
   power `0,025` W, Cable length `0`, Additional loss `0`, Antenna gain
   `2` dBi, Azimuth `0`.

5. **Calcul** : icône ronde rouge et verte de la barre d'outils.

Les positions des passerelles sont déduites de leur place sur le plan,
recalé sur les coordonnées GPS de SC1, SC2 et SC3 : précision de 10 à 20 m.
Les hauteurs d'antenne sont estimées (étage × 3 m environ), à mesurer.

## Cartes à produire

1. Les trois passerelles ensemble.
2. Chaque passerelle seule (décocher les deux autres), comme la campagne
   « par passerelle isolée ».
3. Niveaux prévus aux emplacements des compteurs (Point Analysis), à
   comparer aux RSSI mesurés le 27/11.

## Ce qu'on sait déjà

Premier calcul du 10/12, en rapport signal sur bruit : tout le campus en
SF7 dans un rayon de 1 km. L'échelle du rapport signal sur bruit s'arrête à
45 dB (valeur maximale acceptée par le logiciel) : près des passerelles, le
calcul dépasse 60 dB en terrain dégagé, d'où des zones non colorées. D'où le
passage à la puissance reçue en dBm.

Le modèle est hors de son domaine de validité : P.1812 est prévu à partir de
250 m, les compteurs sont à 60-150 m des passerelles, et il ne voit pas les
murs intérieurs. Il sera donc optimiste ; l'écart avec les mesures, passerelle
par passerelle, servira de perte de traversée (« Additional loss ») pour une
carte calée sur le terrain.

## Prochaine séance

1. Refaire les réglages ci-dessus (5 minutes), en notant que :
   - l'échelle en rapport signal sur bruit refuse toute valeur au-delà de
     45 dB : rester sur `Received Power (UL)` ;
   - les traits qui partent vers l'Italie viennent des capteurs d'exemple du
     modèle, rattachés aux sites réutilisés : à supprimer, sans doute dans
     **Fixed Wireless Access** (à vérifier).
2. Calculer et exporter aussitôt : les trois passerelles ensemble, puis
   e70, e6b et e67 seules.
3. **Point Analysis** aux emplacements des compteurs, pour chaque passerelle :

| Point | Latitude | Longitude | Remarque |
|---|---|---|---|
| SC1 | `N48,047510°` | `W1,742984°` | |
| SC2 | `N48,046397°` | `W1,743181°` | |
| SC3 | `N48,047395°` | `W1,743435°` | |
| SC4 | `N48,046144°` | `W1,744123°` | Nouvel emplacement (après les toilettes de Maupertuis), estimé d'après le plan |
| CG | `N48,047322°` | `W1,742056°` | |

4. Comparer aux RSSI mesurés le 27/11 (`sous-compteurs-2026-11-27.md`),
   passerelle par passerelle, puis reporter l'écart moyen de chaque
   passerelle dans son « Additional loss » et refaire les cartes calées.
