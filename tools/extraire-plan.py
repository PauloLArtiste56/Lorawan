"""Retrouve le plan du rez-de-chaussée à partir de la carte de couverture de l'état de l'art.

Usage : python3 tools/extraire-plan.py docs/img-etat-de-l-art/carte-couverture.jpg \\
            docs/balayage-2026-11-13-passerelles.csv plan-rdc.png

Le plan d'origine (photo du PDF « Plan général de l'école ») n'est pas
versionné. La carte docs/img-etat-de-l-art/carte-couverture.jpg le contient :
build-carte-chaleur.py l'a multiplié par un voile de couleur, calculé à partir
du balayage du 13/11 (rampe rouge-vert, meilleure passerelle à chaque point).
Ce script recalcule ce voile à l'identique et le retire, efface les anciennes
étiquettes des points et blanchit le fond. Il donne le plan en niveaux de
gris, à passer à build-carte-chaleur.py quand le plan d'origine n'est pas à
portée de main. Avec le plan d'origine, mieux vaut l'utiliser lui.
"""

import csv
import sys

import numpy as np
from PIL import Image, ImageDraw

from carte_commun import RAMPES, interpoler, police, teinter
from points_balayage import POINTS

RAMPE_CARTE = "rouge-vert"      # celle de la carte de l'état de l'art
NOIR, BLANC = 30, 232           # niveaux ramenés au noir et au blanc

carte, mesures, sortie = sys.argv[1:4]

src = Image.open(carte).convert("RGB")
L = src.size[0]
B = round(L * 0.15)             # hauteur du bandeau de titre (carte_commun.bandeau)
observe = np.asarray(src, np.float32)[B:]
H = observe.shape[0]

rssi = {}
with open(mesures, encoding="utf-8") as f:
    for ligne in csv.DictReader(f, delimiter=";"):
        p, v = ligne["emplacement"], float(ligne["rssi"])
        rssi[p] = max(v, rssi.get(p, v))
pts = [(n, fx * L, fy * H, rssi.get(n)) for n, fx, fy in POINTS]

# Le voile, recalculé et agrandi comme dans carte_commun.fusionner
valeurs, alpha = interpoler([(x, y, v) for _, x, y, v in pts], L, H, RAMPES[RAMPE_CARTE][1])
couleur = teinter(valeurs, RAMPE_CARTE)


def agrandir(a):
    return np.asarray(Image.fromarray(a.astype(np.uint8)).resize((L, H), Image.BILINEAR), np.float32)


couleur = np.dstack([agrandir(couleur[..., k]) for k in range(3)])
alpha = (agrandir(alpha * 255) / 255)[..., None]
facteur = 1 - alpha + alpha * couleur / 255

# Chaque canal divisé par son facteur ; les canaux les moins assombris par le
# voile portent le moins de bruit de compression, ils pèsent le plus.
plan = np.clip(observe / facteur, 0, 255)
poids = facteur ** 2
gris = (plan * poids).sum(-1) / poids.sum(-1)

# Niveaux : le papier et les restes du voile au blanc, les traits gardés
gris = np.clip((gris - NOIR) / (BLANC - NOIR), 0, 1) * 255
img = Image.fromarray(gris.astype(np.uint8)).convert("RGB")

# Anciennes étiquettes effacées : les nouvelles cartes les redessinent au même endroit
d = ImageDraw.Draw(img)
r = round(L * 0.0048)
fonte = police(L, 0.0125, True)
for nom, x, y, v in pts:
    texte = f"{nom}  non reçu" if v is None else f"{nom}  {v:.0f}"
    x0, y0, x1, y1 = d.textbbox((x + r * 1.8, y), texte, font=fonte, anchor="lm", stroke_width=max(3, r // 2))
    d.rectangle([x0 - 5, y0 - 5, x1 + 5, y1 + 5], fill="white")
    d.ellipse([x - r - 5, y - r - 5, x + r + 5, y + r + 5], fill="white")

img.save(sortie)
print(f"plan {L} x {H}, écrit : {sortie}")
