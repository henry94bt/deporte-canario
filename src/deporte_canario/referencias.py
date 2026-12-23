"""Rivales sencillos del modelo. Se ajustan solo con las temporadas de afinado (2012-13 a 2017-18).

- Elo: una puntuación por equipo que sube o baja tras cada partido; un logit ordenado la
  convierte en probabilidades de victoria, empate y derrota.
- Regresión: puntos por partido que faltan ~ puntos y diferencia de goles por partido hasta hoy.
"""
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit

INICIO = {"primera": 1600.0, "segunda": 1400.0}
CANDIDATOS_K = (10, 15, 20, 25, 30)


def elo(partidos: pd.DataFrame, k: float) -> tuple[dict, np.ndarray]:
    """Recorre los partidos por fecha. Devuelve la puntuación final y la diferencia previa a cada uno."""
    r, dif = {}, np.empty(len(partidos))
    d = partidos.sort_values(["fecha", "partido_id"])
    for n, (comp, i, j, pl, pv) in enumerate(zip(d.competicion_id, d.local_id, d.visitante_id, d.pl, d.pv, strict=True)):
        ri, rj = r.get(i, INICIO[comp]), r.get(j, INICIO[comp])
        dif[n] = ri - rj
        # 65 puntos de ventaja de campo al actualizar; el logit estima la suya aparte.
        paso = k * ((pl > pv) + 0.5 * (pl == pv) - 1 / (1 + 10 ** (-(dif[n] + 65) / 400)))
        r[i], r[j] = ri + paso, rj - paso
    return r, pd.Series(dif, index=d.index).reindex(partidos.index).to_numpy()


def prob_elo(c, dif) -> np.ndarray:
    """c = (corte bajo, ancho en log, pendiente). Columnas: local, empate, visitante."""
    x = c[2] * np.asarray(dif, float) / 100
    baja, alta = expit(c[0] - x), expit(c[0] + np.exp(c[1]) - x)
    return np.stack([1 - alta, alta - baja, baja], 1)


def ajustar_elo(p: pd.DataFrame, afinado) -> dict:
    d = p[p.jugado & ~p.adjudicado & p.temporada.isin(afinado)]
    y = np.where(d.pl > d.pv, 0, np.where(d.pl == d.pv, 1, 2))
    mejor = None
    for k in CANDIDATOS_K:
        dif, total, coef = elo(d, k)[1], 0.0, {}
        for comp in ("primera", "segunda"):
            # El primer año solo sirve para que las puntuaciones se asienten.
            f = ((d.competicion_id == comp) & (d.temporada > min(afinado))).to_numpy()
            m = minimize(lambda c: -np.log(np.maximum(prob_elo(c, dif[f])[np.arange(f.sum()), y[f]], 1e-9)).sum(),
                         [-1.0, 0.2, 0.5], method="Nelder-Mead")
            coef[comp], total = m.x, total + m.fun
        if mejor is None or total < mejor[0]:
            mejor = (total, k, coef)
    return dict(k=mejor[1], coef=mejor[2])


def ajustar_regresion(t: pd.DataFrame, afinado) -> dict:
    """t: una fila por equipo y corte con llevan, dif, jugados, total y puntos_reales."""
    salida = {}
    for clave, d in t[t.temporada.isin(afinado)].groupby(["competicion_id", "corte"]):
        x = np.c_[np.ones(len(d)), d.llevan / d.jugados, d.dif / d.jugados]
        salida[clave] = np.linalg.lstsq(x, (d.puntos_reales - d.llevan) / (d.total - d.jugados), rcond=None)[0]
    return salida


def puntos_regresion(coef, llevan, dif, jugados, total):
    return llevan + (total - jugados) * (coef[0] + coef[1] * llevan / jugados + coef[2] * dif / jugados)
