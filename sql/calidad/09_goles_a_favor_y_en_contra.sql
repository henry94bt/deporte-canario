-- En cada liga, los goles a favor suman lo mismo que los goles en contra.
SELECT competicion_id, temporada FROM agg_equipo_temporada GROUP BY ALL HAVING sum(favor) <> sum(contra)
