# Compteur d'eau simulé sur Heltec WiFi LoRa 32 V2

Programme de test : la carte prêtée par Denys Boiteau (DevEUI
`fda810ece8e5545b`, appareil `capteur_distance_b01` dans ChirpStack) se fait
passer pour un compteur d'eau. Elle envoie toutes les minutes un relevé non
confirmé dont l'index augmente.

En attendant la notice du module B METERS IWM-LR3, la trame suit le format du
projet ([`docs/lorawan-payload.md`](../../docs/lorawan-payload.md), port 1,
10 octets), que décode déjà [`decoders/water_meter_decoder.js`](../../decoders/water_meter_decoder.js).
Pour imiter l'IWM-LR3, seule la fonction `construireTrame()` changera.

Le programme n'a pas pu être compilé là où il a été écrit : signaler toute
erreur de compilation.

## 0. Sauvegarder le programme actuel de la carte (facultatif)

Téléverser ce programme efface celui qui est sur la carte. Pour la carte de
Denys Boiteau, inutile : il ne s'en sert plus (09/12). Pour une autre carte,
sauvegarder d'abord, depuis un PC Linux où elle est branchée :

```bash
sudo apt install pipx && pipx install esptool
```
```bash
sudo ~/.local/bin/esptool.py --port /dev/ttyUSB0 flash_id
```

Noter la taille donnée par « Detected flash size » (8MB sur une Heltec V2),
puis lire toute la mémoire (0x800000 pour 8 Mo, 0x400000 pour 4 Mo) :

```bash
sudo ~/.local/bin/esptool.py --port /dev/ttyUSB0 --baud 460800 read_flash 0 0x800000 heltec-v2-programme-origine.bin
```

Pour le remettre plus tard :
`esptool.py --port /dev/ttyUSB0 write_flash 0 heltec-v2-programme-origine.bin`.

## 1. Préparer l'Arduino IDE

1. Gestionnaire de cartes : installer **esp32 by Espressif Systems**.
2. Carte : **Heltec WiFi LoRa 32(V2)**.
3. Gestionnaire de bibliothèques : installer **MCCI LoRaWAN LMIC library**.
4. Régler cette bibliothèque sur l'Europe. Ouvrir
   `Documents/Arduino/libraries/MCCI_LoRaWAN_LMIC_library/project_config/lmic_project_config.h`
   et laisser actives ces deux lignes seulement, les autres `CFG_...` en
   commentaire :

   ```c
   #define CFG_eu868 1
   #define CFG_sx1276_radio 1
   ```

   Par défaut la bibliothèque est réglée sur les États-Unis (`CFG_us915`) :
   sans ce changement, la carte n'émet pas sur les bonnes fréquences.

## 2. Mettre les clés

1. Copier `cles.exemple.h` en `cles.h`, dans ce même dossier.
2. Le DevEUI est déjà rempli. Dans ChirpStack, page de l'appareil
   `capteur_distance_b01` :
   - onglet **OTAA keys** : recopier l'**Application key** dans `APP_KEY` ;
   - onglet **Configuration** : si un Join EUI est renseigné, le recopier
     dans `JOIN_EUI`, sinon laisser les zéros.

`cles.h` n'est pas versionné. Ne pas recopier la clé ailleurs.

## 3. Préparer ChirpStack

1. Menu de gauche, partie **Tenant** : **Device Profiles > Add device
   profile** (et non « Add device » dans l'application), nommé
   `Compteur eau (test)` :
   - **General** : EU868, LoRaWAN 1.0.3, révision B, même ADR que le profil
     « chirpstack », intervalle attendu de 60 s ;
   - **Join (OTAA / ABP)** : « Device supports OTAA » coché ;
   - **Codec** : « JavaScript functions », et coller tout le contenu de
     `decoders/iwm_lr3_decoder.js`.

   Si le profil existe déjà avec l'ancien décodeur (`water_meter_decoder.js`,
   format du projet), remplacer seulement le contenu de l'onglet Codec.
