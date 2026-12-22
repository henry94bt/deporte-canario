-- Entre 20 y 40 jugadores por temporada y lugar de nacimiento conocido en al menos el 85 %.
SELECT * FROM agg_canarios WHERE plantilla NOT BETWEEN 20 AND 40 OR con_lugar < 0.85 * plantilla
