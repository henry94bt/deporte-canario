-- Minutos entre 0 y 40, porcentajes entre 0 y 1, y no más partidos que los 34 de la liga.
SELECT * FROM fact_jugador_granca
WHERE minutos NOT BETWEEN 0 AND 40 OR partidos NOT BETWEEN 1 AND 34 OR titular > partidos
   OR greatest(pct_tiros, pct_triples, pct_libres) > 1
UNION ALL BY NAME
-- Los puntos del equipo salen de los jugadores: medias por partidos jugados frente a los marcadores.
SELECT 'total' AS jugador, sum(partidos * puntos) AS puntos,
       (SELECT favor FROM agg_equipo_temporada WHERE equipo_id = 'b-cb-gran-canaria' AND temporada = 2015) AS minutos
FROM fact_jugador_granca HAVING abs(puntos - minutos) > 0.02 * minutos
