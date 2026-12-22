-- Entre julio y junio; la 2019-20 llegó a agosto por la pandemia.
SELECT partido_id, fecha FROM fact_partido
WHERE fecha NOT BETWEEN make_date(temporada, 7, 1)
      AND CASE WHEN temporada = 2019 THEN DATE '2020-08-31' ELSE make_date(temporada + 1, 6, 30) END
