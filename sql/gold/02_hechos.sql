-- Un partido por fila. pl/pv: goles o puntos del local y del visitante.
CREATE OR REPLACE TABLE fact_partido (
    partido_id VARCHAR PRIMARY KEY,
    competicion_id VARCHAR NOT NULL REFERENCES dim_competicion (competicion_id),
    temporada INTEGER NOT NULL REFERENCES dim_temporada (temporada),
    local_id VARCHAR NOT NULL REFERENCES dim_equipo (equipo_id),
    visitante_id VARCHAR NOT NULL REFERENCES dim_equipo (equipo_id),
    jornada INTEGER, fecha DATE, hora VARCHAR, fecha_confirmada BOOLEAN NOT NULL,
    pl INTEGER CHECK (pl >= 0), pv INTEGER CHECK (pv >= 0),
    jugado BOOLEAN NOT NULL, adjudicado BOOLEAN NOT NULL, contrastado BOOLEAN NOT NULL,
    corregido BOOLEAN NOT NULL,
    fuente_marcador VARCHAR, fuente_fecha VARCHAR, revision_wikipedia VARCHAR,
    CHECK (local_id <> visitante_id));
INSERT INTO fact_partido
SELECT partido_id, competicion_id, temporada, local_id, visitante_id, jornada, fecha, hora, fecha_confirmada,
       pl, pv, pl IS NOT NULL AND pv IS NOT NULL, adjudicado, contrastado, corregido,
       fuente_marcador, fuente_fecha, revision
FROM silver.partidos;

-- Dos filas por partido jugado, una por equipo.
CREATE OR REPLACE TABLE fact_equipo_partido AS
WITH lados AS (
    SELECT partido_id, competicion_id, temporada, jornada, fecha, hora, fecha_confirmada,
           local_id AS equipo_id, visitante_id AS rival_id, TRUE AS en_casa, pl AS favor, pv AS contra
    FROM fact_partido WHERE jugado
    UNION ALL
    SELECT partido_id, competicion_id, temporada, jornada, fecha, hora, fecha_confirmada,
           visitante_id, local_id, FALSE, pv, pl
    FROM fact_partido WHERE jugado)
SELECT l.*, CASE WHEN favor > contra THEN 'V' WHEN favor = contra THEN 'E' ELSE 'D' END AS resultado,
       -- Puntos de clasificación solo en fútbol; el baloncesto ordena por victorias.
       CASE WHEN c.deporte = 'futbol'
            THEN CASE WHEN favor > contra THEN 3 WHEN favor = contra THEN 1 ELSE 0 END END AS puntos
FROM lados l JOIN dim_competicion c USING (competicion_id);
