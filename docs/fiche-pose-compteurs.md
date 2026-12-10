# Pose des compteurs : ce qu'il faut demander et relever

À l'attention de Denys Boiteau, présent à la pose (devis Rihet n° 26DEC125).
Nous ne serons pas sur place, ni disponibles avant janvier (période en
entreprise) : sans les éléments ci-dessous, les modules ne pourront pas être
intégrés au réseau LoRaWAN, car le devis exclut ce paramétrage.

## Ce qui ne peut pas attendre janvier

- **Le relevé à la pose** (tableau ci-dessous) : deux compteurs sont en
  faux-plafond, accessibles facilement seulement pendant les travaux, avec
  l'échafaudage.
- **La position du compteur de Maupertuis** : une fois posé, on ne le
  déplace plus.

Tout le reste peut attendre notre retour : déclaration des modules (déjà
possible, voir plus bas), référentiel, calage des index. Le cadran mécanique compte de toute
façon, aucune consommation n'est perdue ; on perd seulement la courbe de
décembre.

## Avant la pose

Les identifiants des modules sont transmis avec le matériel (réponse de
Denys Boiteau du 10/12) : **les garder avec les modules** jusqu'à notre
retour, sans les recopier dans un document partagé.

Une seule vérification sur place : le **compteur n° 2 (Maupertuis)** doit
être posé **en amont** de la dérivation, pour mesurer le S1 et Maupertuis
ensemble. Posé sur la seule branche de Maupertuis, il ferait passer le S1
dans le résidu.

Les questions techniques restent à l'équipe, pour janvier, matériel en main :
présence de l'AppKey dans les identifiants, période d'émission de 12 h
réglable seulement par NFC (outil à trouver), comportement d'un module mis
en service avant d'être déclaré (d'après le manuel, il continue d'essayer
de se connecter).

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

## Déclarer les modules (dès réception des clés)

Si les clés arrivent pendant l'absence de l'équipe (du 14/12 à début
janvier), les modules peuvent être déclarés tout de suite, en cinq minutes
chacun ; sinon, garder les clés et le relevé de pose pour janvier, sans les
recopier dans un document partagé.

Chaque module se déclare **dans µWiotys ou dans ChirpStack, jamais dans les
deux** : sinon les deux serveurs répondent à sa demande de connexion.
µWiotys est la voie conseillée : essayée le 10/12 avec le Heltec, les
relevés et les six alarmes arrivent jusqu'à Grafana (voir
`uwiotys-etat-des-lieux.md`).

### Dans µWiotys (conseillé)

`http://10.100.1.6`, **Environment**, l'environnement choisi
(TestDenysIntégration, ou un environnement dédié aux compteurs), **Devices >
Add device** :

| Champ | Valeur |
|---|---|
| Name | Le repère et le lieu, par exemple `SC2-cafeteria` |
| Device EUI | Le DevEUI fourni par B METERS |
| Join EUI | `E41E0A90000FFFFF` (commun aux modules standard) |
| Product | `B-METERS: IWM-LR3` |
| Protocol Id | Un numéro libre (1, 2 et 3 sont pris le 10/12) : c'est le numéro de sa table Modbus |
| Enabled | oui |

**Submit**, puis onglet **OTAA keys** : coller l'**Application key**
(AppKey) fournie par B METERS, **sans** cliquer sur l'icône ↻ (elle
génère une clé au hasard), **Submit**.

### Dans ChirpStack (si µWiotys n'est pas retenu)

L'application « Compteurs eau ECAM » et le profil « B METERS IWM-LR3 » sont
prêts depuis le 09/12. Sur le serveur, ChirpStack (`http://localhost:8080`),
puis **Applications > Compteurs eau ECAM > Add device** :

| Champ | Valeur |
|---|---|
| Name | Le repère et le lieu, par exemple `SC2-cafeteria` |
| Device EUI | Le DevEUI fourni par B METERS |
| Join EUI | `E41E0A90000FFFFF` (commun aux modules standard) |
| Device profile | `B METERS IWM-LR3` |

**Submit**, puis onglet **OTAA keys** : coller l'**Application key**
(AppKey) fournie par B METERS, **Submit**.

## Vérifier qu'un module émet

- Dans µWiotys, page de l'appareil, onglet **LoRaWAN frames** : un
  JoinRequest et un JoinAccept, puis des UnconfirmedDataUp ; onglet
  **uWiotys events** : un « Payload » qui commence par `44`. Dans
  ChirpStack, onglet **Events** : un **join**, puis des **up** sur le
  FPort 1. Le premier relevé arrive dans les 20 minutes qui suivent le
  réveil, les suivants toutes les 12 h.
- Dans Grafana (`http://localhost:3000`), tableau de bord **Compteurs d'eau
  ECAM** : le module apparaît sous « Inconnu » suivi de son DevEUI. C'est
  normal, son nom sera ajouté en janvier, et il s'appliquera aussi aux
  relevés déjà reçus.

## Si les modules ne sont pas déclarés le jour de la pose

Ils se réveilleront sans pouvoir se connecter. Le manuel B METERS ne prévoit
pas d'abandon : dans son schéma des états (p. 2), un module en connexion n'en
sort qu'une fois connecté, ou par une réinitialisation. Il devrait donc
réessayer jusqu'à ce qu'on le déclare en janvier. Rihet pose et clipse donc
les modules normalement ; au pire, il faudra les réinitialiser par NFC en
janvier. Le relevé du tableau ci-dessus reste indispensable dans tous les
cas.

## En janvier

Nous déclarons chaque module dans le référentiel des compteurs (nom, lieu,
index de pose), nous vérifions les relevés, puis nous calons l'index du
module sur celui du cadran par une commande à distance.
