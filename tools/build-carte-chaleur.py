"""Carte de couverture mesurée : RSSI interpolé entre les points du balayage.

Usage : python3 build-carte-chaleur.py plan.png passerelles.csv sortie.png "sous-titre" [passerelle] [rampe]

passerelles.csv : une ligne par point et par passerelle, séparateur « ; »,
colonnes emplacement, gateway_id et rssi (docs/balayage-AAAA-MM-JJ-passerelles.csv).
Sans cinquième argument, la carte montre pour chaque point le RSSI de la
meilleure passerelle. Avec la fin d'un identifiant de passerelle (« 0e67 »),
elle montre cette passerelle seule ; un point qu'elle n'a pas reçu est marqué
« non reçu » (passer "" pour toutes les passerelles). Rampe : « bleu » par
défaut, « rouge-vert » (rouge = faible, vert = fort), « etendue » (la même,
prolongée jusqu'au bleu pour les signaux très forts, comme la carte
théorique) ou « chaud-froid » (bleu = on ne capte pas, rouge = bon signal).
Le plan n'est pas versionné : le passer en argument, ou le retrouver avec
tools/extraire-plan.py.

L'interpolation est une moyenne pondérée par l'inverse du carré de la
distance aux points mesurés. Elle s'efface au-delà d'une certaine distance
du point le plus proche : une zone sans mesure reste blanche. Les
passerelles sont placées à leur position du 13/11/2026.
"""

import csv
import sys

from PIL import Image

from carte_commun import RAMPES, bandeau, cote_etiquettes, fusionner, interpoler, passerelle, point, teinter
from points_balayage import IDENTIFIANTS, PASSERELLES_1311, POINTS

plan, mesures, sortie = sys.argv[1:4]
sous_titre = sys.argv[4] if len(sys.argv) > 4 else ""
choisie = (sys.argv[5] if len(sys.argv) > 5 else "") or None
rampe = sys.argv[6] if len(sys.argv) > 6 else "bleu"

rssi = {}
with open(mesures, encoding="utf-8") as f:
    for ligne in csv.DictReader(f, delimiter=";"):
        if choisie and not ligne["gateway_id"].endswith(choisie):
            continue
        p, v = ligne["emplacement"], float(ligne["rssi"])
        rssi[p] = max(v, rssi.get(p, v))

img = Image.open(plan).convert("RGB")
L, H = img.size
pts = [(n, fx * L, fy * H, rssi.get(n)) for n, fx, fy in POINTS]

valeurs, alpha = interpoler([(x, y, v) for _, x, y, v in pts], L, H, RAMPES[rampe][1])
carte = fusionner(img, teinter(valeurs, rampe), alpha)

# Passerelles montrées : la seule choisie, ou toutes
montrees = [(n, fx, fy) for n, fx, fy in PASSERELLES_1311 if not choisie or IDENTIFIANTS[n].endswith(choisie)]
if choisie and montrees:
    titre = f"Couverture mesurée de la passerelle {montrees[0][0]}, rez-de-chaussée de l'ECAM"
    notes = ["Point creux : non reçu. Blanc : zone non mesurée.", "Carré : la passerelle, à sa place du 13/11."]
else:
    titre = "Couverture LoRaWAN mesurée, rez-de-chaussée de l'ECAM"
    notes = ["Blanc : zone non mesurée.", "Carrés : les passerelles, à leur place du 13/11."]
toile, d, B = bandeau(carte, titre, sous_titre, rampe, notes)

# Les passerelles d'abord : un point de mesure à leur pied reste lisible par-dessus.
# La e67 et la e70 étaient côte à côte : un seul nom pour les deux.
noms = [n for n, _, _ in montrees]
for n, fx, fy in montrees:
    if n == "e70" and "e67" in noms:
        passerelle(d, L, fx * L, fy * H + B, "", 0, 0)
        continue
    libelle = "Passerelles e67 et e70" if n == "e67" and "e70" in noms else f"Passerelle {n}"
    passerelle(d, L, fx * L, fy * H + B, libelle, 1.6, -4.2)

libelles = [(x, y + B, f"{nom}  non reçu" if v is None else f"{nom}  {v:.0f}") for nom, x, y, v in pts]
for (x, y, libelle), (_, _, _, v), gauche in zip(libelles, pts, cote_etiquettes(d, L, libelles)):
    point(d, L, x, y, libelle, creux=v is None, gauche=gauche)

if sortie.lower().endswith((".jpg", ".jpeg")):
    toile.save(sortie, quality=90)
else:
    toile.save(sortie)
print(len(pts), "points, écrit :", sortie)
