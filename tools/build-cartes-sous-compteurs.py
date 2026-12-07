"""Cartes chaud-froid de la campagne du 27/11/2026, une par passerelle.

Usage : python3 tools/build-cartes-sous-compteurs.py plan.png docs/sous-compteurs-2026-11-27.csv dossier_de_sortie

Mesures aux emplacements des futurs sous-compteurs (SC1 à SC4) et du compteur
général (CG), avec les passerelles à leur place depuis le 20/11 : e67 en
A04-A (petite salle derrière le bar), e6b en salle 307 (S3), e70 sur le toit
de l'auditorium Jean Robieux. Les deux mesures du SC3 sont réunies, les trames
étiquetées trajet ne sont pas comptées.

Pour chaque passerelle, la part des trames reçues à chaque emplacement est
interpolée (carte_commun.interpoler) : rouge quand tout passe, bleu quand on
capte peu ou pas, teinte neutre au seuil de fiabilité de 80 %. C'est elle, et
non le RSSI, qui départage les passerelles dans cette campagne : à -112 dBm,
la e6b reçoit 15 trames sur 15 au SC1 et 1 sur 19 au CG. Le RSSI moyen est
écrit à côté de chaque emplacement. Le plan n'est pas versionné : le passer en argument,
ou le retrouver avec tools/extraire-plan.py.
"""

import csv
import pathlib
import sys

from PIL import Image

from carte_commun import RAMPES, bandeau, cote_etiquettes, fusionner, interpoler, passerelle, point, teinter

RAMPE = "taux"

# Emplacements, en fraction de la largeur et de la hauteur de l'image du plan.
# SC1, SC2 et SC3 : coordonnées GPS de la table points_mesure, recalées sur le
# plan avec l'échelle et l'orientation des cartes du 13/11 (précision de
# quelques mètres). CG : petit carré au bord gauche du plan, désigné par
# l'annotation « Compteur » de l'équipe. SC4 : nouvel emplacement de
# Maupertuis, juste après les toilettes de la jonction avec le S1 (position
# estimée, à confirmer).
EMPLACEMENTS = [
    ("SC1", 0.302, 0.849),
    ("SC2", 0.241, 0.336),
    ("SC3", 0.477, 0.770),
    ("SC4", 0.605, 0.165),
    ("CG", 0.072, 0.864),
]

# Passerelles depuis le 20/11 : (nom, identifiant, fraction x, fraction y, lieu)
PASSERELLES = [
    ("e67", "7276ff0039090e67", 0.321, 0.305, "salle A04-A, derrière le bar"),
    ("e6b", "7276ff0039090e6b", 0.730, 0.690, "salle 307, au S3"),
    ("e70", "7276ff0039090e70", 0.280, 0.700, "toit de l'auditorium Jean Robieux"),
]

POINT = {"SC3b": "SC3"}         # les deux mesures du SC3 sont réunies
HORS_MESURE = {"trajet", "essai", ""}

plan, mesures, sortie = sys.argv[1:4]
sortie = pathlib.Path(sortie)
sortie.mkdir(parents=True, exist_ok=True)

# Trames reçues et RSSI par emplacement et par passerelle ; trames émises
# comptées par le compteur de trames, mesure par mesure.
lignes = []
with open(mesures, encoding="utf-8") as f:
    for ligne in csv.DictReader(f):
        if (ligne["emplacement"] or "") not in HORS_MESURE:
            lignes.append(ligne)

emises = {}
for mesure in {l["emplacement"] for l in lignes}:
    trames = [l for l in lignes if l["emplacement"] == mesure]
    fcnt = [int(l["f_cnt"]) for l in trames]
    n = max(max(fcnt) - min(fcnt) + 1, len({l["trame_id"] for l in trames}))
    p = POINT.get(mesure, mesure)
    emises[p] = emises.get(p, 0) + n


def resultats(identifiant):
    """{emplacement: (trames reçues, RSSI moyen ou None)} pour une passerelle."""
    out = {}
    for nom, _, _ in EMPLACEMENTS:
        recues = [l for l in lignes if POINT.get(l["emplacement"], l["emplacement"]) == nom
                  and l["gateway_id"] == identifiant]
        trames = len({l["trame_id"] for l in recues})
        rssi = [float(l["rssi"]) for l in recues if l["rssi"]]
        out[nom] = (trames, sum(rssi) / len(rssi) if rssi else None)
    return out


img = Image.open(plan).convert("RGB")
L, H = img.size


def carte(fichier, titre, sous_titre, valeurs, montrees, notes):
    """valeurs : {emplacement: (trames reçues, RSSI ou None)} ; montrees : passerelles à dessiner."""
    pts = [(fx * L, fy * H, 100 * valeurs[nom][0] / emises[nom]) for nom, fx, fy in EMPLACEMENTS]
    champ, alpha = interpoler(pts, L, H, RAMPES[RAMPE][1])
    toile, d, B = bandeau(fusionner(img, teinter(champ, RAMPE), alpha), titre, sous_titre, RAMPE, notes)
    for nom, _, fx, fy, _ in montrees:
        passerelle(d, L, fx * L, fy * H + B, f"Passerelle {nom}", 1.6, -4.2)
    libelles = []
    for nom, fx, fy in EMPLACEMENTS:
        trames, rssi = valeurs[nom]
        texte = f"{nom}  {trames}/{emises[nom]}" + ("" if rssi is None else f", {rssi:.0f} dBm")
        libelles.append((fx * L, fy * H + B, texte))
    for (x, y, texte), (nom, _, _), gauche in zip(libelles, EMPLACEMENTS, cote_etiquettes(d, L, libelles)):
        point(d, L, x, y, texte, creux=valeurs[nom][1] is None, gauche=gauche)
    toile.save(sortie / fichier, quality=90)
    print("écrit :", sortie / fichier)


SOUS_TITRE = "Relevés du 27/11/2026 aux emplacements des sous-compteurs : trames reçues sur émises, RSSI moyen."
for gw in PASSERELLES:
    nom, identifiant, _, _, lieu = gw
    carte(f"carte-{nom}-2026-11-27.jpg", f"Passerelle {nom} seule : {lieu}", SOUS_TITRE, resultats(identifiant),
          [gw], ["Point creux : aucune trame reçue. Blanc : non mesuré.", "SC4 et CG : positions approximatives."])

# La meilleure des trois à chaque emplacement
toutes = [resultats(identifiant) for _, identifiant, _, _, _ in PASSERELLES]
meilleure = {}
for nom, _, _ in EMPLACEMENTS:
    meilleure[nom] = max((r[nom] for r in toutes), key=lambda t: (t[0], t[1] or -999))
carte("carte-meilleure-2026-11-27.jpg", "Meilleure des trois passerelles à chaque emplacement", SOUS_TITRE,
      meilleure, PASSERELLES, ["Blanc : zone non mesurée.", "SC4 et CG : positions approximatives."])
