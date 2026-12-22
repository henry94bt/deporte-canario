"""Capa bronze: descarga los originales sin modificarlos y anota su procedencia.

Es idempotente: openfootball va fijado a un commit y Wikipedia a un número de revisión.
Solo la temporada en curso se vuelve a pedir, y solo con `actualizar=True`.
"""
import csv
import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from .config import BRONZE, CONFIG, RAIZ, etiqueta, log

AGENTE = {"User-Agent": "deporte-canario/0.1 (analisis reproducible; pocas peticiones)"}
REVISIONES = RAIZ / "config" / "wikipedia_revisiones.csv"
MANIFIESTO = BRONZE / "manifiesto.csv"
CAMPOS = ["archivo", "fuente", "url", "version", "licencia", "extraido_utc", "sha256"]


def _pedir(url: str, intentos: int = 4) -> bytes:
    for n in range(intentos):
        try:
            peticion = urllib.request.Request(url, headers=AGENTE)
            with urllib.request.urlopen(peticion, timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503) or n == intentos - 1:
                raise
            espera = int(e.headers.get("Retry-After") or 5 * 2**n)
            log.warning("HTTP %s, espero %s s", e.code, espera)
            time.sleep(min(espera, 60))
        except urllib.error.URLError:
            if n == intentos - 1:
                raise
            time.sleep(2**n)
    raise RuntimeError("inalcanzable")


def _leer_csv(ruta):
    if not ruta.exists():
        return []
    with ruta.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _escribir_csv(ruta, campos, filas):
    with ruta.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, campos, lineterminator="\n")
        w.writeheader()
        w.writerows(filas)


class Manifiesto:
    def __init__(self):
        self.filas = {f["archivo"]: f for f in _leer_csv(MANIFIESTO)}

    def guardar(self, ruta, contenido: bytes, **meta) -> bool:
        """Escribe solo si el contenido es nuevo. Devuelve True si cambió."""
        clave = ruta.relative_to(BRONZE).as_posix()
        huella = hashlib.sha256(contenido).hexdigest()
        if ruta.exists() and self.filas.get(clave, {}).get("sha256") == huella:
            return False
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_bytes(contenido)
        ahora = datetime.now(timezone.utc).isoformat(timespec="seconds")
        self.filas[clave] = dict(archivo=clave, extraido_utc=ahora, sha256=huella, **meta)
        return True

    def cerrar(self):
        _escribir_csv(MANIFIESTO, CAMPOS, [self.filas[k] for k in sorted(self.filas)])


def ingerir_openfootball(m: Manifiesto) -> int:
    c = CONFIG["openfootball"]
    nuevos = 0
    for t in range(c["primera_temporada"], c["ultima_temporada"] + 1):
        for archivo in ("1-liga.txt", "2-liga2.txt"):
            ruta = BRONZE / "openfootball" / etiqueta(t) / archivo
            clave = ruta.relative_to(BRONZE).as_posix()
            if ruta.exists() and m.filas.get(clave, {}).get("version") == c["commit"]:
                continue
            url = (f"https://raw.githubusercontent.com/{c['repositorio']}/"
                   f"{c['commit']}/{etiqueta(t)}/{archivo}")
            nuevos += m.guardar(ruta, _pedir(url), fuente="openfootball", url=url,
                                version=c["commit"], licencia="CC0-1.0")
    return nuevos


def titulos() -> dict[str, tuple[int, str]]:
    """Artículos que se usan: título -> (temporada, tipo)."""
    c, actual = CONFIG["wikipedia"], CONFIG["general"]["temporada_actual"]
    salida = {}
    for t in range(c["primera_temporada"], actual + 1):
        largo = "1999–2000" if t == 1999 else f"{t}–{(t + 1) % 100:02d}"
        salida[f"{largo} La Liga"] = (t, "primera")
        salida[f"{largo} Segunda División"] = (t, "segunda")
        salida[f"{largo} UD Las Palmas season"] = (t, "ud")
        # En estas temporadas la clasificación vive en una plantilla aparte.
        if t >= 2021:
            salida[f"Template:{largo} La Liga table"] = (t, "tabla-primera")
        if 2017 <= t <= 2022:
            salida[f"Template:{largo} Segunda División table"] = (t, "tabla-segunda")
        if t >= 2014:
            salida[f"{largo} ACB season"] = (t, "acb")
    salida["2026–27 Primera FEB"] = (2026, "primera-feb")
    salida["2015–16 CB Gran Canaria season"] = (2015, "granca")
    return salida


