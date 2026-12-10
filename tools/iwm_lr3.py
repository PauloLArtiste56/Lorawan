"""Décodage du relevé périodique du module B METERS IWM-LR3, en Python.

Même règle que le décodeur ChirpStack (decoders/iwm_lr3_decoder.js), dont il
reprend les noms de champs ; la concordance des deux est vérifiée par
backend/tests/test_iwm_lr3_parity.py. Utilisé par le pont pour les trames
brutes que µWiotys transmet par MQTT (champ `payload`).

Format : docs/iwm-lr3-trame.md (manuel B METERS v1.0, p. 8 à 10).
"""

VIF_LITRES = {0x13: 1, 0x14: 10, 0x15: 100, 0x16: 1000}
INDICE_K = {0: 1, 1: 10, 2: 100}
MILIEU = {0: "water", 1: "hot_water"}
ALARMES = [
    (0x01, "magnetic"),
    (0x02, "removal"),
    (0x04, "sensor_fraud"),
    (0x08, "leak"),
    (0x10, "reverse_flow"),
    (0x20, "low_battery"),
]


def lire_bcd(octets, debut):
    """Compteur sur 8 chiffres BCD, octet de poids faible en premier ; None si invalide."""
    valeur = 0
    for o in reversed(octets[debut:debut + 4]):
        fort, faible = o >> 4, o & 0x0F
        if fort > 9 or faible > 9:
            return None
        valeur = valeur * 100 + fort * 10 + faible
    return valeur


def decoder_releve(octets):
    """Le relevé décodé (dict), ou None si la trame n'est pas un relevé valide."""
    octets = bytes(octets)
    if len(octets) not in (13, 15) or octets[0] != 0x44:
        return None
    absolu, reflux = lire_bcd(octets, 1), lire_bcd(octets, 5)
    unite = VIF_LITRES.get(octets[11])
    if absolu is None or reflux is None or unite is None:
        return None
    alarmes = {nom: bool(octets[12] & bit) for bit, nom in ALARMES}
    data = {
        "message_type": "REPORT",
        "index_l": absolu * unite,
        "index_m3": absolu * unite / 1000,
        "reverse_l": reflux,
        "k_l": INDICE_K.get(octets[9]),
        "medium": MILIEU.get(octets[10], "unknown"),
        "vif": octets[11],
        "alarms": alarmes,
        "active_alarms": [nom for _, nom in ALARMES if alarmes[nom]],
        "alarm_byte": octets[12] & 0x3F,
    }
    if len(octets) == 15:
        t = octets[13] * 256 + octets[14]
        valeur = t & 0x7FFF
        data["temperature_c"] = (-valeur if t & 0x8000 else valeur) / 10
    return data
