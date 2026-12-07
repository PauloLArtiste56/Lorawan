"""Points du balayage radio du 13/11/2026 sur le plan du rez-de-chaussée.

Positions en fraction de la largeur et de la hauteur de l'image du plan
(PDF « Plan général de l'école »), donc indépendantes de sa résolution.
"""

POINTS = [
    ("B01", 0.3165, 0.5954),  # ancien B01
    ("B02", 0.3589, 0.4963),  # ancien B02
    ("B03", 0.2771, 0.4223),  # ancien B03
    ("B04", 0.3619, 0.3379),  # ancien B04
    ("B05", 0.3516, 0.2826),  # ancien B05
    ("B06", 0.4043, 0.4119),  # ancien B06
    ("B07", 0.5175, 0.2718),  # ancien B12
    ("B08", 0.5973, 0.2670),  # ancien B07
    ("B09", 0.5052, 0.3577),  # ancien B11
    ("B10", 0.5768, 0.4473),  # ancien B16
    ("B11", 0.7625, 0.4880),  # ancien B15
    ("B12", 0.6543, 0.5380),  # ancien B17
    ("B13", 0.6192, 0.5891),  # ancien B18
    ("B14", 0.6806, 0.6819),  # ancien B19
    ("B15", 0.7771, 0.7059),  # ancien B20
    ("B16", 0.5768, 0.6777),  # ancien B21
    ("B17", 0.4876, 0.7935),  # ancien B22
    ("B18", 0.5344, 0.8821),  # ancien B23
    ("B19", 0.4554, 0.7518),  # ancien B24
    ("B20", 0.3516, 0.7903),  # ancien B25
    ("B21", 0.2654, 0.8706),  # ancien B26
    ("B22", 0.3487, 0.7184),  # ancien B27
    ("B23", 0.3429, 0.6684),  # ancien B28
]

# Passerelles à leur place du 13/11/2026, même repère. Reportées à partir des
# coordonnées GPS du 08/10, de l'échelle du plan et des maxima du balayage ;
# précision de l'ordre de 5 à 10 m. Depuis le 20/11, la e70 est sur le toit de
# l'auditorium Jean Robieux, la e67 en A04-A (derrière le bar), la e6b en salle
# 307 au S3, et la 7766 est hors ligne : voir build-cartes-sous-compteurs.py.
PASSERELLES_1311 = [
    ("e67", 0.6543, 0.5380),
    ("e70", 0.6630, 0.5310),
    ("7766", 0.7300, 0.6900),
]

# Identifiant complet de chaque passerelle dans ChirpStack
IDENTIFIANTS = {"e67": "7276ff0039090e67", "e70": "7276ff0039090e70", "7766": "7766554433221100"}
