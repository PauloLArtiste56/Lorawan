# Relevés des compteurs et alertes dans Grafana

Suite de [`grafana-propagation.md`](grafana-propagation.md) : même serveur,
même base `propagation`, même pont. Le pont range désormais aussi les
relevés décodés par ChirpStack (codec du profil d'appareil, par exemple
[`../decoders/iwm_lr3_decoder.js`](../decoders/iwm_lr3_decoder.js)).

```
module IWM-LR3 -> passerelles -> ChirpStack (décodage) -> MQTT
               -> pont.py -> PostgreSQL : mesures_radio + releves -> Grafana
```

## Modèle de données

Script : [`../tools/compteurs.sql`](../tools/compteurs.sql), rejouable sans
risque.

| Objet | Contenu |
|---|---|
| `compteurs` | Le référentiel : pour chaque module, son DevEUI, un repère (SC1 à SC4, CG, TEST), un nom, la zone alimentée, la localisation, le numéro de série, la date et l'index de pose |
| `releves` | Une ligne par relevé : date, module, index en litres, reflux, octet d'alarmes, température, nombre de passerelles |
| `v_releves` | Les relevés avec le nom du compteur à la place du DevEUI, la consommation et le débit moyen depuis le relevé précédent, chaque alarme en clair |
| `v_etat_compteurs` | Une ligne par compteur : dernier relevé, heures sans relevé, index, alarmes. C'est la vue des alertes |
| `passerelles`, `v_etat_passerelles` | Les trois passerelles, nommées, et l'heure de leur dernier message d'état, notée par le pont toutes les 30 s environ ; une passerelle inconnue est ajoutée d'office |

Un module absent du référentiel est enregistré quand même et apparaît sous
le nom « Inconnu » suivi de son DevEUI. Un index qui recule (module
remplacé, simulateur redémarré) ne compte pas comme une consommation
négative.

Le jour de la pose, il suffit de déclarer chaque module :

```sql
INSERT INTO compteurs (dev_eui, repere, nom, zone, localisation, numero_serie, date_pose, index_pose_l)
VALUES ('<deveui en minuscules>', 'SC2', 'Cafétéria', 'Cafétéria', 'Faux-plafond', '<n° de série>', '2026-12-21', 0);
```

## Installation sur le serveur

1. Récupérer `compteurs.sql` et `pont_chirpstack_postgres.py` (dossier
   `tools/` du dépôt) dans `~/Téléchargements`.
2. Créer les tables (mot de passe de l'utilisateur `lorawan` demandé) :

   ```bash
   psql -h localhost -U lorawan -d propagation -f ~/Téléchargements/compteurs.sql
   ```

3. Remplacer le pont en gardant l'ancien de côté, puis le relancer :

   ```bash
   cp ~/pont-lorawan/pont.py ~/pont-lorawan/pont.py.avant-releves
   cp ~/Téléchargements/pont_chirpstack_postgres.py ~/pont-lorawan/pont.py
   cp ~/Téléchargements/iwm_lr3.py ~/pont-lorawan/iwm_lr3.py
   sudo systemctl restart pont-lorawan
   ```

4. Vérifier : `journalctl -u pont-lorawan -f` doit afficher, pour chaque
   relevé, `index=... L  alarmes=0x..` en fin de ligne.

Retour arrière : recopier `pont.py.avant-releves` sur `pont.py` et relancer
le service. Si la table `releves` manque, le pont le signale et continue
d'enregistrer les mesures radio.

## Tableau de bord « Compteurs d'eau ECAM »

**Import direct** : [`../tools/grafana-compteurs.json`](../tools/grafana-compteurs.json).
Dans Grafana, **Dashboards > New > Import**, déposer le fichier, choisir la
source PostgreSQL de la base `propagation`, puis **Import**. Il contient
trois compteurs en tête (en alarme, muets, suivis), le tableau d'état, les
courbes d'index et de débit, la liste des derniers relevés avec leurs
alarmes en toutes lettres, et l'état des passerelles (rouge après 10 minutes
de silence). Importé et validé sur le serveur le 09/12 avec
le simulateur.

Pour le construire à la main, source de données : la même source
PostgreSQL que le tableau de bord de propagation.

**1. État des compteurs** (visualisation Table, format Table) :

```sql
SELECT repere, compteur, zone, dernier_releve, heures_sans_releve,
       index_l / 1000.0 AS index_m3, debit_moyen_lh,
       alarme_fuite, alarme_fraude, alarme_reflux, alarme_pile_faible
FROM v_etat_compteurs
ORDER BY repere;
```

Sur les quatre colonnes d'alarme, un value mapping : `true` en rouge
« ALARME », `false` en vert « - ».

**2. Index** (Time series, format Time series, unité m³) :

