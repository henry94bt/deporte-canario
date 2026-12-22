"""Pruebas sobre los datos del repositorio. Reconstruyen la base una vez."""
import csv
import hashlib

import duckdb
import pytest

from deporte_canario import calidad, construir, ingesta
from deporte_canario.config import BASE, BRONZE, GOLD, RAIZ, SILVER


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


def test_desempate_por_subgrupos(con):
    # 2013-14: cuatro equipos a 51 puntos. Girona y Ponferradina siguen iguales tras la liguilla
    # de cuatro y decide el duelo entre los dos, que ganó el Girona.
    g, p = (con.execute("""SELECT puesto FROM clasificacion WHERE competicion_id = 'segunda'
        AND temporada = 2013 AND equipo_id = ?""", [e]).fetchone()[0] for e in ("girona", "ponferradina"))
    assert g < p


def test_puestos_sin_excepciones():
    assert "07_puesto_como_el_publicado" not in calidad.excepciones()


def test_si_falla_la_calidad_no_se_toca_nada(monkeypatch):
    def mal(_):
        raise calidad.CalidadError("prueba")
    antes = {f: f.stat().st_mtime_ns for d in (BASE.parent, SILVER, GOLD) for f in d.glob("*.*")}
    monkeypatch.setattr(calidad, "comprobar", mal)
    with pytest.raises(calidad.CalidadError):
        construir.construir()
    assert antes == {f: f.stat().st_mtime_ns for d in (BASE.parent, SILVER, GOLD) for f in d.glob("*.*")}


def test_la_asistencia_usa_la_fecha_del_partido(con):
    assert con.execute("""SELECT count(*) FROM fact_asistencia a JOIN fact_partido p USING (partido_id)
        WHERE a.fecha IS DISTINCT FROM p.fecha""").fetchone()[0] == 0
