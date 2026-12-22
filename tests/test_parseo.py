from datetime import date

from deporte_canario import parseo


def test_openfootball_lee_los_dos_formatos():
    texto = """= Segunda
▪ Matchday 1
  Fri Aug 17 2012
    19:00  FC Barcelona B          v UD Almería               4-5 (2-2)
           Girona FC               v CE Sabadell              0-0
▪ Matchday 2
Sat Jan 12
  18:15  CD Leganés               1-0 (0-0)  UD Las Palmas
         Real Oviedo              v Málaga CF
"""
    filas, raras = parseo.openfootball(texto, 2012)
    assert raras == []
    a, b, c, d = filas
    assert (a["local"], a["visitante"], a["gl"], a["gv"], a["gl_desc"]) == (
        "FC Barcelona B", "UD Almería", 4, 5, 2)
    assert b["hora"] == "19:00" and b["gl_desc"] is None
    assert c["fecha"] == date(2013, 1, 12) and c["visitante"] == "UD Las Palmas" and c["jornada"] == 2
    assert d["gl"] is None and d["visitante"] == "Málaga CF"


def test_openfootball_temporada_de_la_pandemia():
    texto = "▪ Matchday 1\nSat Aug 17\n  A  v B  1-0\n▪ Matchday 42\nFri Aug 7\n  C  v D  1-0\n"
    filas, _ = parseo.openfootball(texto, 2019)
    assert [f["fecha"] for f in filas] == [date(2019, 8, 17), date(2020, 8, 7)]


def test_matriz_con_guion_menos_y_sin_jugar():
    texto = """|name_LPA=[[UD Las Palmas|Las Palmas]]
| name_CÁD = {{nowrap|[[Cádiz CF|Cádiz]]}}
|match_LPA_CÁD=1−0
| match_CÁD_LPA = a
| match_CÁD_CÁD =
"""
    filas, raras = parseo.wikipedia_matriz(texto)
    assert filas[0] == dict(local="UD Las Palmas", visitante="Cádiz CF", gl=1, gv=0)
    assert filas[1]["gl"] is None
    assert raras == ["CÁD_LPA=a", "CÁD_CÁD="]


def test_ficha_con_asistencia_y_plantilla_de_fecha():
    texto = """{{football box collapsible
|round = 4
|date = {{Start date|2015|09|20|df=y}}
|time = 20:30 ([[Central European Summer Time|UTC+2]])
|team1 = [[UD Las Palmas|Las Palmas]]
|score = 0–1
|team2 = [[Rayo Vallecano]]
|stadium = [[Estadio Gran Canaria]]
|attendance = 19,350
}}"""
    f, = parseo.wikipedia_fichas(texto)
    assert f["fecha"] == date(2015, 9, 20) and f["asistencia"] == 19350
    assert (f["local"], f["visitante"], f["gl"], f["gv"]) == ("Las Palmas", "Rayo Vallecano", 0, 1)
