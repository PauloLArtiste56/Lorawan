// Compteur d'eau simulé sur Heltec WiFi LoRa 32 V2, pour tester la chaîne
// LoRaWAN avant la pose des vrais compteurs.
//
// La carte rejoint le réseau en OTAA, puis envoie toutes les PERIODE_S
// secondes un relevé non confirmé, avec un index qui augmente comme celui
// d'un compteur. En attendant la notice du module B METERS IWM-LR3, la trame
// suit le format du projet (docs/lorawan-payload.md, port 1, 10 octets),
// décodé par decoders/water_meter_decoder.js. Seule construireTrame() sera
// à changer pour imiter l'IWM-LR3.
//
// Bibliothèque : MCCI LoRaWAN LMIC library, réglée sur EU868 (voir LISEZMOI.md).
// Les clés sont dans cles.h, qui n'est pas versionné.

#include <lmic.h>
#include <hal/hal.h>
#include <SPI.h>

#include "cles.h"

// ---------------------------------------------------------------- Réglages

const unsigned PERIODE_S = 60;          // un relevé par minute pendant les essais
const uint8_t PORT_RELEVE = 1;          // port du relevé périodique
const uint32_t INDEX_DEPART_L = 123456; // index de départ du compteur simulé, en litres
const uint8_t CONSO_MAX_L = 10;         // consommation tirée au hasard par période, de 0 à ce maximum
const uint8_t FUITE_L = 0;              // fuite simulée, ajoutée à chaque période (0 : pas de fuite)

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
static bool premierEnvoi = true;
static uint8_t trame[10];
static osjob_t tacheEnvoi;

// Trame du projet, port 1 : en-tête, index (litres), débit (L/h), batterie,
// indicateurs, température. À remplacer par le format IWM-LR3.
static size_t construireTrame(uint32_t index, uint16_t debitLh) {
  trame[0] = premierEnvoi ? 0x12 : 0x10;  // version 1 ; BOOT puis PERIODIC
  trame[1] = (index >> 24) & 0xFF;
  trame[2] = (index >> 16) & 0xFF;
  trame[3] = (index >> 8) & 0xFF;
  trame[4] = index & 0xFF;
  trame[5] = (debitLh >> 8) & 0xFF;
  trame[6] = debitLh & 0xFF;
  trame[7] = 160;                         // 2,00 + 160 x 0,01 = 3,60 V
  trame[8] = 0x00;                        // aucun indicateur
  trame[9] = 20;                          // 20 °C
  return 10;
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
  uint32_t conso = random(0, CONSO_MAX_L + 1) + FUITE_L;
  indexL += conso;
  uint16_t debitLh = (uint16_t)(conso * 3600UL / PERIODE_S);
  size_t n = construireTrame(indexL, debitLh);

  Serial.print(F("Index "));
  Serial.print(indexL);
  Serial.print(F(" L, debit "));
  Serial.print(debitLh);
  Serial.println(F(" L/h"));
  afficherTrame(n);

  LMIC_setTxData2(PORT_RELEVE, trame, n, 0);  // 0 : trame non confirmée
  premierEnvoi = false;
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
  Serial.println(F("Compteur d'eau simule, Heltec WiFi LoRa 32 V2"));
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