```sql
SELECT horodatage AS "time", compteur AS metric, index_m3 AS value
FROM v_releves
WHERE $__timeFilter(horodatage)
ORDER BY 1;
```

**3. Débit moyen entre deux relevés** (Time series, unité L/h, style
« Bars » ou interpolation « Step after ») : même requête avec
`debit_moyen_lh` à la place de `index_m3`.

## Alertes

**Création automatique** : sur le serveur, `bash creer-alertes-grafana.sh`
([`../tools/creer-alertes-grafana.sh`](../tools/creer-alertes-grafana.sh)).
Le mot de passe admin de Grafana est demandé, il n'est stocké nulle part. Le
script crée le dossier « Compteurs d'eau » et les quatre règles ci-dessous,
évaluées chaque minute et modifiables ensuite dans l'interface ; relancé, il
ne crée que les alertes manquantes et laisse les autres telles qu'elles ont
été réglées dans Grafana (`FORCER=1 bash creer-alertes-grafana.sh` revient
aux réglages d'origine). Validé sur le serveur le 09/12 : les quatre règles créées,
« Fuite signalée par le module » déclenchée par le simulateur. Le 10/12 : les dix alertes en place, pont mis à jour (passerelles et
µWiotys), les trois passerelles suivies.

À la main : **Alerting > Alert rules > New alert rule**, une règle par alerte,
toutes sur la source PostgreSQL, requête au format **Table**. Chaque ligne
devient une instance d'alerte étiquetée par le nom du compteur.

| Alerte | Requête | Condition | Conduite à tenir |
|---|---|---|---|
| Fuite signalée par le module | `SELECT compteur, CASE WHEN alarme_fuite THEN 1 ELSE 0 END AS valeur FROM v_etat_compteurs` | au-dessus de 0 | Vérifier la zone sur place, fermer sa vanne si la fuite est confirmée, prévenir le responsable du bâtiment. Rien à remettre à zéro : le module lève l'alarme dès que l'écoulement s'arrête |
| Fraude ou démontage | idem avec `alarme_fraude` | au-dessus de 0 | Vérifier que le module est en place et que rien n'est collé dessus, puis remettre l'alarme à zéro (voir ci-dessous) |
| Pile faible | idem avec `alarme_pile_faible` | au-dessus de 0 | Planifier le remplacement du module |
| Compteur muet | `SELECT compteur, heures_sans_releve AS valeur FROM v_etat_compteurs` | au-dessus de 25 | Deux relevés de 12 h manqués : vérifier les passerelles, puis le module |
| Fuite continue (calculée par Grafana) | `SELECT compteur, MIN(debit_moyen_lh) AS valeur FROM v_releves WHERE $__timeFilter(horodatage) AND debit_moyen_lh IS NOT NULL GROUP BY compteur HAVING count(*) >= 3`, plage de 12 h | au-dessus de 3 (L/h) | Le débit n'est jamais retombé sous 3 L/h en 12 h : même conduite que la fuite signalée par le module. Il faut au moins trois relevés sur la plage : avec un relevé toutes les 12 h, l'alerte se tait |
| Débit anormal | `SELECT compteur, COALESCE(debit_moyen_lh, 0) AS valeur FROM v_etat_compteurs` | au-dessus de 1000 (L/h) | Grosse fuite ou rupture possible : vérifier la zone sans attendre, fermer sa vanne |
| Reflux | idem avec `alarme_reflux` | au-dessus de 0 | Plus de 20 L à contresens : vérifier le sens de pose et le clapet, puis remettre l'alarme à zéro |
| Consommation de nuit | somme de `conso_l` des relevés pris entre 1 h et 5 h (heure de Paris) dans les dernières 24 h, au moins trois relevés | au-dessus de 20 (L) | Le bâtiment est vide : fuite probable, vérifier la zone le matin. Silencieuse avec un relevé toutes les 12 h |
| Bilan incohérent | sur 24 h, consommation des sous-compteurs (`SC%`) moins celle du compteur général (`CG`) | au-dessus de 100 (L) | Impossible en principe : vérifier les relevés, les index de pose et le sens de montage. Silencieuse tant que le compteur général n'a pas deux relevés |
| Passerelle hors ligne | `SELECT passerelle, COALESCE(minutes_sans_nouvelles, 9999) AS valeur FROM v_etat_passerelles` | au-dessus de 10 (minutes) | Vérifier l'alimentation et le réseau de la passerelle ; pour la e6b et la e70, aussi la machine de µWiotys (10.100.1.6) par laquelle elles passent |

**Remise à zéro d'une alarme du module.** L'alarme de fuite retombe seule
quand l'écoulement s'arrête. Les autres (démontage, fraude magnétique ou
capteur, reflux) restent dans chaque relevé jusqu'à leur remise à zéro :
dans ChirpStack, page du compteur, onglet **Queue**, FPort `1`, trame
hexadécimale `29000000050400000000` (commande `SET_ALARM_DATA` du manuel),
**Enqueue**. Le module la reçoit après son relevé suivant (classe A), donc
jusqu'à 12 h plus tard ; l'alerte Grafana se résout au relevé d'après.

Évaluation toutes les minutes. Résumé de l'alerte :
`Alarme sur {{ $labels.compteur }}`.

Le seuil de 25 h suppose la période par défaut de l'IWM-LR3 (12 h). Avec le
simulateur, qui émet chaque minute, 0,1 h suffit pour l'essayer : débrancher
la carte et attendre six minutes.

Les alertes s'affichent dans Grafana (**Alerting > Alert list**).

## Régler les alertes depuis Grafana

Tout se règle dans l'interface, sans script ni SQL. Il faut un compte
Grafana de rôle **Editor** pour chaque personne qui règle les alertes
(**Administration > Users and access > Users > New user**), plutôt que de
partager le compte admin.

| Réglage | Où dans Grafana |
|---|---|
| Seuil d'une alerte (par exemple les heures sans relevé avant « compteur muet ») | **Alert rules**, l'alerte, **Edit**, bloc **Threshold** |
| Durée surveillée par « Fuite continue » (12 h par défaut) | même page, plage de temps de la requête **A** (« 12h to now ») |
| Créneau de « Consommation de nuit » (1 h à 5 h par défaut) | même page, les heures `'01:00'` et `'05:00'` dans la requête **A** |
| Durée pendant laquelle la condition doit tenir avant l'alerte | même page, **Pending period** |
| Fréquence d'évaluation | même page, groupe « compteurs », **Evaluation interval** |
| Texte du mail (résumé, conduite à tenir) | même page, **Summary** et **Description** |
| Suspendre une alerte | **Alert rules**, l'alerte, **More > Pause evaluation** |
| Qui reçoit les mails | **Notification configuration > Contact points**, « Responsables eau », **Edit** |
| Des destinataires différents selon l'alerte (la fuite aux services techniques, la pile à l'équipe projet) | **Notification policies** : une route par valeur de l'étiquette `alertname`, chacune vers son point de contact |
| Fréquence des rappels | **Notification policies**, la route, **Repeat interval** |
| Couper les mails pendant des travaux | **Silences > New silence** : durée et compteur concerné |
| Pas de mail la nuit ou le week-end | **Time intervals**, puis la route, **Mute timings** |
| Nouvelle alerte | **Alert rules > New alert rule**, dossier « Compteurs d'eau », étiquette `projet` = `eau-ecam` pour qu'elle soit envoyée par mail |

