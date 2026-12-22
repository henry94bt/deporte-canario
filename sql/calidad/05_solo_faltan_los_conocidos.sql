-- Solo puede haber partidos sin marcador en la temporada en curso y en la ACB 2019-20.
SELECT competicion_id, temporada, count(*) AS sin_marcador FROM fact_partido
WHERE NOT jugado AND temporada < (SELECT max(temporada) FROM dim_temporada) AND NOT (competicion_id = 'acb' AND temporada = 2019)
GROUP BY ALL
