# Module B METERS IWM-LR3 : trames et mise en service

Source : « IWM-LR3 - IWM-LR4 User Manual v1.0 », B METERS
(<https://www.bmeters.com/wp-content/uploads/2021/07/v1.0_IWM-LR3_LR4_UM_EN.pdf>).
Les numéros de page renvoient à ce manuel.

Décodeur : [`../decoders/iwm_lr3_decoder.js`](../decoders/iwm_lr3_decoder.js),
vérifié sur les exemples du manuel par
[`../backend/tests/test_iwm_lr3_decoder.py`](../backend/tests/test_iwm_lr3_decoder.py).
Simulateur : [`../firmware/heltec_compteur_test/`](../firmware/heltec_compteur_test/).

## Relevé périodique (p. 8 à 10)

Port LoRaWAN 1, 13 octets, ou 15 si la température est activée.

| Octet | Champ | Codage |
|---|---|---|
| 0 | Code d'application | Toujours `0x44` |
| 1 à 4 | Index absolu (compté moins reflux) | 8 chiffres en **BCD**, octet de poids faible en premier |
| 5 à 8 | Compteur de reflux, en litres | Idem |
| 9 | Indice K | `00` : 1 L, `01` : 10 L, `02` : 100 L. Toujours `00` sur l'IWM-LR3 |
| 10 | Milieu | `00` : eau, `01` : eau chaude |
| 11 | VIF, unité de l'index | `13` : L, `14` : daL, `15` : hL, `16` : m³ |
| 12 | Alarmes | Voir ci-dessous |
| 13 et 14 | Température (facultative) | Dixièmes de degré, poids fort en premier, bit 15 à 1 si négatif |

Le BCD se lit en retournant les octets : `74 20 01 00` donne `00012074`,
soit 12 074 L. Au-delà de 99 999 999 L, le module continue en décalitres
(10 000 000 daL, VIF `14`), et ainsi de suite.

Exemple du manuel :

```
44 74200100 34010000 00 00 13 02 0014
```

| Champ | Valeur |
|---|---|
| Index | 12 074 L |
| Reflux | 134 L |
| K, milieu, VIF | 1 L, eau, litres |
| Alarmes | `02` : module démonté |
| Température | `0014` = 20, soit +2,0 °C |

### Octet d'alarmes (p. 6 et 9)

| Bit | Alarme | Condition de déclenchement |
|---|---|---|
| 0 | Magnétique | Champ magnétique pendant 10 minutes |
| 1 | Démontage | Les trois bobines découvertes en même temps |
| 2 | Fraude capteur | Les trois bobines couvertes, ou transition impossible |
| 3 | **Fuite** | Au moins **3 L chaque heure pendant 12 heures de suite** (K = 1). Levée quand l'écoulement s'arrête |
| 4 | Reflux | Plus de 20 L à contresens |
| 5 | Pile faible | Tension sous le seuil (2 200 mV par défaut) sur 5 mesures de suite |

L'alarme de fuite retombe seule quand l'écoulement s'arrête. Les autres
restent dans chaque relevé jusqu'à leur remise à zéro par NFC ou par la
commande `SET_ALARM_DATA` (trame `29000000050400000000`, port 1).

## Commandes descendantes (p. 11 à 21)

Toutes sur le port 1. Elles commencent par un en-tête de 5 octets : code,
C/R/A (`00` commande, `01` réponse, `02` acquittement), erreur, chaîne,
longueur. Les réponses arrivent sur le port 1 et commencent par le même code.

| Code | Commande | Utilité pour nous |
|---|---|---|
| `07` | GET_FW_VERSION | Vérifier qu'un module répond |
| `0a` | RESET | Relancer le module (nouveau join) |
| `16` | SET_REVOLUTION_COUNTERS | **Caler l'index du module sur l'afficheur du compteur à la pose** |
| `17` | GET_REVOLUTION_COUNTERS | Relire l'index |
| `1a`, `1b` | SET / GET_METER_PAR | K, milieu |
| `26`, `27` | SET / GET_ALARM_PAR | Seuils d'alarme, température |
| `28` | GET_ALARM_DATA | Dates des alarmes |
| `29` | SET_ALARM_DATA | **Remettre les alarmes à zéro après intervention** |

Exemples du manuel, prêts à envoyer (hexadécimal, port 1) :

| But | Trame |
|---|---|
| Version du firmware | `0700000000` |
| Index de départ à 864 L | `1600000006040000036000` |
| Remise à zéro de toutes les alarmes | `29000000050400000000` |

Dans `SET_REVOLUTION_COUNTERS`, l'index est un entier binaire sur 4 octets,
poids fort en premier (`00000360` = 864), contrairement au relevé, qui est en
BCD. Le dernier octet vaut `01` pour remettre aussi le reflux à zéro.

Le manuel renvoie à un supplément « intégrateurs », à demander à B METERS,
pour le détail des paramètres de `SET_ALARM_PAR` : ne pas l'utiliser sans lui.

## Mise en service (p. 2 à 5 et 7)

- **Activation OTAA.** JoinEUI commun à tous les modules standard :
  `E41E0A90000FFFFF`. Le DevEUI et l'AppKey de chaque module sont **à
  demander à B METERS** à réception des modules.
- **Les déclarer dans ChirpStack avant la pose**, dans l'application
  « Compteurs eau ECAM », avec le profil « B METERS IWM-LR3 » : EU868,
  LoRaWAN 1.0.2 révision B (version certifiée d'après la fiche LoRa
  Alliance ; le manuel cite 1.0.1, à revoir si le join échoue), OTAA,
  classe A, intervalle attendu 43 200 s (12 h), codec
  `decoders/iwm_lr3_decoder.js`. Procédure pas à pas :
  [`fiche-pose-compteurs.md`](fiche-pose-compteurs.md).
- Le module est livré endormi. Il se réveille **quand environ 5 L traversent
  le compteur** (5 tours de l'index tournant) : faire couler l'eau à la pose.
- Retirer l'autocollant métallique de protection avant de clipser le module.
- Le join commence en SF12 puis le module descend jusqu'au SF7. Après le
  join, il reste 2 minutes en configuration, à l'écoute des commandes. La
  procédure complète peut prendre **jusqu'à 20 minutes**.
- Compteurs compatibles : B METERS CPR-M3-I, GMDM-I, GMB-RP-I, GMB-I
  (index tournant inductif, suffixe « -I »).

## Ce que le manuel change pour le projet

1. **Un relevé toutes les 12 heures par défaut, réglable seulement par NFC.**
   Avec deux index par jour, le minimum nocturne zone par zone n'est plus
   calculable. Il faut demander au fournisseur si la période peut descendre
   à une heure, avec quel outil NFC, et ce que ça coûte en durée de pile
   (10 ans annoncés à 12 h en SF12).
2. **La détection de fuite est faite dans le module** : 3 L/h pendant 12 h
   lèvent le bit 3, quelle que soit la période d'émission. L'alerte Grafana
   « fuite » peut s'appuyer directement sur ce bit. Limite : une fuite plus
   faible que le débit de démarrage du compteur ne fait pas tourner l'index ;
   sur un compteur R160 de calibre 15, la précision n'est garantie
   qu'au-dessus d'environ 15 L/h (voir D7 dans `decisions.md`).
3. **Le démontage et la fraude magnétique sont signalés** : deux alertes de
   plus pour la conduite à tenir.
4. **Le compteur Sferaco du devis doit être de la famille compatible**
   (index inductif). À faire confirmer par Rihet.
