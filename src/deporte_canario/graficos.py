"""Gráficos 1080×1350 para HBTDATA. Requiere Playwright: pip install -e .[graficos]"""
import base64
import json
from pathlib import Path

from .config import RAIZ
from .web import fecha, n

OCRE, OSCURO, SUAVE, GRIS, AZUL = "#C46E14", "#0A3440", "#4C6870", "#A9B4B5", "#0080A0"
SALIDA = RAIZ / "reports" / "graficos"
W, H = 960, 720


def _t(x, y, s, tam=24, color=SUAVE, ancla="middle", peso=400):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{tam}" fill="{color}" text-anchor="{ancla}" font-weight="{peso}">{s}</text>'


def _barra(x, y, a, h, color):
    r = min(4, h)
    return (f'<path fill="{color}" d="M{x},{y + h}V{y + r}Q{x},{y} {x + r},{y}H{x + a - r}'
            f'Q{x + a},{y} {x + a},{y + r}V{y + h}Z"/>') if h > 0 else ""


def _columnas(d, maximo, ancho=52):
    """d: [(etiqueta, valor, color, texto)]"""
    p, s = W / len(d), f'<line x1="0" x2="{W}" y1="{H - 50}" y2="{H - 50}" stroke="#CFC7B8" stroke-width="2"/>'
    for i, (e, v, c, t) in enumerate(d):
        x, h = i * p + (p - ancho) / 2, v / maximo * (H - 110)
        s += _barra(x, H - 50 - h, ancho, h, c) + _t(x + ancho / 2, H - 14, e, 22)
        if t:
            s += _t(x + ancho / 2, H - 64 - h, t, 28, OSCURO, peso=600)
    return s


def _mancuernas(d, maximo, a, b):
    """d: [(etiqueta, valor_a, valor_b, resaltar)]"""
    paso, l, s = (H - 70) / len(d), 130, ""
    x = lambda v: l + v / maximo * (W - l - 40)
    for v in range(0, int(maximo) + 1, 20):
        s += f'<line x1="{x(v)}" x2="{x(v)}" y1="44" y2="{H - 34}" stroke="#DDD6C9" stroke-width="1.5"/>' + _t(x(v), H - 4, f"{v} %", 22)
    s += f'<circle cx="{l + 10}" cy="14" r="10" fill="{OCRE}"/>' + _t(l + 30, 22, a, 24, OSCURO, "start")
    s += f'<circle cx="{l + 190}" cy="14" r="10" fill="{AZUL}"/>' + _t(l + 210, 22, b, 24, OSCURO, "start")
    for i, (e, va, vb, r) in enumerate(d):
        y = 44 + paso * (i + .5)
        if r:
            s += f'<rect x="-14" y="{y - paso / 2 + 2}" width="{W + 14}" height="{paso - 4}" fill="#F0A840" opacity=".22" rx="4"/>'
        s += _t(0, y + 8, e, 24, OSCURO if r else SUAVE, "start", 600 if r else 400)
        s += f'<line x1="{x(va)}" x2="{x(vb)}" y1="{y}" y2="{y}" stroke="{GRIS}" stroke-width="4"/>'
        for v, c in ((vb, AZUL), (va, OCRE)):
            s += f'<circle cx="{x(v)}" cy="{y}" r="11" fill="{c}" stroke="#F7F3EC" stroke-width="3"/>'
    return s


def _derbi(x):
    """Camisetas con el balance arriba y una columna por partido debajo."""
    d = [p["mios"] - p["suyos"] for p in x]
    v, e, p_ = sum(q > 0 for q in d), sum(q == 0 for q in d), sum(q < 0 for q in d)
    foto = lambda n: "data:image/svg+xml;base64," + base64.b64encode((RAIZ / "web/img/camisetas" / f"{n}.svg").read_bytes()).decode()
    s = f'<image href="{foto("las-palmas")}" x="60" y="-10" width="190" height="190"/><image href="{foto("tenerife")}" x="710" y="-10" width="190" height="190"/>'
    for cx, num, t in ((155, v, "victorias de la UD"), (480, e, "empates"), (805, p_, "victorias del Tenerife")):
        s += _t(cx, 262, num, 92, OSCURO, peso=600) + _t(cx, 302, t, 26)
    c, k, a = 505, 48, W / len(d)
    for q in (-3, -2, -1, 0, 1, 2, 3):
        s += f'<line x1="0" x2="{W}" y1="{c - q * k}" y2="{c - q * k}" stroke="{GRIS if q == 0 else "#DDD6C9"}" stroke-width="{2.5 if q == 0 else 1.5}"/>'
    ant = None
    for i, (q, p) in enumerate(zip(d, x)):
        cx = a * i + 4
        if q > 0:
            s += _barra(cx, c - q * k, a - 8, q * k, OCRE)
        elif q < 0:
            s += f'<g transform="translate(0 {2 * c}) scale(1 -1)">{_barra(cx, c + q * k, a - 8, -q * k, AZUL)}</g>'
        else:
            s += f'<circle cx="{cx + a / 2 - 4}" cy="{c}" r="9" fill="{GRIS}" stroke="#F7F3EC" stroke-width="3"/>'
        if p["etiqueta"] != ant and i % 4 == 0:
            s += _t(cx, 690, p["etiqueta"][2:], 21, ancla="start")
        ant = p["etiqueta"]
    return s


