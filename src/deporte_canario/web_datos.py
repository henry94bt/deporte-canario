"""Exporta a web/datos.js lo que consumen las páginas. Solo agregados y datos con licencia abierta."""
import json

import duckdb
import numpy as np
import pandas as pd

from . import derbi, dibujos
from .clasificacion import ordenar
from .config import BASE, BRONZE, GOLD, RAIZ, etiqueta
from .metricas import resumen

UD, GRANCA = "las-palmas", "b-cb-gran-canaria"
WEB = RAIZ / "web"


def _limpio(x):
    if isinstance(x, dict):
        return {k: _limpio(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_limpio(v) for v in x]
    if x is None or x is pd.NA or (isinstance(x, float) and np.isnan(x)):
        return None
    if isinstance(x, (np.floating, float)):
        return round(float(x), 4)
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, np.bool_):
        return bool(x)
    return x


def _historia(con, equipo):
    return con.execute("""
        SELECT t.temporada, dt.etiqueta, t.competicion_id AS comp, c.nombre AS competicion, t.pj, t.v, t.e, t.d,
               t.favor, t.contra, t.pct_victorias AS pct, t.puntos_por_partido AS ppp, cl.puntos, cl.puesto,
               f.n AS equipos, f.completa,
               casa.v AS casa_v, casa.e AS casa_e, casa.d AS casa_d, casa.favor AS casa_f, casa.contra AS casa_c,
               casa.pct_victorias AS casa_pct, casa.puntos_por_partido AS casa_ppp, casa.pj AS casa_pj,
               fu.v AS fuera_v, fu.e AS fuera_e, fu.d AS fuera_d, fu.favor AS fuera_f, fu.contra AS fuera_c,
               fu.pct_victorias AS fuera_pct, fu.puntos_por_partido AS fuera_ppp, fu.pj AS fuera_pj
        FROM agg_equipo_temporada t
        JOIN dim_competicion c USING (competicion_id) JOIN dim_temporada dt USING (temporada)
        LEFT JOIN clasificacion cl USING (competicion_id, temporada, equipo_id)
        LEFT JOIN agg_equipo_campo casa ON (casa.competicion_id, casa.temporada, casa.equipo_id, casa.en_casa)
             = (t.competicion_id, t.temporada, t.equipo_id, TRUE)
        LEFT JOIN agg_equipo_campo fu ON (fu.competicion_id, fu.temporada, fu.equipo_id, fu.en_casa)
             = (t.competicion_id, t.temporada, t.equipo_id, FALSE)
        JOIN (SELECT competicion_id, temporada, count(DISTINCT local_id) AS n, bool_and(jugado) AS completa
              FROM fact_partido GROUP BY ALL) f ON (f.competicion_id, f.temporada) = (t.competicion_id, t.temporada)
        WHERE t.equipo_id = ? ORDER BY t.temporada""", [equipo]).df().to_dict("records")


def _por_jornada(con):
    """Puntos y puesto tras cada jornada, contando los aplazados en la suya."""
    salida = {}
    ligas = con.execute("""SELECT DISTINCT competicion_id, temporada FROM fact_equipo_partido
        WHERE equipo_id = ? GROUP BY ALL HAVING count(jornada) = count(*) AND bool_and(fecha_confirmada)
        ORDER BY 2""", [UD]).fetchall()
    for comp, t in ligas:
        d = con.execute("SELECT jornada, local_id, visitante_id, pl, pv FROM fact_partido "
                        "WHERE competicion_id = ? AND temporada = ?", [comp, t]).df()
        eq = sorted(set(d.local_id))
        pos = {e: i for i, e in enumerate(eq)}
        i, j = d.local_id.map(pos).to_numpy(), d.visitante_id.map(pos).to_numpy()
        n = int(d.jornada.max())
        gl = np.full((n, len(eq), len(eq)), -1)
        gv = gl.copy()
        for k in range(n):
            s = (d.jornada <= k + 1).to_numpy()
            gl[k, i[s], j[s]], gv[k, i[s], j[s]] = d.pl[s].to_numpy(int), d.pv[s].to_numpy(int)
        puntos, puesto = ordenar(gl, gv)
        salida[etiqueta(t)] = dict(comp=comp, puntos=puntos[:, pos[UD]].tolist(), puesto=puesto[:, pos[UD]].tolist(),
                                   equipos=len(eq))
    return salida


