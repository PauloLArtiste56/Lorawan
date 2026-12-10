# µWiotys et ChirpStack : état des lieux

Relevé le 10/12/2026 sur le serveur (`10.100.1.251`), sans rien modifier,
pour préparer l'« inversion » demandée par Denys Boiteau (compte rendu du
08/12).

## Ce qui relie ChirpStack à µWiotys

Un **pont MQTT** de Mosquitto, dans `/etc/mosquitto/mosquitto.conf` :

```
listener 1883 0.0.0.0
connection second_broker_bridge
address 10.100.1.6:1883  #uwiotis server
topic eu868/# both 0
allow_anonymous true
```

- Notre Mosquitto se connecte au broker MQTT de **10.100.1.6**, annoté
  « uwiotis server ».
- Il recopie les sujets `eu868/#` **dans les deux sens**. Ce sont les sujets
  des **passerelles** dans ChirpStack v4 : trames radio brutes reçues
  (`eu868/gateway/<id>/event/up`) et ordres d'émission
  (`eu868/gateway/<id>/command/down`). Ce ne sont **pas** les données
  décodées, qui passent par `application/#`.

Conséquence : µWiotys reçoit déjà toutes les trames brutes des passerelles,
en parallèle de ChirpStack, et une passerelle reliée au broker de µWiotys est
aussi vue par ChirpStack. Le lien n'est donc pas « ChirpStack décode puis
pousse vers µWiotys » : les deux reçoivent les mêmes trames brutes.

## Chemin réel des trames

Relevés du 10/12 : journal de Mosquitto, capture du trafic, écoute de
`eu868/gateway/+/event/+` pendant 70 s.

| Machine | Ce qu'elle fait |
|---|---|
| `10.100.1.5` | Passerelle **e67** (A04-A) : se connecte à notre broker sous son EUI et y publie ses trames |
| `10.100.1.4` | Client de notre broker sous un nom aléatoire, sans rien publier : une **application** qui lit des données, à identifier |
| `10.100.1.6` | La passerelle **e6b** elle-même, avec µWiotys et son broker : la e6b et la **e70** (toit) y publient leurs trames, qui arrivent à ChirpStack par le pont |
| Port UDP 1700 | Aucun trafic : aucune passerelle n'utilise le protocole UDP |

```
e67 ──────────────► Mosquitto (serveur) ──► ChirpStack, pont vers les bases, Node-RED
                        ▲   │
                        │   │ pont MQTT eu868/# dans les deux sens
                        │   ▼
e6b, e70 ─────────► broker µWiotys (10.100.1.6) ──► µWiotys
```

Les deux serveurs de réseau voient donc les trames des trois passerelles.
Sur 70 s : e70 9 trames et 3 états, e6b 1 trame et 2 états, e67 2 états.

Fragilité : si la machine `10.100.1.6` s'arrête, ChirpStack ne reçoit plus
que la e67. Le SC1, le SC3 et le CG, couverts par la e6b ou la e70, seraient
perdus, de même que les capteurs des autres projets.

Les connexions de `10.100.1.4` et `10.100.1.5` sont recréées toutes les
38 minutes environ, avec une régularité d'horloge : quelques trames peuvent
se perdre à chaque fois. Cause à chercher (équipement réseau ?).

## µWiotys tourne sur la passerelle e6b

Accès à l'interface obtenu le 10/12 (`http://10.100.1.6`). La machine
`10.100.1.6` est la **passerelle e6b elle-même** (EUI `7276FF0039090E6B`,
salle S307), qui fait tourner µWiotys v4.7.1, en service depuis 16 jours :

| Élément | État le 10/12 |
|---|---|
| Région | EU868 |
| Appareils déclarés | 2 : 1 inactif, 1 jamais vu |
| Sortie Modbus | activée |
| Sorties BACnet, HTTP, MQTT, OPC-UA | désactivées |

Son interface reprend celle de ChirpStack v4 (adresses `#/tenants/...`) :
µWiotys embarque vraisemblablement un ChirpStack, ce qui explique les sujets
MQTT `eu868/#` au format ChirpStack.

Conséquence pour la fragilité : la e70 publie elle aussi sur le broker de la
e6b. **Si la e6b s'arrête (courant, réseau), ChirpStack perd la e6b et la
e70 d'un coup.**

### Ce que montre l'interface (10/12)

