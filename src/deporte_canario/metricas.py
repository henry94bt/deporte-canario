"""Resumen del backtest. Los intervalos remuestrean temporadas enteras, no partidos sueltos."""
import numpy as np
import pandas as pd

from .backtest import cargar
from .config import CONFIG, GOLD


def _brier(d, p):
    q = d[[f"{p}_local", f"{p}_empate", f"{p}_visitante"]].to_numpy()
    return ((q - np.eye(3)[d.resultado]) ** 2).sum(1)


def _intervalo(valores: pd.Series, temporadas: pd.Series, n=5000):
    """Media e intervalo del 95 % por remuestreo de temporadas."""
    g = valores.groupby(temporadas).agg(["sum", "size"]).to_numpy(float)
    i = np.random.default_rng(1).integers(0, len(g), (n, len(g)))
    m = g[i, 0].sum(1) / g[i, 1].sum(1)
    return float(valores.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def precedentes(margen: int = 2) -> dict:
    """Equipos de Segunda con puntos parecidos a los de la UD tras los mismos partidos (desde 2012-13)."""
    p, yo, t = cargar(), CONFIG["general"]["equipo_futbol"], CONFIG["general"]["temporada_actual"]
    d = p[p.jugado & (p.competicion_id == "segunda")]
    lados = pd.concat([d.assign(e=d.local_id, pts=np.select([d.pl > d.pv, d.pl == d.pv], [3, 1], 0)),
                       d.assign(e=d.visitante_id, pts=np.select([d.pv > d.pl, d.pl == d.pv], [3, 1], 0))])
    mio = lados[(lados.e == yo) & (lados.temporada == t)]
    n, puntos = len(mio), int(mio.pts.sum())
    con_jornada = lados[(lados.temporada < t) & lados.jornada.notna()]
    llevan = con_jornada[con_jornada.jornada <= n].groupby(["temporada", "e"]).pts.sum()
    tabla = pd.read_parquet(GOLD / "clasificacion.parquet").query("competicion_id == 'segunda'")
    final = tabla.set_index(["temporada", "equipo_id"])
    primera = set(zip(*p.loc[p.competicion_id == "primera", ["temporada", "local_id"]].to_numpy().T, strict=True))
    parecidos = llevan[(llevan - puntos).abs() <= margen].index
    f = final.loc[parecidos]
    ultimos = tabla.groupby("temporada").equipo_id.size()
    return dict(jornada=n, puntos=puntos, margen=margen, casos=len(f), media=f.puntos.mean(),
                entre_seis=int((f.puesto <= 6).sum()), suben=sum((a + 1, e) in primera for a, e in parecidos),
                bajan=int((f.puesto.to_numpy() > ultimos.loc[[a for a, _ in parecidos]].to_numpy() - 4).sum()))


def resumen() -> dict:
    m = pd.read_parquet(GOLD / "backtest_partidos.parquet").reset_index(drop=True)
    li = pd.read_parquet(GOLD / "backtest_ligas.parquet").reset_index(drop=True)
    m["bm"], m["bb"], m["be"] = _brier(m, "p"), _brier(m, "b"), _brier(m, "e")
    ud = (m.local_id == "las-palmas") | (m.visitante_id == "las-palmas")
    partidos = []
    for nombre, f in (("Primera", m.competicion_id == "primera"), ("Segunda", m.competicion_id == "segunda"),
                      ("UD en Segunda", ud & (m.competicion_id == "segunda"))):
        d = m[f]
        mejora = _intervalo(d.bb - d.bm, d.temporada)
        partidos.append(dict(grupo=nombre, partidos=len(d), brier=d.bm.mean(), brier_base=d.bb.mean(),
                             mejora=mejora[0], mejora_lo=mejora[1], mejora_hi=mejora[2],
                             **dict(zip(("elo", "elo_lo", "elo_hi"), _intervalo(d.be - d.bm, d.temporada), strict=True)),
                             brier_elo=d.be.mean()))
    finales = []
    for (comp, corte), d in li.groupby(["competicion_id", "corte"]):
        x = dict(competicion=comp, corte=int(corte), casos=len(d))
        for k in ("modelo", "iguales", "ritmo", "regresion"):
            x[f"mae_puntos_{k}"] = (d[f"puntos_{k}"] - d.puntos_reales).abs().mean()
            x[f"mae_puesto_{k}"] = (d[f"puesto_{k}"] - d.puesto_real).abs().mean()
        for n in (50, 80, 90):
            x[f"cobertura_puntos_{n}"] = d[f"dentro_puntos_{n}"].mean()
            x[f"cobertura_puesto_{n}"] = d[f"dentro_puesto_{n}"].mean()
        finales.append(x)
    columnas = ["p_local", "p_empate", "p_visitante"]
    q = pd.concat([pd.DataFrame(dict(p=m[c], y=m.resultado == i, comp=m.competicion_id)) for i, c in enumerate(columnas)])
    q["tramo"] = pd.cut(q.p, np.arange(0, 1.01, 0.1))
    cal = q.groupby(["comp", "tramo"], observed=True).agg(p=("p", "mean"), y=("y", "mean"), n=("y", "size")).reset_index()
    sesgo = [dict(competicion=c, resultado=r, modelo=d[col].mean(), real=(d.resultado == i).mean())
             for c, d in m.groupby("competicion_id") for i, (r, col) in enumerate(zip(("Gana el local", "Empate", "Gana el visitante"), columnas, strict=True))]
    anual = [dict(competicion=c, temporada=int(t), mae=(d.puntos_modelo - d.puntos_reales).abs().mean(), cobertura=d.dentro_puntos_80.mean())
             for (c, t), d in li[li.corte == 19].groupby(["competicion_id", "temporada"])]
    s = li[li.competicion_id == "segunda"]
    ascenso = [dict(corte=int(c), brier=((d.p_ascenso - d.subio) ** 2).mean(), base=(3 / 22 * 19 / 22))
               for c, d in s.groupby("corte")]
    u = li[li.equipo_id == "las-palmas"]
    return dict(partidos=partidos, finales=finales,
                calibracion=cal[cal.n >= 100].drop(columns="tramo").to_dict("records"), sesgo=sesgo, anual=anual,
                ascenso=ascenso, precedentes=precedentes(),
                ud=u[["temporada", "competicion_id", "corte", "puntos_modelo", "puntos_reales", "puesto_modelo",
                      "puesto_real", "dentro_puntos_80"]].to_dict("records"))