def ingerir_wikipedia(m: Manifiesto, actualizar: bool = False) -> int:
    c, actual = CONFIG["wikipedia"], CONFIG["general"]["temporada_actual"]
    api = f"https://{c['idioma']}.wikipedia.org/w/api.php?"
    fijadas = {f["titulo"]: f for f in _leer_csv(REVISIONES)}
    por_revision, por_titulo = [], []
    for titulo, (t, tipo) in titulos().items():
        ruta = BRONZE / "wikipedia" / tipo / f"{etiqueta(t)}.json"
        fija = fijadas.get(titulo)
        if fija and fija["revision"] == "no existe":
            if not (actualizar and t == actual):
                continue
        if fija and not (actualizar and t == actual):
            if not ruta.exists():
                por_revision.append(fija["revision"])
        else:
            por_titulo.append(titulo)

    nuevos, primera = 0, True
    lotes = [("revids", por_revision), ("titles", por_titulo)]
    for parametro, elementos in lotes:
        for i in range(0, len(elementos), c["articulos_por_peticion"]):
            if not primera:
                time.sleep(c["pausa_segundos"])
            primera = False
            consulta = {
                "action": "query", "prop": "revisions", "rvprop": "ids|timestamp|content",
                "rvslots": "main", "format": "json", "formatversion": 2, "maxlag": 5,
                parametro: "|".join(elementos[i:i + c["articulos_por_peticion"]]),
            }
            respuesta = json.loads(_pedir(api + urllib.parse.urlencode(consulta)))
            if "query" not in respuesta:
                raise RuntimeError(f"Respuesta inesperada de Wikipedia: {respuesta}")
            for p in respuesta["query"]["pages"]:
                nuevos += _guardar_articulo(m, p, fijadas)
    _escribir_csv(REVISIONES, ["titulo", "revision", "fecha_revision"],
                  sorted(fijadas.values(), key=lambda f: f["titulo"]))
    return nuevos


def _guardar_articulo(m, pagina, fijadas) -> bool:
    titulo = pagina["title"]
    if pagina.get("missing"):
        fijadas[titulo] = dict(titulo=titulo, revision="no existe", fecha_revision="")
        return False
    r = pagina["revisions"][0]
    texto = r["slots"]["main"]["content"]
    t, tipo = titulos()[titulo]
    if texto.lstrip().upper().startswith("#REDIRECT"):
        log.warning("%s es una redirección, no se usa", titulo)
        fijadas[titulo] = dict(titulo=titulo, revision="no existe", fecha_revision="")
        return False
    fijadas[titulo] = dict(titulo=titulo, revision=str(r["revid"]), fecha_revision=r["timestamp"])
    contenido = json.dumps(
        dict(titulo=titulo, revision=r["revid"], fecha_revision=r["timestamp"], wikitexto=texto),
        ensure_ascii=False, indent=1).encode()
    url = f"https://en.wikipedia.org/w/index.php?oldid={r['revid']}"
    return m.guardar(BRONZE / "wikipedia" / tipo / f"{etiqueta(t)}.json", contenido,
                     fuente="wikipedia-en", url=url, version=str(r["revid"]), licencia="CC-BY-SA-4.0")


def ingerir(actualizar: bool = False) -> None:
    m = Manifiesto()
    try:
        log.info("openfootball: %s archivos nuevos", ingerir_openfootball(m))
        log.info("wikipedia: %s artículos nuevos", ingerir_wikipedia(m, actualizar))
    finally:
        m.cerrar()
