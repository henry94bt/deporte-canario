import numpy as np
import pandas as pd
import pytest

from deporte_canario import modelo


@pytest.fixture(scope="module")
def liga():
    """Liga sintética solo para probar el código: el equipo «a» es claramente mejor."""
    rng, eq, filas = np.random.default_rng(0), list("abcdefgh"), []
    for t in (2020, 2021, 2022):
        for x in eq:
            for y in eq:
                if x != y:
                    filas.append(dict(temporada=t, competicion_id="segunda", local_id=x, visitante_id=y, adjudicado=False,
                                      pl=rng.poisson(1.4 * (2 if x == "a" else 1)), pv=rng.poisson(1.0 * (2 if y == "a" else 1))))
    return pd.DataFrame(filas)


@pytest.fixture(scope="module")
def ajuste(liga):
    return modelo.ajustar(liga, 2022, {e: "segunda" for e in "abcdefgh"}, modelo.Parametros())


def test_matriz_suma_uno():
    m = modelo.matriz_marcadores(np.array([1.3, 0.4]), np.array([0.9, 2.5]), -0.05)
    assert np.allclose(m.sum((1, 2)), 1) and (m >= 0).all()


def test_el_mejor_gana_mas(ajuste):
    # Media contra todos los rivales: una pareja suelta depende demasiado del azar de la liga sintética.
    otros = list("bcdefgh")
    pares = [(x, y) for x in otros for y in otros if x != y]
    a_casa = modelo.probabilidades(ajuste, ["a"] * 7, otros, False)
    a_fuera = modelo.probabilidades(ajuste, otros, ["a"] * 7, False)
    resto = modelo.probabilidades(ajuste, *zip(*pares, strict=True), False)
    assert np.allclose(resto.sum(1), 1)
    assert a_casa[:, 0].mean() > resto[:, 0].mean() + 0.1
    assert a_fuera[:, 2].mean() > resto[:, 2].mean() + 0.1


def test_simular_respeta_lo_jugado_y_es_reproducible(liga, ajuste):
    l = liga[liga.temporada == 2022].astype({"pl": float, "pv": float}).reset_index(drop=True)
    _, puntos, _ = modelo.simular(ajuste, l, False, 50, 1)
    assert (puntos == puntos[0]).all()
    l.loc[l.index[::2], ["pl", "pv"]] = np.nan
    a, b = (modelo.simular(ajuste, l, False, 200, 7)[1] for _ in range(2))
    assert (a == b).all() and a.std() > 0


def test_ascensos_cuadran(ajuste):
    eq = list("abcdefgh")
    puesto = np.array([np.random.default_rng(i).permutation(8) + 1 for i in range(300)])
    directo, playoff, sube = modelo.ascensos(ajuste, eq, puesto, 1)
    assert (directo.sum(1) == 2).all() and (playoff.sum(1) == 4).all() and (sube.sum(1) == 3).all()
    assert (directo == (puesto <= 2)).all() and (sube <= (directo | playoff)).all()
