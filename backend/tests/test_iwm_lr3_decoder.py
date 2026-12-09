"""Vérifie le décodeur JavaScript du module B METERS IWM-LR3.

Les trames de référence sont celles du manuel B METERS (« IWM-LR3 - IWM-LR4
User Manual v1.0 », pages 9, 10 et 21) : si le décodeur s'écarte d'une valeur
écrite dans la notice, c'est lui qui a tort.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

DECODER_JS = Path(__file__).resolve().parents[2] / "decoders" / "iwm_lr3_decoder.js"

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None, reason="Node.js absent de l'environnement"
)


def decode(hexa: str) -> dict:
    payload = list(bytes.fromhex(hexa.replace(" ", "")))
    script = f"""
    const {{ decodeUplink }} = require({str(DECODER_JS)!r});
    console.log(JSON.stringify(decodeUplink({{ bytes: {payload}, fPort: 1 }})));
    """
    completed = subprocess.run(
        ["node", "-e", script], capture_output=True, text=True, check=True
    )
    return json.loads(completed.stdout)


def test_exemple_du_manuel():
    # Page 10 : 12 074 L, reflux de 134 L, K = 1, eau, litres, module démonté, +2,0 °C.
    data = decode("44 74200100 34010000 00 00 13 02 0014")["data"]
    assert data["message_type"] == "REPORT"
    assert data["index_l"] == 12074
    assert data["index_m3"] == pytest.approx(12.074)
    assert data["reverse_l"] == 134
    assert data["k_l"] == 1
    assert data["medium"] == "water"
    assert data["active_alarms"] == ["removal"]
    assert data["temperature_c"] == pytest.approx(2.0)


def test_trame_sans_temperature():
    data = decode("44 74200100 34010000 00 00 13 00")["data"]
    assert data["index_l"] == 12074
    assert data["active_alarms"] == []
    assert "temperature_c" not in data


@pytest.mark.parametrize(
    ("octets", "attendu"),
    [("011b", 28.3), ("80be", -19.0)],  # exemples de la page 9
)
def test_temperature(octets, attendu):
    data = decode("44 00000000 00000000 00 00 13 00" + octets)["data"]
    assert data["temperature_c"] == pytest.approx(attendu)


def test_alarmes():
    noms = ["magnetic", "removal", "sensor_fraud", "leak", "reverse_flow", "low_battery"]
    for bit, nom in enumerate(noms):
        data = decode(f"44 00000000 00000000 00 00 13 {1 << bit:02x}")["data"]
        assert data["active_alarms"] == [nom]
        assert data["alarms"][nom] is True


def test_passage_en_decalitres():
    # Au-delà de 99 999 999 L, le module passe à 10 000 000 daL avec le VIF 0x14.
    data = decode("44 00000010 00000000 00 00 14 00")["data"]
    assert data["index_l"] == 100_000_000


def test_reponse_version_firmware():
    # Page 21 : réponse à GET_FW_VERSION.
    data = decode("07 01 00 00 04 01 000008")["data"]
    assert data["message_type"] == "COMMAND_ANSWER"
    assert data["command"] == "GET_FW_VERSION"
    assert data["cra"] == "answer"
    assert data["error"] == "none"
    assert data["fw_version"] == "000008"


@pytest.mark.parametrize(
    "hexa",
    [
        "44 00",  # longueur
        "44 7a200100 34010000 00 00 13 00",  # chiffre non décimal dans le BCD
        "44 00000000 00000000 00 00 99 00",  # VIF inconnu
    ],
)
def test_trames_rejetees(hexa):
    assert "errors" in decode(hexa)


def test_trame_inconnue_transmise_brute():
    data = decode("01 02 00 00")["data"]
    assert data == {"message_type": "UNKNOWN", "raw_hex": "01020000"}


def test_trame_vide_sans_erreur():
    # Après un join, le réseau reçoit des trames sans données (réponses aux
    # commandes MAC) : ChirpStack appelle quand même le décodeur.
    assert decode("") == {"data": {"message_type": "EMPTY"}}
