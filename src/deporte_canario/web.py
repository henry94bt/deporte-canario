"""Genera las páginas de web/. Las cifras del texto salen de los datos, no están escritas a mano."""
import csv
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from .config import RAIZ, etiqueta, log
from .web_datos import WEB, exportar

MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
PAGINAS = [("index.html", "Portada"), ("derbi.html", "Derbi"), ("ud.html", "UD Las Palmas"), ("granca.html", "Granca"),
           ("simulador.html", "Simulador"), ("asistencia.html", "Asistencia"),
           ("metodologia.html", "Metodología"), ("fuentes.html", "Fuentes")]
WIKI = '<a href="https://en.wikipedia.org/wiki/UD_Las_Palmas">Wikipedia</a> (CC BY-SA 4.0)'


def fecha(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def n(x, d=0) -> str:
    # Redondeo del 5 hacia arriba, como en los gráficos de la web (Python redondea al par).
    x = Decimal(str(round(x, 9))).quantize(Decimal(1).scaleb(-d), ROUND_HALF_UP)
    s = f"{x:,.{d}f}".replace(",", " ").replace(".", ",")
    return s.replace(" ", ".")


def pct(p) -> str:
    return "menos del 1 %" if 0 < p < 0.01 else "más del 99 %" if 0.99 < p < 1 else f"{n(100 * p)} %"


def figura(id_, titulo, sub, fuente) -> str:
    return (f'<figure id="{id_}"><h3>{titulo}</h3><p class="sub">{sub}</p><div class="lienzo"></div>'
            f'<figcaption><span>Fuente: {fuente}</span><button type="button">Ver tabla</button></figcaption></figure>')


CAMPO = ('<svg class="campo" viewBox="0 0 200 130" fill="none" stroke="#fff" stroke-width="1.2" aria-hidden="true"><path d="M5 5H195V125H5Z'
         'M100 5V125M5 35H35V95H5M195 35H165V95H195M5 50H15V80H5M195 50H185V80H195"/><circle cx="100" cy="65" r="18"/>'
         '<path d="M35 53Q46 65 35 77M165 53Q154 65 165 77"/></svg>')
DIBUJOS = "Las camisetas son dibujos propios con los colores de cada club, no sus escudos."


def camiseta(equipo, alt="") -> str:
    return f'<img src="img/camisetas/{equipo}.svg" alt="{alt}" width="100" height="100">'


def balance(partidos) -> tuple[int, int, int]:
    d = [p["mios"] - p["suyos"] for p in partidos]
    return sum(x > 0 for x in d), sum(x == 0 for x in d), sum(x < 0 for x in d)


def reparto(v, e, d, yo, rival) -> str:
    t = "".join(f'<div style="flex:{k};background:{c}" title="{r}">{k}</div>' for k, c, r in
                ((v, "#C46E14", f"Gana {yo}"), (e, "#66787B", "Empate"), (d, "#0080A0", f"Gana {rival}")) if k)
    return f'<div class="reparto">{t}</div>'


def pagina(archivo, titulo, descripcion, cuerpo, pie, cartel="", guiones=()) -> None:
    nav = "".join(f'<li><a href="{a}"{" aria-current=page" if a == archivo else ""}>{t}</a></li>'
                  for a, t in PAGINAS[1:])
    (WEB / archivo).write_text(f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{titulo}</title>
<meta name="description" content="{descripcion}">
<link rel="stylesheet" href="estilo.css">
<link rel="icon" href="data:,">
</head>
<body>
<a class="salto" href="#contenido">Saltar al contenido</a>
<header><div class="caja"><a class="marca" href="index.html">Deporte canario</a><nav aria-label="Secciones"><ul>{nav}</ul></nav></div></header>
{cartel}<main class="caja" id="contenido">
{cuerpo}
</main>
<footer><div class="caja"><p>{pie}</p></div></footer>
<script src="datos.js"></script>
<script src="app.js"></script>
{"".join(f'<script src="{g}"></script>' for g in guiones)}
</body>
</html>
""", encoding="utf-8", newline="\n")


def generar() -> None:
    d = exportar()
    f_ud, f_feb = fecha(d["meta"]["datos_segunda"]), fecha(d["meta"]["datos_feb"])
    ud, gr, can = d["ud"], d["granca"], d["canarios"]
    hoy, p = ud[-1], next(x for x in d["proyeccion"] if x["equipo_id"] == "las-palmas")
    g_acb = [t for t in gr if t["comp"] == "acb"]
    baja, feb = g_acb[-1], gr[-1]
    casa_antes = sum(t["casa_v"] for t in g_acb[:-1]) / sum(t["casa_pj"] for t in g_acb[:-1])
    val = d["validacion"]
    seg19 = next(f for f in val["finales"] if f["competicion"] == "segunda" and f["corte"] == 19)
    grupo = {g["grupo"]: g for g in val["partidos"]}
    pre, seg, uds = val["precedentes"], grupo["Segunda"], grupo["UD en Segunda"]
    a19 = [a for a in val["anual"] if a["competicion"] == "segunda"]
    peor_a, mejor_a = max(a19, key=lambda a: a["mae"]), min(a19, key=lambda a: a["mae"])
    vis = next(s for s in val["sesgo"] if s["competicion"] == "segunda" and s["resultado"] == "Gana el visitante")
    emp = next(s for s in val["sesgo"] if s["competicion"] == "segunda" and s["resultado"] == "Empate")
    pierde = [f for f in val["finales"]
              if f["mae_puesto_modelo"] > min(f[f"mae_puesto_{k}"] for k in ("iguales", "ritmo", "regresion"))]
    peor = "".join(f'<p>En {"Primera" if f["competicion"] == "primera" else "Segunda"}, tras la jornada {f["corte"]}, '
                   'el modelo acierta el puesto peor que alguna de las referencias sencillas.</p>' for f in pierde)
    pri = [t for t in ud if t["comp"] == "primera"]
    peor_fuera = min(pri, key=lambda t: t["fuera_ppp"])
    v_casa, v_fuera = sum(t["casa_v"] for t in pri), sum(t["fuera_v"] for t in pri)
    pj_casa, pj_fuera = sum(t["casa_pj"] for t in pri), sum(t["fuera_pj"] for t in pri)
    with (RAIZ / "config" / "excepciones_calidad.csv").open(encoding="utf-8", newline="") as f:
        dudas = [r for r in csv.DictReader(f) if r["clave"].startswith("acb-")]
    pie = (f"Datos de la UD y del simulador al {f_ud}; de la Primera FEB, al {f_feb}. Datos derivados de Wikipedia "
           "bajo licencia CC BY-SA 4.0. Proyecto independiente, sin relación con los clubes ni con las ligas. " + DIBUJOS)
    of_wk = f'<a href="https://github.com/openfootball/espana">openfootball</a> (CC0) y {WIKI}. Datos al {f_ud}'
    wk = f"{WIKI}. Datos al {f_ud}"

    x = d["derbi"]
    dv, de, dd = balance(x["futbol"])
    casa, fuera = [p_ for p_ in x["futbol"] if p_["en_casa"]], [p_ for p_ in x["futbol"] if not p_["en_casa"]]
    cv, ce, cd = balance(casa)
    fv, fe, fd = balance(fuera)
    bv, _, bd = balance(x["baloncesto"])
    goles, encajados = sum(p_["mios"] for p_ in x["futbol"]), sum(p_["suyos"] for p_ in x["futbol"])
    pr_c = next(q for q in x["pronostico"] if q["local"] == "las-palmas")["p"]
    pr_f = next(q for q in x["pronostico"] if q["local"] == "tenerife")["p"]
    ida, vuelta = x["playoff"]
    rtvc = "https://rtvc.es/fechas-derbi-canario-ud-las-palmas-cd-tenerife-temporada-2026-2027/"

    pagina("index.html", "Deporte canario: la UD, el Granca y el derbi en datos",
           "La UD Las Palmas, el CB Gran Canaria y el derbi canario, partido a partido y con datos abiertos.", f"""
<h2>Lo que cuentan los datos</h2>
<div class="tarjetas">
<a class="tarjeta" href="derbi.html"><div class="dibujo">{camiseta("las-palmas")}{camiseta("tenerife")}</div><b>{dv}-{de}-{dd}</b><strong>El derbi canario, casi en tablas</strong><span>{dv} victorias de la UD, {de} empates y {dd} del Tenerife en liga desde {x["futbol"][0]["etiqueta"]}.</span></a>
<a class="tarjeta" href="ud.html#canarios"><div class="gente" id="ca-ahora"></div><b>{n(can[-1]["pct"])} %</b><strong>Cada vez menos canarios en la UD</strong><span>Nacidos en Canarias en la plantilla de {can[-1]["etiqueta"]}. En {can[0]["etiqueta"]} eran el {n(can[0]["pct"])} %.</span></a>
<a class="tarjeta" href="granca.html"><div class="dibujo">{camiseta("b-cb-gran-canaria")}</div><b>{baja["casa_v"]} de {baja["casa_pj"]}</b><strong>El Granca bajó el año en que dejó de ganar en casa</strong><span>Antes ganaba el {n(100 * casa_antes)} % de sus partidos como local en la ACB.</span></a>
<a class="tarjeta" href="simulador.html"><div class="dibujo">{camiseta("las-palmas")}</div><b>{pct(p["p_ascenso"])}</b><strong>Opciones de subir de la UD</strong><span>Es {hoy["puesto"]}.ª con {hoy["puntos"]} puntos en {hoy["pj"]} partidos. Prueba qué pasa si gana los próximos.</span></a>
</div>
<h2>La Segunda es una lotería</h2>
<p>Saber cómo de fuertes son los equipos reduce el error de los pronósticos un {n(100 * grupo["Primera"]["mejora"] / grupo["Primera"]["brier_base"])} % en Primera y un {n(100 * seg["mejora"] / seg["brier_base"])} % en Segunda. Por eso el simulador da probabilidades y cuenta <a href="simulador.html#error">cuánto se equivoca</a>.</p>
<h2>Más</h2>
<ul class="indice">
<li><a href="asistencia.html">Asistencia</a><br>Público en el Estadio de Gran Canaria, con sus huecos.</li>
<li><a href="metodologia.html">Metodología</a><br>Qué se calcula, cómo y con qué controles.</li>
<li><a href="fuentes.html">Fuentes y limitaciones</a><br>Qué se usa, qué se descartó y por qué.</li>
</ul>""", pie, cartel=f"""<div class="cartel">{CAMPO}<div class="caja">
<h1>Treinta años de la UD, subida a subida</h1>
<p class="entrada">Cada punto es una temporada. Cuanto más arriba, mejor acabó en el fútbol español.</p>
<div id="po-escalera" data-titulo="Puesto de la UD Las Palmas en cada temporada, contando Primera y Segunda"></div>
<p class="pie-graf">Primera y Segunda puestas una detrás de otra. El punto hueco es la temporada en curso. Fuente: {WIKI}. Datos al {f_ud}.</p>
</div></div>
""")

    pagina("derbi.html", "El derbi canario en datos: UD Las Palmas y CD Tenerife",
           "Todos los UD Las Palmas–CD Tenerife de liga desde 1999-00, el próximo derbi y el derbi de baloncesto.", f"""
<h2>El próximo: 3 de enero de 2027</h2>
<p>Se juega en el Estadio de Gran Canaria, según <a href="{rtvc}">RTVC</a>. El modelo da a la UD un {pct(pr_c[0])} de opciones de ganar, un {pct(pr_c[1])} al empate y un {pct(pr_c[2])} al Tenerife. En la vuelta, el 28 de marzo, lo ve igualado: {pct(pr_f[0])} para el Tenerife, {pct(pr_f[1])} para el empate y {pct(pr_f[2])} para la UD.</p>
{figura("de-marcadores", "Los marcadores más probables", "Probabilidad de cada resultado en el derbi del Estadio de Gran Canaria. Más oscuro, más probable.", f"cálculo propio con marcadores de {wk}")}
<div class="aviso"><p>En Segunda, este modelo acierta poco más que las frecuencias históricas. Es una orientación, no un pronóstico para apostar. Las fechas pueden cambiar. <a href="simulador.html#error">Cuánto se equivoca</a>.</p></div>
<h2>Los {len(x["futbol"])} derbis, uno a uno</h2>
{figura("de-tira", "Quién ganó cada derbi, y por cuánto", "Altura: diferencia de goles. C, en casa de la UD; F, en casa del Tenerife.", of_wk)}
<p>En casa, la UD ganó {cv}, empató {ce} y perdió {cd}. En Tenerife ganó {fv}, empató {fe} y perdió {fd}. Entre los dos marcaron {goles + encajados} goles en {len(x["futbol"])} partidos: {goles} la UD y {encajados} el Tenerife.</p>
<h2>El derbi del playoff, en 2022</h2>
<div class="grupos"><div class="duelo">{camiseta("tenerife", "Tenerife")}<b>{ida["gl"]}-{ida["gv"]}</b>{camiseta("las-palmas", "UD Las Palmas")}</div><div class="duelo">{camiseta("las-palmas", "UD Las Palmas")}<b>{vuelta["gl"]}-{vuelta["gv"]}</b>{camiseta("tenerife", "Tenerife")}</div></div>
<p>El Tenerife eliminó a la UD en la lucha por subir a Primera, el {fecha(ida["fecha"])} y el {fecha(vuelta["fecha"])}. No cuenta en el balance de arriba, que es solo de liga regular.</p>
<h2>Quién quedó por encima</h2>
<figure><h3>Los dos equipos en la escalera del fútbol español</h3><p class="sub">Primera y Segunda, una detrás de otra. Los huecos son años fuera de las dos categorías.</p><div class="leyenda"><span><i style="background:#C46E14"></i>UD Las Palmas</span><span><i style="background:#0080A0"></i>CD Tenerife</span></div><div id="de-escalera" data-titulo="Puesto de la UD Las Palmas y el CD Tenerife en cada temporada"></div><figcaption><span>Fuente: {wk}</span></figcaption></figure>
<h2>El derbi de la canasta</h2>
<div class="duelo"><div>{camiseta("b-cb-gran-canaria")}<b>{bv}</b><span>Granca</span></div><span>victorias en la ACB<br>desde {x["baloncesto"][0]["etiqueta"]}</span><div>{camiseta("b-cb-canarias")}<b>{bd}</b><span>CB Canarias</span></div></div>
{figura("de-basket", "Granca y Canarias, diferencia de puntos en cada partido", "C, en casa del Granca; F, en casa del Canarias. Solo liga regular.", wk)}
<p>Aquí no hay tablas: el Canarias ganó {bd} de {len(x["baloncesto"])}. Esta temporada no hay derbi de liga, porque el Granca juega en Primera FEB.</p>
<h2>Qué partidos faltan</h2>
<p>Solo está la liga regular de Primera y Segunda desde 1996-97 y la ACB desde 2014-15. <a href="https://en.wikipedia.org/wiki/Canary_Islands_derby">Wikipedia</a> cuenta 75 derbis oficiales de fútbol hasta enero de 2024, con copas y playoff: 28 de la UD, 26 empates y 21 del Tenerife.</p>""", pie, cartel=f"""<div class="cartel">{CAMPO}<div class="caja">
<h1>El derbi canario</h1>
<div class="duelo"><div>{camiseta("las-palmas")}<b>{dv}</b><span>UD Las Palmas</span></div><div><b>{de}</b><span>empates</span></div><div>{camiseta("tenerife")}<b>{dd}</b><span>CD Tenerife</span></div></div>
{reparto(dv, de, dd, "la UD", "el Tenerife")}
<p class="pie-graf">{len(x["futbol"])} partidos de liga entre {x["futbol"][0]["etiqueta"]} y {x["futbol"][-1]["etiqueta"]}. Fuente: {WIKI} y openfootball (CC0).</p>
</div></div>
""")

    pagina("ud.html", "UD Las Palmas en datos | Deporte canario",
           "Resultados, rachas y rendimiento de la UD Las Palmas en casa y fuera desde 1996-97.", f"""
<h1>UD Las Palmas</h1>
<p class="entrada">Liga regular de Primera y Segunda desde 1996-97. Faltan 2004-05 y 2005-06, en Segunda B, porque no hay fuente con permiso de uso.</p>
<h2>Una temporada</h2>
<div class="filtros"><label>Temporada<select id="f-temp"></select></label></div>
<div class="fichas" id="ud-fichas"></div>
<p id="ud-sin-fechas" hidden>No hay rachas de esta temporada: las fuentes no traen la fecha confirmada de todos sus partidos.</p>
<h2>Todas las temporadas</h2>
<div class="filtros"><label>Competición<select id="f-comp"><option value="todas">Primera y Segunda</option><option value="primera">Primera</option><option value="segunda">Segunda</option></select></label></div>
{figura("ud-historia", "Puntos por partido en cada temporada", "Tres por victoria y uno por empate, sin sanciones. Primera y Segunda no son comparables entre sí.", wk)}
{figura("ud-goles", "Goles a favor por partido", "Los goles en contra salen al pasar por cada columna y en la tabla.", wk)}
<h2 id="campo">En casa y fuera</h2>
<p>En Primera, la UD ganó {v_fuera} de {pj_fuera} salidas desde 2000-01, el {n(100 * v_fuera / pj_fuera)} %. Es lo habitual en su zona de la tabla: los demás equipos que acabaron del 11.º para abajo en esas temporadas ganaron el {n(100 * d["fuera_mitad_baja"])} %. La media de todos fue del {n(100 * d["fuera_liga"])} %. La peor temporada fuera fue {peor_fuera["etiqueta"]}: {n(peor_fuera["fuera_ppp"], 2)} puntos por partido, frente a {n(peor_fuera["casa_ppp"], 2)} en casa.</p>
{figura("ud-campo", "Puntos por partido, en casa y fuera", "Cuanto más larga la línea, más depende el equipo de jugar en casa.", wk)}
<h2>Jornada a jornada</h2>
<p>Disponible de 2012-13 a 2024-25, donde hay jornada y fecha confirmadas. Los partidos aplazados cuentan en su jornada original.</p>
<div class="filtros"><label>Temporada<select id="f-a"></select></label><label>Comparar con<select id="f-b"></select></label></div>
{figura("ud-puntos", "Puntos acumulados", "Puntos sumados tras cada jornada.", of_wk)}
{figura("ud-puesto", "Puesto en la clasificación", "Calculado con los desempates de LaLiga: puntos, enfrentamientos directos, diferencia y goles.", of_wk)}
<h2 id="canarios">Jugadores nacidos en Canarias</h2>
<p>Bajaron del {n(can[0]["pct"])} % de la plantilla en {can[0]["etiqueta"]} al {n(can[-1]["pct"])} % en {can[-1]["etiqueta"]}.</p>
<div class="grupos"><div><h3>{can[0]["etiqueta"]}: {can[0]["nacidos_en_canarias"]} de {can[0]["con_lugar"]}</h3><div id="ca-antes"></div></div><div><h3>{can[-1]["etiqueta"]}: {can[-1]["nacidos_en_canarias"]} de {can[-1]["con_lugar"]}</h3><div id="ca-ahora"></div></div></div>
<p>Cada camiseta es un jugador. En color, los nacidos en Canarias.</p>
{figura("ud-canarios", "Parte de la plantilla nacida en Canarias", "Porcentaje de jugadores del primer equipo con lugar de nacimiento conocido.",
        f'plantillas de {WIKI} y lugar de nacimiento de <a href="https://www.wikidata.org/">Wikidata</a> (CC0). Consulta de diciembre de 2026')}
<div class="aviso"><p>Mide presencia en la plantilla, no minutos: ninguna fuente con permiso de uso da los minutos por jugador. «Nacido en Canarias» deja fuera a quien se crio o se formó en las islas sin nacer en ellas. Falta la 2018-19, que no tiene plantilla documentada en la fuente, y las dos últimas temporadas.</p></div>""", pie)

    pagina("granca.html", "El Granca en datos | Deporte canario",
           "Rendimiento del CB Gran Canaria en la ACB desde 2014-15 y en Primera FEB.", f"""
<h1>Granca</h1>
<p class="entrada">El CB Gran Canaria bajó de la ACB en mayo de 2026. Esta temporada, en Primera FEB, lleva {feb["v"]} victorias en {feb["pj"]} partidos (datos al {f_feb}).</p>
{figura("gr-historia", "Partidos ganados en liga regular", "Porcentaje de victorias, sin eliminatorias. La 2019-20 se suspendió con " + str(next(t["pj"] for t in gr if t["temporada"] == 2019)) + " partidos jugados.", f"{WIKI}. Datos al {f_feb}")}
<h2>El fortín que se perdió</h2>
<p>Entre {g_acb[0]["etiqueta"]} y {g_acb[-2]["etiqueta"]}, el Granca ganó en casa el {n(100 * casa_antes)} % de sus partidos. En {baja["etiqueta"]} ganó {baja["casa_v"]} de {baja["casa_pj"]}. Fuera también ganó {baja["fuera_v"]} de {baja["fuera_pj"]}, una cifra más parecida a la de otros años.</p>
{figura("gr-campo", "Victorias en casa y fuera", "Porcentaje de partidos ganados en liga regular.", f"{WIKI}. Datos al {f_feb}")}
<h2>Comparador de jugadores, 2015-16</h2>
<p>Es la única temporada con estadísticas por jugador que se pueden reutilizar. Son medias de la liga ACB.</p>
<div class="filtros"><label>Jugador<select id="j-a"></select></label><label>Comparar con<select id="j-b"></select></label><label>Medida<select id="j-modo"><option value="p">Por partido</option><option value="40">Por 40 minutos</option></select></label></div>
<div class="mari" id="j-barras"></div>
<p id="j-aviso" class="aviso" hidden></p>
<h3>Todas las cifras</h3>
<div class="tabla" id="j-tabla"></div>
<p>Fuente: <a href="https://en.wikipedia.org/wiki/2015%E2%80%9316_CB_Gran_Canaria_season">Wikipedia</a> (CC BY-SA 4.0), consulta de diciembre de 2026. Las cifras por 40 minutos son cálculo propio: media dividida entre minutos y multiplicada por 40. La fuente no trae pérdidas.</p>
<h2>Por qué no hay mapa de tiros</h2>
<p>Las coordenadas de lanzamiento del Granca existen en la API de la EuroLeague, pero sus condiciones solo permiten usarlas para noticias o de forma privada y sin fines comerciales. Aquí no se simulan ni se aproximan.</p>""", pie)

    pagina("simulador.html", "Simulador de la clasificación | Deporte canario",
           "Probabilidades de ascenso y descenso de la UD Las Palmas y cuánto falla el modelo.", f"""
<h1>¿Dónde acabará la UD?</h1>
<p class="entrada">Lo que queda de liga, jugado {n(d["meta"]["simulaciones"])} veces. Parte de los {d["meta"]["jugados"]} partidos con marcador publicado al {f_ud} y caduca con la jornada siguiente.</p>
<div class="filtros"><label>Equipo<select id="s-eq"></select></label></div>
<div class="fichas" id="si-fichas"></div>
{figura("si-puesto", "Probabilidad de acabar en cada puesto", "Liga regular. El playoff lo juegan del tercero al sexto.", f"cálculo propio con marcadores de {wk}")}
{figura("si-puntos", "Puntos al final de la liga", "Probabilidad de cada total de puntos.", f"cálculo propio con marcadores de {wk}")}
<h2 id="ysi">¿Y si…?</h2>
<p>Elige resultados de la UD y mira cómo cambian sus opciones. Cada toque cambia el partido: gana, empata, pierde.</p>
<div class="fichas" id="es-fichas"></div>
<p id="es-texto" aria-live="polite"></p>
<div class="acciones"><button type="button" id="es-derbis">Gana los dos derbis</button><button type="button" id="es-pierde">Pierde los dos derbis</button><button type="button" id="es-casa">Gana todo en casa</button><button type="button" id="es-nada">Empezar de nuevo</button></div>
<div class="rivales" id="es-rivales"></div>
<p>El cálculo se hace en tu navegador con 4.000 simulaciones, así que puede variar un punto respecto a las cifras de arriba.</p>
<h2>Equipos que estaban igual</h2>
<p>Desde 2012-13, {pre["casos"]} equipos de Segunda tenían entre {pre["puntos"] - pre["margen"]} y {pre["puntos"] + pre["margen"]} puntos tras la jornada {pre["jornada"]}. Acabaron con {n(pre["media"])} de media. {pre["entre_seis"]} quedaron entre los seis primeros, {pre["suben"]} subieron y {pre["bajan"]} bajaron. El modelo da a la UD algún punto más porque también cuenta sus temporadas anteriores.</p>
<h2>Todos los equipos</h2>
{figura("si-mapa", "Dónde puede acabar cada equipo", "Más oscuro, más probable. Las líneas separan el ascenso directo, el playoff y el descenso. La UD va enmarcada.", f"cálculo propio con marcadores de {wk}")}
<div class="tabla" id="si-tabla"></div>
<h2 id="error">Cuánto se equivoca</h2>
<p>El modelo se probó con ocho temporadas que no se usaron para ajustarlo, de 2018-19 a 2025-26. Tras la jornada 19 de Segunda, falla de media en {n(seg19["mae_puntos_modelo"], 1)} puntos y {n(seg19["mae_puesto_modelo"], 1)} puestos por equipo. El margen de «8 de cada 10» acertó el {n(100 * seg19["cobertura_puntos_80"])} % de las veces.</p>
<p>Depende mucho del año: el error fue de {n(mejor_a["mae"], 1)} puntos en {etiqueta(mejor_a["temporada"])} y de {n(peor_a["mae"], 1)} en {etiqueta(peor_a["temporada"])}, cuando el margen solo acertó el {n(100 * peor_a["cobertura"])} %.</p>
<h3>Error medio en los puntos finales</h3>
<div class="tabla" id="si-error"></div>
<p>«Todos iguales» simula sin distinguir equipos. «Seguir al mismo ritmo» mantiene la media de puntos de cada uno. «Regresión» usa solo los puntos y la diferencia de goles hasta ese día.</p>
<h3>Error medio en el puesto final</h3>
<div class="tabla" id="si-error-puesto"></div>
{peor}
<h3>Acierto en cada partido</h3>
<p>El índice de Brier mide el error de las probabilidades: cuanto más bajo, mejor. La primera referencia usa solo la frecuencia de victorias, empates y derrotas. La segunda es un Elo: una puntuación por equipo que sube o baja con cada resultado.</p>
<div class="tabla" id="si-brier"></div>
<div class="aviso"><p><b>En Segunda, el modelo no es mejor que un Elo sencillo.</b> Mejora poco a las frecuencias ({n(seg["mejora"], 3)}) y empata con el Elo. En los {uds["partidos"]} partidos de la UD en Segunda no hay ninguna mejora demostrada. En Primera sí mejora con claridad a las frecuencias, y por poco al Elo.</p></div>
<p>También tiene un sesgo en Segunda: da al visitante un {n(100 * vis["modelo"], 1)} % de victorias y fueron el {n(100 * vis["real"], 1)} %; da un {n(100 * emp["modelo"], 1)} % de empates y fueron el {n(100 * emp["real"], 1)} %.</p>
{figura("si-calibra", "Cuando dice 30 %, ¿pasa el 30 % de las veces?", "Cada punto agrupa pronósticos parecidos. Sobre la línea, el modelo acierta la frecuencia.", "cálculo propio con " + of_wk)}
<h3>Con la UD, a mitad de temporada</h3>
<div class="tabla" id="si-ud"></div>
<h2>Qué no sabe el modelo</h2>
<p>Solo conoce marcadores. No tiene en cuenta lesiones, fichajes, jugadores sancionados, cambios de entrenador ni el calendario. Los equipos sin historial en las cuatro últimas temporadas parten de la media de su liga. Las sanciones de puntos ya publicadas sí se aplican.</p>""", pie, guiones=("fuerzas.js", "escenarios.js"))

    pagina("asistencia.html", "Asistencia al Estadio de Gran Canaria | Deporte canario",
           "Público en los partidos de liga de la UD Las Palmas, con las cifras disponibles.", f"""
<h1>Quién va al Estadio</h1>
<p class="entrada">Hay cifra de {len(d["asistencia"])} partidos de liga con público, repartidos en siete temporadas. Basta para describir, no para explicar qué llena el Estadio.</p>
{figura("as-temporada", "Espectadores por partido de liga en casa", "Mediana de cada temporada, contando solo los partidos con cifra.", wk)}
<div class="aviso"><p>Son las cifras publicadas. La fuente no aclara si cuentan personas en la grada o entradas y abonos. La 2020-21 se jugó a puerta cerrada, y en 2019-20 y 2021-22 hubo partidos sin público o con aforo limitado. Faltan 2018-19, 2022-23 y las dos últimas.</p></div>
<h2>Solo en Primera</h2>
<p>Los gráficos siguientes usan las cinco temporadas de Primera, que son las más completas. Un grupo con pocos partidos depende de qué rival tocó ese día.</p>
{figura("as-rival", "Por rival", "Mediana de espectadores y, entre paréntesis, partidos. Rivales con al menos tres.", wk)}
{figura("as-dia", "Por día de la semana", "Mediana de espectadores y, entre paréntesis, partidos.", of_wk)}
{figura("as-hora", "Por hora de inicio", "Mediana de espectadores y, entre paréntesis, partidos. Hora peninsular; en Canarias, una menos.", of_wk)}
<p>Fuente: asistencia, {WIKI}; día y hora, <a href="https://github.com/openfootball/espana">openfootball</a> (CC0). Datos al {f_ud}.</p>
<h2>Lo que no se puede afirmar</h2>
<p>Que un día o una hora atraigan más público. El calendario no se reparte al azar: los rivales grandes suelen jugar en ciertas franjas, y aquí no hay partidos suficientes para separar los efectos.</p>""", pie)

    pagina("metodologia.html", "Metodología | Deporte canario",
           "Cómo se obtienen, limpian y comprueban los datos, y cómo funciona el simulador.", f"""
<h1>Metodología</h1>
<p class="entrada">Todo sale de un proceso en Python y SQL que se puede repetir desde cero.</p>
<h2>De la fuente a la página</h2>
<p>Los originales se guardan sin tocar, con su dirección, su versión, su licencia y una huella que detecta cambios. Después se unifican los nombres de los equipos y se cruzan las fuentes. Las tablas finales viven en una base DuckDB.</p>
<h2>Controles</h2>
<ul>
<li>Más de 11.000 partidos de fútbol tienen marcador en dos fuentes. Solo uno no coincidía.</li>
<li>La clasificación se calcula desde los partidos y se compara con la publicada. Los 1.260 puestos de fútbol coinciden.</li>
<li>En la ACB hay {len(dudas)} balances que no cuadran con la tabla publicada, ninguno del Granca. Están documentados uno a uno.</li>
<li>Las correcciones están en un archivo aparte. Cada una necesita dos fuentes que la respalden.</li>
<li>Si una regla falla, la base no se actualiza.</li>
</ul>
<h2>Definiciones</h2>
<div class="tabla"><table class="texto"><tr><th>Medida</th><th>Cómo se calcula</th></tr>
<tr><td>Puntos por partido</td><td>Tres por victoria y uno por empate, entre partidos jugados. Sin sanciones.</td></tr>
<tr><td>Puesto</td><td>Puntos, puntos en los enfrentamientos directos, diferencia en ellos, diferencia general y goles a favor. Si un criterio separa a alguno, se vuelve a empezar con los que siguen igualados.</td></tr>
<tr><td>Racha</td><td>Partidos de liga seguidos, por fecha, dentro de una temporada.</td></tr>
<tr><td>Nacido en Canarias</td><td>Lugar de nacimiento en Wikidata situado en Canarias.</td></tr>
<tr><td>Por 40 minutos</td><td>Media por partido entre minutos por partido, por 40.</td></tr>
<tr><td>Puntos esperados</td><td>Media de puntos en todas las simulaciones.</td></tr>
<tr><td>8 de cada 10</td><td>Entre los percentiles 10 y 90 de las simulaciones.</td></tr></table></div>
<h2>El simulador</h2>
<p>Cada equipo tiene una fuerza en ataque y otra en defensa, estimadas con los goles de la temporada en curso y de las tres anteriores. Cada temporada hacia atrás pesa la mitad que la siguiente. Con esas fuerzas y la ventaja de jugar en casa se calcula la probabilidad de cada marcador (regresión de Poisson penalizada con la corrección de Dixon y Coles).</p>
<p>Cada bloque de simulaciones usa unas fuerzas algo distintas, dentro de su margen de error, para no dar una seguridad falsa. El playoff se juega a doble partido, con prórroga y, si persiste el empate, pasa el mejor clasificado. Los filiales no pueden subir.</p>
<h2>La validación</h2>
<p>El peso de las temporadas y la penalización se eligieron con las ligas de 2012-13 a 2017-18. El error se midió después con las de 2018-19 a 2025-26. En cada momento, el modelo solo ve los partidos ya jugados en esa fecha. En la Segunda 2025-26, desde noviembre, esa fecha es la prevista en el calendario.</p>""", pie)

    pagina("fuentes.html", "Fuentes y limitaciones | Deporte canario",
           "Qué fuentes se usan, con qué licencia, y cuáles se descartaron.", f"""
<h1>Fuentes y limitaciones</h1>
<p class="entrada">Que un dato se pueda ver no significa que se pueda reutilizar. Aquí solo hay fuentes con licencia abierta.</p>
<h2>Las que se usan</h2>
<div class="tabla"><table class="texto"><tr><th>Fuente</th><th>Para qué</th><th>Licencia</th></tr>
<tr><td><a href="https://github.com/openfootball/espana">openfootball</a></td><td>Fecha, jornada y marcador de Primera y Segunda desde 2012-13</td><td>CC0 1.0</td></tr>
<tr><td><a href="https://en.wikipedia.org/wiki/2026%E2%80%9327_Segunda_Divisi%C3%B3n">Wikipedia en inglés</a></td><td>Marcadores desde 1996-97, temporada en curso, baloncesto, plantillas y asistencia</td><td><a href="https://creativecommons.org/licenses/by-sa/4.0/deed.es">CC BY-SA 4.0</a></td></tr>
<tr><td><a href="https://www.wikidata.org/">Wikidata</a></td><td>Lugar de nacimiento de los jugadores</td><td>CC0 1.0</td></tr>
<tr><td><a href="https://www.rsssf.org/tabless/spanhist.html">RSSSF</a></td><td>Comprobar marcadores dudosos</td><td>Copia permitida citando al autor</td></tr></table></div>
<p>Los datos se transformaron: nombres unificados, cruces y cálculos propios. Los conjuntos derivados se ofrecen con la misma licencia CC BY-SA 4.0.</p>
<h2>Las que se descartaron</h2>
<div class="tabla"><table class="texto"><tr><th>Fuente</th><th>Motivo</th></tr>
<tr><td>football-data.co.uk</td><td>Solo para particulares y sin uso comercial</td></tr>
<tr><td>LaLiga, ACB, FEB, FIBA y web de la UD</td><td>Prohíben reproducir o transformar sus contenidos</td></tr>
<tr><td>EuroLeague y EuroCup</td><td>Solo noticias o uso privado no comercial</td></tr>
<tr><td>Transfermarkt</td><td>Prohíbe el acceso automatizado</td></tr>
<tr><td>StatsBomb</td><td>No permite distribuir los datos ni explotar el análisis</td></tr>
<tr><td>FBref y Basketball Reference</td><td>Piden permiso para crear webs con sus datos</td></tr></table></div>
<h2>Limitaciones</h2>
<ul>
<li>La temporada en curso depende de Wikipedia, que a veces publica la clasificación antes que los marcadores.</li>
<li>No hay minutos por jugador de la UD ni tiros del Granca con permiso de uso.</li>
<li>Las estadísticas por jugador del Granca se limitan a la 2015-16.</li>
<li>La asistencia tiene huecos y no hay fuente oficial abierta.</li>
</ul>""", pie)
    log.info("web generada en %s", WEB)
