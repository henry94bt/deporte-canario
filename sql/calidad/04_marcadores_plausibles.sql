-- Fútbol: hasta 12 goles por equipo. Baloncesto: de 35 a 150 puntos y sin empates.
SELECT partido_id, pl, pv FROM fact_partido JOIN dim_competicion USING (competicion_id)
WHERE jugado AND CASE deporte WHEN 'futbol' THEN greatest(pl, pv) > 12
    ELSE least(pl, pv) < 35 OR greatest(pl, pv) > 150 OR pl = pv END
