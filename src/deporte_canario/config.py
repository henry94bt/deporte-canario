"""Rutas y configuración. Todo cuelga de la raíz del repositorio."""
import logging
import os
import tomllib
from pathlib import Path

RAIZ = Path(os.environ.get("DEPORTE_CANARIO_RAIZ", Path(__file__).resolve().parents[2]))
BRONZE = RAIZ / "data" / "bronze"
SILVER = RAIZ / "data" / "silver"
GOLD = RAIZ / "data" / "gold"
BASE = RAIZ / "database" / "deporte_canario.duckdb"
SQL = RAIZ / "sql"

CONFIG = tomllib.loads((RAIZ / "config" / "config.toml").read_text(encoding="utf-8"))

log = logging.getLogger("deporte_canario")


def etiqueta(temporada: int) -> str:
    """2023 -> '2023-24'."""
    return f"{temporada}-{(temporada + 1) % 100:02d}"
