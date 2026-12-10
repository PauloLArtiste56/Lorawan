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

## Connexions MQTT observées

| Machine | Rôle supposé |
|---|---|
| `127.0.0.1` : chirpstack, chirpstack-gateway-bridge, node-red, notre pont (python3) | Services du serveur |
| `10.100.1.4` et `10.100.1.5`, clients de notre broker | Passerelles qui publient leurs trames en MQTT (à confirmer) |
| `10.100.1.6`, broker distant | µWiotys |

**Node-RED** tourne aussi sur le serveur (port 1880) et lit le MQTT : son rôle
reste à voir.

## Ce que ça change pour l'inversion

Si µWiotys sait jouer le rôle de serveur de réseau à partir de ces trames
brutes, il n'y a **pas besoin de toucher aux passerelles** : les compteurs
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

1. Le nom (identifiant client) de `10.100.1.4` et `10.100.1.5` dans le
   journal de Mosquitto, pour savoir quelles passerelles ils sont.
2. Les passerelles qui passent par UDP (port 1700, chirpstack-gateway-bridge).
3. L'interface de `10.100.1.6` : µWiotys déclare-t-il déjà des capteurs,
   connaît-il l'IWM-LR3, sert-il de serveur de réseau ?
4. Les flux Node-RED (`http://localhost:1880`).
