-- Medias por partido publicadas y su equivalente por 40 minutos (media / minutos * 40).
-- `muestra_corta`: menos de 10 partidos o de 10 minutos de media; ahí el «por 40» engaña.
CREATE OR REPLACE TABLE fact_jugador_granca AS
SELECT temporada, competicion_id, jugador, partidos::INTEGER AS partidos, titular::INTEGER AS titular, minutos,
       puntos, rebotes, asistencias, robos, tapones, valoracion, pct_tiros, pct_triples, pct_libres,
       round(puntos / minutos * 40, 1) AS puntos_40, round(rebotes / minutos * 40, 1) AS rebotes_40,
       round(asistencias / minutos * 40, 1) AS asistencias_40, round(robos / minutos * 40, 1) AS robos_40,
       round(tapones / minutos * 40, 1) AS tapones_40, round(valoracion / minutos * 40, 1) AS valoracion_40,
       partidos < 10 OR minutos < 10 AS muestra_corta, revision AS revision_wikipedia
FROM silver.medias_granca;