def _html(titulo, sub, svg, nota, fuente):
    b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
    fuentes = "".join(f'@font-face{{font-family:Poppins;font-weight:{w};src:url(data:font/woff2;base64,'
                      f'{b64(RAIZ / "web" / "fuentes" / f"poppins-latin-{w}-normal.woff2")})}}' for w in (400, 600))
    logo = b64(RAIZ / "reports" / "plantilla" / "logo_azul.png")
    return f"""<!DOCTYPE html><html lang="es"><meta charset="utf-8"><style>{fuentes}
*{{box-sizing:border-box;margin:0}}body{{width:1080px;height:1350px;background:#F7F3EC;color:{OSCURO};font-family:Poppins;padding:64px 60px 48px;display:flex;flex-direction:column}}
h1{{font-size:56px;line-height:1.12;letter-spacing:-.02em;font-weight:600;max-width:880px;text-wrap:balance}}.sub{{font-size:28px;line-height:1.4;color:{SUAVE};margin:18px 0 34px}}
svg{{width:960px;height:720px;overflow:visible;font-family:Poppins}}.nota{{font-size:24px;line-height:1.4;margin-top:26px}}
.pie{{margin-top:auto;display:flex;justify-content:space-between;align-items:flex-end;gap:40px;font-size:20px;line-height:1.4;color:{SUAVE}}}.pie img{{height:52px}}</style>
<h1>{titulo}</h1><p class="sub">{sub}</p><svg viewBox="0 0 {W} {H}">{svg}</svg><p class="nota">{nota}</p>
<div class="pie"><span>{fuente}</span><img src="data:image/png;base64,{logo}" alt="HBTDATA"></div></html>"""


