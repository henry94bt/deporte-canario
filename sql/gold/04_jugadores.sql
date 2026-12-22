CREATE OR REPLACE TABLE dim_jugador (
    jugador_id VARCHAR PRIMARY KEY, nombre VARCHAR NOT NULL, nacimiento VARCHAR,
    lugar_nacimiento VARCHAR, nacido_en_canarias BOOLEAN);
INSERT INTO dim_jugador SELECT * FROM silver.jugadores_ud;

CREATE OR REPLACE TABLE fact_plantilla (
    temporada INTEGER REFERENCES dim_temporada (temporada),
    jugador_id VARCHAR REFERENCES dim_jugador (jugador_id),
    revision_wikipedia VARCHAR, PRIMARY KEY (temporada, jugador_id));
INSERT INTO fact_plantilla SELECT temporada, jugador_id, revision FROM silver.plantillas_ud;

-- Peso en la plantilla, no en los minutos: no hay fuente de minutos con permiso de uso.
CREATE OR REPLACE TABLE agg_canarios AS
SELECT temporada, count(*) AS plantilla, count(nacido_en_canarias) AS con_lugar,
       count(*) FILTER (nacido_en_canarias) AS nacidos_en_canarias,
       round(100.0 * count(*) FILTER (nacido_en_canarias) / nullif(count(nacido_en_canarias), 0), 1) AS pct
FROM fact_plantilla JOIN dim_jugador USING (jugador_id) GROUP BY temporada;
