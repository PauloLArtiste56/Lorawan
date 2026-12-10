#!/bin/bash
# Sauvegarde quotidienne du serveur des compteurs d'eau (salle S307).
#
# Copie dans /var/backups/eau-ecam/<date>/ :
#   - propagation.dump : la base des relevés, des mesures radio et du référentiel ;
#   - chirpstack.dump  : la base de ChirpStack (appareils déclarés, clés) ;
#   - grafana.db       : tableaux de bord et alertes, y compris les seuils
#                        réglés dans l'interface.
# Garde les 14 derniers jours. Dossier lisible par root seul : la base de
# ChirpStack contient les clés des capteurs.
#
# Installation (docs/grafana-compteurs.md, « Sauvegarde ») : copier ce fichier
# en /etc/cron.daily/sauvegarde-eau-ecam, sans extension, exécutable. Ubuntu
# le lance chaque jour, ou au démarrage suivant si le PC était éteint.
# Journal : /var/log/sauvegarde-eau-ecam.log

set -euo pipefail

DOSSIER="${DOSSIER:-/var/backups/eau-ecam}"
GARDER="${GARDER:-14}"
JOURNAL="${JOURNAL:-/var/log/sauvegarde-eau-ecam.log}"
GRAFANA_DB="${GRAFANA_DB:-/var/lib/grafana/grafana.db}"

exec >>"$JOURNAL" 2>&1
cd /  # pg_dump tourne sous postgres, qui n'a pas accès au dossier courant de root

JOUR=$(date +%F)
CIBLE="$DOSSIER/$JOUR"
umask 077
mkdir -p "$CIBLE"

bases=$(runuser -u postgres -- psql -Atc "SELECT datname FROM pg_database")
for base in propagation chirpstack; do
    if grep -qx "$base" <<<"$bases"; then
        runuser -u postgres -- pg_dump -Fc "$base" >"$CIBLE/$base.dump"
    else
        echo "$JOUR : base $base absente, ignorée"
    fi
done

if [ -f "$GRAFANA_DB" ]; then
    if command -v sqlite3 >/dev/null; then
        sqlite3 "$GRAFANA_DB" ".backup '$CIBLE/grafana.db'"
    else
        cp "$GRAFANA_DB" "$CIBLE/grafana.db"
    fi
fi

# Ne garder que les GARDER derniers jours.
ls -1d "$DOSSIER"/20[0-9][0-9]-[0-9][0-9]-[0-9][0-9] 2>/dev/null | sort | head -n -"$GARDER" | xargs -r rm -rf

echo "$JOUR : sauvegarde faite, $(du -sh "$CIBLE" | cut -f1) ($(ls "$CIBLE" | tr '\n' ' '))"
