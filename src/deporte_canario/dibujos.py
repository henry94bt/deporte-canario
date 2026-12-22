"""Camisetas dibujadas para el proyecto. Solo evocan los colores de cada club: no son sus escudos."""
import csv

from .config import RAIZ, log

SALIDA = RAIZ / "web" / "img" / "camisetas"
MANGA_CORTA = ("M33 12 L12 24 L4 46 L20 53 L25 43 V90 Q50 96 75 90 V43 L80 53 L96 46 L88 24 L67 12 "
               "Q50 26 33 12Z")
TIRANTES = "M30 10 Q32 34 21 42 V90 Q50 96 79 90 V42 Q68 34 70 10 L61 10 Q50 32 39 10Z"


def _relleno(patron, a, b, c):
    r = f'<rect width="100" height="100" fill="{a}"/>'
    if patron == "rayas":
        r += "".join(f'<rect x="{x}" width="9" height="100" fill="{b}"/>' for x in range(0, 100, 18))
    elif patron == "franjas":
        r += "".join(f'<rect y="{y}" width="100" height="10" fill="{b}"/>' for y in range(14, 100, 20))
    elif patron == "cuadros":
        r += "".join(f'<rect x="{x * 25}" y="{y * 25}" width="25" height="25" fill="{b}"/>'
                     for x in range(4) for y in range(4) if (x + y) % 2)
    elif patron == "tricolor":
        r += f'<rect x="38" width="24" height="100" fill="{b}"/><rect x="62" width="38" height="100" fill="{c}"/>'
    return r


def camiseta(patron, a, b, vivo) -> str:
    forma = TIRANTES if patron == "tirantes" else MANGA_CORTA
    cuello = "M39 10 Q50 32 61 10" if patron == "tirantes" else "M33 12 Q50 26 67 12"
    extra = "" if patron == "tirantes" else (
        f'<path d="M4 46 L20 53 L22 48 L6 41Z M96 46 L80 53 L78 48 L94 41Z" fill="{vivo}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><defs><clipPath id="f"><path d="{forma}"/></clipPath></defs>'
            f'<g clip-path="url(#f)">{_relleno(patron, a, b, vivo)}{extra}'
            '<path d="M75 0 H100 V100 H66 Q78 60 75 0Z" fill="#0A3440" opacity=".10"/></g>'
            f'<path d="{cuello}" fill="none" stroke="{vivo}" stroke-width="5" stroke-linecap="round"/>'
            f'<path d="{forma}" fill="none" stroke="#0A3440" stroke-width="2.5" stroke-linejoin="round"/></svg>\n')


def generar() -> set[str]:
    SALIDA.mkdir(parents=True, exist_ok=True)
    hechas = set()
    with (RAIZ / "config" / "colores.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            (SALIDA / f"{r['equipo_id']}.svg").write_text(
                camiseta(r["patron"], r["color1"], r["color2"], r["vivo"]), encoding="utf-8", newline="\n")
            hechas.add(r["equipo_id"])
    log.info("%s camisetas dibujadas", len(hechas))
    return hechas
