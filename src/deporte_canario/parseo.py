"""De los originales a filas. Sin corregir datos: lo que no se entiende se cuenta y se avisa."""
import re
from datetime import date

MESES = {m: i for i, m in enumerate(
    "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}
_FECHA = re.compile(r"^\s*(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+([A-Z][a-z]{2})\s+(\d{1,2})(?:\s+(\d{4}))?\s*$")
_JORNADA = re.compile(r"^▪\s*(?:Matchday\s+|Regular Season - )?(\d+)(?:\. Round)?\s*$")
_HORA = re.compile(r"^\s*(\d{1,2}[:.]\d{2})(?:\s+UTC[+-]\d+)?\s+(.*)$")
_MARCADOR = r"(?P<gl>\d+)-(?P<gv>\d+)(?:\s+\((?P<dl>\d+)-(?P<dv>\d+)\))?"
_CON_V = re.compile(rf"^(?P<l>.+?)\s+v\s+(?P<v>.+?)(?:\s{{2,}}{_MARCADOR})?\s*(?P<nota>\[.*\])?$")
_SIN_V = re.compile(rf"^(?P<l>.+?)\s{{2,}}{_MARCADOR}\s{{2,}}(?P<v>.+?)\s*(?P<nota>\[.*\])?$")


def _entero(x):
    return None if x is None else int(x)


def openfootball(texto: str, temporada: int) -> tuple[list[dict], list[str]]:
    """Devuelve (partidos, líneas no reconocidas)."""
    filas, raras = [], []
    jornada = fecha = hora = None
    for linea in texto.splitlines():
        if not linea.strip() or linea.lstrip().startswith(("#", "=")):
            continue
        if m := _JORNADA.match(linea):
            jornada, fecha, hora = int(m[1]), None, None
            continue
        if m := _FECHA.match(linea):
            mes = MESES[m[1]]
            # Sin año escrito: de julio a diciembre es el primero de la temporada. La
            # 2019-20 acabó en agosto por la pandemia; ahí manda la jornada.
            tardia = temporada == 2019 and mes in (7, 8) and (jornada or 0) > 20
            anio = int(m[3]) if m[3] else temporada + (mes < 7 or tardia)
            fecha, hora = date(anio, mes, int(m[2])), None
            continue
        resto = linea.strip()
        if m := _HORA.match(linea):
            hora, resto = m[1].replace(".", ":").zfill(5), m[2].strip()
        m = _CON_V.match(resto) or _SIN_V.match(resto)
        if not m or fecha is None:
            raras.append(linea.strip())
            continue
        numeros = [_entero(m[g]) for g in ("gl", "gv", "dl", "dv")]
        filas.append(dict(jornada=jornada, fecha=fecha, hora=hora, local=m["l"].strip(),
                          visitante=m["v"].strip(), gl=numeros[0], gv=numeros[1],
                          gl_desc=numeros[2], gv_desc=numeros[3],
                          adjudicado="[awarded]" in (m["nota"] or "")))
    return filas, raras


_CELDA = re.compile(r"\|\s*match_([^\W_]+)_([^\W_]+)\s*=([^\n]*)")
_NOMBRE = re.compile(r"\|\s*name_([^\W_]+)\s*=([^\n]*)")
_GOLES = re.compile(r"(\d+)\s*(?:[–−—-]|&ndash;|&minus;|\{\{ndash\}\})\s*(\d+)")


def _limpio(v: str) -> str:
    v = re.sub(r"<!--.*?-->|<ref.*?(?:/>|</ref>)", "", v)
    return v.strip()


def _enlace(v: str) -> str:
    """Artículo enlazado: identifica al club mejor que el texto visible."""
    m = re.search(r"\[\[([^|\]#]+)", v)
    return (m[1] if m else re.sub(r"[{}\[\]']|nowrap\|", "", v)).strip()


def wikipedia_matriz(texto: str) -> tuple[list[dict], list[str]]:
    nombres = {c: _enlace(_limpio(v)) for c, v in _NOMBRE.findall(texto)}
    filas, raras = [], []
    for loc, vis, valor in _CELDA.findall(texto):
        # Un parámetro puede compartir línea con el siguiente.
        valor = re.sub(r"\[\[[^|\]]*\|([^\]]*)\]\]", r"\1", _limpio(valor)).split("|")[0].strip()
        if loc == vis or loc not in nombres or vis not in nombres:
            raras.append(f"{loc}_{vis}={valor}")
            continue
        m = _GOLES.search(valor)
        if valor and not m:
            raras.append(f"{loc}_{vis}={valor}")
        filas.append(dict(local=nombres[loc], visitante=nombres[vis],
                          gl=int(m[1]) if m else None, gv=int(m[2]) if m else None))
    return filas, raras


def wikipedia_clasificacion(texto: str) -> list[dict]:
    """Clasificación publicada en el artículo. Sirve de control de la calculada."""
    nombres = {c: _enlace(_limpio(v)) for c, v in _NOMBRE.findall(texto)}
    orden = re.search(r"\|\s*team_order\s*=([^\n]*)", texto)
    puesto = {}
    if orden:
        puesto = {c.strip(): i for i, c in enumerate(_limpio(orden[1]).split(","), 1)}
    else:  # formato antiguo: |team1=ALA|team2=ALB…
        # La primera lista es la clasificación; la segunda, la tabla de resultados.
        for n, c in re.findall(r"\|\s*team(\d+)\s*=\s*([^\W_]+)", texto):
            puesto.setdefault(c, int(n))
    filas = []
    for cod, nombre in nombres.items():
        v = {}
        for campo in ("win", "draw", "loss", "gf", "ga", "adjust_points"):
            nombre_campo = {"gf": "(?:gf|pf)", "ga": "(?:ga|pa)"}.get(campo, campo)   # pf, pa: baloncesto
            m = re.search(rf"\|\s*{nombre_campo}_{cod}\s*=\s*([+−-]?\d+)", texto)
            v[campo] = int(m[1].replace("−", "-")) if m else None
        if v["win"] is None:
            continue
        filas.append(dict(equipo=nombre, puesto=puesto.get(cod), g=v["win"], e=v["draw"], p=v["loss"],
                          gf=v["gf"], gc=v["ga"], ajuste_puntos=v["adjust_points"] or 0))
    return filas


def _fecha_ficha(v: str) -> date | None:
    if m := re.search(r"(\d{4})\|(\d{1,2})\|(\d{1,2})", v):
        return date(int(m[1]), int(m[2]), int(m[3]))
    if m := re.search(r"(\d{1,2})\s+([A-Z][a-z]{2})[a-z]*\s+(\d{4})", v):
        return date(int(m[3]), MESES[m[2]], int(m[1]))
    return None


def wikipedia_fichas(texto: str) -> list[dict]:
    """Fichas de partido de fútbol («football box»): solo los campos con valor propio."""
    filas = []
    for ficha in re.findall(r"(?is)\{\{\s*football ?box.*?\n\}\}", texto):
        campo = {k.lower(): _limpio(v) for k, v in re.findall(r"\|\s*(\w+)\s*=([^\n]*)", ficha)}
        fecha = _fecha_ficha(campo.get("date", ""))
        g = _GOLES.search(campo.get("score", ""))
        h = re.search(r"\b(\d{1,2}):(\d{2})\b", campo.get("time", ""))
        a = re.match(r"\s*(\d{1,3}(?:[.,]\d{3})+|\d+)", campo.get("attendance", ""))
        filas.append(dict(
            ronda=campo.get("round", ""),
            fecha=fecha,
            hora=f"{int(h[1]):02d}:{h[2]}" if h else None,
            local=re.sub(r"\[\[[^|\]]*\|([^\]]*)\]\]|\[\[([^\]]*)\]\]", r"\1\2", campo.get("team1", "")),
            visitante=re.sub(r"\[\[[^|\]]*\|([^\]]*)\]\]|\[\[([^\]]*)\]\]", r"\1\2", campo.get("team2", "")),
            gl=int(g[1]) if g else None, gv=int(g[2]) if g else None,
            estadio=re.sub(r"[\[\]]", "", campo.get("stadium", "").split("|")[0]),
            asistencia=int(re.sub(r"\D", "", a[1])) if a else None))
    return filas


_SECCIONES_PLANTILLA = ("first-team squad", "first team squad", "first team", "squad", "players",
                        "appearances and goals", "squad statistics", "statistics", "overall")


def wikipedia_plantilla(texto: str) -> list[str]:
    """Artículos enlazados en la plantilla del primer equipo. Excluye filial y cedidos."""
    trozos = re.split(r"\n(=+)\s*([^=\n]+?)\s*\1[^\n]*", "\n" + texto)
    secciones = list(zip(trozos[2::3], trozos[3::3], strict=True))
    for patron in (r"(?i)\{\{\s*(?:e?fs player|football squad player|extended football squad player)\b(.*)",
                   r'(?m)^\|.*?align="left"\s*\|(.*)$'):
        for titulo, cuerpo in secciones:
            if titulo.strip().lower() not in _SECCIONES_PLANTILLA:
                continue
            enlaces = []
            for fila in re.findall(patron, cuerpo):
                fila = re.sub(r"\{\{[^{}]*\}\}", "", fila)
                m = re.search(r"name\s*=\s*[^\[|]*\[\[([^|\]#]+)", fila) or re.search(r"\[\[([^|\]#:]+)", fila)
                if m:
                    enlaces.append(m[1].strip())
            if len(enlaces) >= 15:
                return list(dict.fromkeys(enlaces))
    return []


_ESTADISTICAS = ["partidos", "titular", "minutos", "pct_tiros", "pct_triples", "pct_libres", "rebotes",
                 "asistencias", "robos", "tapones", "puntos", "valoracion"]


def wikipedia_medias_acb(texto: str) -> list[dict]:
    """Medias por partido de cada jugador en la liga ACB (sección Statistics > Liga ACB)."""
    estad = texto[texto.index("==Statistics=="):]
    tabla = estad[estad.index("===Liga ACB==="):]
    tabla = tabla[:tabla.index("\n|}")]
    filas = []
    for trozo in tabla.split("\n|-")[2:]:
        nombre = re.search(r"\{\{sortname\|([^|}]+)\|([^|}]+)", trozo) or re.search(r"\[\[(?:[^|\]]*\|)?([^\]]+)()\]\]", trozo)
        celdas = trozo.strip().split("\n")[-1].lstrip("| ").split("||")
        if not nombre or len(celdas) != len(_ESTADISTICAS):
            continue
        v = [re.sub(r"[^\d.\-−]", "", c).replace("−", "-") for c in celdas]
        filas.append(dict(jugador=f"{nombre[1]} {nombre[2]}".strip(),
                          **{k: float(x) if x not in ("", "-") else None for k, x in zip(_ESTADISTICAS, v, strict=True)}))
    return filas
