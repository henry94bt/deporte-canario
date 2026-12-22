CREATE OR REPLACE TABLE dim_equipo (
    equipo_id VARCHAR PRIMARY KEY, deporte VARCHAR NOT NULL, nombre VARCHAR NOT NULL);
INSERT INTO dim_equipo SELECT equipo_id, deporte, nombre FROM silver.equipos;

CREATE OR REPLACE TABLE dim_competicion (
    competicion_id VARCHAR PRIMARY KEY, deporte VARCHAR NOT NULL, nombre VARCHAR NOT NULL,
    nivel INTEGER NOT NULL);
INSERT INTO dim_competicion VALUES
    ('primera', 'futbol', 'Primera División', 1), ('segunda', 'futbol', 'Segunda División', 2),
    ('acb', 'baloncesto', 'Liga ACB', 1), ('primera-feb', 'baloncesto', 'Primera FEB', 2);

CREATE OR REPLACE TABLE dim_temporada (temporada INTEGER PRIMARY KEY, etiqueta VARCHAR NOT NULL);
INSERT INTO dim_temporada
SELECT DISTINCT temporada, temporada || '-' || lpad(((temporada + 1) % 100)::VARCHAR, 2, '0')
FROM silver.partidos;
