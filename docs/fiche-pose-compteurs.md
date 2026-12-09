# Pose des compteurs : ce qu'il faut demander et relever

À l'attention de Denys Boiteau, présent à la pose (devis Rihet n° 26DEC125).
Nous ne serons pas sur place : sans les éléments ci-dessous, les modules ne
pourront pas être intégrés au réseau LoRaWAN, car le devis exclut ce
paramétrage.

## Avant la pose : à demander à Rihet

1. **Les identifiants LoRaWAN de chaque module IWM-LR3 : DevEUI et AppKey.**
   B METERS les fournit sur demande, avec le numéro de série de chaque
   module. C'est le point bloquant : il faut les avoir **avant la pose**,
   pour que nous déclarions les modules dans ChirpStack. Un module qui se
   réveille sans être déclaré n'arrive pas à rejoindre le réseau.
2. **Ce que fait un module dont la connexion échoue** : réessaie-t-il seul,
   ou faut-il le réinitialiser (par NFC) ?
3. **La référence exacte des compteurs Sferaco**, pour confirmer qu'ils sont
   compatibles avec l'IWM-LR3 (compteurs B METERS à index inductif, gamme
   « -I » : CPR-M3-I, GMDM-I, GMB-RP-I, GMB-I).
4. **La période d'émission** : 12 h par défaut, réglable seulement par NFC.
   Peut-on la passer à 1 h avant la pose, et avec quel outil ? Avec deux
   relevés par jour, on ne voit pas la consommation de nuit zone par zone.
5. **Le compteur n° 2 (Maupertuis)** doit être posé **en amont** de la
   dérivation, pour mesurer le S1 et Maupertuis ensemble. Posé sur la seule
   branche de Maupertuis, il ferait passer le S1 dans le résidu.

## Pendant la pose : pour chaque module

1. Retirer l'**autocollant métallique** de protection avant de clipser le
   module.
2. Une fois le compteur posé, **faire couler environ 5 L** en aval (un
   robinet de la zone) : c'est ce qui réveille le module. Il se connecte
   ensuite en 20 minutes au plus.
3. Remplir une ligne du tableau ci-dessous et prendre **deux photos** :
   l'étiquette du module (numéro de série) et le cadran du compteur.

| N° devis | Repère | Emplacement | N° de série du compteur | N° de série du module | Index affiché (m³) | Heure de pose |
|---|---|---|---|---|---|---|
| 1 | SC3 | Zone sciences et génie des matériaux, faux-plafond | | | | |
| 2 | SC4 | Vers Maupertuis | | | | |
| 3 | SC2 | Vers la cafétéria, faux-plafond | | | | |
| 4 | SC1 | Local annexes, chaufferie | | | | |

La correspondance entre numéros du devis et repères est déduite des zones.
La corriger sur place si besoin.

## Après la pose

Nous envoyer le tableau et les photos. De notre côté, nous déclarons chaque
module dans le référentiel des compteurs et nous vérifions dans ChirpStack
qu'il émet. Puis, par une commande à distance, nous calons l'index du module
sur celui du cadran.
