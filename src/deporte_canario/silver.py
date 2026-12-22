"""Capa silver: partidos normalizados, con una fila por partido y la fuente de cada dato."""
import json
import re

import pandas as pd

from . import parseo
from .config import BRONZE, CONFIG, RAIZ, SILVER, log

COMPETICIONES = {  # carpeta bronze -> (competicion_id, deporte)
    "primera": ("primera", "futbol"), "segunda": ("segunda", "futbol"),
    "acb": ("acb", "baloncesto"), "primera-feb": ("primera-feb", "baloncesto"),
}


class NombreDesconocido(ValueError):
    pass


def equipos() -> pd.DataFrame:
    return pd.read_csv(RAIZ / "config" / "equipos.csv", dtype=str)


def _traductor():
    tabla = {(r.deporte, r.alias): r.equipo_id for r in equipos().itertuples()}

    def traducir(deporte, nombre):
        try:
            return tabla[(deporte, nombre)]
        except KeyError:
            raise NombreDesconocido(
                f"«{nombre}» ({deporte}) no está en config/equipos.csv: añade el alias") from None
    return traducir


def _articulo(carpeta, archivo) -> dict:
    return json.loads(archivo.read_text(encoding="utf-8"))


def _partido_id(comp, temporada, local, visitante):
    return f"{comp}-{temporada}-{local}-{visitante}"


def _de_wikipedia(traducir) -> tuple[pd.DataFrame, pd.DataFrame]:
    partidos, clasif = [], []
    for carpeta, (comp, deporte) in COMPETICIONES.items():
        for archivo in sorted((BRONZE / "wikipedia" / carpeta).glob("*.json")):
            t, art = int(archivo.stem[:4]), _articulo(carpeta, archivo)
            filas, raras = parseo.wikipedia_matriz(art["wikitexto"])
            for r in raras:
                log.info("celda sin marcador %s %s: %s", comp, archivo.stem, r)
            for f in filas:
                loc, vis = traducir(deporte, f["local"]), traducir(deporte, f["visitante"])
                partidos.append(dict(
                    partido_id=_partido_id(comp, t, loc, vis), deporte=deporte, competicion_id=comp,
                    temporada=t, local_id=loc, visitante_id=vis, pl=f["gl"], pv=f["gv"],
                    revision=str(art["revision"])))
            tabla = BRONZE / "wikipedia" / f"tabla-{carpeta}" / archivo.name
            origen = _articulo(carpeta, tabla) if tabla.exists() else art
            texto = origen["wikitexto"]
            if deporte == "baloncesto" and origen is art:
                # Solo la primera tabla es de liga regular; las otras suman eliminatorias. En 2026-27
                # de Primera FEB también es la primera.
                texto = texto.split("Sports table")[1] if t in (2014, 2026) else ""
            if texto:
                for f in parseo.wikipedia_clasificacion(texto):
                    clasif.append(dict(competicion_id=comp, temporada=t,
                                       revision=str(origen["revision"]),
                                       equipo_id=traducir(deporte, f.pop("equipo")), **f))
    return pd.DataFrame(partidos), pd.DataFrame(clasif)


def _de_openfootball(traducir) -> pd.DataFrame:
    filas = []
    for archivo in sorted((BRONZE / "openfootball").rglob("*.txt")):
        t = int(archivo.parent.name[:4])
        comp = "primera" if archivo.name.startswith("1") else "segunda"
        partidos, raras = parseo.openfootball(archivo.read_text(encoding="utf-8"), t)
        if perdidos := [r for r in raras if re.search(r"\s(v|\d+-\d+)\s", r)]:
            raise ValueError(f"{archivo}: líneas con pinta de partido sin leer: {perdidos[:3]}")
        for p in partidos:
            loc, vis = traducir("futbol", p["local"]), traducir("futbol", p["visitante"])
            filas.append(dict(partido_id=_partido_id(comp, t, loc, vis), jornada=p["jornada"],
                              fecha=p["fecha"], hora=p["hora"], pl_of=p["gl"], pv_of=p["gv"],
                              pl_desc=p["gl_desc"], pv_desc=p["gv_desc"],
                              adjudicado=p["adjudicado"]))
    return pd.DataFrame(filas)


def _asistencia_ud() -> pd.DataFrame:
    yo, filas = CONFIG["general"]["equipo_futbol"], []
    for archivo in sorted((BRONZE / "wikipedia" / "ud").glob("*.json")):
        t, art = int(archivo.stem[:4]), _articulo("ud", archivo)
        for f in parseo.wikipedia_fichas(art["wikitexto"]):
            # Liga: la ronda es solo el número de jornada. En casa: la UD es el local.
            f["ronda"] = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", f["ronda"])   # derbi: [[…|6]]
            if not f["ronda"].isdigit() or "Las Palmas" not in f["local"] or not f["fecha"]:
                continue
            filas.append(dict(temporada=t, fecha_ficha=f["fecha"], hora_ficha=f["hora"],
                              jornada_ficha=int(f["ronda"]), rival_texto=f["visitante"],
                              gf=f["gl"], gc=f["gv"], estadio=f["estadio"],
                              asistencia=f["asistencia"], revision=str(art["revision"]), local_id=yo))
    return pd.DataFrame(filas)


