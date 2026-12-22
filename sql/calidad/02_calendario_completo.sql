-- Todos contra todos a ida y vuelta: n * (n - 1) partidos.
SELECT competicion_id, temporada, count(*) AS partidos, count(DISTINCT local_id) AS equipos
FROM fact_partido GROUP BY ALL HAVING count(*) <> count(DISTINCT local_id) * (count(DISTINCT local_id) - 1)
