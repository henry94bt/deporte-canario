"""Pruebas sobre los datos del repositorio. Reconstruyen la base una vez."""
import csv
import hashlib

import duckdb
import pytest

from deporte_canario import calidad, construir, ingesta
from deporte_canario.config import BASE, BRONZE, RAIZ


@pytest.fixture(scope="module")
def con():
    construir.construir()
    with duckdb.connect(str(BASE), read_only=True) as c:
        yield c


def test_reglas_de_calidad(con):
    assert len(calidad.comprobar(con)) >= 10


def test_bronze_no_se_ha_tocado():
    with ingesta.MANIFIESTO.open(encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))
    assert filas
    for fila in filas:
        contenido = (BRONZE / fila["archivo"]).read_bytes()
        assert hashlib.sha256(contenido).hexdigest() == fila["sha256"], fila["archivo"]
        assert fila["licencia"] in {"CC0-1.0", "CC-BY-SA-4.0"}


def test_ingesta_idempotente(monkeypatch):
    def sin_red(*_):
        raise AssertionError("no debería pedir nada")
    monkeypatch.setattr(ingesta, "_pedir", sin_red)
    ingesta.ingerir()


def test_contraste_entre_fuentes(con):
    contrastados, distintos = con.execute(
        "SELECT (SELECT count(*) FROM fact_partido WHERE contrastado), (SELECT count(*) FROM silver.discrepancias)"
    ).fetchone()
    assert contrastados > 11_000 and distintos == 1


def test_toda_correccion_tiene_evidencia(con):
    with (RAIZ / "config" / "correcciones.csv").open(encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))
    assert all(f["evidencia"].count(" y ") for f in filas), "cada corrección pide dos fuentes"
    assert con.execute("SELECT count(*) FROM fact_partido WHERE corregido").fetchone()[0] == len(filas)


def test_ud_temporada_conocida(con):
    # Ascenso de 2022-23: segunda con 72 puntos.
    assert con.execute("""SELECT puntos, puesto FROM clasificacion
        WHERE equipo_id = 'las-palmas' AND temporada = 2022""").fetchone() == (72, 2)


def test_rachas_solo_con_fechas_confirmadas(con):
    assert con.execute("""SELECT count(*) FROM agg_rachas
        WHERE competicion_id = 'segunda' AND temporada >= 2025""").fetchone()[0] == 0


def test_los_filiales_existen():
    from deporte_canario.modelo import FILIALES
    from deporte_canario.silver import equipos
    assert FILIALES <= set(equipos().equipo_id)