def piezas(d: dict) -> dict[str, str]:
    f, ff = fecha(d["meta"]["datos_segunda"]), fecha(d["meta"]["datos_feb"])
    corta = lambda e: e[2:]
    can, wk = d["canarios"], "Wikipedia (CC BY-SA 4.0)"
    acb = [t for t in d["granca"] if t["comp"] == "acb"]
    ult = acb[-1]
    antes = 100 * sum(t["casa_v"] for t in acb[:-1]) / sum(t["casa_pj"] for t in acb[:-1])
    pri = [t for t in d["ud"] if t["comp"] == "primera"]
    v, pj = sum(t["fuera_v"] for t in pri), sum(t["fuera_pj"] for t in pri)
    media = 100 * d["fuera_liga"]
    p = next(x for x in d["proyeccion"] if x["equipo_id"] == "las-palmas")
    pos = d["distribucion"]["las-palmas"]["puesto"]
    mitad = [u for u in d["validacion"]["ud"] if u["corte"] == 19]
    fallo = sum(abs(u["puntos_modelo"] - u["puntos_reales"]) for u in mitad) / len(mitad)

    fuera = _columnas([(corta(t["etiqueta"]), t["fuera_pct"], OCRE, f'{t["fuera_v"]} de {t["fuera_pj"]}') for t in pri], 40, 64)
    baja = 100 * d["fuera_mitad_baja"]
    y = H - 50 - media / 40 * (H - 110)
    fuera += (f'<line x1="0" x2="{W}" y1="{y}" y2="{y}" stroke="{SUAVE}" stroke-width="3" stroke-dasharray="12 8"/>'
              + _t(W, y - 14, f"Media de los demás equipos: {n(media)} %", 24, OSCURO, "end", 600))

    color = lambda q: OCRE if q <= 2 else "#F0A840" if q <= 6 else OSCURO if q >= 19 else GRIS
    puesto = _columnas([(str(q) if q % 2 == 0 or q == 1 else "", 100 * r, color(q), f"{n(100 * r)} %" if r == max(z for _, z in pos) else "") for q, r in pos], 100 * max(r for _, r in pos) * 1.12, 32)
    for i, (c, t) in enumerate(((OCRE, "Ascenso directo"), ("#F0A840", "Playoff"), (GRIS, "Sigue en Segunda"), (OSCURO, "Descenso"))):
        yy = 30 + i * 38
        puesto += f'<rect x="650" y="{yy - 18}" width="22" height="22" rx="3" fill="{c}"/>' + _t(684, yy + 2, t, 24, OSCURO, "start")

    paso, cruces = W / len(mitad), ""
    yy = lambda q: H - 60 - (q - 20) / 60 * (H - 130)
    for q in (20, 40, 60, 80):
        cruces += f'<line x1="50" x2="{W}" y1="{yy(q)}" y2="{yy(q)}" stroke="#DDD6C9" stroke-width="1.5"/>' + _t(36, yy(q) + 8, q, 22, ancla="end")
    cruces += (f'<circle cx="70" cy="10" r="11" fill="{OCRE}"/>' + _t(92, 18, "Puntos reales", 24, OSCURO, "start")
               + f'<circle cx="330" cy="10" r="11" fill="{AZUL}"/>' + _t(352, 18, "Lo que previó", 24, OSCURO, "start"))
    for i, u in enumerate(mitad):
        x, a, b = 50 + (W - 50) / len(mitad) * (i + .5), yy(u["puntos_reales"]), yy(u["puntos_modelo"])
        cruces += f'<line x1="{x}" x2="{x}" y1="{a}" y2="{b}" stroke="{GRIS}" stroke-width="5"/>'
        cruces += f'<circle cx="{x}" cy="{b}" r="13" fill="{AZUL}" stroke="#F7F3EC" stroke-width="3"/><circle cx="{x}" cy="{a}" r="13" fill="{OCRE}" stroke="#F7F3EC" stroke-width="3"/>'
        cruces += _t(x, H - 14, f'{u["temporada"] % 100}-{(u["temporada"] + 1) % 100}', 22)

    cadena = f"Fuente: {wk} y openfootball (CC0). Cálculo propio.<br>Datos al {f}."
    return {
        "0-derbi-canario": _html(
            "El derbi canario está casi en tablas",
            f'Los {len(d["derbi"]["futbol"])} UD Las Palmas–Tenerife de liga desde {d["derbi"]["futbol"][0]["etiqueta"]}', _derbi(d["derbi"]["futbol"]),
            "Cada columna es un partido y su altura, la diferencia de goles: hacia arriba gana la UD y hacia abajo, el Tenerife. Sin copas ni playoff.",
            cadena),
        "1-nacidos-en-canarias": _html(
            f'La UD pasó del {n(can[0]["pct"])} % al {n(can[-1]["pct"])} % de jugadores nacidos en Canarias',
            "Porcentaje de la plantilla del primer equipo nacida en Canarias, por temporada",
            _columnas([(corta(c["etiqueta"]), c["pct"], OCRE, f'{n(c["pct"])} %') for c in can], 80),
            "Cuenta jugadores en plantilla, no minutos. No hay datos de la 18-19 ni de las dos últimas temporadas.",
            f"Fuente: {wk} y Wikidata (CC0). Cálculo propio.<br>Consulta: {f}."),
        "2-granca-en-casa": _html(
            "El año que el Granca dejó de ganar en casa",
            "Porcentaje de partidos ganados en liga regular de la ACB, en casa y fuera",
            _mancuernas([(corta(t["etiqueta"]), t["casa_pct"], t["fuera_pct"], t is ult) for t in acb], 100, "En casa", "Fuera"),
            f'Ganaba en casa el {n(antes)} % de los partidos. En la temporada del descenso ganó {ult["casa_v"]} de {ult["casa_pj"]}, igual que fuera. La 19-20 se suspendió.',
            f"Fuente: {wk}. Cálculo propio.<br>Datos al {ff}."),
        "3-ud-fuera-en-primera": _html(
            f"En Primera, la UD ganó {v} de {pj} partidos fuera",
            "Porcentaje de salidas ganadas en cada temporada en Primera desde 2000-01", fuera,
            f"Es el {n(100 * v / pj)} %. Es lo habitual en su zona de la tabla: los equipos que acabaron del 11.º para abajo en esas temporadas ganaron el {n(baja)} %.",
            f"Fuente: {wk}. Cálculo propio.<br>Datos al {f}."),
        "4-donde-acabara-la-ud": _html(
            f'¿Sube la UD? Pasa en {n(100 * p["p_ascenso"])} de cada 100 simulaciones',
            "Probabilidad de acabar la liga regular en cada puesto, del 1.º al 22.º", puesto,
            f'Es una estimación con {d["meta"]["jugados"]} partidos jugados y caduca con la próxima jornada. Entre 7.º y 18.º acaba en {n(100 * sum(r for q, r in pos if 7 <= q <= 18))} de cada 100.',
            cadena),
        "5-cuanto-falla-el-modelo": _html(
            f"Nuestro modelo falla {n(fallo)} puntos de media con la UD",
            "Puntos finales que daba tras la jornada 19 y puntos que sumó de verdad", cruces,
            "En sus dos años en Primera la vio bastante mejor de lo que acabó. Cada previsión usa solo lo que se sabía ese día.",
            cadena),
    }


def generar() -> None:
    from playwright.sync_api import sync_playwright
    texto = (RAIZ / "web" / "datos.js").read_text(encoding="utf-8")
    d = json.loads(texto[len("window.DATOS="):].rstrip().rstrip(";"))
    SALIDA.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        nav = p.chromium.launch()
        pag = nav.new_page(viewport={"width": 1080, "height": 1350})
        for nombre, html in piezas(d).items():
            pag.set_content(html)
            pag.evaluate("document.fonts.ready")
            if pag.evaluate("document.documentElement.scrollHeight") > 1350:
                raise RuntimeError(f"{nombre} no cabe en 1350 px")
            pag.screenshot(path=str(Path(SALIDA) / f"{nombre}.png"))
        nav.close()


if __name__ == "__main__":
    generar()