**Passerelles.** µWiotys fonctionne en maître et esclaves : la e6b est la
**maîtresse**, la e67 (« Local Eth - A04-A ») et la e70 (« Toit ») sont ses
**esclaves**, toutes trois en ligne. Les deux anciennes passerelles
(`0011223344556677`, ancien toit, hors ligne depuis le 07/10 ;
`7766554433221100`, ancienne 307, hors ligne depuis le 20/11) y sont
encore déclarées. µWiotys entend donc les trois passerelles, comme
ChirpStack.

**Environnements** (les applications) et leurs appareils :

| Environnement | Appareil | DevEUI | Produit | Dernière trame |
|---|---|---|---|---|
| TestDenysIntégration | testDeviceDenys | `3d262176b39c09e6` | B-METERS: HYDRODIGIT-S1 | jamais |
| Capteurs qualité d'air | Milesigth | `24e124710e312692` | MILESIGHT: EM300-TH | 30/09/2026 |

**Catalogue de produits** : environ 105 profils d'appareils (11 pages),
classés par fabricant, plus un profil « CUSTOM: uWiotys ». **L'IWM-LR3 y
figure : « B-METERS: IWM-LR3 »** (EU868, LoRaWAN 1.0.4), ainsi que le
HYDRODIGIT-S1 du même fabricant. µWiotys décode donc nativement le module
retenu : c'était la question du compte rendu du 08/12.

**Sortie des données** : un seul serveur de protocole à la fois (Modbus,
BACnet, OPC-UA ou aucun), ici **Modbus TCP** sur le port 502 de la e6b, sans
traduction de registres (table par défaut, chaque appareil repéré par son
« Protocol Id »). C'est par là que µWiotys livre les données décodées (à la
GTB ?).

En plus de ce serveur, l'onglet **Administration > Applications** propose
deux **clients** qui envoient les données décodées : **HTTP** (adresse et
en-têtes) et **MQTT**, chacun avec sa « traduction », tous deux désactivés
le 10/12. Ils fonctionnent en parallèle du Modbus.

### Formats de sortie par défaut (fichiers « Current configuration »)

**MQTT** : un message JSON à plat par trame, avec pour chaque appareil
`deveui`, `device_name`, `device_id`, `timestamp`, `uplink_fcnt`, `fport`,
`RSSI`, `SNR`, `SF`, `payload` (la trame brute en hexadécimal), `error`,
`version`, puis les champs décodés propres au produit. Exemple du
HYDRODIGIT-S1 (B METERS) : `volume`, `unit_volume`, `inverse_volume`,
`unit_inverse_volume`, `volume_history_1` à `14`, états des voies A à F,
`temperature_0`, `device_battery_percent`.

**Modbus** : une table par appareil (repéré par son Protocol Id), avec les
registres communs (`deveui` en 0001, `timestamp` en 1000, `RSSI` en 000F,
`payload` en 0015...) et ceux du produit (HYDRODIGIT-S1 : `unit_volume`
en 4072, `volume` en 4073 sur 4 registres, `inverse_volume` en 407D).

Les champs de l'IWM-LR3 n'apparaîtront qu'une fois un appareil de ce type
déclaré. Le champ `payload` permet de s'en passer : le pont peut décoder la
trame brute avec notre propre décodeur IWM-LR3, testé sur le manuel.

### Recevoir les relevés de µWiotys dans Grafana (activé le 10/12)

Le pont écoute `uwiotys/#` depuis le 10/12. Il lit `deveui`, `timestamp`,
`uplink_fcnt` et la trame brute `payload` (hexadécimal ou base 64), la
décode avec `tools/iwm_lr3.py` (même résultat que le décodeur ChirpStack,
vérifié par `test_iwm_lr3_parity.py`) et range le relevé dans `releves`.
Grafana, les alertes et les mails n'ont rien à changer.

Client MQTT de µWiotys activé le 10/12, **avec l'accord de Denys
Boiteau** (Administration > Applications > MQTT) :

