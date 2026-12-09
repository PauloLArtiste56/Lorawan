# Devis du plombier : Rihet n° 26DEC125 du 08/12/2026

Objet : « Ajout compteurs communicants LoRaWAN sur réseau eau potable ».
Le PDF n'est pas versionné (il contient les coordonnées personnelles de
l'interlocuteur) ; il est à conserver dans le dossier partagé du PRI.

## Contenu

| Poste | Localisation selon le devis | Calibre | Montant HT |
|---|---|---|---|
| Compteur n° 1, Sferaco + module LoRa IWM-LR3 | Alimentation de la zone sciences et génie des matériaux, en faux-plafond | 30 | 585,19 € |
| Compteur n° 2, Sferaco + module LoRa IWM-LR3 | Alimentation vers Maupertuis | 15 | 486,26 € |
| Compteur n° 3, Sferaco + module LoRa IWM-LR3 | Alimentation vers la cafétéria, en faux-plafond | 15 | 474,00 € |
| Compteur n° 4, Sferaco + module LoRa IWM-LR3 | Alimentation vers le local « annexes », chaufferie | 15 | 598,72 € |
| **Lot plomberie** | | | **2 144,17 €** |
| Repérage des réseaux d'eau froide dans le faux-plafond | | | 160,88 € |
| 3 vannes d'isolement DN20 | | | 89,79 € |
| 1 vanne d'isolement DN40 | | | 74,67 € |
| Essais d'étanchéité | | | 103,88 € |
| Échafaudage | | | 308,00 € |
| **Lot divers** | | | **737,22 €** |
| **Total** | | | **2 881,39 € HT, 3 457,67 € TTC** |

Conditions : devis valable un mois (jusqu'au 08/01/2027), acompte de 30 %
à la commande, prix révisable selon l'indice BT38.

**Non compris, écrit en toutes lettres : « Paramétrage et intégration des
compteurs sur réseau LoRa ».** C'est notre part du travail.

## Correspondance avec nos repères

Déduite des zones ; **à confirmer** avec le plombier ou Denys Boiteau.

| Devis | Repère probable | Raison | Réception radio le 27/11 |
|---|---|---|---|
| N° 4, annexes / chaufferie | SC1 (annexe / NE) | Même zone | e6b et e70 : validé |
| N° 3, cafétéria | SC2 | Cafétéria dans le découpage du 17/09 et dans la grille du plombier (P2) | e67 et e70 (e70 en limite) : validé |
| N° 1, sciences et génie des matériaux | SC3 (S4, salles de TP) | Seul compteur de calibre 30, avec la seule vanne DN40 : la vanne V1 qui manquait au S4 | e6b seule fiable, pertes de la e70 |
| N° 2, Maupertuis | SC4 (S1 / Maupertuis) | Même zone | e67 et e70 : validé |

Ce que le devis confirme :

- quatre sous-compteurs avec module IWM-LR3, comme décidé (D8) ;
- l'arrivée générale (CG) n'y figure pas : elle reste à traiter à part ;
- les calibres manquaient à la grille de diagnostic : 30 pour le n° 1,
  15 pour les autres.

## Points à vérifier avant la pose

Nous ne pouvons pas contacter Rihet et ne serons pas à la pose : ces points
passent par Denys Boiteau, avec la fiche [`fiche-pose-compteurs.md`](fiche-pose-compteurs.md).

1. **Compteurs en faux-plafond (n° 1 et n° 3).** Le n° 1 est sans doute le
   SC3, le point le plus fragile de la campagne. Si le testeur avait été tenu
   sous le faux-plafond le 27/11, le module, posé au-dessus, peut perdre
   quelques dB (dalles, gaines métalliques). Test proposé : poser la carte
   Heltec dans le faux-plafond, à l'endroit exact, et compter les trames par
   passerelle pendant une heure.
2. **Position du n° 2.** « Vers Maupertuis » doit s'entendre en amont de la
   dérivation, pour mesurer le S1 et Maupertuis ensemble (question Q2 de
   l'expression des besoins). Posé sur la seule branche de Maupertuis, il
   ferait tomber le S1 dans le résidu.
3. **Ce qu'il faut obtenir avec les modules**, faute de quoi l'intégration
   n'est pas possible :
   - pour chaque module : DevEUI et AppKey, que B METERS fournit sur demande
     (le JoinEUI est commun : `E41E0A90000FFFFF`) ;
   - la confirmation que le compteur Sferaco est compatible avec l'IWM-LR3
     (famille B METERS à index inductif, suffixe « -I ») ;
   - la possibilité de passer la période d'émission de 12 h à 1 h, et l'outil
     NFC pour le faire ;
   - **à la pose** : pour chaque compteur, son emplacement, son numéro de
     série, le DevEUI de son module et l'index affiché. Sans ce relevé, on ne
     saura pas quel identifiant correspond à quelle zone.
4. **Calendrier.** La pose était prévue le 21/12. L'acompte conditionne le
   démarrage et les délais d'approvisionnement ne sont qu'indicatifs.
