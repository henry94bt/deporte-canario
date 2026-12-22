-- Aviso: la tabla publicada va por delante de los marcadores cuando Wikipedia se edita a medias.
SELECT concat_ws('-', p.competicion_id, p.temporada, p.equipo_id) AS clave,
       a.pj, p.g + p.e + p.p AS pj_publicado
FROM silver.clasificacion_publicada p
JOIN agg_equipo_temporada a USING (competicion_id, temporada, equipo_id)
WHERE p.temporada = (SELECT max(temporada) FROM dim_temporada) AND a.pj <> p.g + p.e + p.p