| Champ | Valeur |
|---|---|
| Enable | activé |
| Host | `10.100.1.251` (le serveur de la S307) |
| Port | `1883` |
| Topic | `uwiotys/releves` |
| Login, Password | vides (notre broker n'a pas d'authentification aujourd'hui) |
| Secure (TLS) | OFF |

Le Modbus reste actif. Vérification sur le serveur :
`mosquitto_sub -h localhost -t 'uwiotys/#' -v`, puis
`journalctl -u pont-lorawan -f` (lignes « µWiotys ... index=... »).

### Essai du Heltec par µWiotys (10/12)

Avec l'accord de Denys Boiteau :

- `capteur_distance_b01` désactivé dans ChirpStack (un capteur ne doit être
  déclaré que dans un seul des deux serveurs) ;
- appareil `heltec-test` déclaré dans µWiotys : environnement
  TestDenysIntégration, produit « B-METERS: IWM-LR3 », Protocol Id 3, même
  DevEUI (`fda810ece8e5545b`) et même AppKey que dans ChirpStack ;
- client MQTT activé comme ci-dessus, puis RST sur le Heltec.

**Connexion** : JoinRequest à 16:04:14, JoinAccept à 16:04:19. Viennent
ensuite trois trames vides (pas de port, seulement `LinkADRAns`) pendant
que le serveur règle la radio du module, comme avec ChirpStack. Depuis
16:05:38 : une trame par minute sur le port 1, plus aucun envoi du serveur.

**Réception** : e6b (-30 à -41 dBm, même salle) et e70 (-104 à -108 dBm).
Les envois du serveur passent tantôt par l'une, tantôt par l'autre, la
JoinAccept par la e70 : le serveur tire au sort parmi les passerelles qui
entendent assez bien le module. Le module les a toutes reçues.

**Sortie MQTT** : µWiotys ajoute le DevEUI, en majuscules, au sujet réglé :
`uwiotys/releves/FDA810ECE8E5545B`. Le pont écoute `uwiotys/#` et les
reçoit. Un message (le premier, abrégé) :

```json
{
  "deveui": "FDA810ECE8E5545B", "device_name": "heltec-test",
  "device_id": "4255650028", "id_reference": 98, "version": 40701,
  "timestamp": 1796915059, "uplink_fcnt": 0, "fport": 1,
  "RSSI": -30, "SNR": 12, "SF": 7, "error": "",
  "payload": "44613412000000000000001300",
  "volume": 123461, "unit_volume": "0",
  "inverse_volume": 0, "unit_inverse_volume": "0",
  "channelA_currentState": 0, "channelB_currentState": 0,
  "channelC_currentState": 0, "channelD_currentState": 0,
  "channelE_currentState": 0, "channelF_currentState": 0,
  "device_battery_percent": "100"
}
```

**Comparaison avec notre décodeur** (7 trames, fCnt 0 et 4 à 9) :

| Champ µWiotys | Reçu | Chez nous | Remarque |
|---|---|---|---|
| `volume` | 123461 à 123517 | `index_l` | identique sur les 7 trames |
| `inverse_volume` | 0 | `reverse_l` | identique |
| `unit_volume`, `unit_inverse_volume` | "0" | VIF 0x13 (litre) | code d'unité, sans doute « litre », à confirmer |
| `channelA` à `channelF_currentState` | 0 ou 1 | les six bits d'alarme | une voie par bit, dans l'ordre (tableau suivant) |
| `device_battery_percent` | "100" ou "0" | bit « pile faible » | "0" quand l'alarme pile faible est levée, "100" sinon : pas une mesure |
| `timestamp` | 1796915059 | horodatage | secondes depuis 1970 : 10/12 à 16:04:19 |
| `RSSI`, `SNR` | -104, 8 | `mesures_radio` | ceux de la **première passerelle de la liste**, pas de la meilleure |

**Voies d'alarme** (essai du 10/12, réglage `TOUR_DES_ALARMES` du Heltec :
une seule alarme par relevé, six relevés de suite) :

| Bit de l'octet d'alarmes | Alarme | Champ µWiotys |
|---|---|---|
| 0x01 | aimant (fraude magnétique) | `channelA_currentState` (déduit : message non capté, voir ci-dessous) |
| 0x02 | démontage | `channelB_currentState` |
| 0x04 | fraude capteur | `channelC_currentState` |
| 0x08 | fuite | `channelD_currentState` |
| 0x10 | reflux | `channelE_currentState` |
| 0x20 | pile faible | `channelF_currentState`, et `device_battery_percent` passe à "0" |

Chaque voie vaut 1 seulement pour son bit, les autres restent à 0. Le
message 0x01 est arrivé avant le lancement de `mosquitto_sub` : la voie A
est déduite de l'ordre des cinq autres. Grafana a bien affiché les six
alarmes (magnétique, démontage, fraude capteur, fuite, reflux, pile
faible), décodées par le pont depuis la trame brute. µWiotys recopie l'état
de chaque trame : sur le vrai module, les alarmes autres que la fuite
restent levées jusqu'à la commande de remise à zéro, les voies resteront
donc à 1 jusque-là.

Colonne « Passerelles » de Grafana : vide pour les relevés venus de
µWiotys. Ses messages ne disent pas quelle passerelle a reçu la trame (un
seul RSSI, voir plus haut).

