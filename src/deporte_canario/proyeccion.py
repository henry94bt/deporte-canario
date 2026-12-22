"""Proyección de la temporada en curso. El resultado caduca con la jornada siguiente."""
import json

import numpy as np
import pandas as pd

from . import modelo
from .backtest import PARAMETROS, cargar
from .config import CONFIG, GOLD, SILVER, log

N_SIM = 20_000
MUESTRAS = 1_000      # juegos de fuerzas distintos entre los que se reparten las simulaciones


def proyectar(n_sim: int = N_SIM, semilla: int = 2026) -> tuple[pd.DataFrame, pd.DataFrame]:
    p, t = cargar(), CONFIG["general"]["temporada_actual"]
    liga = p[(p.temporada == t) & (p.competicion_id == "segunda")]
    parametros = modelo.Parametros(**json.loads(PARAMETROS.read_text(encoding="utf-8")))
    division = dict(zip(*p.loc[p.temporada == t, ["local_id", "competicion_id"]].to_numpy().T))
    a = modelo.ajustar(p[p.jugado], t, division, parametros)
    publicada = pd.read_parquet(SILVER / "clasificacion_publicada.parquet").query(
        "competicion_id == 'segunda' and temporada == @t").set_index("equipo_id").ajuste_puntos
    sanciones = np.array([int(publicada.get(e, 0)) for e in sorted(set(liga.local_id))])
    if sanciones.any():
        log.warning("sanciones de puntos aplicadas: %s", publicada[publicada != 0].to_dict())
    eq, puntos, puesto = modelo.simular(a, liga, False, n_sim, semilla, MUESTRAS, ajuste_puntos=sanciones)
    directo, playoff, sube = modelo.ascensos(a, eq, puesto, semilla, MUESTRAS)
    filas, dist = [], []
    for k, e in enumerate(eq):
        q = np.percentile(puntos[:, k], [5, 10, 25, 50, 75, 90, 95])
        filas.append(dict(equipo_id=e, puntos_esperados=puntos[:, k].mean(), puesto_medio=puesto[:, k].mean(),
                          **{f"puntos_p{n:02d}": v for n, v in zip((5, 10, 25, 50, 75, 90, 95), q)},
                          p_directo=directo[:, k].mean(), p_playoff=playoff[:, k].mean(),
                          p_ascenso=sube[:, k].mean(), p_descenso=(puesto[:, k] > len(eq) - 4).mean(),
                          simulaciones=n_sim, partidos_jugados=int(liga.jugado.sum())))
        for q_, c in enumerate(np.bincount(puesto[:, k], minlength=len(eq) + 1)[1:], 1):
            dist.append(dict(equipo_id=e, tipo="puesto", valor=q_, probabilidad=c / n_sim))
        for v, c in zip(*np.unique(puntos[:, k], return_counts=True)):
            dist.append(dict(equipo_id=e, tipo="puntos", valor=int(v), probabilidad=c / n_sim))
    r, d = pd.DataFrame(filas), pd.DataFrame(dist)
    r.to_parquet(GOLD / "proyeccion_equipos.parquet", index=False)
    d.to_parquet(GOLD / "proyeccion_distribucion.parquet", index=False)
    log.info("proyección con %s partidos jugados", int(liga.jugado.sum()))
    return r, d