2. Sur l'appareil `capteur_distance_b01`, onglet **Configuration** : choisir
   ce profil et enregistrer.

## 4. Téléverser et vérifier

1. Brancher la carte sur le PC qui a l'Arduino IDE, ouvrir
   `heltec_compteur_test.ino`, choisir le port, téléverser.
2. Moniteur série à 115200 baud : « Reseau rejoint », puis toutes les
   minutes « Index ... L », la trame (13 octets commençant par `44`) et
   « Trame envoyee ».
3. Dans ChirpStack, onglet **Events**, une ligne **up** par minute sur le
   FPort 1, avec un champ **object** décodé : `message_type` (`REPORT`),
   `index_l`, `reverse_l`, `alarms`...
4. Sur le serveur, `journalctl -u pont-lorawan -f` montre les mêmes trames.

Essai du 09/12/2026 réussi avec la première version, au format du projet :
join, puis une trame par minute décodée dans ChirpStack (par exemple
`10 00 01 E2 6B 00 78 A0 00 14`, soit 123 499 L, 120 L/h, 3,60 V, 20 °C),
reçue par la e6b et la e70 depuis la S307. La carte imite depuis le format
de l'IWM-LR3 (`docs/iwm-lr3-trame.md`), validé le même jour : la trame
`44 56341200 00000000 00 00 13 00` est décodée dans ChirpStack en relevé de
123 456 L, sans reflux ni alarme. Avec `FUITE_L = 5`, l'alarme de fuite est
apparue au 12e relevé après le join (`44 57351200 00000000 00 00 13 08`,
`leak: true`). Les trames vides du FPort 0 qui suivent un join sont
décodées en `EMPTY`, sans erreur.

## Si ça ne marche pas

| Symptôme | Piste |
|---|---|
| « Connexion au reseau (join)... » sans suite | Bibliothèque restée sur US915 (étape 1.4) ; AppKey mal recopiée |
| Events ChirpStack : erreur de DevNonce déjà utilisé | La carte réutilise un nonce déjà vu ; supprimer l'appareil et le recréer avec le même DevEUI et la même AppKey |
| Pas de champ object, ou log `UPLINK_CODEC` en erreur | Profil pas changé (le profil « chirpstack » décode en Cayenne LPP), ou décodeur mal collé |
| Serial Monitor : « Not connected » juste après le téléversement | Fermer l'onglet du moniteur, **Tools > Port** et recliquer sur le port, rouvrir le moniteur, puis appuyer sur RST |
| Trames **up** sur le FPort 0 juste après le join | Normal : la carte répond aux commandes du réseau (état de la pile, ADR). Elles cessent au bout de quelques trames |
| Erreur de compilation | Me l'envoyer telle quelle |

## Réglages

En tête du programme :

| Réglage | Effet |
|---|---|
| `PERIODE_S` | Période d'envoi : 60 s pour les essais (12 h sur le vrai module) |
| `INDEX_DEPART_L` | Index de départ, en litres |
| `CONSO_MAX_L` | Consommation par période : nulle une fois sur deux, sinon de 1 L à ce maximum |
| `FUITE_L` | Fuite ajoutée à chaque période. À 3 L ou plus, l'alarme de fuite se lève au bout de 12 périodes, comme sur le module au bout de 12 heures |
| `REFLUX_L` | Compteur de reflux. Au-delà de 20 L, l'alarme de reflux se lève |
| `ALARMES_FORCEES` | Alarmes ajoutées à chaque trame, par exemple `ALARME_DEMONTAGE` ou `ALARME_PILE_FAIBLE` |
| `TOUR_DES_ALARMES` | À `true` : les 6 premiers relevés portent chacun une seule alarme (0x01, 0x02, 0x04, 0x08, 0x10, 0x20), puis plus aucune. Sert à voir dans quel champ µWiotys range chaque alarme |
| `AVEC_TEMPERATURE`, `TEMPERATURE_DIXIEMES` | Trame de 15 octets avec la température |

Le simulateur ne répond pas aux commandes descendantes du module.