Pas de température : le Heltec envoie la trame courte (13 octets). Le pont
n'utilise que `deveui`, `timestamp`, `uplink_fcnt` et `payload`, qu'il
décode lui-même : les codes d'unité et d'alarme de µWiotys ne le concernent
pas. Ils comptent pour qui lit le Modbus (la GTB).

**Le pont les range** : sur le serveur, `journalctl -u pont-lorawan`
montre le dernier relevé passé par ChirpStack à 16:00:13, puis une ligne
« µWiotys » par minute à partir de 16:04:20 (relevés insérés dans
`releves`). Les trames vides sont ignorées. Chaîne validée de bout en bout :
Heltec, passerelles, µWiotys, MQTT, pont, PostgreSQL, Grafana.

Effet visible dans Grafana : après le RST, le Heltec repart de son index de
départ (123456 L), plus bas que son dernier relevé par ChirpStack. La vue
`v_releves` met la consommation de ce relevé à NULL (index en recul), aucune
alerte ne part ; la courbe d'index montre une marche vers le bas.

**Revenir à ChirpStack** : désactiver le client MQTT si besoin, supprimer
`heltec-test` dans µWiotys, réactiver `capteur_distance_b01` dans
ChirpStack, RST sur le Heltec.

## Ce que ça change pour l'inversion

**La couverture est préservée** : µWiotys entend aussi les trois passerelles
(maîtresse et esclaves). Déclarer les compteurs dans µWiotys ne fait donc
perdre aucune passerelle.

Une partie du chemin est donc déjà « inversée » : deux passerelles sur trois
passent d'abord par µWiotys. Si µWiotys sait jouer le rôle de serveur de
réseau à partir de ces trames brutes, il n'y a **pas besoin de toucher aux
passerelles** : les compteurs
seraient déclarés dans µWiotys seulement, les autres capteurs (PRTE,
autres tenants) restant dans ChirpStack. Règle à respecter : un capteur
n'est déclaré que dans un des deux, sinon les deux répondent à sa demande de
connexion. Les deux serveurs se partagent alors l'émission des passerelles
vers les capteurs, ce qui reste négligeable avec peu de capteurs.

## Point de sécurité

Le broker écoute sur tout le réseau (`0.0.0.0`) **sans authentification**
(`allow_anonymous true`) : n'importe quelle machine de l'ECAM peut lire les
trames ou envoyer des ordres d'émission aux passerelles. À signaler à la DSI
et à corriger avant la mise en exploitation.

## Reste à vérifier

1. Vérifié le 10/12 : aucun des deux DevEUI n'est déclaré dans ChirpStack.
   Chaque appareil n'a qu'un serveur de réseau, pas de conflit.
2. Les onglets Applications et Gateway de l'administration.
3. Pour Grafana, si les compteurs passent sur µWiotys. Le 10/12, son broker
   ne publiait que des sujets de passerelles (`eu868/gateway/...` : états,
   trames, configuration), aucun `application/...` : pas de données décodées
   en MQTT, du moins pas avec sa sortie réglée sur Modbus (ses deux appareils
   étaient muets, l'essai du Heltec le confirmera). Piste retenue : **lire
   le Modbus de µWiotys avec Node-RED**, déjà installé sur le serveur, et
   écrire les relevés dans la table `releves`. À vérifier : la table des
   registres (« Modbus Output Translation »), et que µWiotys accepte un
   second lecteur Modbus en plus de la GTB.
   Remarque : la e67 reçoit des ordres `command/config` ; ChirpStack et
   µWiotys gèrent tous deux les mêmes passerelles, avec le même plan de
   fréquences EU868 à ce jour.
   **Piste la plus simple, apparue ensuite** : activer le client MQTT de
   µWiotys vers notre broker (`10.100.1.251:1883`). Les relevés arrivent
   alors au fil de l'eau, à la seconde près, alarmes comprises, sans couper
   le Modbus ; le pont les range dans `releves`. **Activée et essayée le
   10/12 avec l'accord de Denys Boiteau** (voir « Essai du Heltec par
   µWiotys »).
4. Ce que lit `10.100.1.4`, et les flux Node-RED (`http://localhost:1880`).
5. Fait le 10/12 : Heltec déclaré dans µWiotys avec le produit « B-METERS:
   IWM-LR3 », décodage identique au nôtre, voies d'alarme A à F relevées
   (voir « Voies d'alarme »). Utile à qui lit le Modbus (la GTB).
