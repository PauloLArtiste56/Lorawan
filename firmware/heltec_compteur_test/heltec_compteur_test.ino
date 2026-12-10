// Compteur d'eau simulé sur Heltec WiFi LoRa 32 V2, qui imite le module
// B METERS IWM-LR3 retenu pour les sous-compteurs.
//
// La carte rejoint le réseau en OTAA, puis envoie toutes les PERIODE_S
// secondes un relevé non confirmé sur le port 1, au format du relevé
// périodique de l'IWM-LR3 (13 octets, 15 avec la température), décrit dans
// docs/iwm-lr3-trame.md et décodé par decoders/iwm_lr3_decoder.js.
//
// Ce qui diffère du vrai module : la période (12 h par défaut sur l'IWM-LR3,
// une minute ici pour les essais), et l'absence de réponse aux commandes
// descendantes.
//
// Bibliothèque : MCCI LoRaWAN LMIC library, réglée sur EU868 (voir LISEZMOI.md).
// Les clés sont dans cles.h, qui n'est pas versionné.

#include <lmic.h>
#include <hal/hal.h>
#include <SPI.h>

#include "cles.h"

// ---------------------------------------------------------------- Réglages

const unsigned PERIODE_S = 60;          // un relevé par minute pendant les essais (12 h sur le vrai module)
const uint8_t PORT_RELEVE = 1;          // l'IWM-LR3 émet sur le port 1
const uint32_t INDEX_DEPART_L = 123456; // index de départ du compteur simulé, en litres
const uint8_t CONSO_MAX_L = 10;         // consommation par période : nulle une fois sur deux, sinon de 1 à ce maximum
const uint8_t FUITE_L = 0;              // fuite simulée, ajoutée à chaque période (0 : pas de fuite)
const uint32_t REFLUX_L = 0;            // compteur de reflux simulé, en litres (alarme au-delà de 20 L)
const uint8_t ALARMES_FORCEES = 0x00;   // alarmes à ajouter pour un essai (bits ci-dessous), 0 : aucune
const bool TOUR_DES_ALARMES = false;    // true : les 6 premiers relevés portent chacun une seule alarme,
                                        // dans l'ordre des bits ci-dessous, puis plus aucune
const bool AVEC_TEMPERATURE = false;    // true : trame de 15 octets avec la température
const int16_t TEMPERATURE_DIXIEMES = 200;  // 20,0 °C

// Octet d'alarmes de l'IWM-LR3
const uint8_t ALARME_MAGNETIQUE = 0x01;
const uint8_t ALARME_DEMONTAGE = 0x02;
const uint8_t ALARME_FRAUDE_CAPTEUR = 0x04;
const uint8_t ALARME_FUITE = 0x08;
const uint8_t ALARME_REFLUX = 0x10;
const uint8_t ALARME_PILE_FAIBLE = 0x20;

// ------------------------------------------------- Brochage Heltec V2 (SX1276)

const lmic_pinmap lmic_pins = {
  .nss = 18,
  .rxtx = LMIC_UNUSED_PIN,
  .rst = 14,
  .dio = {26, 35, 34},
};

// --------------------------------------------------------------- Clés OTAA
// cles.h donne les identifiants en hexadécimal, tels que ChirpStack les
// affiche. LMIC attend le DevEUI et le JoinEUI octets inversés, l'AppKey
// dans l'ordre : la conversion est faite ici.

static uint8_t hexa(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'a' && c <= 'f') return c - 'a' + 10;
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  return 0;
}

static void lireHexa(const char* texte, uint8_t* octets, size_t n, bool inverser) {
  for (size_t i = 0; i < n; i++) {
    uint8_t v = (hexa(texte[2 * i]) << 4) | hexa(texte[2 * i + 1]);
    octets[inverser ? n - 1 - i : i] = v;
  }
}

void os_getArtEui(u1_t* buf) { lireHexa(JOIN_EUI, buf, 8, true); }
void os_getDevEui(u1_t* buf) { lireHexa(DEV_EUI, buf, 8, true); }
void os_getDevKey(u1_t* buf) { lireHexa(APP_KEY, buf, 16, false); }

// ------------------------------------------------------- Compteur simulé

static uint32_t indexL = INDEX_DEPART_L;
static uint8_t heuresDeFuite = 0;  // périodes consécutives avec au moins 3 L
static uint8_t tourAlarmes = 0;    // relevés déjà envoyés pendant le tour des alarmes
static uint8_t trame[15];
static osjob_t tacheEnvoi;

// Compteur sur 8 chiffres en BCD, octet de poids faible en premier :
// 12074 L donne 74 20 01 00.
static void ecrireBcd(uint8_t* octets, uint32_t valeur) {
  for (int i = 0; i < 4; i++) {
    uint8_t unites = valeur % 10;
    valeur /= 10;
    uint8_t dizaines = valeur % 10;
    valeur /= 10;
    octets[i] = (dizaines << 4) | unites;
  }
}

