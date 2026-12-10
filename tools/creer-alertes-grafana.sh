#!/usr/bin/env bash
# Crée dans Grafana les alertes des compteurs d'eau décrites dans
# docs/grafana-compteurs.md : fuite signalée par le module, fraude ou
# démontage, pile faible, compteur muet, fuite continue et débit anormal
# (ces deux dernières calculées par Grafana, seuils réglables). Elles sont
# rangées dans le dossier « Compteurs d'eau » et restent modifiables dans
# l'interface.
#
# Usage, sur le serveur :  bash creer-alertes-grafana.sh
# Le mot de passe du compte admin de Grafana est demandé, il n'est stocké
# nulle part.
#
# Une fois créées, les alertes se règlent dans Grafana (seuils, délais,
# destinataires) : relancé, le script ne crée que celles qui manquent et
# laisse les autres telles qu'elles ont été réglées. Pour revenir aux
# réglages d'origine :  FORCER=1 bash creer-alertes-grafana.sh

set -euo pipefail

GRAFANA="${GRAFANA:-http://localhost:3000}"
UTILISATEUR="${UTILISATEUR:-admin}"
FORCER="${FORCER:-0}"
read -r -s -p "Mot de passe Grafana de ${UTILISATEUR} : " MDP
echo
export GRAFANA UTILISATEUR MDP FORCER

python3 - <<'PYTHON'
import base64
import json
import os
import sys
import urllib.error
import urllib.request

GRAFANA = os.environ["GRAFANA"].rstrip("/")
JETON = base64.b64encode(f"{os.environ['UTILISATEUR']}:{os.environ['MDP']}".encode()).decode()
DOSSIER = "compteurs-eau"
GROUPE = "compteurs"
FORCER = os.environ.get("FORCER") == "1"


def appel(methode, chemin, corps=None):
    requete = urllib.request.Request(
        GRAFANA + chemin,
        method=methode,
        data=None if corps is None else json.dumps(corps).encode(),
        headers={
            "Authorization": "Basic " + JETON,
            "Content-Type": "application/json",
            # Sans cet en-tête, les alertes créées par l'API seraient
            # verrouillées dans l'interface.
            "X-Disable-Provenance": "true",
        },
    )
    try:
        with urllib.request.urlopen(requete) as reponse:
            contenu = reponse.read()
            return reponse.status, json.loads(contenu) if contenu else None
    except urllib.error.HTTPError as erreur:
        return erreur.code, erreur.read().decode(errors="replace")
    except urllib.error.URLError as erreur:
        sys.exit(f"Grafana injoignable à {GRAFANA} : {erreur.reason}")


# 1. La source PostgreSQL de la base « propagation »
statut, sources = appel("GET", "/api/datasources")
if statut == 401:
    sys.exit("Mot de passe refusé par Grafana.")
if statut != 200:
    sys.exit(f"Lecture des sources de données impossible ({statut}) : {sources}")
postgres = [s for s in sources if s.get("type") in ("grafana-postgresql-datasource", "postgres")]
propagation = [
    s for s in postgres
    if "propagation" in (s.get("database"), (s.get("jsonData") or {}).get("database"))
]
choix = propagation or postgres
if len(choix) != 1:
    noms = ", ".join(s.get("name", "?") for s in postgres) or "aucune"
    sys.exit(f"Impossible de choisir la source PostgreSQL (trouvées : {noms}).")
source = choix[0]
print(f"Source de données : {source['name']}")

# 2. Le dossier des alertes
statut, _ = appel("GET", f"/api/folders/{DOSSIER}")
if statut == 404:
    statut, reponse = appel("POST", "/api/folders", {"uid": DOSSIER, "title": "Compteurs d'eau"})
    if statut not in (200, 201):
        sys.exit(f"Création du dossier impossible ({statut}) : {reponse}")
    print("Dossier « Compteurs d'eau » créé")


# 3. Les alertes : une requête SQL au format table (une ligne par compteur,
#    le nom du compteur devient une étiquette), puis un seuil.
def regle(uid, titre, sql, seuil, resume, conduite, plage_s=600):
    return {
        "uid": uid,
        "title": titre,
        "orgID": 1,
        "folderUID": DOSSIER,
        "ruleGroup": GROUPE,
        "condition": "C",
        "for": "0s",
        "noDataState": "OK",
        "execErrState": "Error",
        "labels": {"projet": "eau-ecam"},
        "annotations": {"summary": resume, "description": conduite},
        "data": [
            {
                "refId": "A",
                "relativeTimeRange": {"from": plage_s, "to": 0},
                "datasourceUid": source["uid"],
                "model": {
                    "refId": "A",
                    "datasource": {"type": source["type"], "uid": source["uid"]},
                    "editorMode": "code",
                    "rawQuery": True,
                    "format": "table",
                    "rawSql": sql,
                },
            },
            {
                "refId": "C",
                "relativeTimeRange": {"from": 0, "to": 0},
                "datasourceUid": "__expr__",
                "model": {
                    "refId": "C",
                    "datasource": {"type": "__expr__", "uid": "__expr__"},
                    "type": "threshold",
                    "expression": "A",
                    "conditions": [{"evaluator": {"type": "gt", "params": [seuil]}}],
                },
            },
        ],
    }


