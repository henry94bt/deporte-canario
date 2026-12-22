# Fuentes de datos

Fecha de consulta de todas las fuentes: **22-12-2026**. Las condiciones y la cobertura pueden cambiar: hay que revisarlas antes de publicar.

Criterio: una fuente es **apta** si su licencia permite descargar, transformar y publicar, también con fines comerciales o promocionales (los gráficos van a HBTDATA). Es **condicionada** si se puede usar con obligaciones o límites concretos. En los demás casos, y si no se pudieron leer sus condiciones, queda **descartada**. Que un dato se pueda ver no significa que se pueda reutilizar.

Esto es una lectura técnica de las condiciones, no asesoramiento jurídico.

## 1. Fuentes seleccionadas

| Fuente | Para qué | Licencia | Decisión |
|---|---|---|---|
| [openfootball/espana](https://github.com/openfootball/espana) y [football.json](https://github.com/openfootball/football.json) | Partidos de Primera y Segunda con fecha y jornada, desde 2012-13 | [CC0 1.0](https://github.com/openfootball/espana/blob/master/LICENSE.md) | Apta |
| [Wikipedia en inglés](https://en.wikipedia.org/wiki/2026%E2%80%9327_Segunda_Divisi%C3%B3n), artículos de temporada | Marcadores desde 1996-97, temporada en curso, asistencia, plantillas de la UD y medias de jugadores del Granca | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | Condicionada: atribución y misma licencia para los datos derivados |
| [Wikidata](https://www.wikidata.org/wiki/Q11979) | Lugar de nacimiento de los futbolistas | [CC0 1.0](https://www.wikidata.org/wiki/Wikidata:Licensing) | Apta, con cobertura incompleta |
| [RSSSF](https://www.rsssf.org/tabless/spanhist.html) | Comprobar marcadores dudosos; no se guarda ningún archivo suyo | Copia libre citando al autor | Solo verificación |

Para el Granca se usa Wikipedia. Wikidata también tiene a sus jugadores, pero esta versión no los usa.

**Aviso sobre el Granca:** bajó de la ACB el 29-05-2026 ([RTVC](https://rtvc.es/el-dreamland-gran-canaria-deja-la-acb-31-anos-despues-30-mayo-2026/)) y Dreamland dejó el patrocinio en agosto ([elDiario.es](https://www.eldiario.es/canariasahora/deportes/baloncesto/dreamland-studios-deja-patrocinar-granca-sido-honor-formar-parte-familia_1_13424708.html)). Esta temporada juega en Primera FEB. El proyecto lo llama «CB Gran Canaria» o «Granca», sin patrocinador.

## 2. Fútbol: fichas

### openfootball

| Campo | Descripción |
|---|---|
| Competición | Primera, Segunda y Copa del Rey (Copa desde 2020-21) |
| Cobertura real | 2012-13 a 2026-27 en Primera. En Segunda, completa hasta 2023-24 |
| Variables | Fecha, jornada, equipos, marcador final y al descanso, hora en parte de los partidos |
| Granularidad | Partido |
| Acceso | Repositorio git, texto y JSON |
| Licencia | «dedicated to the public domain. Use as you please with no restrictions whatsoever» ([README](https://github.com/openfootball/football.json#license)) |
| Descarga, transformación y publicación | Permitidas, en bruto y derivados |
| Versión consultada | `espana` 2a585f77 y `football.json` d2e7f3a1 |
| Decisión | **Apta** |

Limitaciones comprobadas:

- La UD tiene todos sus partidos con marcador de 2012-13 a 2024-25: 13 temporadas.
- Segunda 2024-25: faltan 9 marcadores de la jornada 42. Ninguno es de la UD.
- Segunda 2025-26: los resultados se paran el 3-11-2025.
- Segunda 2026-27: no existe el archivo.
- `football.json` no tiene la Segunda de 2021-22, 2022-23 ni 2023-24. El repositorio `espana` sí.
- Alineaciones, cambios y asistencia: solo en Primera 2025-26, donde no estaba la UD.
- El repositorio no documenta de dónde sale cada marcador. Por eso se cruza con Wikipedia.

### Wikipedia en inglés

| Campo | Descripción |
|---|---|
| Competición | Primera y Segunda. Artículos propios de la UD para parte de las temporadas |
| Cobertura real | Tabla de resultados completa o casi completa de ambas categorías, 1996-97 a 2025-26. No se miraron temporadas anteriores |
| Temporada en curso | Segunda 2026-27: 208 de 462 partidos, revisión del 22-12-2026 |
| Variables | Marcador por pareja local-visitante. En artículos de la UD: fecha, hora, rival, estadio, asistencia |
| Granularidad | Partido |
| Acceso | API de MediaWiki. Limita las peticiones: hay que ir despacio y guardar en caché |
| Licencia | Texto en CC BY-SA 4.0 ([condiciones de uso](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use)) |
| Descarga, transformación y publicación | Permitidas con atribución, enlace, indicación de cambios y misma licencia |
| Decisión | **Condicionada** |

Limitaciones: las tablas de resultados no traen fecha ni jornada. La editan voluntarios, así que se guarda el número de revisión de cada artículo.

### Wikidata

| Campo | Descripción |
|---|---|
| Cobertura real | 386 personas con la UD como equipo; 383 con lugar de nacimiento; 128 nacidas en Canarias; 305 con fecha de inicio |
| Variables | Lugar y fecha de nacimiento, equipos y periodos |
| Granularidad | Jugador |
| Acceso | SPARQL |
| Descarga, transformación y publicación | Permitidas |
| Decisión | **Apta** |

Limitaciones: faltan jugadores y fechas, sobre todo recientes. No basta para reconstruir plantillas por temporada sin cruzarla con otra fuente.

### Contraste entre openfootball y Wikipedia

El proceso compara partido a partido todos los que están en las dos fuentes, desde 2012-13.

- **Coinciden 11.447 marcadores y difiere uno:** Valladolid–Girona, de Segunda 2014-15. Wikipedia daba 1-0; el 2-1 de openfootball cuadra con la clasificación publicada.
- **UD Las Palmas:** ninguna diferencia.
- **Que coincidan no prueba que sean independientes:** openfootball no dice de dónde saca sus datos.

### Contraste con la clasificación publicada

La clasificación calculada desde los marcadores se compara con la que publica Wikipedia. El puesto coincide en los 1.260 casos de fútbol.

Así aparecieron 15 marcadores erróneos en las tablas de Wikipedia. Se corrigieron con RSSSF u openfootball más la clasificación. Están en `config/correcciones.csv`; dos son de la UD. Lo que no se pudo aclarar está en `config/excepciones_calidad.csv`.

### Derbi canario y dibujos

- **Playoff de 2022:** los dos partidos salen del artículo de la UD 2021-22 en Wikipedia.
- **Fechas de los derbis de 2026-27:** 3 de enero y 28 de marzo de 2027, según [RTVC](https://rtvc.es/fechas-derbi-canario-ud-las-palmas-cd-tenerife-temporada-2026-2027/). Se citan como dato suelto.
- **Escudos:** no se usan. Son marcas de los clubes y no se encontró permiso para reproducirlos. Las camisetas de `web/img/camisetas` son dibujos propios; los colores están en `config/colores.csv`, sin fuente externa.

## 3. Fútbol: fuentes descartadas

| Fuente | Motivo | Evidencia |
|---|---|---|
| [football-data.co.uk](https://www.football-data.co.uk/data.php) | Solo uso particular; veta bots de IA | «intended for private individuals only, NOT commerical or data training products using automated bots/scrapers/AI». Su [robots.txt](https://www.football-data.co.uk/robots.txt) bloquea esos bots |
| [LaLiga](https://www.laliga.com/aviso-legal/legal-web) | Prohíbe reproducir y transformar | «para su uso personal y no comercial» |
| [UD Las Palmas](https://www.udlaspalmas.es/aviso-legal) | Prohíbe la reproducción; solo copia privada | «para su exclusivo uso personal y privado» |
| [Transfermarkt](https://www.transfermarkt.com/intern/anb) | Prohíbe el acceso automatizado | «not permitted to access or copy the Digital Content using bots, spiders, screen scraping» |
| [transfermarkt-datasets](https://github.com/dcaribou/transfermarkt-datasets) | Se declara CC0, pero sale de Transfermarkt | Quien extrae datos sin permiso no puede liberarlos |
| [StatsBomb Open Data](https://github.com/hudl/open-data/blob/master/LICENSE.pdf) | No deja distribuir los datos ni explotar comercialmente el análisis | Cláusulas 1.2.1 y 1.2.2 |
| [engsoccerdata](https://github.com/jalapic/engsoccerdata) | «Free to use for non-commerical use»; de España solo trae Primera | README |
| [schochastics/football-data](https://github.com/schochastics/football-data) | Se declara ODC-BY, pero no aclara el origen; acaba en 2023 | [Consultas 5](https://github.com/schochastics/football-data/issues/5) y [6](https://github.com/schochastics/football-data/issues/6), sin respuesta del autor |
| [Sports Reference / FBref](https://www.sports-reference.com/data_use.html) | Pide permiso para crear webs o herramientas con sus datos | La página bloqueó la lectura directa; la cláusula se leyó en un buscador |

Descartadas por no poder leer sus condiciones: [RFEF](https://rfef.es/es/aviso-legal) y [API-Football](https://www.api-football.com/terms) (error 403). De [football-data.org](https://docs.football-data.org/general/v4/policies.html) no se encontró permiso de redistribución.

## 4. Baloncesto: fichas

### Wikipedia en inglés y en español

Licencia, acceso y obligaciones: los mismos que en fútbol.

| Contenido | Cobertura real | Granularidad |
|---|---|---|
| Tablas de resultados de la ACB (en) | 2014-15 a 2025-26: 12 temporadas. En 2019-20 hay 205 de 306 partidos, por la suspensión. De 2011-12 a 2013-14 y antes no hay tabla | Marcador por partido, sin fecha |
| [Primera FEB 2026-27](https://en.wikipedia.org/wiki/2026%E2%80%9327_Primera_FEB) (en) | 108 de 306 partidos, a 21-12-2026. Granca: 10-2, 2.º | Marcador por partido, sin fecha |
| Temporada regular de la ACB 2025-26 (es) | 34 de 34 partidos del Granca; asistencia en 32 | Partido: fecha, hora, parciales, máximos anotadores, asistencia |
| 2015–16 CB Gran Canaria season (en) | 68 partidos, amistosos incluidos; asistencia en 67 | Partido y **medias por jugador** en ACB |
| 2018–19 EuroLeague Regular Season (en) | 30 de 30 partidos, todos con asistencia | Partido |
| EuroCup, varios artículos (en) | Partidos sueltos de 2009-10 a 2024-25 | Partido |

Limitaciones: cita a acb.com y euroleague.net como origen. En octavos de EuroCup 2025 da una asistencia de 5.297 y la API oficial da 4.029, con el partido emparejado por orden y no por fecha. Otras 16 cifras contrastadas coincidieron.

**Contraste de la ACB:** los marcadores se comparan con la tabla de liga regular de la propia Wikipedia. El Granca cuadra en las 12 temporadas. Hay 20 balances de otros equipos que no cuadran, por celdas que parecen cruzadas o por erratas. Solo se corrigió uno (Breogán–Andorra, 2025-26), porque Wikipedia en español lo confirma. El resto está en `config/excepciones_calidad.csv`. No hay una fuente ajena a Wikipedia para la ACB.

### Wikidata

148 personas con el Granca como equipo, todas con lugar de nacimiento y 79 con fecha de inicio. No trae partidos jugados. **Apta**, como apoyo.

### Entradas del Pabellón Santiago Martín

Datos abiertos del Cabildo de Tenerife en [datos.canarias.es](https://datos.canarias.es/), licencia CC BY, años 2025 y 2026. **Apta**, pero es de otro equipo y cuenta entradas tramitadas, no asistencia. No se usa en esta versión.

### TheSportsDB

Trae al Granca en Primera FEB. Sus [términos](https://www.thesportsdb.com/docs_terms_of_use.php) limitan el plan gratuito a «while developing and testing your projects». **En reserva**: haría falta el plan de pago.

## 5. Baloncesto: fuentes descartadas

| Fuente | Motivo | Evidencia |
|---|---|---|
| [ACB](https://acb.com/es/liga/aviso-legal) | Solo uso personal o periodístico | «requiriéndose para ello el consentimiento previo y expreso de ACEB, S.A.U.» |
| [API de EuroLeague y EuroCup](https://id.euroleague.net/terms) | Solo noticias o uso privado no comercial. Es la única con **coordenadas de tiro** y estadística completa del Granca | «may only be used, displayed or published for legitimate news reporting or private, non-commercial purposes» |
| [FIBA y Champions League](https://www.fiba.basketball/en/terms-and-conditions) | Prohíbe redistribuir | «No portion of FIBA.basketball may be duplicated, redistributed or manipulated in any form» |
| [FEB](https://www.feb.es/avisoLegal.html) | Prohíbe la reproducción con fines comerciales | Aviso legal |
| Paquetes de GitHub (`euroleague_api`, `euroleaguer`, `BAwiR`) | La licencia cubre el código, no los datos | Todos tiran de EuroLeague o ACB |
| Conjuntos de Kaggle sobre EuroLeague y ACB | Licencia desconocida, no comercial o sin origen acreditado | Ninguno se descargó |
| Basketball Reference | Igual que FBref | Ver fútbol |
| Proballers, RealGM, API-Basketball | Bloquean la lectura de sus condiciones o vetan bots de IA | Sin leer |

**Asistencia oficial:** no se encontraron datos abiertos del Cabildo de Gran Canaria ni del Instituto Insular de Deportes. El portal del Ayuntamiento de Las Palmas de Gran Canaria tenía el certificado revocado. Queda la vía de una solicitud de acceso a la información.

## 6. Qué se puede hacer con el fútbol

| Bloque | Viabilidad | Detalle |
|---|---|---|
| Rendimiento, local y visitante | Sí | Desde 1996-97 en Primera y Segunda |
| Rachas y evolución por jornada | Sí, de 2012-13 a 2024-25 | En 1999-00, 2000-01, 2002-03 y 2003-04 hay fechas en las fichas de Wikipedia de la UD, sin usar todavía. En Segunda 2025-26, las fechas desde noviembre son las previstas |
| Montecarlo | Sí | Los partidos pendientes de 2026-27 salen de los huecos de la tabla |
| Backtesting | Sí | 2012-13 a 2025-26; en la última Segunda, con las fechas previstas desde noviembre |
| Jugadores canarios | Parcial | Recuento de **nacidos en Canarias** en 10 temporadas: 2014-15 a 2024-25 sin 2018-19. Plantillas de Wikipedia y lugar de nacimiento de Wikidata |
| Minutos de los canarios | **No** | Ninguna fuente apta da minutos por futbolista |
| Asistencia de la UD | Parcial | Ver abajo |

**Definición de jugador canario:** futbolista cuyo lugar de nacimiento en Wikidata está en Canarias. Se rotulará siempre «nacido en Canarias». No recoge a quien se crio o se formó en las islas sin nacer en ellas.

### Asistencia de la UD: partidos de liga en casa con cifra en Wikipedia

| Temporada | Con cifra | Partidos en casa |
|---|---|---|
| 2015-16 | 19 | 19 |
| 2016-17 | 18 | 19 |
| 2017-18 | 18 | 19 |
| 2019-20 | 14 | 21 |
| 2020-21 | 0 (a puerta cerrada) | 21 |
| 2021-22 | 18 | 21 |
| 2023-24 | 19 | 19 |
| 2024-25 | 13 | 19 |

Son cifras anunciadas: la fuente no distingue entre espectadores reales y entradas vendidas. El día y la hora salen de openfootball, porque 10 fichas de Wikipedia traen la fecha provisional.

## 7. Qué se puede hacer con el Granca

| Bloque | Viabilidad | Detalle |
|---|---|---|
| Rendimiento colectivo, local y visitante | Sí | ACB 2014-15 a 2025-26 y Primera FEB 2026-27 |
| Rachas y evolución por jornada | Solo 2015-16 y 2025-26 | Las tablas no traen fechas; esas dos temporadas tienen fichas de partido. Pendiente |
| Comparador de jugadores | Muy limitado | Solo la 2015-16, con medias. Hecho con ese límite; no permite evolución temporal |
| Mapa de tiros | **No** | Las coordenadas existen, pero sin permiso de uso. No se simulan |
| Asistencia | Parcial | 2015-16, EuroLeague 2018-19 y ACB 2025-26. Descriptivo, sin conclusiones causales. **Pendiente: no está en esta versión** |

Alternativa al comparador y al mapa de tiros: centrar el módulo en el rendimiento colectivo de 12 temporadas de ACB, el descenso y el regreso. El 22-12-2026 se pidió permiso por correo a la EuroLeague; sin respuesta todavía. Si lo diera, el comparador y el mapa pasarían a ser posibles.

## 8. Limitaciones del proyecto

- Las temporadas de la UD en Segunda B (2004-05 y 2005-06) quedan fuera: no hay fuente en las tablas consultadas.
- La temporada 2026-27 depende de Wikipedia. Cualquier cifra suya lleva fecha y caduca con la jornada siguiente.
- CC BY-SA obliga a publicar con la misma licencia los conjuntos de datos que salgan de Wikipedia. El código puede llevar otra.
