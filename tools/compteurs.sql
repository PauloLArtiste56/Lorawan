-- Relevés des compteurs d'eau, lisibles par un humain et par Grafana.
--
-- À appliquer dans la base `propagation`, à côté de `mesures_radio` :
--   psql -h localhost -U lorawan -d propagation -f compteurs.sql
-- Le script peut être relancé sans risque : il ne crée que ce qui manque et
-- remplace les vues.
--
-- - `compteurs` : le référentiel, qui donne un nom et un lieu à chaque module ;
-- - `releves`   : une ligne par relevé décodé, remplie par le pont ;
-- - `v_releves` : les relevés avec le nom du compteur, la consommation et le
--   débit moyen depuis le relevé précédent, les alarmes en clair ;
-- - `v_etat_compteurs` : une ligne par compteur, son dernier relevé et ses
--   alarmes. C'est la vue des alertes Grafana.
-- Voir docs/grafana-compteurs.md.

CREATE TABLE IF NOT EXISTS compteurs (
    dev_eui       TEXT PRIMARY KEY,         -- en minuscules, comme ChirpStack l'affiche
    repere        TEXT NOT NULL UNIQUE,     -- SC1 à SC4, CG, TEST
    nom           TEXT NOT NULL,            -- ce qu'on lit dans Grafana
    zone          TEXT,                     -- ce que le compteur alimente
    localisation  TEXT,                     -- où il est posé
    numero_serie  TEXT,
    date_pose     DATE,
    index_pose_l  BIGINT,                   -- index affiché sur le compteur le jour de la pose
    actif         BOOLEAN NOT NULL DEFAULT true
);

-- Pas de clé étrangère vers `compteurs` : un module pas encore déclaré dans
-- le référentiel est enregistré quand même et apparaît sous son DevEUI.
CREATE TABLE IF NOT EXISTS releves (
    id              BIGSERIAL PRIMARY KEY,
    horodatage      TIMESTAMPTZ NOT NULL,
    trame_id        TEXT UNIQUE,            -- deduplicationId de ChirpStack : une trame, une ligne
    dev_eui         TEXT NOT NULL,
    f_cnt           INTEGER,
    index_l         BIGINT NOT NULL,
    reflux_l        BIGINT,
    alarmes         SMALLINT NOT NULL DEFAULT 0,  -- octet d'alarmes de l'IWM-LR3
    temperature_c   REAL,
    nb_passerelles  SMALLINT
);

CREATE INDEX IF NOT EXISTS releves_dev_eui_horodatage ON releves (dev_eui, horodatage);

-- La carte Heltec qui simule un IWM-LR3.
INSERT INTO compteurs (dev_eui, repere, nom, zone, localisation)
VALUES ('fda810ece8e5545b', 'TEST', 'Simulateur IWM-LR3 (Heltec)', 'Essais', 'Salle S307')
ON CONFLICT (dev_eui) DO NOTHING;

-- Les quatre sous-compteurs, à compléter avec le DevEUI de chaque module et
-- le relevé fait à la pose (correspondance devis / repères à confirmer) :
-- INSERT INTO compteurs (dev_eui, repere, nom, zone, localisation, numero_serie, date_pose, index_pose_l) VALUES
--   ('...', 'SC1', 'Annexe / NE',          'Annexe, cuisine, appartement', 'Local annexes, chaufferie', '...', '2026-12-21', 0),
--   ('...', 'SC2', 'Cafétéria',            'Cafétéria',                    'Faux-plafond',              '...', '2026-12-21', 0),
--   ('...', 'SC3', 'S4 (TP matériaux)',    'S4, salles de TP',             'Faux-plafond',              '...', '2026-12-21', 0),
--   ('...', 'SC4', 'S1 et Maupertuis',     'S1 et Maupertuis',             'Après les toilettes',       '...', '2026-12-21', 0);

