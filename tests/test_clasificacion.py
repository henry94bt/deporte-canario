import numpy as np

from deporte_canario.clasificacion import ordenar


def liga(n, partidos):
    gl = np.full((1, n, n), -1)
    gv = gl.copy()
    for i, j, a, b in partidos:
        gl[0, i, j], gv[0, i, j] = a, b
    return gl, gv


def test_el_directo_manda_sobre_la_diferencia():
    # 0 y 1 empatan a puntos; 1 tiene mejor diferencia general, pero 0 le ganó el doble duelo.
    gl, gv = liga(3, [(0, 1, 1, 0), (1, 0, 0, 0), (0, 2, 0, 1), (2, 0, 0, 0), (1, 2, 5, 0), (2, 1, 0, 0)])
    puntos, puesto = ordenar(gl, gv)
    assert puntos[0].tolist() == [5, 5, 5]
    gl, gv = liga(3, [(0, 1, 1, 0), (1, 0, 0, 0), (0, 2, 0, 1), (2, 0, 1, 0), (1, 2, 5, 0), (2, 1, 1, 0)])
    puntos, puesto = ordenar(gl, gv)
    assert puntos[0, 0] == puntos[0, 1] == 4
    assert puesto[0, 0] < puesto[0, 1]


def test_sin_acabar_el_duelo_manda_la_diferencia():
    gl, gv = liga(3, [(0, 1, 1, 0), (1, 2, 5, 0)])
    puntos, puesto = ordenar(gl, gv)
    assert puntos[0].tolist() == [3, 3, 0]
    assert puesto[0].tolist() == [2, 1, 3]


def test_ajuste_de_puntos():
    gl, gv = liga(2, [(0, 1, 2, 0), (1, 0, 0, 0)])
    puntos, puesto = ordenar(gl, gv, np.array([-6, 0]))
    assert puntos[0].tolist() == [-2, 1] and puesto[0].tolist() == [2, 1]

