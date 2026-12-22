-- ¿En qué temporadas rindió mejor la UD fuera que en casa, o casi igual?
SELECT t.etiqueta, c.nombre AS liga,
       max(puntos_por_partido) FILTER (en_casa) AS casa,
       max(puntos_por_partido) FILTER (NOT en_casa) AS fuera,
       round(casa - fuera, 2) AS dependencia_de_casa,
       rank() OVER (ORDER BY casa - fuera) AS orden
FROM agg_equipo_campo JOIN dim_temporada t USING (temporada) JOIN dim_competicion c USING (competicion_id)
WHERE equipo_id = 'las-palmas'
GROUP BY ALL ORDER BY orden;
