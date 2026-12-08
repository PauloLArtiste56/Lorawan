#!/usr/bin/env python3
"""Analyse d'une campagne de propagation aux emplacements des sous-compteurs.

Entrée : export CSV de la table mesures_radio, une ligne par trame et par
passerelle (voir docs/protocole-sous-compteurs.md pour la commande d'export).
Colonnes attendues : emplacement, gateway_id, trame_id, rssi, snr, sf, f_cnt.

Sortie : trois tableaux Markdown.

1. Chaque passerelle à chaque point : trames reçues, RSSI, SNR, marge.
2. Chaque passerelle isolée : les points qu'elle couvrirait si elle était seule.
3. La perte d'une passerelle : les points qui restent couverts sans elle.

Usage : python3 tools/analyse_sous_compteurs.py campagne.csv [> resultats.md]
"""

import csv
import sys
from collections import defaultdict
from statistics import mean

# Limite de démodulation LoRa par facteur d'étalement (SNR en dB).
LIMITE_SNR = {7: -7.5, 8: -10.0, 9: -12.5, 10: -15.0, 11: -17.5, 12: -20.0}

# Critère de passerelle fiable, repris de la campagne du 08/10.
MARGE_MIN_DB = 5.0
TAUX_MIN = 0.75  # 80 % jusqu'au 08/12, voir docs/sous-compteurs-2026-11-27.md

NOMS = {
    "7276ff0039090e67": "e67",
    "7276ff0039090e6b": "e6b",
    "7276ff0039090e70": "e70",
    "7766554433221100": "7766",
    "0011223344556677": "0011",
}

EXCLUS = {"", "trajet"}


def nom(gw):
    return NOMS.get(gw, gw[-4:])


def lire(chemin):
    with open(chemin, newline="", encoding="utf-8") as f:
        echantillon = f.read(4096)
        f.seek(0)
        dialecte = csv.Sniffer().sniff(echantillon, delimiters=",;")
        lignes = list(csv.DictReader(f, dialect=dialecte))
    return [l for l in lignes if (l.get("emplacement") or "").strip() not in EXCLUS]


def trames_emises(lignes_point):
    """Trames émises au point.

    Les trames reçues par aucune passerelle n'apparaissent pas en base. Le
    compteur de trames (f_cnt) les révèle : l'écart entre le premier et le
    dernier compte toutes les trames émises, perdues comprises.
    """
    vues = {l["trame_id"] for l in lignes_point}
    fcnt = [int(l["f_cnt"]) for l in lignes_point if (l.get("f_cnt") or "").strip()]
    par_fcnt = max(fcnt) - min(fcnt) + 1 if fcnt else 0
    # Garde-fou : un f_cnt remis à zéro en cours de point fausserait l'écart.
    if par_fcnt > 3 * len(vues):
        par_fcnt = 0
    return max(len(vues), par_fcnt)


def analyser(lignes):
    par_point = defaultdict(list)
    for l in lignes:
        par_point[l["emplacement"].strip()].append(l)

    passerelles = sorted({l["gateway_id"] for l in lignes}, key=nom)
    resultats = {}
    for point, lp in sorted(par_point.items()):
        emises = trames_emises(lp)
        for gw in passerelles:
            lg = [l for l in lp if l["gateway_id"] == gw]
            # Une passerelle peut remonter deux fois la même trame : on
            # compte les trames distinctes, pas les lignes.
            recues = len({l["trame_id"] for l in lg})
            if not recues:
                resultats[point, gw] = dict(emises=emises, recues=0)
                continue
            # Une trame très faible peut arriver sans SNR : elle compte comme
            # reçue, mais n'entre pas dans les moyennes.
            avec_snr = [l for l in lg if (l.get("snr") or "").strip()]
            avec_rssi = [l for l in lg if (l.get("rssi") or "").strip()]
            marges = [
                float(l["snr"]) - LIMITE_SNR.get(int(l["sf"]), -12.5) for l in avec_snr
            ]
            r = dict(
                emises=emises,
                recues=recues,
                rssi=mean(float(l["rssi"]) for l in avec_rssi) if avec_rssi else float("nan"),
                snr=mean(float(l["snr"]) for l in avec_snr) if avec_snr else float("nan"),
                marge=mean(marges) if marges else float("-inf"),
                sf=sorted({int(l["sf"]) for l in lg}),
            )
            r["fiable"] = r["marge"] >= MARGE_MIN_DB and recues >= TAUX_MIN * emises
            resultats[point, gw] = r
    return sorted(par_point), passerelles, resultats


