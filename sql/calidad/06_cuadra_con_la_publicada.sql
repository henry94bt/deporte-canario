-- Victorias, empates, derrotas y goles sumados partido a partido frente a la tabla publicada.
SELECT concat_ws('-', p.competicion_id, p.temporada, p.equipo_id) AS clave, a.v, p.g, a.e, p.e AS e_pub, a.d, p.p, a.favor, p.gf,
       a.contra, p.gc
FROM silver.clasificacion_publicada p
JOIN agg_equipo_temporada a USING (competicion_id, temporada, equipo_id)
WHERE (a.v, a.e, a.d, a.favor, a.contra) IS DISTINCT FROM (p.g, p.e, p.p, p.gf, p.gc)
  AND p.temporada < 2026  -- la temporada en curso va en la regla 10
