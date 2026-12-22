"""Cada archivo de sql/calidad devuelve las filas que incumplen una regla.

Las excepciones, una a una y con motivo, van en config/excepciones_calidad.csv. Una excepción
que deja de hacer falta también falla: así la lista no envejece. Las reglas de AVISO no paran.
"""
import csv

from .config import RAIZ, SQL, log

AVISO = {"10_temporada_en_curso_al_dia"}


class CalidadError(AssertionError):
    pass


def excepciones() -> dict[str, set[str]]:
    salida: dict[str, set[str]] = {}
    with (RAIZ / "config" / "excepciones_calidad.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            salida.setdefault(r["regla"], set()).add(r["clave"])
    return salida


def comprobar(con) -> dict[str, int]:
    admitidas, recuento, fallos = excepciones(), {}, []
    for archivo in sorted((SQL / "calidad").glob("*.sql")):
        regla = archivo.stem
        filas = con.execute(archivo.read_text(encoding="utf-8")).df()
        recuento[regla] = len(filas)
        if regla in AVISO:
            if len(filas):
                log.warning("%s:\n%s", regla, filas.to_string(index=False))
            continue
        previstas = admitidas.get(regla, set())
        if previstas:
            claves = set(filas.clave)
            if sobran := previstas - claves:
                fallos.append(f"{regla}: excepciones que ya no hacen falta: {sorted(sobran)}")
            filas = filas[~filas.clave.isin(previstas)]
        if len(filas):
            fallos.append(f"{regla}: {len(filas)} filas\n{filas.head(60).to_string()}")
    if fallos:
        raise CalidadError("\n\n".join(fallos))
    log.info("calidad: %s reglas correctas", len(recuento) - len(AVISO))
    return recuento