def alarme(colonne):
    return f"SELECT compteur, CASE WHEN {colonne} THEN 1 ELSE 0 END AS valeur FROM v_etat_compteurs"


REGLES = [
    regle(
        "compteur-fuite", "Fuite signalée par le module", alarme("alarme_fuite"), 0,
        "Fuite signalée par {{ $labels.compteur }}",
        "Au moins 3 L/h pendant 12 h. Vérifier la zone sur place, fermer sa vanne si la "
        "fuite est confirmée, prévenir le responsable du bâtiment. Rien à remettre à "
        "zéro : le module lève l'alarme dès que l'écoulement s'arrête.",
    ),
    regle(
        "compteur-fraude", "Fraude ou démontage", alarme("alarme_fraude"), 0,
        "Fraude ou démontage sur {{ $labels.compteur }}",
        "Module retiré, aimant ou objet sur le capteur. Vérifier que le module est en "
        "place et que rien n'est collé dessus. Cette alarme reste levée : une fois la "
        "cause réglée, dans ChirpStack, page du compteur, onglet Queue, envoyer sur le "
        "FPort 1 la trame hexadécimale 29000000050400000000.",
    ),
    regle(
        "compteur-pile", "Pile faible", alarme("alarme_pile_faible"), 0,
        "Pile faible sur {{ $labels.compteur }}",
        "Planifier le remplacement du module.",
    ),
    regle(
        "compteur-muet", "Compteur muet",
        "SELECT compteur, COALESCE(heures_sans_releve, 9999) AS valeur FROM v_etat_compteurs",
        25,
        "Plus de relevé de {{ $labels.compteur }} depuis plus de 25 h",
        "Deux relevés de 12 h manqués. Vérifier les passerelles dans ChirpStack, puis le "
        "module (pile, position, faux-plafond).",
    ),
    # Fuite calculée par Grafana à partir des relevés : le débit n'est jamais
    # retombé sous le seuil pendant toute la plage de temps de la requête.
    # Seuil (L/h) et durée (plage de la requête A) se règlent dans Grafana.
    # Il faut au moins 3 intervalles dans la plage : avec un relevé toutes les
    # 12 h, la règle se tait plutôt que de juger sur une moyenne de 12 h.
    regle(
        "compteur-fuite-continue", "Fuite continue (calculée par Grafana)",
        "SELECT compteur, MIN(debit_moyen_lh) AS valeur FROM v_releves "
        "WHERE $__timeFilter(horodatage) AND debit_moyen_lh IS NOT NULL "
        "GROUP BY compteur HAVING count(*) >= 3",
        3,
        "Débit jamais nul sur {{ $labels.compteur }} : fuite probable",
        "Le débit n'est pas retombé sous le seuil pendant toute la période surveillée. "
        "Vérifier la zone sur place, fermer sa vanne si la fuite est confirmée, prévenir "
        "le responsable du bâtiment. Réglages dans Grafana : seuil en L/h (bloc Threshold), "
        "durée surveillée (plage de temps de la requête A, 12 h par défaut). "
        "Il faut au moins trois relevés sur cette durée.",
        plage_s=12 * 3600,
    ),
    regle(
        "compteur-debit", "Débit anormal",
        "SELECT compteur, COALESCE(debit_moyen_lh, 0) AS valeur FROM v_etat_compteurs",
        1000,
        "Débit anormal sur {{ $labels.compteur }}",
        "Débit moyen depuis le relevé précédent au-dessus du seuil : grosse fuite ou "
        "rupture possible. Vérifier la zone sans attendre, fermer sa vanne. Seuil en L/h "
        "réglable dans Grafana (bloc Threshold), 1000 L/h par défaut, à ajuster selon la "
        "consommation normale de chaque zone.",
    ),
]

creees = 0
for r in REGLES:
    statut, _ = appel("GET", f"/api/v1/provisioning/alert-rules/{r['uid']}")
    if statut == 200 and not FORCER:
        print(f"Alerte « {r['title']} » déjà présente : laissée telle qu'elle est réglée")
        continue
    if statut == 200:
        statut, reponse = appel("PUT", f"/api/v1/provisioning/alert-rules/{r['uid']}", r)
        action = "remise aux réglages d'origine"
    else:
        statut, reponse = appel("POST", "/api/v1/provisioning/alert-rules", r)
        action = "créée"
        creees += 1
    if statut not in (200, 201):
        sys.exit(f"Alerte « {r['title']} » refusée ({statut}) : {reponse}")
    print(f"Alerte « {r['title']} » {action}")

# 4. Évaluation toutes les minutes, réglée seulement à la création du groupe
#    ou sur demande : un intervalle changé dans Grafana est respecté.
statut, groupe = appel("GET", f"/api/v1/provisioning/folder/{DOSSIER}/rule-groups/{GROUPE}")
if statut == 200 and (creees or FORCER) and groupe.get("interval") != 60:
    groupe["interval"] = 60
    statut, reponse = appel("PUT", f"/api/v1/provisioning/folder/{DOSSIER}/rule-groups/{GROUPE}", groupe)
    if statut not in (200, 201):
        print(f"Intervalle d'évaluation non modifié ({statut}) : {reponse}")

print(f"Terminé. Les alertes sont visibles dans {GRAFANA}/alerting/list")
PYTHON