Deux détections de fuite coexistent. « Fuite signalée par le module » suit
la règle fixe de l'IWM-LR3 (3 L/h pendant 12 h), que Grafana ne peut pas
changer. « Fuite continue » et « Débit anormal » sont calculées par Grafana
à partir des relevés : leurs critères se règlent dans l'interface. Elles ne
sont fines qu'avec un relevé par heure.

Limite : un seuil vaut pour tous les compteurs d'une même alerte. Des seuils
par compteur, utiles pour « débit anormal » puisque chaque zone consomme
différemment, demandent une table de seuils en base que l'alerte compare au
dernier relevé. La modifier depuis Grafana demande une extension de
formulaire. À voir en janvier, une fois les consommations normales connues.

## Prévenir par mail

Trois étapes : donner à Grafana un serveur d'envoi, créer un point de contact
avec les destinataires, puis y envoyer les alertes des compteurs.

**1. Serveur d'envoi**, dans `/etc/grafana/grafana.ini` (section `[smtp]`),
puis `sudo systemctl restart grafana-server` :

```ini
[smtp]
enabled = true
host = smtp.gmail.com:587
user = <adresse du compte d'envoi>
password = """<mot de passe d'application>"""
from_address = <adresse du compte d'envoi>
from_name = Compteurs d'eau ECAM
```

- Pour la démonstration : un compte Gmail créé pour le projet, avec la
  validation en deux étapes et un **mot de passe d'application** (Compte
  Google > Sécurité). Le mot de passe habituel du compte est refusé.
- Pour la version définitive : le relais SMTP de l'ECAM, à demander à la DSI
  (adresse, port, authentification). Le pare-feu de l'école peut aussi
  bloquer le port 587 vers l'extérieur.
- Le mot de passe reste dans ce fichier, sur le serveur : ne le recopier ni
  dans le dépôt ni dans un document.

**2. Point de contact** : **Alerting > Notification configuration >
Contact points > + Add contact point**. Nom `Responsables eau`, intégration
**Email**, adresses des destinataires séparées par des points-virgules.
Le bouton **Test** envoie un mail d'essai.

