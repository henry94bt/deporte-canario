"""Silver -> gold -> DuckDB, y controles de calidad. Si un control falla, no hay base."""
import duckdb
import numpy as np
import pandas as pd

from .clasificacion import ordenar
from .config import BASE, GOLD, SILVER, SQL, log
from .silver import construir_silver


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
        for nombre in tablas:
            ruta = (SILVER / f"{nombre}.parquet").as_posix()
            con.execute(f"CREATE TABLE silver.{nombre} AS SELECT * FROM read_parquet('{ruta}')")
        for archivo in sorted((SQL / "gold").glob("*.sql")):
            con.execute(archivo.read_text(encoding="utf-8"))
        con.register("c", clasificacion)
        con.execute("CREATE TABLE clasificacion AS SELECT * FROM c")
        con.unregister("c")
        con.execute("""CREATE TABLE fact_asistencia AS
            SELECT partido_id, temporada, fecha_ficha AS fecha, hora_ficha AS hora, asistencia,
                   puerta_cerrada, revision AS revision_wikipedia
            FROM silver.asistencia_ud
            WHERE asistencia IS NOT NULL AND partido_id IS NOT NULL AND marcador_coincide""")
        from .calidad import comprobar
        comprobar(con)
        GOLD.mkdir(parents=True, exist_ok=True)
        for (t,) in con.execute("SELECT table_name FROM duckdb_tables() WHERE schema_name='main'").fetchall():
            con.execute(f"COPY (SELECT * FROM {t} ORDER BY ALL) TO '{(GOLD / t).as_posix()}.parquet'")
    finally:
        con.close()
    provisional.replace(BASE)
    log.info("base lista: %s", BASE)
