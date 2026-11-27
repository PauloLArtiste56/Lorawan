# PRI LoRaWAN — Suivi de la consommation d'eau à l'ECAM

Projet de Recherche et Innovation 2026-2027, dans le cadre du projet
collaboratif **DAISI** — *Data Acquisition Intelligence for Sustainable Industry*.

**Encadrants :** Ivan Martinez, Denys Boiteau
**Volume :** 180 heures

## Le sujet

> Structurer une procédure de mise en œuvre **clé en main** d'une architecture
> logicielle et matérielle sécurisée pour le relevé et l'exploitation de données
> de consommation d'énergie.
>
> Enjeu : répondre au défi de la raréfaction des ressources, en particulier de l'eau.
>
> Mots-clés : *capteurs, LoRaWAN, déploiement physique, gestion de projet.*

Le résultat attendu n'est donc pas seulement une installation qui fonctionne à
l'ECAM, mais une **procédure reproductible sur un autre site**. C'est ce qui
donne sa valeur à la documentation produite ici.

Le périmètre porte principalement sur le **déploiement physique et la gestion de
projet** : revue de l'existant, étude de propagation, plan de déploiement,
chiffrage, suivi des travaux, rapport d'exploitation. La mise en œuvre logicielle
se fait **dans la plateforme ECAM existante** (livrable T6).

👉 **[Liste complète des livrables et état d'avancement](docs/livrables.md)**

## État du projet

Fin novembre 2026 : cadrage terminé, étude de propagation mesurée et
modélisée, commande des sous-compteurs en préparation. La date qui fixe le
calendrier est le **21/12**, pose des quatre sous-compteurs par le plombier.
Le compteur général (EDBR) reste le point bloquant. Détail dans
[`livrables.md`](docs/livrables.md) et le
[compte rendu du 03/11](docs/reunion-2026-11-03.md).

## Documentation

| Document | Contenu |
|----------|---------|
| [`docs/expression-besoins.md`](docs/expression-besoins.md) | **Expression des besoins (G1)** : les 5 points de comptage, le calcul du résidu, les questions ouvertes |
| [`docs/Expression-des-besoins.docx`](docs/Expression-des-besoins.docx) | **Version finale relue par l'équipe**, sur 2 pages, à faire signer. Fait foi ; `tools/build-expression-besoins.js` la reproduit à l'identique |
| [`docs/reunion-2026-09-17.md`](docs/reunion-2026-09-17.md) | **Prépa 17/09** — réunion bâtiment : dates, accès aux locaux, plans |
| [`docs/reunion-2026-09-18.md`](docs/reunion-2026-09-18.md) | **Prépa 18/09** — revue avec les encadrants : validation du G1, arbitrages |
| [`docs/grille-diagnostic-plombier.md`](docs/grille-diagnostic-plombier.md) | Grille de relevé pour le diagnostic du plombier |
| [`docs/fiche-releve-passerelles.md`](docs/fiche-releve-passerelles.md) | Fiche de relevé des passerelles, avec le premier constat terrain |
| [`docs/livrables.md`](docs/livrables.md) | Livrables du PRI, avancement, questions aux encadrants |
| [`docs/planning-180h.md`](docs/planning-180h.md) | Les 180 h sur 35 séances réelles, chemin critique, jalons |
| [`docs/seances.csv`](docs/seances.csv) | Le calendrier des séances, exploitable par un tableur |
| [`docs/taches-gantt.csv`](docs/taches-gantt.csv) | Les tâches du Gantt, à coller dans le classeur |
| [`docs/prompt-gantt.md`](docs/prompt-gantt.md) | Prompts pour construire le classeur de suivi avec Claude pour Excel |
| [`docs/etat-de-l-art-sommaire.md`](docs/etat-de-l-art-sommaire.md) | **Sommaire de l'état de l'art v2**, soumis à validation des encadrants |
| [`docs/Etat-de-l-art-sommaire.docx`](docs/Etat-de-l-art-sommaire.docx) | Le même en Word, 3 pages, à envoyer aux encadrants |
| [`docs/etat-de-l-art.md`](docs/etat-de-l-art.md) | **État de l'art** : comptage, transmission, propagation, détection de fuites — avec références |
| [`docs/Etat-de-l-art.docx`](docs/Etat-de-l-art.docx) | La version condensée en Word sur 4 pages, pour le dossier |
| [`docs/sous-compteurs-2026-11-27.md`](docs/sous-compteurs-2026-11-27.md) | **Campagne du 27/11 aux sous-compteurs**, passerelle par passerelle, avec les graphiques pour les encadrants |
| [`docs/materiel.md`](docs/materiel.md) | **Références matériel** : compteurs à impulsion, nœuds LoRaWAN, chiffrage, checklist fournisseur |
| [`docs/lorawan-payload.md`](docs/lorawan-payload.md) | Spécification du payload applicatif |
| [`docs/decisions.md`](docs/decisions.md) | Décisions prises et décisions ouvertes |

## Architecture cible

```
┌─────────────────────────────────────────────────────────┐
│  Terrain                                                │
│  Compteur d'eau           Nœud LoRaWAN Class A          │
│  (sortie impulsion)  ──▶  compte les impulsions,        │
│                           émet un uplink périodique     │
└───────────────────────────────┬─────────────────────────┘
                                │  LoRa 868 MHz
┌───────────────────────────────▼─────────────────────────┐
│  3 passerelles LoRaWAN (déjà disponibles)               │
└───────────────────────────────┬─────────────────────────┘
                                │  Backhaul IP
┌───────────────────────────────▼─────────────────────────┐
│  ChirpStack — visualisation et paramétrage des nœuds    │
└───────────────────────────────┬─────────────────────────┘
                                │  MQTT (JSON)
┌───────────────────────────────▼─────────────────────────┐
│  Plateforme ECAM — périmètre exact à établir (T1)       │
│  historisation, bilan SC5 − (SC1+SC2+SC3+SC4), alertes   │
└─────────────────────────────────────────────────────────┘
```

## Outillage développé

Ce dépôt contient un outillage technique produit pendant la phase de cadrage.
**Son utilité dépend des réponses aux questions ci-dessus** : si la plateforme
ECAM assure déjà l'ingestion et le décodage, seule une partie restera pertinente.
Il est conservé parce qu'il coûte peu et qu'il sert d'appui documentaire au
choix du format de trame.

| Composant | Rôle | Reste utile si… |
|-----------|------|-----------------|
| `decoders/water_meter_decoder.js` | Décodeur à déployer sur le serveur de réseau | …quel que soit le cas : tout LNS a besoin d'un décodeur |
| `backend/app/codec/` | Référence exécutable du format de trame | …le format de trame reste à définir |
| `backend/app/ingest/` | Normalisation ChirpStack / The Things Stack | …la plateforme ECAM n'assure pas déjà l'ingestion |
| `simulator/` | Simulateur de parc, avec injection de fuite | …il faut démontrer la chaîne sans matériel |

```bash
# Aperçu : 30 h de consommation simulée, avec une fuite injectée
python3 simulator/simulate_nodes.py --dry-run --hours 30 --leak compteur-labos

# Tests
cd backend && pip install -e ".[dev]" && pytest
```
