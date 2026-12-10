"""Le décodeur IWM-LR3 du pont (Python) et celui de ChirpStack (JavaScript)
donnent les mêmes valeurs sur les mêmes trames.

Le relevé peut arriver par deux chemins : décodé par ChirpStack, ou brut par
µWiotys et décodé par le pont. Les deux doivent remplir la base à l'identique.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[2]
DECODER_JS = RACINE / "decoders" / "iwm_lr3_decoder.js"

spec = importlib.util.spec_from_file_location("iwm_lr3", RACINE / "tools" / "iwm_lr3.py")
iwm_lr3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(iwm_lr3)

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None, reason="Node.js absent de l'environnement"
)

TRAMES = [
    "44742001003401000000001302" "0014",   # exemple du manuel, avec température
    "44742001003401000000001302",          # sans température
    "4400000000000000000000130001" "1b",   # +28,3 °C
    "4400000000000000000000130080" "be",   # -19,0 °C
    "44563412000000000000001300",          # simulateur Heltec, 123 456 L
    "44573512000000000000001308",          # simulateur, alarme de fuite
    "44000000100000000000001400",          # passage en décalitres
    "4405999999340100000000131280be",      # reflux, démontage, température
    "443f",                                # trop courte
    "447a200100340100000000130" "0",       # chiffre non décimal
    "44000000000000000000009900",          # VIF inconnu
    "0701000004010000" "08",               # réponse de commande, pas un relevé
]


def decode_js(octets: bytes) -> dict:
    script = f"""
    const {{ decodeUplink }} = require({str(DECODER_JS)!r});
    console.log(JSON.stringify(decodeUplink({{ bytes: {list(octets)}, fPort: 1 }})));
    """
    sortie = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
    return json.loads(sortie.stdout)


@pytest.mark.parametrize("hexa", TRAMES)
def test_meme_decodage(hexa):
    octets = bytes.fromhex(hexa)
    py = iwm_lr3.decoder_releve(octets)
    js = decode_js(octets)
    if py is None:
        assert js.get("data", {}).get("message_type") != "REPORT"
        return
    data = js["data"]
    for cle in ("message_type", "index_l", "reverse_l", "k_l", "medium", "vif", "alarms", "active_alarms"):
        assert py[cle] == data[cle], cle
    assert py["index_m3"] == pytest.approx(data["index_m3"])
    if "temperature_c" in data:
        assert py["temperature_c"] == pytest.approx(data["temperature_c"])
    else:
        assert "temperature_c" not in py
