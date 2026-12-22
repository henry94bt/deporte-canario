-- Victorias en casa del Granca frente a la media de la ACB, y su puesto como local.
WITH casa AS (
    SELECT temporada, equipo_id, pct_victorias, rank() OVER (PARTITION BY temporada ORDER BY pct_victorias DESC) AS puesto,
           avg(pct_victorias) OVER (PARTITION BY temporada) AS media, count(*) OVER (PARTITION BY temporada) AS equipos
    FROM agg_equipo_campo WHERE competicion_id = 'acb' AND en_casa)
SELECT etiqueta, pct_victorias AS granca, round(media, 1) AS media_liga, puesto AS puesto_como_local, equipos
FROM casa JOIN dim_temporada USING (temporada) WHERE equipo_id = 'b-cb-gran-canaria' ORDER BY etiqueta;
