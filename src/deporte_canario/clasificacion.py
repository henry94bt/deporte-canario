"""Orden de la clasificación española: puntos, enfrentamientos directos, diferencia y goles.

El desempate directo solo cuenta si se jugaron todos los partidos entre los empatados. Se
aplica una vez por grupo de empatados; no se repite con los subgrupos que sigan igualados.
"""
import numpy as np


def ordenar(gl: np.ndarray, gv: np.ndarray, ajuste: np.ndarray | None = None):
    """gl y gv: goles [simulación, local, visitante]; -1 si no se jugó.

    Devuelve (puntos, puesto) con forma [simulación, equipo].
    """
    s, n, _ = gl.shape
    jugado = gl >= 0
    dif = np.where(jugado, gl - gv, 0)
    pl = np.where(jugado, np.where(dif > 0, 3, np.where(dif == 0, 1, 0)), 0)
    pv = np.where(jugado, np.where(dif < 0, 3, np.where(dif == 0, 1, 0)), 0)
    entre = pl + pv.transpose(0, 2, 1)           # puntos de i contra j, ida y vuelta
    dif_entre = dif - dif.transpose(0, 2, 1)
    puntos = entre.sum(2)
    if ajuste is not None:
        puntos = puntos + ajuste
    dg = dif_entre.sum(2)
    gf = np.where(jugado, gl, 0).sum(2) + np.where(jugado, gv, 0).sum(1)

    empate = puntos[:, :, None] == puntos[:, None, :]
    empate[:, np.arange(n), np.arange(n)] = False
    ambos = jugado & jugado.transpose(0, 2, 1)
    # El grupo entero tiene que haber cerrado sus enfrentamientos.
    pendiente = (empate & ~ambos).any(2)
    grupo_pendiente = pendiente | (empate & pendiente[:, None, :]).any(2)
    directo = np.where(grupo_pendiente, 0, (entre * empate).sum(2))
    dif_directo = np.where(grupo_pendiente, 0, (dif_entre * empate).sum(2))

    clave = np.lexsort((-gf, -dg, -dif_directo, -directo, -puntos), axis=1)
    puesto = np.empty((s, n), int)
    np.put_along_axis(puesto, clave, np.arange(1, n + 1)[None, :].repeat(s, 0), 1)
    return puntos, puesto