def fr(x, decimales=1):
    return f"{x:.{decimales}f}".replace(".", ",")


def cellule(r):
    if not r["recues"]:
        return f"0/{r['emises']}"
    marque = "**fiable**" if r["fiable"] else "insuffisant"
    return (
        f"{r['recues']}/{r['emises']}, {fr(r['rssi'], 0)} dBm, "
        f"{fr(r['snr'])} dB, marge {fr(r['marge'])} dB, {marque}"
    )


def rapport(points, passerelles, res):
    noms = [nom(g) for g in passerelles]
    sortie = []

    sf = sorted({s for r in res.values() for s in r.get("sf", [])})
    sortie.append(f"Facteurs d'étalement observés : {', '.join(f'SF{s}' for s in sf)}.")
    if len(sf) > 1:
        sortie.append(
            "**Attention : plusieurs SF dans la campagne.** Les taux de réception "
            "ne sont comparables entre passerelles qu'à SF fixe."
        )
    sortie.append(
        f"\nCritère : marge de SNR d'au moins {fr(MARGE_MIN_DB)} dB sur la limite "
        f"de démodulation du SF, et au moins {int(TAUX_MIN * 100)} % des trames reçues.\n"
    )

    sortie.append("## 1. Chaque passerelle à chaque point\n")
    sortie.append("| Point | " + " | ".join(noms) + " |")
    sortie.append("|---|" + "---|" * len(noms))
    for p in points:
        sortie.append(
            f"| {p} | " + " | ".join(cellule(res[p, g]) for g in passerelles) + " |"
        )

    sortie.append("\n## 2. Chaque passerelle isolée\n")
    sortie.append("Les points qu'elle couvrirait de façon fiable si elle était seule.\n")
    sortie.append("| Passerelle | Points couverts | Points non couverts |")
    sortie.append("|---|---|---|")
    for g in passerelles:
        ok = [p for p in points if res[p, g].get("fiable")]
        ko = [p for p in points if not res[p, g].get("fiable")]
        sortie.append(
            f"| {nom(g)} | {len(ok)}/{len(points)} : {', '.join(ok) or 'aucun'} "
            f"| {', '.join(ko) or 'aucun'} |"
        )

    sortie.append("\n## 3. Perte d'une passerelle\n")
    sortie.append(
        "Nombre de passerelles fiables par point, puis ce qui reste si l'une "
        "d'elles tombe. Un point est validé s'il garde au moins une passerelle "
        "fiable quelle que soit celle qui tombe, c'est-à-dire s'il en a au moins deux.\n"
    )
    sortie.append(
        "| Point | Fiables | " + " | ".join(f"Sans {n}" for n in noms) + " | Verdict |"
    )
    sortie.append("|---|---|" + "---|" * len(noms) + "---|")
    for p in points:
        fiables = [g for g in passerelles if res[p, g].get("fiable")]
        sans = [str(len([f for f in fiables if f != g])) for g in passerelles]
        verdict = "Validé" if len(fiables) >= 2 else (
            "Une seule passerelle" if fiables else "**Non couvert**")
        sortie.append(
            f"| {p} | {len(fiables)} ({', '.join(nom(f) for f in fiables) or '-'}) | "
            + " | ".join(sans) + f" | {verdict} |"
        )
    return "\n".join(sortie)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(rapport(*analyser(lire(sys.argv[1]))))


if __name__ == "__main__":
    main()