**3. Routage** : onglet **Notification policies**, **+ New child policy**
sous la politique par défaut. Étiquette `projet` = `eau-ecam` (portée par
les quatre alertes), point de contact `Responsables eau`. Dans les réglages
de temps, **Repeat interval** à `24h` : sans cela, Grafana renvoie le mail
toutes les 4 h tant que l'alarme dure.

Le mail reprend le résumé de l'alerte (« Fuite signalée par SC2-cafeteria »)
et sa description, qui contient la conduite à tenir.

Sans serveur SMTP, Grafana sait aussi prévenir sur Microsoft Teams (adresse
de webhook d'un canal), Discord ou Telegram : même point de contact, autre
intégration.

Mis en place le 10/12 avec un compte Gmail personnel, pour l'essai : mail
d'essai reçu, route `projet = eau-ecam` vers « Responsables eau », rappel
toutes les 24 h. Le mot de passe d'application de ce compte est à révoquer
après l'essai ; Grafana n'envoie alors plus de mails jusqu'à ce qu'un compte
du projet ou le relais de l'ECAM le remplace dans `grafana.ini`.

Premier mail reçu le 10/12 à 10:30 : « [FIRING:1] Fuite signalée par le
module », avec le résumé, la conduite à tenir et un lien « Silence » pour
suspendre l'alerte. Les liens du mail pointent vers `localhost:3000` et ne
s'ouvrent donc que sur le serveur : pour les rendre utilisables ailleurs,
renseigner `root_url` (section `[server]` de `grafana.ini`) avec l'adresse du
serveur sur le réseau de l'ECAM.

Destinataires et canal définitifs : à décider avec les encadrants.

## Sauvegarde quotidienne

`tools/sauvegarde-eau-ecam.sh` copie chaque jour, dans
`/var/backups/eau-ecam/<date>/` : la base des relevés (`propagation.dump`),
celle de ChirpStack (`chirpstack.dump`, appareils et clés) et celle de
Grafana (`grafana.db` : tableaux de bord, alertes et seuils réglés dans
l'interface). Elle garde les 14 derniers jours. Le dossier n'est lisible
que par root, puisque la base de ChirpStack contient les clés des capteurs.

Installation, une fois, depuis le dossier où le script a été téléchargé :

```bash
sudo install -m 755 sauvegarde-eau-ecam.sh /etc/cron.daily/sauvegarde-eau-ecam
sudo apt install -y sqlite3
sudo /etc/cron.daily/sauvegarde-eau-ecam
sudo tail -3 /var/log/sauvegarde-eau-ecam.log
sudo ls -l /var/backups/eau-ecam/
```

Le nom sans extension est obligatoire : Ubuntu ignore les fichiers de
`/etc/cron.daily` qui contiennent un point. Le script tourne chaque matin, ou
au démarrage suivant si le PC était éteint. `sqlite3` permet de copier la
base de Grafana proprement pendant qu'il tourne ; sans lui, le script fait
une simple copie.

Restaurer la base des relevés (pont arrêté pendant l'opération ; `sh -c`
car le fichier n'est lisible que par root) :

```bash
sudo systemctl stop pont-lorawan
sudo sh -c 'runuser -u postgres -- pg_restore --clean -d propagation < /var/backups/eau-ecam/AAAA-MM-JJ/propagation.dump'
sudo systemctl start pont-lorawan
```

Limite : les copies restent sur le même disque. Elles protègent d'une
erreur de manipulation, pas d'une panne du disque : en copier une de temps
en temps sur une clé USB.

## Essai avec le simulateur

Avec `FUITE_L = 5` dans le programme du Heltec, l'alarme de fuite se lève au
12e relevé après le démarrage : le panneau « État » passe la colonne fuite
en rouge et l'alerte « Fuite signalée par le module » se déclenche. Remettre
`FUITE_L = 0` et téléverser : l'alarme retombe et l'alerte se résout.

## Limites

- Les valeurs viennent du décodeur de ChirpStack. Si le décodage passe un
  jour à µWiotys, le pont devra lire sa sortie à la place.
- Avec un relevé toutes les 12 h, `debit_moyen_lh` est une moyenne sur 12 h :
  il ne montre pas le minimum nocturne. La détection de fuite repose alors
  sur l'alarme du module.
- L'alerte « bilan incohérent » ne parlera qu'avec la télérelève du compteur
  général, déclaré dans `compteurs` sous le repère `CG`. Les relevés des
  compteurs ne tombent pas aux mêmes heures : son seuil de 100 L absorbe ce
  décalage, à ajuster.
- « Consommation de nuit » et « Fuite continue » ne parlent qu'avec un relevé
  par heure ; avec la période par défaut de 12 h, elles se taisent.
