-- Un local y un visitante solo se cruzan una vez por liga y temporada.
SELECT competicion_id, temporada, local_id, visitante_id, count(*) AS veces
FROM fact_partido GROUP BY ALL HAVING count(*) > 1
