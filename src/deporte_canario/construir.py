"""Silver -> gold -> DuckDB, y controles de calidad. Si un control falla, no hay base."""
import time

import duckdb
import numpy as np
import pandas as pd

from .clasificacion import ordenar
from .config import BASE, GOLD, SQL, log
from .silver import construir_silver, guardar


CLAVES = {"fact_asistencia": "partido_id", "clasificacion": "competicion_id, temporada, equipo_id",
          "fact_equipo_partido": "partido_id, equipo_id",
          "agg_equipo_temporada": "competicion_id, temporada, equipo_id",
          "agg_equipo_campo": "competicion_id, temporada, equipo_id, en_casa"}


def clasificaciones(partidos: pd.DataFrame, publicada: pd.DataFrame) -> pd.DataFrame:
    ajustes = publicada.set_index(["competicion_id", "temporada", "equipo_id"]).ajuste_puntos
    filas = []
    for (comp, t), g in partidos.groupby(["competicion_id", "temporada"]):
        eq = sorted(set(g.local_id))
        pos = {e: i for i, e in enumerate(eq)}
        gl = np.full((1, len(eq), len(eq)), -1)
        gv = gl.copy()
        j = g[g.pl.notna()]
        i, k = j.local_id.map(pos), j.visitante_id.map(pos)
        gl[0, i, k], gv[0, i, k] = j.pl.astype(int), j.pv.astype(int)
        aj = np.array([ajustes.get((comp, t, e), 0) for e in eq])
        puntos, puesto = ordenar(gl, gv, aj)
        filas += [dict(competicion_id=comp, temporada=t, equipo_id=e, puntos=int(puntos[0, n]),
                       ajuste_puntos=int(aj[n]), puesto=int(puesto[0, n]),
                       completa=len(j) == len(g)) for n, e in enumerate(eq)]
    return pd.DataFrame(filas)


def construir() -> None:
    tablas = construir_silver()
    p = tablas["partidos"]
    futbol = p[p.deporte == "futbol"]
    clasificacion = clasificaciones(futbol, tablas["clasificacion_publicada"])

    BASE.parent.mkdir(parents=True, exist_ok=True)
    provisional = BASE.with_suffix(".nueva")
    provisional.unlink(missing_ok=True)
    con = duckdb.connect(str(provisional))
    try:
        con.execute("CREATE SCHEMA silver")
        for nombre, tabla in tablas.items():
            con.register("t", tabla)
            con.execute(f"CREATE TABLE silver.{nombre} AS SELECT * FROM t")
            con.unregister("t")
        for archivo in sorted((SQL / "gold").glob("*.sql")):
            con.execute(archivo.read_text(encoding="utf-8"))
        con.register("c", clasificacion)
        con.execute("CREATE TABLE clasificacion AS SELECT * FROM c")
        con.unregister("c")
        con.execute("""CREATE TABLE fact_asistencia AS
            SELECT partido_id, temporada, fecha::DATE AS fecha, hora AS hora_peninsular, asistencia::INTEGER AS asistencia,
                   puerta_cerrada, revision AS revision_wikipedia
            FROM silver.asistencia_ud
            WHERE asistencia IS NOT NULL AND partido_id IS NOT NULL AND marcador_coincide""")
        for tabla, clave in CLAVES.items():
            con.execute(f"ALTER TABLE {tabla} ADD PRIMARY KEY ({clave})")
        from .calidad import comprobar
        try:
            comprobar(con)
        except Exception:
            con.close()
            provisional.unlink(missing_ok=True)     # nada a medias: silver, gold y base siguen como estaban
            raise
        guardar(tablas)
        GOLD.mkdir(parents=True, exist_ok=True)
        for (t,) in con.execute("SELECT table_name FROM duckdb_tables() WHERE schema_name='main'").fetchall():
            con.execute(f"COPY (SELECT * FROM {t} ORDER BY ALL) TO '{(GOLD / t).as_posix()}.parquet'")
    finally:
        con.close()
    for intento in range(20):      # en Windows falla mientras alguien tenga la base abierta
        try:
            provisional.replace(BASE)
            break
        except PermissionError:
            if intento == 19:
                raise RuntimeError(f"Cierra los programas que usan {BASE} y repite") from None
            time.sleep(1)
    log.info("base lista: %s", BASE)
