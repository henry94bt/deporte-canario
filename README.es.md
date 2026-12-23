# Deporte canario

La UD Las Palmas y el CB Gran Canaria en datos: de las fuentes abiertas a una web, pasando por una base DuckDB y un simulador de la clasificación con su error medido.

**[Ver la web](https://henry94bt.github.io/deporte-canario/)**

![Portada: treinta años de la UD, temporada a temporada](docs/img/portada.png)

**Hecho con:** Python, SQL, DuckDB, pandas, NumPy, SciPy, Parquet y pytest. La web es HTML, CSS y JavaScript sin dependencias.

## Qué hay

| | |
|---|---|
| Datos | 29.974 partidos de Primera, Segunda, ACB y Primera FEB, cada uno con su procedencia |
| Derbi canario | Los 30 UD–Tenerife de liga desde 1999-00, el próximo, y los 23 Granca–Canarias |
| UD | Rendimiento desde 1996-97, rachas, casa y fuera, jornada a jornada, jugadores nacidos en Canarias |
| Granca | Rendimiento desde 2014-15 y comparador de jugadores de la 2015-16 |
| Simulador | Montecarlo de la Segunda 2026-27, validado con ocho temporadas |
| Asistencia | 119 partidos de la UD con cifra publicada |

## Lo que cuentan los datos

| | |
|---|---|
| ![El derbi canario, casi en tablas](reports/graficos/0-derbi-canario.png) | ![Nacidos en Canarias en la plantilla de la UD](reports/graficos/1-nacidos-en-canarias.png) |
| ![El Granca dejó de ganar en casa](reports/graficos/2-granca-en-casa.png) | ![Cuánto falla el modelo](reports/graficos/5-cuanto-falla-el-modelo.png) |

El simulador deja probar resultados: qué pasa si la UD gana los dos derbis, por ejemplo.

![Simulador: ¿y si la UD gana los dos derbis?](docs/img/simulador.png)

Los resultados y sus límites están en el [informe ejecutivo](reports/informe_ejecutivo.md).

## Cómo reproducirlo

Requiere Python 3.12 o posterior. Se desarrolló con 3.14 en Windows.

```bash
python -m venv .venv
.venv\Scripts\activate            # en Linux o macOS: source .venv/bin/activate
pip install -r requirements.lock
pip install -e . --no-deps

deporte-canario construir         # bronze -> silver -> gold, con controles de calidad
deporte-canario backtest          # validación histórica, alrededor de un minuto
deporte-canario proyeccion        # simulación de la temporada en curso
deporte-canario web               # genera web/
pytest
```

Los originales van en `data/bronze`, así que no hace falta descargar nada. Para ver la web, abre `web/index.html`.

| Orden | Para qué |
|---|---|
| `deporte-canario ingesta` | Descarga solo lo que falte |
| `deporte-canario ingesta --actualizar` | Vuelve a pedir la temporada en curso. Después: `construir`, `proyeccion` y `web` |
| `deporte-canario graficos` | Los PNG de `reports/graficos`. Antes: `playwright install chromium` |

En Windows, si salen mal las tildes en la consola, pon `PYTHONUTF8=1`.

## Dónde está cada cosa

```
config/      temporadas, nombres de equipos, revisiones, correcciones y excepciones
data/        bronze (originales), silver (limpio), gold (analítico)
sql/         tablas gold, reglas de calidad y consultas de análisis
src/         ingesta, transformación, modelo, validación, web y gráficos
tests/       pruebas de lectura, datos, clasificación y modelo
web/         la web, lista para GitHub Pages
reports/     informe ejecutivo y gráficos
```

- [FUENTES.md](FUENTES.md): qué se usa, qué se descartó y con qué licencia.
- [docs/arquitectura.md](docs/arquitectura.md): capas, modelo de datos, diccionario y reglas de calidad.
- [docs/modelo.md](docs/modelo.md): cómo funciona el simulador y cuánto falla.

## Licencias

El código, MIT. Los datos derivados, [CC BY-SA 4.0](data/LICENCIA.md), porque parten de Wikipedia. Proyecto independiente, sin relación con los clubes ni con las ligas.
