"""Línea de órdenes: python -m deporte_canario.cli <paso>."""
import argparse
import logging


def main() -> None:
    p = argparse.ArgumentParser(prog="deporte-canario")
    p.add_argument("paso", choices=["ingesta", "construir", "todo"])
    p.add_argument("--actualizar", action="store_true",
                   help="vuelve a pedir los artículos de la temporada en curso")
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if a.paso in ("ingesta", "todo"):
        from .ingesta import ingerir
        ingerir(a.actualizar)
    if a.paso in ("construir", "todo"):
        from .construir import construir
        construir()


if __name__ == "__main__":
    main()
