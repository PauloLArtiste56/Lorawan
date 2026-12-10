#!/usr/bin/env python3
"""Pont entre ChirpStack et PostgreSQL.

Écoute les trames montantes publiées par ChirpStack sur MQTT et enregistre :

- dans `mesures_radio`, une ligne par couple trame/passerelle, de sorte
  qu'une trame reçue par trois passerelles donne trois lignes. C'est ce qui
  permet de tracer une courbe de RSSI par passerelle, là où ChirpStack ne
  montre que la meilleure ;
- dans `releves`, une ligne par relevé de compteur, à partir des valeurs
  décodées par le codec du profil ChirpStack (champ `object`) ;
- dans `passerelles`, l'heure du dernier message d'état de chaque passerelle,
  pour l'alerte « passerelle hors ligne ». Tables et vues : tools/compteurs.sql.

Si la table `releves` ou `passerelles` n'existe pas encore, le pont le signale
et continue d'enregistrer les mesures radio.
"""

import json
import pathlib
import sys
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
import psycopg2

MQTT_HOTE = "localhost"
MQTT_PORT = 1883
MQTT_TOPIC = "application/+/device/+/event/up"
# Messages d'état des passerelles, publiés toutes les 30 s environ. Leur
# contenu (binaire) n'est pas lu : le sujet porte l'identifiant de la
# passerelle, et l'heure d'arrivée suffit.
MQTT_TOPIC_ETATS = "eu868/gateway/+/event/stats"

BASE = {
    "host": "localhost",
    "dbname": "propagation",
    "user": "lorawan",
    "password": "admin",
}

# Lu à chaque trame : on peut changer d'emplacement sans redémarrer le pont.
FICHIER_EMPLACEMENT = pathlib.Path(__file__).with_name("emplacement.txt")

INSERTION = """
INSERT INTO mesures_radio
  (horodatage, trame_id, dev_eui, nom_appareil, emplacement,
   gateway_id, rssi, snr, sf, frequence, f_cnt, nb_passerelles)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""


INSERTION_RELEVE = """
INSERT INTO releves
  (horodatage, trame_id, dev_eui, f_cnt, index_l, reflux_l, alarmes,
   temperature_c, nb_passerelles)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (trame_id) DO NOTHING
"""

# Bits de l'octet d'alarmes de l'IWM-LR3, sous les noms du décodeur
# (decoders/iwm_lr3_decoder.js).
BITS_ALARMES = {
    "magnetic": 0x01,
    "removal": 0x02,
    "sensor_fraud": 0x04,
    "leak": 0x08,
    "reverse_flow": 0x10,
    "low_battery": 0x20,
}


MISE_A_JOUR_PASSERELLE = """
INSERT INTO passerelles (gateway_id, derniere_vue) VALUES (%s, now())
ON CONFLICT (gateway_id) DO UPDATE SET derniere_vue = EXCLUDED.derniere_vue
"""

# Les états arrivent toutes les 30 s : une table manquante n'est signalée
# qu'une fois, pour ne pas remplir le journal.
_table_passerelles_signalee = False


def passerelle_de(sujet):
    """L'identifiant de la passerelle d'un message d'état, sinon None."""
    morceaux = sujet.split("/")
    if len(morceaux) == 5 and morceaux[1] == "gateway" and morceaux[3:] == ["event", "stats"]:
        return morceaux[2]
    return None


def noter_passerelle(cnx, gateway_id):
    global _table_passerelles_signalee
    try:
        with cnx, cnx.cursor() as curseur:
            curseur.execute(MISE_A_JOUR_PASSERELLE, (gateway_id,))
    except psycopg2.Error as erreur:
        if not _table_passerelles_signalee:
            print(f"état de passerelle non enregistré : {erreur}".strip(), file=sys.stderr, flush=True)
            _table_passerelles_signalee = True


def emplacement_courant():
    try:
        return FICHIER_EMPLACEMENT.read_text(encoding="utf-8").strip() or None
    except FileNotFoundError:
        return None


def lignes_de(trame):
    """Une ligne par passerelle ayant reçu la trame."""
    recus = trame.get("rxInfo") or []
    if not recus:
        return []

    infos = trame.get("deviceInfo") or {}
    tx = trame.get("txInfo") or {}
    lora = (tx.get("modulation") or {}).get("lora") or {}
    horodatage = trame.get("time") or datetime.now(timezone.utc).isoformat()
    lieu = emplacement_courant()

    return [
        (
            horodatage,
            trame.get("deduplicationId"),
            infos.get("devEui"),
            infos.get("deviceName"),
            lieu,
            recu.get("gatewayId"),
            recu.get("rssi"),
            recu.get("snr"),
            lora.get("spreadingFactor"),
            tx.get("frequency"),
            trame.get("fCnt"),
            len(recus),
        )
        for recu in recus
    ]


def releve_de(trame):
    """Le relevé décodé par ChirpStack, ou None si la trame n'en porte pas."""
    objet = trame.get("object") or {}
    index = objet.get("index_l")
    if not isinstance(index, (int, float)):
        return None
    alarmes = objet.get("alarms") or {}
    octet = sum(bit for nom, bit in BITS_ALARMES.items() if alarmes.get(nom))
    infos = trame.get("deviceInfo") or {}
    return (
        trame.get("time") or datetime.now(timezone.utc).isoformat(),
        trame.get("deduplicationId"),
        infos.get("devEui"),
        trame.get("fCnt"),
        int(index),
        objet.get("reverse_l"),
        octet,
        objet.get("temperature_c"),
        len(trame.get("rxInfo") or []),
    )


def enregistrer_releve(cnx, releve):
    try:
        with cnx, cnx.cursor() as curseur:
            curseur.execute(INSERTION_RELEVE, releve)
    except psycopg2.Error as erreur:
        print(f"relevé non enregistré : {erreur}".strip(), file=sys.stderr, flush=True)
        return False
    return True


def sur_message(client, donnees, message):
    passerelle = passerelle_de(message.topic)
    if passerelle:
        noter_passerelle(donnees["cnx"], passerelle)
        return

    try:
        trame = json.loads(message.payload)
    except json.JSONDecodeError:
        print("trame illisible, ignorée", file=sys.stderr)
        return

    lignes = lignes_de(trame)
    if not lignes:
        return

    cnx = donnees["cnx"]
    with cnx, cnx.cursor() as curseur:
        curseur.executemany(INSERTION, lignes)

    releve = releve_de(trame)
    texte_releve = ""
    if releve and enregistrer_releve(cnx, releve):
        texte_releve = f"  index={releve[4]} L  alarmes=0x{releve[6]:02x}"

    premiere = lignes[0]
    print(
        f"{premiere[0]}  {premiere[3]}  fCnt={premiere[10]}  "
        f"SF{premiere[8]}  {len(lignes)} passerelle(s)  "
        f"lieu={premiere[4] or '-'}{texte_releve}",
        flush=True,
    )


def main():
    cnx = psycopg2.connect(**BASE)
    client = mqtt.Client(userdata={"cnx": cnx})
    client.on_message = sur_message
    client.connect(MQTT_HOTE, MQTT_PORT, 60)
    client.subscribe([(MQTT_TOPIC, 0), (MQTT_TOPIC_ETATS, 0)])
    print(f"abonné à {MQTT_TOPIC} et {MQTT_TOPIC_ETATS}, en attente de trames", flush=True)
    client.loop_forever()


if __name__ == "__main__":
    main()
