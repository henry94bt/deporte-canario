-- Victorias, empates, derrotas y goles (o puntos) sumados partido a partido frente a la tabla publicada.
-- La clave lleva la diferencia exacta (V/E/D/a favor/en contra): una excepción no tapa otro error.
WITH d AS (
    SELECT competicion_id, temporada, equipo_id, a.v - p.g AS v, a.e - coalesce(p.e, 0) AS e, a.d - p.p AS d,
           a.favor - p.gf AS f, a.contra - p.gc AS c
    FROM silver.clasificacion_publicada p
    JOIN agg_equipo_temporada a USING (competicion_id, temporada, equipo_id)
    WHERE p.temporada < (SELECT max(temporada) FROM dim_temporada))  -- la temporada en curso va en la regla 10
SELECT concat_ws('-', competicion_id, temporada, equipo_id) || ':' ||
       concat_ws('/', v::INT, e::INT, d::INT, f::INT, c::INT) AS clave
FROM d WHERE (v, e, d, f, c) IS DISTINCT FROM (0, 0, 0, 0, 0)