def _plantillas_ud() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Jugadores y su presencia en la plantilla del primer equipo, temporada a temporada."""
    ficha = json.loads((BRONZE / "wikidata" / "jugadores_ud.json").read_text(encoding="utf-8"))
    jugadores, plantillas = {}, []
    for archivo in sorted((BRONZE / "wikipedia" / "ud").glob("*.json")):
        if int(archivo.stem[:4]) < 2014:   # 2002-03 enlaza a páginas de nombres de pila, no a jugadores
            continue
        art = _articulo("ud", archivo)
        for titulo in parseo.wikipedia_plantilla(art["wikitexto"]):
            d = ficha.get(titulo, {})
            clave = d.get("wikidata") or f"sin-ficha:{titulo}"
            jugadores.setdefault(clave, dict(
                jugador_id=clave, nombre=titulo.split(" (")[0], nacimiento=d.get("nacimiento"),
                lugar_nacimiento=d.get("lugar"), nacido_en_canarias=d.get("en_canarias")))
            plantillas.append(dict(temporada=int(archivo.stem[:4]), jugador_id=clave,
                                   revision=str(art["revision"])))
    j = pd.DataFrame(jugadores.values())
    j["nacido_en_canarias"] = j.nacido_en_canarias.astype("boolean")
    return j, pd.DataFrame(plantillas).drop_duplicates(["temporada", "jugador_id"])


def _enlazar_asistencia(fichas: pd.DataFrame, p: pd.DataFrame) -> pd.DataFrame:
    """Une cada ficha a su partido por temporada y jornada, y exige el mismo marcador."""
    casa = p.loc[(p.local_id == CONFIG["general"]["equipo_futbol"]) & p.jornada.notna(),
                 ["partido_id", "temporada", "jornada", "fecha", "hora", "pl", "pv"]]
    a = fichas.merge(casa, left_on=["temporada", "jornada_ficha"],
                     right_on=["temporada", "jornada"], how="left")
    a["marcador_coincide"] = (a.gf == a.pl) & (a.gc == a.pv)
    a["puerta_cerrada"] = a.asistencia == 0
    # La ficha trae a veces la fecha provisional o la hora canaria: mandan las de openfootball.
    a["fecha_distinta"] = a.fecha.notna() & (a.fecha != a.fecha_ficha)
    return a.drop(columns=["jornada", "pl", "pv"])


def _corregir(p: pd.DataFrame) -> pd.DataFrame:
    """Aplica config/correcciones.csv. Falla si el original ya no es el que se corrigió."""
    p["corregido"] = False
    for c in pd.read_csv(RAIZ / "config" / "correcciones.csv").itertuples():
        fila = p.partido_id == c.partido_id
        if fila.sum() != 1 or tuple(p.loc[fila, ["pl", "pv"]].iloc[0]) != (c.pl_original, c.pv_original):
            raise ValueError(f"La corrección de {c.partido_id} ya no encaja con el original: revísala")
        p.loc[fila, ["pl", "pv", "corregido"]] = [c.pl, c.pv, True]
    p["corregido"] = p.corregido.astype(bool)
    p.loc[p.corregido, "fuente_marcador"] = "config/correcciones.csv"
    return p


def construir_silver() -> dict[str, pd.DataFrame]:
    traducir = _traductor()
    wiki, clasif = _de_wikipedia(traducir)
    of = _de_openfootball(traducir)
    if of.partido_id.duplicated().any():
        raise ValueError("openfootball repite partidos")

    p = wiki.merge(of, on="partido_id", how="left", validate="one_to_one", indicator=True)
    sobran = set(of.partido_id) - set(wiki.partido_id)
    if sobran:
        raise ValueError(f"{len(sobran)} partidos de openfootball no casan: {sorted(sobran)[:4]}")
    ambos = p.pl.notna() & p.pl_of.notna()
    distinto = ambos & ((p.pl != p.pl_of) | (p.pv != p.pv_of))
    discrepancias = p.loc[distinto, ["partido_id", "competicion_id", "temporada", "fecha",
                                     "pl", "pv", "pl_of", "pv_of"]]
    # Wikipedia manda: es la única con cobertura completa. Las diferencias quedan en su tabla.
    p["fuente_marcador"] = "wikipedia-en"
    p.loc[p.pl.isna() & p.pl_of.notna(), "fuente_marcador"] = "openfootball"
    p.loc[p.pl.isna() & p.pl_of.isna(), "fuente_marcador"] = None
    p["contrastado"] = ambos & ~distinto
    p["pl"], p["pv"] = p.pl.fillna(p.pl_of), p.pv.fillna(p.pv_of)
    p = _corregir(p)
    p["adjudicado"] = p.adjudicado.fillna(False).astype(bool)
    # Sin marcador en openfootball, la fecha es la prevista en el calendario, no la jugada.
    p["fecha_confirmada"] = p.fecha.notna() & p.pl_of.notna()
    p["fuente_fecha"] = p.fecha.notna().map({True: "openfootball", False: None})
    for c in ("pl", "pv", "pl_desc", "pv_desc", "jornada"):
        p[c] = p[c].astype("Int64")
    p = p.drop(columns=["_merge", "pl_of", "pv_of"])

    eq = equipos()[["equipo_id", "deporte", "nombre"]].drop_duplicates()
    tablas = dict(equipos=eq, partidos=p, clasificacion_publicada=clasif,
                  discrepancias=discrepancias, asistencia_ud=_enlazar_asistencia(_asistencia_ud(), p))
    tablas["jugadores_ud"], tablas["plantillas_ud"] = _plantillas_ud()
    granca = _articulo("granca", BRONZE / "wikipedia" / "granca" / "2015-16.json")
    tablas["medias_granca"] = pd.DataFrame(parseo.wikipedia_medias_acb(granca["wikitexto"])).assign(
        temporada=2015, competicion_id="acb", revision=str(granca["revision"]))
    return tablas


def guardar(tablas: dict[str, pd.DataFrame]) -> None:
    SILVER.mkdir(parents=True, exist_ok=True)
    for nombre, tabla in tablas.items():
        tabla.to_parquet(SILVER / f"{nombre}.parquet", index=False)
        log.info("silver.%s: %s filas", nombre, len(tabla))