// Relevé périodique de l'IWM-LR3 (manuel B METERS v1.0, pages 8 à 10).
static size_t construireTrame(uint32_t index, uint32_t reflux, uint8_t alarmes) {
  // Au-delà de 99 999 999 L, le module passe en décalitres (VIF 0x14), etc.
  uint8_t vif = 0x13;
  while (index > 99999999UL && vif < 0x16) {
    index /= 10;
    vif++;
  }
  trame[0] = 0x44;               // code d'application
  ecrireBcd(&trame[1], index);   // index absolu : compté moins reflux
  ecrireBcd(&trame[5], reflux);  // compteur de reflux
  trame[9] = 0x00;               // K = 1 litre, toujours le cas sur l'IWM-LR3
  trame[10] = 0x00;              // milieu : eau (0x01 : eau chaude)
  trame[11] = vif;
  trame[12] = alarmes;
  if (!AVEC_TEMPERATURE) return 13;
  // Dixièmes de degré, poids fort en premier, bit 15 à 1 si négatif.
  uint16_t t = TEMPERATURE_DIXIEMES < 0 ? (uint16_t)(-TEMPERATURE_DIXIEMES) | 0x8000
                                        : (uint16_t)TEMPERATURE_DIXIEMES;
  trame[13] = t >> 8;
  trame[14] = t & 0xFF;
  return 15;
}

static void afficherTrame(size_t n) {
  Serial.print(F("Trame : "));
  for (size_t i = 0; i < n; i++) {
    if (trame[i] < 0x10) Serial.print('0');
    Serial.print(trame[i], HEX);
    Serial.print(' ');
  }
  Serial.println();
}

static void envoyer(osjob_t* tache) {
  if (LMIC.opmode & OP_TXRXPEND) {
    Serial.println(F("Envoi précédent encore en cours, relevé reporté"));
    return;
  }
  uint32_t conso = (random(0, 2) ? random(1, CONSO_MAX_L + 1) : 0) + FUITE_L;
  indexL += conso;

  // Alarme de fuite comme sur le module : au moins 3 L par heure pendant
  // 12 heures de suite, levée dès que l'écoulement s'arrête. Ici, une
  // période compte pour une heure.
  if (conso == 0) heuresDeFuite = 0;
  else if (conso >= 3 && heuresDeFuite < 12) heuresDeFuite++;
  uint8_t alarmes = ALARMES_FORCEES;
  if (heuresDeFuite >= 12) alarmes |= ALARME_FUITE;
  if (REFLUX_L > 20) alarmes |= ALARME_REFLUX;

  // Tour des alarmes : 0x01, 0x02, 0x04, 0x08, 0x10, 0x20, une par relevé,
  // pour voir dans quel champ le serveur range chacune.
  if (TOUR_DES_ALARMES && tourAlarmes < 6) {
    alarmes = 1 << tourAlarmes;
    tourAlarmes++;
  }

  size_t n = construireTrame(indexL, REFLUX_L, alarmes);

  Serial.print(F("Index "));
  Serial.print(indexL);
  Serial.print(F(" L (+"));
  Serial.print(conso);
  Serial.print(F(" L), alarmes 0x"));
  Serial.println(alarmes, HEX);
  afficherTrame(n);

  LMIC_setTxData2(PORT_RELEVE, trame, n, 0);  // 0 : trame non confirmée
}

// ---------------------------------------------------------- Événements LMIC

void onEvent(ev_t ev) {
  switch (ev) {
    case EV_JOINING:
      Serial.println(F("Connexion au reseau (join)..."));
      break;
    case EV_JOINED:
      Serial.println(F("Reseau rejoint"));
      LMIC_setLinkCheckMode(0);
      break;
    case EV_JOIN_FAILED:
      Serial.println(F("Echec du join"));
      break;
    case EV_REJOIN_FAILED:
      Serial.println(F("Echec du rejoin"));
      break;
    case EV_TXSTART:
      Serial.println(F("Emission..."));
      break;
    case EV_TXCOMPLETE:
      Serial.println(F("Trame envoyee"));
      if (LMIC.dataLen) {
        Serial.print(F("Downlink recu, "));
        Serial.print(LMIC.dataLen);
        Serial.println(F(" octets"));
      }
      os_setTimedCallback(&tacheEnvoi, os_getTime() + sec2osticks(PERIODE_S), envoyer);
      break;
    case EV_LINK_DEAD:
      Serial.println(F("Liaison perdue"));
      break;
    default:
      break;
  }
}

// ------------------------------------------------------------------ Arduino

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println();
  Serial.println(F("Compteur d'eau simule (format IWM-LR3), Heltec WiFi LoRa 32 V2"));
  Serial.print(F("DevEUI "));
  Serial.println(DEV_EUI);

  SPI.begin(5, 19, 27, 18);  // SCK, MISO, MOSI, NSS de la Heltec V2

  os_init();
  LMIC_reset();
  LMIC_setClockError(MAX_CLOCK_ERROR * 1 / 100);  // fenêtres de réception élargies, utile sur ESP32
  LMIC_setAdrMode(1);

  envoyer(&tacheEnvoi);  // lance le join, puis le premier relevé
}

void loop() {
  os_runloop_once();
}
