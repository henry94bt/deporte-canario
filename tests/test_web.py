"""Derbi, dibujos y simulador del navegador."""
import json
import shutil
import subprocess

import duckdb
import pandas as pd
import pytest

from deporte_canario import derbi, dibujos
from deporte_canario.config import BASE, GOLD, RAIZ

WEB = RAIZ / "web"


def test_derbis_de_liga():
    with duckdb.connect(str(BASE), read_only=True) as con:
        f, b = derbi.partidos(con, derbi.UD, derbi.TENERIFE), derbi.partidos(con, derbi.GRANCA, derbi.CANARIAS)
    assert [sum(s(p["mios"], p["suyos"]) for p in f[:30]) for s in (int.__gt__, int.__eq__, int.__lt__)] == [10, 11, 9]
    assert all(sum(p["etiqueta"] == e for p in f) <= 2 for e in {p["etiqueta"] for p in f})
    assert len(b) >= 23 and not any(p["mios"] == p["suyos"] for p in b)


def test_playoff_2022():
    assert [(p["gl"], p["gv"]) for p in derbi.playoff_2022()] == [(1, 0), (1, 2)]


def test_pronostico_del_derbi_suma_uno():
    p = pd.read_parquet(GOLD / "derbi_pronostico.parquet")
    assert (p.groupby("local_id").prob.sum() - 1).abs().max() < 1e-6


def test_hay_camiseta_para_cada_equipo_de_segunda():
    assert set(pd.read_parquet(GOLD / "proyeccion_equipos.parquet").equipo_id) <= dibujos.generar()


@pytest.mark.skipif(not shutil.which("node"), reason="necesita Node")
def test_el_simulador_del_navegador_da_lo_mismo_que_python():
    guion = """global.window = global; global.document = {getElementById: () => null}; const fs = require('fs');
      for (const f of ['datos', 'fuerzas', 'escenarios']) (0, eval)(fs.readFileSync(process.argv[1] + '/' + f + '.js', 'utf8'));
      console.log(JSON.stringify(ESCENARIOS.simula(new Map(), 8000)))"""
    r = json.loads(subprocess.run(["node", "-e", guion, str(WEB)], capture_output=True, text=True, check=True).stdout)
    p = pd.read_parquet(GOLD / "proyeccion_equipos.parquet").set_index("equipo_id").loc["las-palmas"]
    assert abs(r["puntos"] / r["sims"] - p.puntos_esperados) < 0.5
    for clave, columna in (("sube", "p_ascenso"), ("directo", "p_directo"), ("playoff", "p_playoff"), ("baja", "p_descenso")):
        assert abs(r[clave] / r["sims"] - p[columna]) < 0.02, clave
