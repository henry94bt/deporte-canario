-- Aforo del Estadio de Gran Canaria: unas 32.400 localidades.
SELECT * FROM fact_asistencia WHERE asistencia < 0 OR asistencia > 32500
