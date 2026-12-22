-- El orden calculado frente al publicado, en temporadas acabadas.
SELECT concat_ws('-', c.competicion_id, c.temporada, c.equipo_id) || ':' || c.puesto || '/' || p.puesto AS clave, c.puntos, c.puesto, p.puesto AS publicado
FROM clasificacion c JOIN silver.clasificacion_publicada p USING (competicion_id, temporada, equipo_id)
WHERE c.completa AND p.puesto IS NOT NULL AND c.puesto <> p.puesto
