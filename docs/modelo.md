# El simulador

## Qué hace

1. Estima el ataque y la defensa de cada equipo con los goles de la temporada en curso y de las tres anteriores. Cada temporada hacia atrás pesa la mitad. Es una regresión de Poisson penalizada, con ventaja de campo y corrección de Dixon y Coles.
2. Juega los partidos que faltan 20.000 veces, con 4.000 juegos de fuerzas distintos dentro de su margen de error.
3. Ordena cada clasificación con los desempates españoles y juega el playoff con las mismas fuerzas.

**Supuestos del playoff:** ida y vuelta, prórroga y, si sigue el empate, pasa el mejor clasificado. Los filiales no suben.

**En la web,** el apartado «¿Y si…?» repite la liga en el navegador (`web/escenarios.js`) con 400 juegos de fuerzas y 4.000 simulaciones. Un test comprueba que da lo mismo que Python, con un margen de dos puntos.

## Cómo se validó

- **Ajuste:** 2012-13 a 2017-18, para elegir el peso de las temporadas y la penalización.
- **Prueba:** 2018-19 a 2025-26, tras las jornadas 10, 19 y 30. Solo entra lo jugado hasta esa fecha.
- **Rivales:** frecuencias históricas, equipos iguales, seguir al mismo ritmo, un Elo y una regresión con puntos y diferencia de goles. Los dos últimos se ajustan solo con las temporadas de ajuste.

## Resultados

Brier por partido (más bajo es mejor). Intervalos del 95 %, remuestreando temporadas.

| Partidos | N.º | Modelo | Frecuencias | Elo | Mejora sobre frecuencias | Mejora sobre Elo |
|---|---|---|---|---|---|---|
| Primera | 2.543 | 0,590 | 0,645 | 0,592 | 0,056 (0,049 a 0,063) | 0,003 (0,000 a 0,005) |
| Segunda | 3.201 | 0,637 | 0,647 | 0,636 | 0,011 (0,006 a 0,016) | −0,001 (−0,003 a 0,002) |
| UD en Segunda | 218 | 0,646 | 0,646 | 0,642 | 0,000 (−0,016 a 0,017) | −0,004 (−0,016 a 0,009) |

Error medio en los puntos finales, en Segunda:

| Tras la jornada | Modelo | Regresión | Equipos iguales | Mismo ritmo | El margen del 80 % acierta |
|---|---|---|---|---|---|
| 10 | 7,6 | 7,8 | 8,3 | 10,9 | 82 % |
| 19 | 5,3 | 5,3 | 6,3 | 6,6 | 85 % |
| 30 | 3,5 | 3,6 | 4,0 | 3,7 | 88 % |

## Lo que sale mal

- **En Segunda no es mejor que un Elo.** Con la UD en Segunda no hay mejora demostrada sobre las frecuencias.
- **2025-26 fue el peor año en Segunda:** 7,9 puntos de error tras la jornada 19, y el margen del 80 % acertó el 73 %.
- **Sesgo en Segunda:** da al visitante el 27,5 % de victorias y fueron el 25,2 %. Probar una ventaja de campo por liga queda pendiente; una prueba del auditor apenas mejoró Segunda y empeoró Primera.
- **En Primera, tras la jornada 30,** acierta el puesto peor que las referencias sencillas (1,27 puestos de error frente a 1,19 a 1,24).
- No conoce lesiones, fichajes ni cambios de entrenador.
- En la Segunda 2025-26, desde noviembre, las fechas son las previstas en el calendario.

## Comparación con otros

| | StatsUltra | FootballProbs | Este proyecto |
|---|---|---|---|
| Método | Modelo propio con goles esperados | Elo y Montecarlo | Poisson y Montecarlo |
| UD: playoff y ascenso | 12 % y 1 % (22-12-2026) | No consultado | 21 % y 6 % (22-12-2026) |
| UD–Tenerife del 3 de enero: gana la UD, empate, Tenerife | 48, 28 y 24 % | No consultado | 52, 27 y 21 % |
| Publica cuánto falla | No se encontró | No se encontró | Sí |

[StatsUltra](https://statsultra.com/forecasts/la-liga-2/) da a la UD bastantes menos opciones. Usa goles esperados, que aquí no hay porque ninguna fuente abierta los tiene. No se puede saber todavía cuál acierta más: habrá que mirarlo en junio.

La mezcla de modelo y Elo pareció algo mejor en Segunda, pero se vio con los datos de prueba. Hay que confirmarlo con una temporada nueva antes de usarla.
