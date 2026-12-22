# Arquitectura y diccionario de datos

## Recorrido

```
openfootball ─┐
Wikipedia ────┼─► bronze ─► silver ─► gold (DuckDB) ─► backtest y proyección ─► web y gráficos
Wikidata ─────┘   original   limpio    analítico
```

| Capa | Dónde | Qué garantiza |
|---|---|---|
| Bronze | `data/bronze/` | Original sin tocar. `manifiesto.csv` guarda URL, versión, licencia, fecha y huella SHA-256 |
| Silver | `data/silver/*.parquet` | Nombres unificados, tipos, un partido por fila y fuente de cada dato |
| Gold | `data/gold/*.parquet` y `database/deporte_canario.duckdb` | Claves, integridad referencial y agregados |

- **Reproducible:** openfootball va fijado a un commit y Wikipedia a un número de revisión (`config/wikipedia_revisiones.csv`).
- **Idempotente:** repetir la ingesta no descarga nada. Solo `--actualizar` vuelve a pedir la temporada en curso.
- **Segura:** la base se construye aparte. Si falla un control, silver, gold y la base anterior se quedan como estaban.

## Modelo

```mermaid
erDiagram
    dim_competicion ||--o{ fact_partido : ""
    dim_temporada ||--o{ fact_partido : ""
    dim_equipo ||--o{ fact_partido : "local y visitante"
    fact_partido ||--o{ fact_equipo_partido : "dos filas"
    fact_partido ||--o| fact_asistencia : ""
    dim_temporada ||--o{ fact_plantilla : ""
    dim_jugador ||--o{ fact_plantilla : ""
```

| Tabla | Una fila por | Clave | Contenido |
|---|---|---|---|
| `dim_equipo` | Club | `equipo_id` | Deporte y nombre |
| `dim_competicion` | Liga | `competicion_id` | `primera`, `segunda`, `acb`, `primera-feb` |
| `dim_temporada` | Temporada | `temporada` | Año de inicio: 2023 es la 2023-24 |
| `fact_partido` | Partido | `partido_id` | Marcador, jornada, fecha y procedencia |
| `fact_equipo_partido` | Equipo y partido | `partido_id`, `equipo_id` | Visión de cada equipo: a favor, en contra, resultado |
| `fact_asistencia` | Partido de la UD en casa | `partido_id` | Asistencia publicada y puerta cerrada |
| `fact_plantilla` | Jugador y temporada | `temporada`, `jugador_id` | Plantilla de la UD |
| `dim_jugador` | Jugador de la UD | `jugador_id` | Lugar de nacimiento |
| `fact_jugador_granca` | Jugador | `jugador` | Medias de la ACB 2015-16 y su valor por 40 minutos |
| `clasificacion` | Equipo, liga y temporada | las tres | Puntos y puesto calculados (fútbol) |
| `agg_equipo_temporada`, `agg_equipo_campo` | Equipo, liga y temporada (y campo) | | Balance, goles y medias |
| `agg_rachas` | Racha | | Tipo, duración y fechas |
| `agg_canarios` | Temporada | `temporada` | Jugadores nacidos en Canarias |

Columnas de `fact_partido` que conviene conocer:

| Columna | Significado |
|---|---|
| `pl`, `pv` | Goles o puntos del local y del visitante. Nulo si no se jugó |
| `contrastado` | El marcador original coincide en Wikipedia y openfootball |
| `corregido` | Se cambió con dos fuentes de respaldo (`config/correcciones.csv`) |
| `adjudicado` | Resultado administrativo, como los del Reus en 2018-19 |
| `fecha_confirmada` | Falso si es solo la fecha prevista en el calendario |
| `revision_wikipedia` | Revisión exacta del artículo de origen |

## Reglas de calidad

Cada archivo de `sql/calidad/` devuelve las filas que incumplen una regla. Si devuelve alguna que no esté en `config/excepciones_calidad.csv`, la construcción se para. La excepción guarda la diferencia exacta, así que no tapa otro error del mismo equipo. Una que ya no hace falta también para la construcción.

Punto ciego: si se cruzan la ida y la vuelta de una misma pareja, los totales no cambian. Desde 2012-13 lo detecta openfootball; antes, nada automático.

| Regla | Comprueba |
|---|---|
| 01, 02 | Sin duplicados y calendario completo a doble vuelta |
| 03, 04 | Fechas y marcadores plausibles |
| 05 | Solo faltan marcadores donde se sabe que faltan |
| 06, 07 | Balance y goles (fútbol y ACB) y puesto (fútbol) iguales a los publicados |
| 08 | Asistencia dentro del aforo |
| 09 | Los goles a favor suman lo mismo que los goles en contra |
| 10 | Aviso: marcadores por detrás de la clasificación publicada |
| 11 | Ningún equipo en dos ligas a la vez (detecta filiales mal unidos) |
| 12, 13 | Plantillas y medias de jugadores plausibles; los puntos de los jugadores suman los del equipo |
