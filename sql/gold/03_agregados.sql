CREATE OR REPLACE TABLE agg_equipo_temporada AS
SELECT competicion_id, temporada, equipo_id, count(*) AS pj,
       count(*) FILTER (resultado = 'V') AS v, count(*) FILTER (resultado = 'E') AS e,
       count(*) FILTER (resultado = 'D') AS d,
       sum(favor) AS favor, sum(contra) AS contra, sum(favor - contra) AS diferencia,
       sum(puntos) AS puntos_campo,
       round(100.0 * count(*) FILTER (resultado = 'V') / count(*), 1) AS pct_victorias,
       round(avg(puntos), 3) AS puntos_por_partido
FROM fact_equipo_partido GROUP BY ALL;

CREATE OR REPLACE TABLE agg_equipo_campo AS
SELECT competicion_id, temporada, equipo_id, en_casa, count(*) AS pj,
       count(*) FILTER (resultado = 'V') AS v, count(*) FILTER (resultado = 'E') AS e,
       count(*) FILTER (resultado = 'D') AS d, sum(favor) AS favor, sum(contra) AS contra,
       round(100.0 * count(*) FILTER (resultado = 'V') / count(*), 1) AS pct_victorias,
       round(avg(puntos), 3) AS puntos_por_partido
FROM fact_equipo_partido GROUP BY ALL;

-- Rachas: solo temporadas en las que todos los partidos del equipo tienen fecha confirmada.
CREATE OR REPLACE TABLE agg_rachas AS
WITH completas AS (
    SELECT competicion_id, temporada, equipo_id FROM fact_equipo_partido
    GROUP BY ALL HAVING bool_and(fecha_confirmada)),
tipos AS (
    SELECT f.*, t.tipo, CASE t.tipo WHEN 'victorias' THEN resultado = 'V'
        WHEN 'sin perder' THEN resultado <> 'D' WHEN 'derrotas' THEN resultado = 'D' END AS cumple
    FROM fact_equipo_partido f JOIN completas USING (competicion_id, temporada, equipo_id)
    CROSS JOIN (VALUES ('victorias'), ('sin perder'), ('derrotas')) t(tipo)),
grupos AS (
    SELECT *, count(*) FILTER (NOT cumple) OVER (
        PARTITION BY competicion_id, temporada, equipo_id, tipo ORDER BY fecha, partido_id) AS grupo
    FROM tipos)
SELECT competicion_id, temporada, equipo_id, tipo, count(*) AS partidos,
       min(fecha) AS desde, max(fecha) AS hasta
FROM grupos WHERE cumple
GROUP BY competicion_id, temporada, equipo_id, tipo, grupo;
