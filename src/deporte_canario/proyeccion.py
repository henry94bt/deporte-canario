"""Proyección de la temporada en curso. El resultado caduca con la jornada siguiente."""
import json

import numpy as np
import pandas as pd

from . import modelo
from .backtest import PARAMETROS, cargar
from .config import CONFIG, GOLD, SILVER, log

N_SIM = 20_000
MUESTRAS = 4_000      # juegos de fuerzas distintos entre los que se reparten las simulaciones


def _derbis(a, semilla: int) -> None:
    """Probabilidad de cada marcador en los dos UD–Tenerife, promediando la incertidumbre."""
    b, filas = modelo.muestrear(a, MUESTRAS, semilla), []
    for local, visitante in (("las-palmas", "tenerife"), ("tenerife", "las-palmas")):
        lam, mu = a.tasas([a.equipos[local]], [a.equipos[visitante]], False, b)
        m = modelo.matriz_marcadores(lam, mu, a.rho).mean((0, 1))
        filas += [dict(local_id=local, visitante_id=visitante, gl=i, gv=j, prob=m[i, j])
                  for i in range(len(m)) for j in range(len(m))]
    pd.DataFrame(filas).to_parquet(GOLD / "derbi_pronostico.parquet", index=False)


def _fuerzas(a, liga, eq, sanciones, semilla: int, juegos: int = 400) -> None:
    """Lo que necesita el simulador de la web para repetir la liga en el navegador."""
    b = modelo.muestrear(a, juegos, semilla)
    k, n, pos = np.array([a.equipos[e] for e in eq]), len(a.equipos), {e: i for i, e in enumerate(eq)}
    ataque, defensa = b[:, 5:5 + n][:, k], b[:, 5 + n:][:, k]
    r = lambda x: np.round(x, 3).tolist()
    salida = dict(equipos=eq, filiales=[e in modelo.FILIALES for e in eq], sanciones=sanciones.tolist(), rho=a.rho,
                  base=r(b[:, 1]), casa=r(b[:, 2]), ataque=r(ataque), defensa=r(defensa),
                  jugados=[[pos[f.local_id], pos[f.visitante_id], int(f.pl), int(f.pv)] for f in liga[liga.jugado].itertuples()],
                  pendientes=[[pos[f.local_id], pos[f.visitante_id]] for f in liga[~liga.jugado].itertuples()])
    (GOLD / "fuerzas.json").write_text(json.dumps(salida, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def proyectar(n_sim: int = N_SIM, semilla: int = 2026) -> tuple[pd.DataFrame, pd.DataFrame]:
    p, t = cargar(), CONFIG["general"]["temporada_actual"]
    liga = p[(p.temporada == t) & (p.competicion_id == "segunda")]
    parametros = modelo.Parametros(**json.loads(PARAMETROS.read_text(encoding="utf-8")))
    division = dict(zip(*p.loc[p.temporada == t, ["local_id", "competicion_id"]].to_numpy().T, strict=True))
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
                          **{f"puntos_p{n:02d}": v for n, v in zip((5, 10, 25, 50, 75, 90, 95), q, strict=True)},
                          p_directo=directo[:, k].mean(), p_playoff=playoff[:, k].mean(),
                          p_ascenso=sube[:, k].mean(), p_descenso=(puesto[:, k] > len(eq) - 4).mean(),
                          simulaciones=n_sim, partidos_jugados=int(liga.jugado.sum())))
        for q_, c in enumerate(np.bincount(puesto[:, k], minlength=len(eq) + 1)[1:], 1):
            dist.append(dict(equipo_id=e, tipo="puesto", valor=q_, probabilidad=c / n_sim))
        for v, c in zip(*np.unique(puntos[:, k], return_counts=True), strict=True):
            dist.append(dict(equipo_id=e, tipo="puntos", valor=int(v), probabilidad=c / n_sim))
    _derbis(a, semilla)
    _fuerzas(a, liga, eq, sanciones, semilla)
    r, d = pd.DataFrame(filas), pd.DataFrame(dist)
    r.to_parquet(GOLD / "proyeccion_equipos.parquet", index=False)
    d.to_parquet(GOLD / "proyeccion_distribucion.parquet", index=False)
    log.info("proyección con %s partidos jugados", int(liga.jugado.sum()))
    return r, d
