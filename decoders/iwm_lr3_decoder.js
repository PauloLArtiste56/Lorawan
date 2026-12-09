/**
 * Décodeur des trames montantes du module B METERS IWM-LR3 (et IWM-LR4).
 *
 * À coller dans le profil d'appareil ChirpStack v4 : Codec, « JavaScript
 * functions ». La signature `decodeUplink(input)` sert aussi à The Things
 * Stack.
 *
 * Source : « IWM-LR3 - IWM-LR4 User Manual v1.0 », B METERS, pages 8 à 12.
 * Résumé et exemples : docs/iwm-lr3-trame.md.
 *
 * Deux sortes de trames arrivent sur le port 1 :
 * - le relevé périodique, qui commence par 0x44 (13 octets, 15 avec la
 *   température) ;
 * - les réponses aux commandes descendantes, qui commencent par le code de la
 *   commande (en-tête de 5 octets : code, C/R/A, erreur, chaîne, longueur).
 */

var VIF_LITRES = { 0x13: 1, 0x14: 10, 0x15: 100, 0x16: 1000 };
var INDICE_K = { 0: 1, 1: 10, 2: 100 };
var MILIEU = { 0: "water", 1: "hot_water" };

var ALARMES = [
  [0x01, "magnetic"],
  [0x02, "removal"],
  [0x04, "sensor_fraud"],
  [0x08, "leak"],
  [0x10, "reverse_flow"],
  [0x20, "low_battery"]
];

var COMMANDES = {
  0x07: "GET_FW_VERSION",
  0x0a: "RESET",
  0x14: "SET_DATE_AND_TIME",
  0x15: "GET_DATE_AND_TIME",
  0x16: "SET_REVOLUTION_COUNTERS",
  0x17: "GET_REVOLUTION_COUNTERS",
  0x1a: "SET_METER_PAR",
  0x1b: "GET_METER_PAR",
  0x26: "SET_ALARM_PAR",
  0x27: "GET_ALARM_PAR",
  0x28: "GET_ALARM_DATA",
  0x29: "SET_ALARM_DATA"
};
var CRA = { 0: "command", 1: "answer", 2: "acknowledge" };
var ERREURS = { 0: "none", 1: "out_of_range", 2: "device_type", 3: "wrong_request", 4: "length", 5: "eeprom_write", 7: "data" };

function hexa(octets) {
  var s = "";
  for (var i = 0; i < octets.length; i++) {
    s += (octets[i] < 16 ? "0" : "") + octets[i].toString(16);
  }
  return s;
}

// Compteur sur 8 chiffres en BCD, octet de poids faible en premier :
// 74 20 01 00 se lit 00012074. Renvoie null si un chiffre n'est pas décimal.
function lireBcd(octets, debut) {
  var valeur = 0;
  for (var i = 3; i >= 0; i--) {
    var o = octets[debut + i];
    var fort = o >> 4;
    var faible = o & 0x0f;
    if (fort > 9 || faible > 9) {
      return null;
    }
    valeur = valeur * 100 + fort * 10 + faible;
  }
  return valeur;
}

function decoderReleve(octets) {
  if (octets.length !== 13 && octets.length !== 15) {
    return { errors: ["relevé de " + octets.length + " octets, 13 ou 15 attendus"] };
  }
  var absolu = lireBcd(octets, 1);
  var reflux = lireBcd(octets, 5);
  if (absolu === null || reflux === null) {
    return { errors: ["compteur qui n'est pas en BCD : " + hexa(octets)] };
  }
  var unite = VIF_LITRES[octets[11]];
  if (unite === undefined) {
    return { errors: ["VIF inconnu : 0x" + hexa([octets[11]])] };
  }

  var alarmes = {};
  var actives = [];
  for (var i = 0; i < ALARMES.length; i++) {
    var levee = (octets[12] & ALARMES[i][0]) !== 0;
    alarmes[ALARMES[i][1]] = levee;
    if (levee) {
      actives.push(ALARMES[i][1]);
    }
  }

  var data = {
    message_type: "REPORT",
    index_l: absolu * unite,
    index_m3: (absolu * unite) / 1000,
    // Le manuel exprime le reflux en litres (exemple : 34 01 00 00 = 134 L).
    reverse_l: reflux,
    k_l: INDICE_K[octets[9]] !== undefined ? INDICE_K[octets[9]] : null,
    medium: MILIEU[octets[10]] !== undefined ? MILIEU[octets[10]] : "unknown",
    vif: octets[11],
    alarms: alarmes,
    active_alarms: actives
  };

  if (octets.length === 15) {
    // Dixièmes de degré, poids fort en premier, bit 15 à 1 si négatif.
    var t = octets[13] * 256 + octets[14];
    var valeur = t & 0x7fff;
    data.temperature_c = ((t & 0x8000) !== 0 ? -valeur : valeur) / 10;
  }
  return { data: data };
}

function decoderReponse(octets) {
  var data = {
    message_type: "COMMAND_ANSWER",
    command: COMMANDES[octets[0]],
    cra: CRA[octets[1]] !== undefined ? CRA[octets[1]] : octets[1],
    error: ERREURS[octets[2]] !== undefined ? ERREURS[octets[2]] : octets[2],
    length: octets[4],
    payload_hex: hexa(octets.slice(5))
  };
  if (octets[0] === 0x07 && octets.length >= 9) {
    data.device_type = octets[5];
    data.fw_version = hexa(octets.slice(6, 9));
  }
  return { data: data };
}

function decodeUplink(input) {
  var octets = input.bytes;
  if (octets.length === 0) {
    // Trame sans données (port 0) : elle ne porte que des réponses aux
    // commandes du réseau, juste après un join. Rien à décoder, pas d'erreur.
    return { data: { message_type: "EMPTY" } };
  }
  if (octets[0] === 0x44) {
    return decoderReleve(octets);
  }
  if (octets[0] in COMMANDES && octets.length >= 5) {
    return decoderReponse(octets);
  }
  // Trames d'état émises pendant la phase de configuration : non détaillées
  // par le manuel, transmises brutes plutôt que rejetées.
  return { data: { message_type: "UNKNOWN", raw_hex: hexa(octets) } };
}

// Export pour les tests Node ; ignoré par les LNS.
if (typeof module !== "undefined") {
  module.exports = { decodeUplink: decodeUplink };
}
