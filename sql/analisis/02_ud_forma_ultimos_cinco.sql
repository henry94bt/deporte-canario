-- Puntos de la UD en cada tramo de cinco partidos: el mejor y el peor de cada temporada.
WITH tramos AS (
    SELECT temporada, fecha, sum(puntos) OVER w AS puntos_5, count(*) OVER w AS n
    FROM fact_equipo_partido WHERE equipo_id = 'las-palmas' AND fecha_confirmada
      AND temporada <= 2024  -- 2025-26 solo tiene confirmadas 12 de 42 fechas
    WINDOW w AS (PARTITION BY temporada ORDER BY fecha ROWS 4 PRECEDING))
SELECT etiqueta, max(puntos_5) AS mejor_tramo, arg_max(fecha, puntos_5) AS acaba_el,
       min(puntos_5) AS peor_tramo, arg_min(fecha, puntos_5) AS acaba_el_peor
FROM tramos JOIN dim_temporada USING (temporada) WHERE n = 5
GROUP BY etiqueta ORDER BY etiqueta;
