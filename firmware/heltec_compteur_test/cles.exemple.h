// Modèle du fichier des clés. Le copier en cles.h, dans le même dossier, puis
// le remplir. cles.h n'est pas versionné : ne jamais le committer ni le
// recopier dans un document partagé.
//
// Les valeurs se recopient telles que ChirpStack les affiche (hexadécimal,
// sans espaces), le programme se charge de l'ordre des octets.

#pragma once

// Page de l'appareil, en haut : « device eui »
static const char DEV_EUI[] = "fda810ece8e5545b";

// Join EUI : onglet Configuration de l'appareil s'il est renseigné, sinon des zéros
static const char JOIN_EUI[] = "0000000000000000";

// Onglet « OTAA keys » de l'appareil : Application key (32 caractères)
static const char APP_KEY[] = "00000000000000000000000000000000";
