"""Validación histórica. Afina con 2012-13 a 2017-18 y evalúa con 2018-19 a 2025-26.

En cada corte solo se usan los partidos ya jugados en esa fecha: los aplazados quedan fuera
aunque su jornada sea anterior. En Segunda 2025-26 las fechas desde noviembre son las previstas.
"""
import json
import os
from concurrent.futures import ProcessPoolExecutor
from itertools import product

import duckdb
import numpy as np
import pandas as pd

from . import modelo, referencias
from .config import BASE, GOLD, RAIZ, log

AFINADO, PRUEBA = range(2012, 2018), range(2018, 2026)
CORTES = (10, 19, 30)
N_SIM = 4000
PARAMETROS = RAIZ / "config" / "modelo.json"
_P = None
_ELO = None


def cargar() -> pd.DataFrame:
    with duckdb.connect(str(BASE), read_only=True) as con:
        return con.execute("""SELECT partido_id, competicion_id, temporada, local_id, visitante_id,
            jornada, fecha, pl, pv, jugado, adjudicado FROM fact_partido
            JOIN dim_competicion USING (competicion_id) WHERE deporte = 'futbol'
            ORDER BY partido_id""").df()


def _iniciar():
    global _P, _ELO
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    _P = cargar()
    _P["fecha"] = pd.to_datetime(_P.fecha)
    _ELO = referencias.ajustar_elo(_P, AFINADO)


