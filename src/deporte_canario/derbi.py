"""El derbi canario: UD Las Palmas–CD Tenerife en liga y CB Gran Canaria–CB Canarias en la ACB."""
import json

import pandas as pd

from . import parseo
from .config import BRONZE, GOLD

UD, TENERIFE = "las-palmas", "tenerife"
GRANCA, CANARIAS = "b-cb-gran-canaria", "b-cb-canarias"


def partidos(con, yo: str, rival: str) -> list[dict]:
    """Del más antiguo al más reciente. Sin fecha, el orden dentro de la temporada no se conoce."""
    return con.execute("""
        SELECT dt.etiqueta, p.competicion_id AS comp, p.local_id = $yo AS en_casa, p.jornada,
               CASE WHEN p.fecha_confirmada THEN p.fecha::VARCHAR END AS fecha,
               CASE WHEN p.local_id = $yo THEN p.pl ELSE p.pv END AS mios,
               CASE WHEN p.local_id = $yo THEN p.pv ELSE p.pl END AS suyos
        FROM fact_partido p JOIN dim_temporada dt USING (temporada)
        WHERE p.jugado AND (p.local_id, p.visitante_id) IN (($yo, $rival), ($rival, $yo))
        ORDER BY p.temporada, p.fecha NULLS LAST, en_casa DESC""", dict(yo=yo, rival=rival)).df().to_dict("records")


def escalera(con, equipo: str) -> list[dict]:
    """Puesto contando Primera y Segunda seguidas: el primero de Segunda va detrás del último de Primera."""
    return con.execute("""
        WITH n AS (SELECT temporada, count(*) AS primera FROM clasificacion
                   WHERE competicion_id = 'primera' GROUP BY temporada)
        SELECT dt.temporada, dt.etiqueta, c.competicion_id AS comp, c.puesto, c.completa,
               -- La Primera en curso no está en la base: son 20 equipos.
               c.puesto + CASE WHEN c.competicion_id = 'segunda' THEN coalesce(n.primera, 20) ELSE 0 END AS escalon
        FROM clasificacion c JOIN dim_temporada dt USING (temporada) LEFT JOIN n USING (temporada)
        WHERE c.equipo_id = ? AND c.competicion_id IN ('primera', 'segunda') ORDER BY 1""", [equipo]).df().to_dict("records")


def playoff_2022() -> list[dict]:
    """La eliminatoria de ascenso, que no es liga regular: sale de las fichas de Wikipedia."""
    art = json.loads((BRONZE / "wikipedia" / "ud" / "2021-22.json").read_text(encoding="utf-8"))
    return [dict(fecha=str(f["fecha"]), local=parseo._enlace(f["local"]), visitante=parseo._enlace(f["visitante"]),
                 gl=f["gl"], gv=f["gv"]) for f in parseo.wikipedia_fichas(art["wikitexto"])
            if "leg" in f["ronda"] and "Tenerife" in f["local"] + f["visitante"]]


def datos(con) -> dict:
    p = pd.read_parquet(GOLD / "derbi_pronostico.parquet")
    pron = [dict(local=l, p=[g[g.gl > g.gv].prob.sum(), g[g.gl == g.gv].prob.sum(), g[g.gl < g.gv].prob.sum()],
                 marcadores=[[int(a), int(b), q] for a, b, q in g[(g.gl < 5) & (g.gv < 5)][["gl", "gv", "prob"]].to_numpy()])
            for l, g in p.groupby("local_id")]
    return dict(futbol=partidos(con, UD, TENERIFE), baloncesto=partidos(con, GRANCA, CANARIAS), playoff=playoff_2022(),
                escalera={"UD Las Palmas": escalera(con, UD), "CD Tenerife": escalera(con, TENERIFE)}, pronostico=pron)
