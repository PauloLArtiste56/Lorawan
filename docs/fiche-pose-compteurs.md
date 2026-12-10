# Pose des compteurs : ce qu'il faut demander et relever

À l'attention de Denys Boiteau, présent à la pose (devis Rihet n° 26DEC125).
Nous ne serons pas sur place, ni disponibles avant janvier (période en
entreprise) : sans les éléments ci-dessous, les modules ne pourront pas être
intégrés au réseau LoRaWAN, car le devis exclut ce paramétrage.

## Ce qui ne peut pas attendre janvier

- **Le relevé à la pose** (tableau ci-dessous) : deux compteurs sont en
  faux-plafond, accessibles facilement seulement pendant les travaux, avec
  l'échafaudage.
- **La position du compteur de Maupertuis** et **la compatibilité des
  compteurs Sferaco** avec le module : une fois posés, on ne les change plus.

Tout le reste peut attendre notre retour : déclaration des modules (déjà
possible, voir plus bas), référentiel, calage des index. Le cadran mécanique compte de toute
façon, aucune consommation n'est perdue ; on perd seulement la courbe de
décembre. Seule inconnue : un module qui n'a pas pu se connecter
réessaie-t-il seul (question 2) ?

## Avant la pose : à demander à Rihet

Demandé par mail le 09/12 (Paul Thiboult, Denys Boiteau en copie). Réponse
du 10/12 : **les identifiants sont transmis avec le matériel**. Ils arriveront
donc à la livraison, pendant notre absence : les récupérer avec les modules
et vérifier qu'il y a bien, pour chaque module, l'AppKey en plus du DevEUI.
Avec l'application et le profil déjà prêts, les modules peuvent être déclarés
le jour même (voir plus bas).

1. **Les identifiants LoRaWAN de chaque module IWM-LR3 : DevEUI et AppKey.**
   Fournis avec le matériel (réponse du 10/12). À confirmer : l'AppKey en
   fait bien partie, pas seulement le DevEUI ou le numéro de série. Un module
   qui se réveille sans être déclaré n'arrive pas à rejoindre le réseau.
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

## Déclarer les modules dans ChirpStack (dès réception des clés)

L'application « Compteurs eau ECAM » et le profil « B METERS IWM-LR3 » sont
prêts depuis le 09/12. Si les clés arrivent pendant l'absence de l'équipe
(du 14/12 à début janvier), les modules peuvent être déclarés tout de suite,
en cinq minutes chacun ; sinon, garder les clés et le relevé de pose pour
janvier, sans les recopier dans un document partagé.

Sur le serveur, ChirpStack (`http://localhost:8080`), puis **Applications >
Compteurs eau ECAM > Add device** :

| Champ | Valeur |
|---|---|
| Name | Le repère et le lieu, par exemple `SC2-cafeteria` |
| Device EUI | Le DevEUI fourni par B METERS |
| Join EUI | `E41E0A90000FFFFF` (commun aux modules standard) |
| Device profile | `B METERS IWM-LR3` |

**Submit**, puis onglet **OTAA keys** : coller l'**Application key**
(AppKey) fournie par B METERS, **Submit**.

## Vérifier qu'un module émet

- Dans ChirpStack, page de l'appareil, onglet **Events** : un **join**, puis
  des **up** sur le FPort 1. Le premier relevé arrive dans les 20 minutes
  qui suivent le réveil, les suivants toutes les 12 h.
- Dans Grafana (`http://localhost:3000`), tableau de bord **Compteurs d'eau
  ECAM** : le module apparaît sous « Inconnu » suivi de son DevEUI. C'est
  normal, son nom sera ajouté en janvier, et il s'appliquera aussi aux
  relevés déjà reçus.

## Si les clés n'arrivent pas avant la pose

Les modules se réveilleront sans pouvoir se connecter. Le manuel B METERS
ne prévoit pas d'abandon : dans son schéma des états (p. 2), un module en
connexion n'en sort qu'une fois connecté, ou par une réinitialisation. Il
devrait donc réessayer jusqu'à ce qu'on le déclare en janvier.

Sans réponse de Rihet à la question 2, on laisse donc Rihet poser et clipser
les modules normalement. Au pire, il faudra les réinitialiser par NFC en
janvier. Le relevé du tableau ci-dessus reste indispensable dans tous les
cas.

## En janvier

Nous déclarons chaque module dans le référentiel des compteurs (nom, lieu,
index de pose), nous vérifions les relevés, puis nous calons l'index du
module sur celui du cadran par une commande à distance.
