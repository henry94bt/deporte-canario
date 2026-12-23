# Deporte Canario

Thirty years of UD Las Palmas and CB Gran Canaria in data: a reproducible Bronze/Silver/Gold pipeline, a league simulator with its error measured, and a website to explore it.

**[Open the website](https://henry94bt.github.io/deporte-canario/)** (in Spanish) · [Documentación en español](README.es.md)

![Website home page: thirty years of UD Las Palmas, season by season](docs/img/portada.png)

## Problem statement

Results for these clubs are scattered across sources that disagree, change team names and leave gaps. And forecasts for the league table are usually published without saying how often they fail. This project builds one audited dataset and a simulator that reports its own error, including where it does not beat simpler methods.

## Data sources

| Source | Used for | Licence |
|---|---|---|
| [openfootball](https://github.com/openfootball/espana) | First and Second Division matches since 2012-13 | CC0 |
| Wikipedia | Results since 1996-97, current season, attendance, squads | CC BY-SA 4.0 |
| Wikidata | Players' birthplaces | CC0 |

Sources without a clear reuse licence were rejected. The full assessment is in [FUENTES.md](FUENTES.md).

## Tech stack

Python 3.12+, SQL, DuckDB, pandas, NumPy, SciPy, Parquet, pytest, Ruff and GitHub Actions. The website is HTML, CSS and JavaScript with no dependencies.

## Architecture

```mermaid
flowchart LR
  S[openfootball<br/>Wikipedia<br/>Wikidata] --> B[(Bronze<br/>originals + SHA-256)]
  B --> V[(Silver<br/>one row per match)]
  V --> G[(Gold<br/>DuckDB)]
  G --> Q{13 SQL checks}
  Q --> M[Simulator<br/>and backtest] --> W[Website and charts]
  Q --> W
```

Data model, dictionary and quality rules: [docs/arquitectura.md](docs/arquitectura.md) (in Spanish).

## Data workflow

1. **Bronze.** Originals pinned to a commit or a page revision, with URL, licence, date and hash.
2. **Silver.** Unifies team names and types, and cross-checks scores between sources.
3. **Gold.** Facts, dimensions and aggregates in DuckDB. League tables are calculated from matches and compared with the published ones.
4. **Checks.** Any unexplained difference stops the build and leaves the previous database as it was.
5. **Model.** Penalised Poisson regression with the Dixon-Coles correction and 20,000 simulated seasons.

## Key features

- 29,974 matches from four competitions, each with its source.
- "What if…?" simulator in the browser, tested against the Python version.
- Every manual correction needs two supporting sources.

![Simulator: what if UD Las Palmas wins both derbies?](docs/img/simulador.png)

## Results and insights

Data as of 22 December 2026. Current-season figures expire with each matchday.

- **Data quality:** 11,447 football scores match in two sources and only one differed. All 1,260 calculated league positions match the published ones.
- **Fewer local players:** 18 of 25 UD Las Palmas players were born in the Canary Islands in 2014-15, and 7 of 29 in 2024-25. This counts squad members, not minutes.
- **Home advantage lost:** CB Gran Canaria won 71 % of home games between 2014-15 and 2024-25, and 5 of 17 in the season it went down.
- **Where the model helps, and where it does not.** Tested on eight seasons, it reduces forecast error by 9 % in the First Division and 2 % in the Second, against historical frequencies. In the Second Division it is no better than an Elo rating.

![Points forecast by the model against actual points](reports/graficos/5-cuanto-falla-el-modelo.png)

Validation in detail: [docs/modelo.md](docs/modelo.md) (in Spanish).

## Installation and execution

```bash
git clone https://github.com/henry94bt/deporte-canario.git
cd deporte-canario
python -m venv .venv
source .venv/bin/activate         # Windows: .venv\Scripts\activate
pip install -r requirements.lock
pip install -e ".[dev]"

deporte-canario construir         # bronze -> silver -> gold, with checks
deporte-canario backtest          # validation, about a minute
deporte-canario proyeccion        # simulate the current season
deporte-canario web               # build the website
ruff check src tests && pytest
```

The originals are in the repository, so nothing needs downloading. On Windows, set `PYTHONUTF8=1` if accents look wrong in the console.

## Project structure

```
config/      seasons, team names, corrections and known exceptions
data/        bronze (originals), silver (clean), gold (analytical)
sql/         gold tables, quality rules and analysis queries
src/         ingestion, transformation, model, validation and website
tests/       parsing, data, league-table and model tests
web/         website, ready for GitHub Pages
reports/     executive report and charts, in Spanish
```

## Limitations

- The model only knows scores: no injuries, transfers or expected goals.
- The current season comes from Wikipedia alone.
- Player statistics for CB Gran Canaria cover only 2015-16.

## Future improvements

- A home advantage specific to each division.
- Testing a blend of the model and Elo on a new season.
- Attendance for CB Gran Canaria, if a source with a reuse licence appears.

## Licence and attribution

Code under the [MIT licence](LICENSE). Derived data under [CC BY-SA 4.0](data/LICENCIA.md), because it comes from Wikipedia. Independent project, not linked to the clubs or the leagues.
