-- Un equipo en dos ligas del mismo deporte la misma temporada delata un alias mal unido (un filial).
SELECT c.deporte, p.temporada, p.local_id, count(DISTINCT competicion_id) AS ligas
FROM fact_partido p JOIN dim_competicion c USING (competicion_id)
GROUP BY ALL HAVING count(DISTINCT competicion_id) > 1