def fecha_corte(liga: pd.DataFrame, jornada: int):
    """Tres días después de la fecha mediana de la jornada."""
    return liga.loc[liga.jornada == jornada, "fecha"].sort_values().iloc[
        (liga.jornada == jornada).sum() // 2] + pd.Timedelta(days=3)


def conocido(p: pd.DataFrame, temporada: int, corte) -> pd.DataFrame:
    antes = p[(p.temporada < temporada) & p.jugado]
    ahora = p[(p.temporada == temporada) & p.jugado & (p.fecha <= corte)]
    return pd.concat([antes, ahora])


def _division(p, temporada):
    t = p[p.temporada == temporada]
    return dict(zip(t.local_id, t.competicion_id, strict=True))


def _resultado(d):
    return np.where(d.pl > d.pv, 0, np.where(d.pl == d.pv, 1, 2))


def _predicciones(args):
    """Probabilidades de los partidos de las cinco jornadas siguientes a cada corte."""
    temporada, parametros = args
    p, salida = _P, []
    for comp in ("primera", "segunda"):
        liga = p[(p.temporada == temporada) & (p.competicion_id == comp)]
        for j in range(5, int(liga.jornada.max()), 5):
            corte = fecha_corte(liga, j)
            a = modelo.ajustar(conocido(p, temporada, corte), temporada, _division(p, temporada), parametros)
            s = liga[(liga.fecha > corte) & liga.jornada.between(j + 1, j + 5) & ~liga.adjudicado]
            q = modelo.probabilidades(a, s.local_id, s.visitante_id, comp == "primera")
            base = conocido(p, temporada, corte)
            base = base[(base.competicion_id == comp) & (base.temporada >= temporada - 3)]
            con_fecha = conocido(p, temporada, corte)
            r, _ = referencias.elo(con_fecha[con_fecha.fecha.notna() & ~con_fecha.adjudicado], _ELO["k"])
            nota = lambda x: x.map(r).fillna(referencias.INICIO[comp]).to_numpy()
            e = referencias.prob_elo(_ELO["coef"][comp], nota(s.local_id) - nota(s.visitante_id))
            frec = np.bincount(_resultado(base), minlength=3) / len(base)
            salida.append(pd.DataFrame(dict(
                partido_id=s.partido_id, competicion_id=comp, temporada=temporada, corte=j,
                local_id=s.local_id, visitante_id=s.visitante_id, p_local=q[:, 0], p_empate=q[:, 1],
                p_visitante=q[:, 2], b_local=frec[0], b_empate=frec[1], b_visitante=frec[2],
                e_local=e[:, 0], e_empate=e[:, 1], e_visitante=e[:, 2],
                resultado=_resultado(s))))
    return pd.concat(salida)


def puntuar(d: pd.DataFrame, prefijo: str) -> dict:
    q = d[[f"{prefijo}_local", f"{prefijo}_empate", f"{prefijo}_visitante"]].to_numpy()
    y = np.eye(3)[d.resultado]
    return dict(brier=float(((q - y) ** 2).sum(1).mean()),
                log_loss=float(-np.log(q[np.arange(len(d)), d.resultado]).mean()))


def _liga_en_corte(args):
    """Simula la clasificación final desde un corte y la compara con la real."""
    temporada, comp, j, parametros = args
    p = _P
    liga = p[(p.temporada == temporada) & (p.competicion_id == comp)].copy()
    corte = fecha_corte(liga, j)
    datos = conocido(p, temporada, corte)
    parcial = liga.copy()
    futuro = parcial.fecha > corte
    # Expulsado un equipo, sus partidos dados por perdidos ya se conocen.
    if (liga.adjudicado & (liga.fecha <= corte)).any():
        futuro &= ~liga.adjudicado
    parcial.loc[futuro, ["pl", "pv"]] = np.nan
    a = modelo.ajustar(datos, temporada, _division(p, temporada), parametros)
    semilla = temporada * 100 + j
    eq, puntos, puesto = modelo.simular(a, parcial, comp == "primera", N_SIM, semilla)
    previos = datos[(datos.competicion_id == comp) & (datos.temporada >= temporada - 3)]
    _, bp, bq = modelo.simular(None, parcial, False, N_SIM, semilla,
                               tasas_fijas=(previos.pl.mean(), previos.pv.mean()))
    _, rp, rq = modelo.simular(None, liga, False, 1, 0, tasas_fijas=(1, 1))
    # Ritmo: cada equipo mantiene su media de puntos.
    ya = parcial[parcial.pl.notna()]
    llevan, jugados, dif = np.zeros(len(eq)), np.zeros(len(eq)), np.zeros(len(eq))
    pos = {e: k for k, e in enumerate(eq)}
    for f in ya.itertuples():
        i, k = pos[f.local_id], pos[f.visitante_id]
        llevan[i] += 3 if f.pl > f.pv else f.pl == f.pv
        llevan[k] += 3 if f.pv > f.pl else f.pl == f.pv
        jugados[[i, k]] += 1
        dif[i] += f.pl - f.pv
        dif[k] += f.pv - f.pl
    total = 2 * (len(eq) - 1)
    ritmo = llevan / jugados * total
    asc = modelo.ascensos(a, eq, puesto, semilla) if comp == "segunda" else None
    arriba = set(p[(p.temporada == temporada + 1) & (p.competicion_id == "primera")].local_id)
    n_baja = 3 if comp == "primera" else 4
    filas = []
    for k, e in enumerate(eq):
        x = dict(temporada=temporada, competicion_id=comp, corte=j, equipo_id=e,
                 puntos_reales=int(rp[0, k]), puesto_real=int(rq[0, k]),
                 puntos_modelo=puntos[:, k].mean(), puesto_modelo=puesto[:, k].mean(),
                 puntos_iguales=bp[:, k].mean(), puesto_iguales=bq[:, k].mean(),
                 puntos_ritmo=ritmo[k], puesto_ritmo=float(1 + (ritmo > ritmo[k]).sum()),
                 llevan=llevan[k], jugados=jugados[k], dif=dif[k], total=total,
                 p_top2=(puesto[:, k] <= 2).mean(), p_top6=(puesto[:, k] <= 6).mean(),
                 p_baja=(puesto[:, k] > len(eq) - n_baja).mean(),
                 b_top2=(bq[:, k] <= 2).mean(), b_top6=(bq[:, k] <= 6).mean(),
                 b_baja=(bq[:, k] > len(eq) - n_baja).mean(), n_equipos=len(eq))
        if asc:  # quién subió de verdad: está en Primera la temporada siguiente
            x |= dict(p_directo=asc[0][:, k].mean(), p_playoff=asc[1][:, k].mean(),
                      p_ascenso=asc[2][:, k].mean(), subio=e in arriba)
        for nivel in (50, 80, 90):
            lo, hi = np.percentile(puntos[:, k], [50 - nivel / 2, 50 + nivel / 2])
            x[f"dentro_puntos_{nivel}"] = lo <= x["puntos_reales"] <= hi
            lo, hi = np.percentile(puesto[:, k], [50 - nivel / 2, 50 + nivel / 2])
            x[f"dentro_puesto_{nivel}"] = lo <= x["puesto_real"] <= hi
        filas.append(x)
    return pd.DataFrame(filas)


def afinar(ex) -> modelo.Parametros:
    rejilla = [modelo.Parametros(w, pen) for w, pen in product((0.3, 0.5, 0.7, 0.9), (3.0, 6.0, 12.0, 25.0))]
    tareas = [(t, r) for r in rejilla for t in AFINADO]
    trozos = list(ex.map(_predicciones, tareas, chunksize=2))
    tabla = []
    for r in rejilla:
        d = pd.concat([x for (_, q), x in zip(tareas, trozos, strict=True) if q == r])
        tabla.append(dict(peso=r.peso, penalizacion=r.penalizacion, partidos=len(d), **puntuar(d, "p")))
    tabla = pd.DataFrame(tabla).sort_values("log_loss")
    tabla.to_parquet(GOLD / "backtest_afinado.parquet", index=False)
    log.info("afinado:\n%s", tabla.head(6).to_string(index=False))
    mejor = tabla.iloc[0]
    return modelo.Parametros(float(mejor.peso), float(mejor.penalizacion))


def ejecutar() -> None:
    procesos = max(1, min(10, (os.cpu_count() or 2) - 2))
    with ProcessPoolExecutor(procesos, initializer=_iniciar) as ex:
        parametros = afinar(ex)
        PARAMETROS.write_text(json.dumps(dict(peso=parametros.peso, penalizacion=parametros.penalizacion,
                                              temporadas=parametros.temporadas), indent=1) + "\n", encoding="utf-8")
        # Las de afinado solo sirven para ajustar la regresión de referencia.
        previas = pd.concat(ex.map(_liga_en_corte, [(t, c, j, parametros) for t in AFINADO
                                                   for c in ("primera", "segunda") for j in CORTES]))
        partidos = pd.concat(ex.map(_predicciones, [(t, parametros) for t in PRUEBA]))
        ligas = pd.concat(ex.map(_liga_en_corte, [(t, c, j, parametros) for t in PRUEBA
                                                 for c in ("primera", "segunda") for j in CORTES]))
    coef = referencias.ajustar_regresion(previas, AFINADO)
    ligas["puntos_regresion"] = [
        referencias.puntos_regresion(coef[f.competicion_id, f.corte], f.llevan, f.dif, f.jugados, f.total)
        for f in ligas.itertuples()]
    ligas["puesto_regresion"] = ligas.groupby(["temporada", "competicion_id", "corte"]).puntos_regresion.rank(
        ascending=False, method="min")
    partidos.to_parquet(GOLD / "backtest_partidos.parquet", index=False)
    ligas.to_parquet(GOLD / "backtest_ligas.parquet", index=False)
    log.info("backtest: %s partidos, %s equipos-corte", len(partidos), len(ligas))