CREATE OR REPLACE VIEW v_releves AS
WITH ecarts AS (
    SELECT r.*,
           r.index_l - LAG(r.index_l) OVER w                               AS ecart_l,
           EXTRACT(EPOCH FROM r.horodatage - LAG(r.horodatage) OVER w)     AS duree_s
    FROM releves r
    WINDOW w AS (PARTITION BY r.dev_eui ORDER BY r.horodatage)
)
SELECT e.horodatage,
       COALESCE(c.repere, e.dev_eui)                AS repere,
       COALESCE(c.nom, 'Inconnu ' || e.dev_eui)     AS compteur,
       c.zone,
       e.index_l,
       e.index_l / 1000.0                           AS index_m3,
       -- Un index qui recule (module remplacé, simulateur redémarré) ne donne
       -- pas de consommation pour l'intervalle.
       CASE WHEN e.ecart_l >= 0 THEN e.ecart_l END  AS conso_l,
       CASE WHEN e.ecart_l >= 0 AND e.duree_s > 0
            THEN ROUND((e.ecart_l * 3600.0 / e.duree_s)::numeric, 1) END AS debit_moyen_lh,
       e.reflux_l,
       (e.alarmes & 1)  <> 0                        AS alarme_magnetique,
       (e.alarmes & 2)  <> 0                        AS alarme_demontage,
       (e.alarmes & 4)  <> 0                        AS alarme_fraude_capteur,
       (e.alarmes & 8)  <> 0                        AS alarme_fuite,
       (e.alarmes & 16) <> 0                        AS alarme_reflux,
       (e.alarmes & 32) <> 0                        AS alarme_pile_faible,
       e.temperature_c,
       e.nb_passerelles,
       e.f_cnt,
       e.dev_eui
FROM ecarts e
LEFT JOIN compteurs c USING (dev_eui);

CREATE OR REPLACE VIEW v_etat_compteurs AS
WITH dernier AS (
    SELECT DISTINCT ON (dev_eui) *
    FROM v_releves
    ORDER BY dev_eui, horodatage DESC
)
SELECT COALESCE(c.repere, d.repere)                 AS repere,
       COALESCE(c.nom, d.compteur)                  AS compteur,
       COALESCE(c.zone, d.zone)                     AS zone,
       d.horodatage                                 AS dernier_releve,
       ROUND((EXTRACT(EPOCH FROM now() - d.horodatage) / 3600.0)::numeric, 2) AS heures_sans_releve,
       d.index_l,
       d.debit_moyen_lh,
       COALESCE(d.alarme_fuite, false)              AS alarme_fuite,
       COALESCE(d.alarme_demontage OR d.alarme_magnetique OR d.alarme_fraude_capteur, false)
                                                    AS alarme_fraude,
       COALESCE(d.alarme_reflux, false)             AS alarme_reflux,
       COALESCE(d.alarme_pile_faible, false)        AS alarme_pile_faible,
       d.nb_passerelles,
       COALESCE(c.dev_eui, d.dev_eui)               AS dev_eui
FROM compteurs c
FULL JOIN dernier d ON d.dev_eui = c.dev_eui
WHERE c.actif IS DISTINCT FROM false;

-- Passerelles : la date du dernier message d'état de chacune, mise à jour par
-- le pont (sujet eu868/gateway/<id>/event/stats, toutes les 30 s environ).
-- Une passerelle inconnue est ajoutée d'office, sous son identifiant.
CREATE TABLE IF NOT EXISTS passerelles (
    gateway_id    TEXT PRIMARY KEY,
    nom           TEXT,
    emplacement   TEXT,
    derniere_vue  TIMESTAMPTZ,
    actif         BOOLEAN NOT NULL DEFAULT true   -- false : passerelle retirée, plus surveillée
);

INSERT INTO passerelles (gateway_id, nom, emplacement) VALUES
    ('7276ff0039090e67', 'e67', 'A04-A, derrière le bar'),
    ('7276ff0039090e6b', 'e6b', 'Salle S307'),
    ('7276ff0039090e70', 'e70', 'Toit de l''auditorium Jean Robieux')
ON CONFLICT (gateway_id) DO NOTHING;

CREATE OR REPLACE VIEW v_etat_passerelles AS
SELECT COALESCE(nom, gateway_id)                                         AS passerelle,
       emplacement,
       derniere_vue,
       ROUND((EXTRACT(EPOCH FROM now() - derniere_vue) / 60.0)::numeric, 1) AS minutes_sans_nouvelles,
       gateway_id
FROM passerelles
WHERE actif;