def exportar() -> dict:
    nombre = pd.read_csv(RAIZ / "config" / "equipos.csv").drop_duplicates("equipo_id").set_index("equipo_id").nombre
    revision = json.loads((BRONZE / "wikipedia" / "segunda" / "2026-27.json").read_text(encoding="utf-8"))
    feb = json.loads((BRONZE / "wikipedia" / "primera-feb" / "2026-27.json").read_text(encoding="utf-8"))
    pr = pd.read_parquet(GOLD / "proyeccion_equipos.parquet").sort_values("puntos_esperados", ascending=False)
    di = pd.read_parquet(GOLD / "proyeccion_distribucion.parquet")
    pr.insert(0, "nombre", pr.equipo_id.map(nombre))
    with duckdb.connect(str(BASE), read_only=True) as con:
        d = dict(
            meta=dict(datos_segunda=revision["fecha_revision"][:10], datos_feb=feb["fecha_revision"][:10],
                      jugados=int(pr.partidos_jugados.iloc[0]), simulaciones=int(pr.simulaciones.iloc[0])),
            ud=_historia(con, UD), granca=_historia(con, GRANCA), jornadas=_por_jornada(con),
            rachas=con.execute("""SELECT etiqueta, tipo, max(partidos) AS n FROM agg_rachas
                JOIN dim_temporada USING (temporada) WHERE equipo_id = ? GROUP BY ALL ORDER BY 1, 2""", [UD]).df().to_dict("records"),
            fuera_liga=con.execute("""SELECT avg((resultado = 'V')::INT) FROM fact_equipo_partido
                WHERE NOT en_casa AND competicion_id = 'primera' AND equipo_id <> ? AND temporada IN (
                    SELECT temporada FROM agg_equipo_temporada WHERE equipo_id = ? AND competicion_id = 'primera')""",
                                   [UD, UD]).fetchone()[0],
            # Comparación justa: en Primera, la UD siempre acabó del 11.º para abajo.
            fuera_mitad_baja=con.execute("""SELECT avg((resultado = 'V')::INT) FROM fact_equipo_partido
                JOIN clasificacion c USING (competicion_id, temporada, equipo_id)
                WHERE NOT en_casa AND competicion_id = 'primera' AND equipo_id <> ? AND c.puesto > 10 AND temporada IN (
                    SELECT temporada FROM agg_equipo_temporada WHERE equipo_id = ? AND competicion_id = 'primera')""",
                                   [UD, UD]).fetchone()[0],
            canarios=con.execute("SELECT etiqueta, a.* FROM agg_canarios a JOIN dim_temporada USING (temporada) ORDER BY temporada").df().to_dict("records"),
            jugadores=con.execute("SELECT * EXCLUDE (temporada, competicion_id, revision_wikipedia) FROM fact_jugador_granca ORDER BY valoracion DESC, jugador").df().to_dict("records"),
            asistencia=con.execute("""SELECT dt.etiqueta, a.fecha::VARCHAR AS fecha, a.hora_peninsular AS hora, isodow(a.fecha) AS dia, a.asistencia,
                e.nombre AS rival, c.nombre AS competicion FROM fact_asistencia a JOIN fact_partido p USING (partido_id)
                JOIN dim_equipo e ON e.equipo_id = p.visitante_id JOIN dim_competicion c USING (competicion_id)
                JOIN dim_temporada dt ON dt.temporada = a.temporada WHERE NOT puerta_cerrada ORDER BY a.fecha""").df().to_dict("records"),
            proyeccion=pr.to_dict("records"),
            distribucion={e: dict(puesto=[[int(a), b] for a, b in g[g.tipo == "puesto"][["valor", "probabilidad"]].to_numpy()],
                                  puntos=[[int(a), b] for a, b in g[g.tipo == "puntos"][["valor", "probabilidad"]].to_numpy()])
                          for e, g in di.groupby("equipo_id")},
            derbi=derbi.datos(con), camisetas=sorted(dibujos.generar()),
            validacion=resumen())
    d = _limpio(d)
    WEB.mkdir(exist_ok=True)
    (WEB / "datos.js").write_text("window.DATOS=" + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + ";\n",
                                  encoding="utf-8", newline="\n")
    fuerzas = (GOLD / "fuerzas.json").read_text(encoding="utf-8").strip()
    (WEB / "fuerzas.js").write_text(f"window.FUERZAS={fuerzas};\n", encoding="utf-8", newline="\n")
    return d
