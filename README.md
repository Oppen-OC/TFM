# TFM — Daniel Alpeñes

**Fusión de posiciones GPS de flota y estado de tráfico urbano en tiempo real
para la predicción de retrasos del transporte público: el caso de la EMT de
València.** Trabajo de Fin de Máster, Máster en Big Data.

Este README presenta el proyecto a quien no lo conoce; da por sabidos los conceptos
básicos de aprendizaje automático. Dice qué se pregunta, qué se encontró, qué hay
detrás de los datos, cómo se comprobó y qué no funciona todavía. Cada cifra se ha
leído en su fuente (`metrics/*.json` o una entrada de la
[bitácora](docs/bitacora/README.md)) antes de escribirla.

---

## 1. Qué es

**Pregunta de investigación:** ¿cuánto del retraso de un autobús urbano se explica
por la congestión medida aguas abajo de su ruta, y con cuánta antelación puede
anticiparse?

La EMT publica la posición GPS de su flota y el Ajuntament el estado de congestión
de 410 tramos viarios. Combinar GPS de autobuses y tráfico tiene antecedentes en otras
ciudades; no hemos encontrado ningún trabajo que lo haga en València para predecir el
retraso ([bitácora 071](docs/bitacora/071-cruzar-gps-de-autobuses-y-trafico-no-es-nuevo-en-valencia-no-se-ha-encontrado.md)).
Ninguna de las dos fuentes guarda histórico: lo que no se captura se pierde. Por eso el
trabajo empieza capturando (desde el 15/08/2026) y sigue con un pipeline reproducible
(DVC + MLflow), un modelo XGBoost servido por FastAPI y una UI NiceGUI.

**Objetivo:** segundos de retraso en la siguiente parada (regresión), con una
variante binaria `retraso > 5 min` para la API. Alcance, riesgos y plan B en
[docs/00_tema_y_alcance.md](docs/00_tema_y_alcance.md); decisiones cerradas, con
sus consecuencias, en [docs/07_decisiones.md](docs/07_decisiones.md).

---

## 2. Resultados y aportaciones

### El resultado, en pocas líneas

Todo sobre la prueba: 12 días, del 07 al 19/10/2026 sin el 13/10 (3 h 45 min sin
posiciones; trampa 018), evaluada una vez con el protocolo fijado antes
([ADR-021](docs/07_decisiones.md), [ADR-024](docs/07_decisiones.md)).

- **El modelo predice mejor que la mejor regla simple.** Esa regla supone que el autobús
  mantendrá su retraso actual, ajustado con lo que su línea suele ganar o perder entre la
  parada actual y la de destino (*persistencia más sesgo del tramo*, «el listón»). El
  modelo (v2) se equivoca de media **entre un 5 y un 6 % menos**, con cualquier distancia:

  | Paradas por delante | Antelación típica | Error de la regla | Error del modelo | Mejora (IC del 95 %) |
  |---|---|---|---|---|
  | 1 | menos de 1 min | 25,7 s | 24,3 s | 1,5 s (1,4 a 1,5) · 5,7 % |
  | 2 | 1,5 min | 34,1 s | 32,3 s | 1,8 s (1,7 a 1,9) · 5,3 % |
  | 3 | 3 min | 43,0 s | 40,6 s | 2,4 s (2,2 a 2,6) · 5,6 % |
  | **5** | **6 min** | **58,4 s** | **55,0 s** | **3,4 s (2,9 a 3,8) · 5,8 %** |
  | 10 | 13,5 min | 90,5 s | 84,9 s | 5,6 s (4,6 a 6,5) · 6,1 % |

  Cuanto más lejos está la parada, más difícil es acertar para los dos. La mejora es
  pequeña, pero estable entre días. A una parada apenas hay antelación: en la validación,
  esa ventaja venía sobre todo de autobuses que ya habían pasado cuando llegó el dato.
  Solo cuentan las predicciones que, según lo previsto, llegan antes que el autobús.
- **Añadir el tráfico no mejora la predicción en general, pero sí cuando hay congestión.**
  Comparamos el mismo modelo con y sin los datos de tráfico del Ayuntamiento (capa 192),
  cinco paradas por delante:
  - **En general, sin mejora demostrable.** En los recorridos bien cubiertos por sensores,
    el error medio baja solo 0,13 s, de unos 56 s, y puede ser casualidad (IC del 95 %:
    entre 0,30 s mejor y 0,01 s peor). En los recorridos sin sensores baja lo mismo
    (0,12 s). Esta era la comparación decisiva, fijada antes de ver los resultados.
  - **Con congestión a la vista, el error baja casi un 5 %** (de 98,0 a 93,2 s), pero
    son solo el 3,2 % de las predicciones: muy pocas para mover la media. Es un dato
    descriptivo, que no cambia la conclusión anterior.

  ([ADR-024](docs/07_decisiones.md), bitácora 057)
- **También avisa de si un autobús llegará más de 5 minutos tarde.** Es un segundo modelo
  que, en vez de segundos de retraso, da la probabilidad de superar los 5 minutos, y se
  puede consultar en la API. A partir de dos paradas por delante acierta algo más que la
  regla simple, pero en general no mejora lo que ya se obtiene mirando si el retraso
  previsto por el modelo principal pasa de 5 minutos. Por eso se ofrece como
  complemento, no como un resultado del trabajo (ADR-025).

Todo análisis posterior sobre la prueba es exploratorio.

### Aportaciones

1. **Una etiqueta de retraso que la fuente no da.** La EMT no publica identificador de
   vehículo, viaje ni retraso. Se reconstruyen con las posiciones y el GTFS, y el
   método se valida con una flota simulada de verdad conocida (apartado 4).
2. **Una medida de cuánto añade el tráfico** a un modelo que ya conoce el retraso del
   propio autobús, con el criterio fijado antes de evaluar: no aporta una mejora
   demostrable en general; con congestión a la vista, el error baja casi un 5 %. Un
   resultado negativo también responde a la pregunta.
3. **Un corpus que no se puede volver a descargar:** posiciones y tráfico desde el
   15/08/2026, con la respuesta original de cada fuente guardada (apartado 3).
4. **Un registro de fallos silenciosos de las fuentes y del proceso:** 23 fichas de
   errores que dan resultados creíbles pero falsos, 22 de ellas con un test que las
   vigila (apartados 3 y 5).

---

## 3. Los datos

Todas las fuentes son de acceso público y sin clave; cada enlace lleva a la original.
Viabilidad de cada una en
[docs/01_viabilidad_fuentes_valencia.md](docs/01_viabilidad_fuentes_valencia.md);
calidad medida sobre captura real en
[docs/05_hallazgos_primera_captura.md](docs/05_hallazgos_primera_captura.md).

| Fuente original | Contenido | Papel | Licencia |
|---|---|---|---|
| [EMT, capa `384`](https://geoportal.valencia.es/server/rest/services/EMT/Seguimiento_EMT/MapServer/384) | posición GPS de la flota, refresco ~29 s | fuente principal | no publicada (1) |
| [Tráfico, capa `192`](https://geoportal.valencia.es/server/rest/services/OPENDATA/Trafico/MapServer/192) | estado de congestión (410 tramos) | variables explicativas | [CC BY 4.0](https://opendata.vlci.valencia.es/dataset/estat-transit-temps-real-estado-trafico-tiempo-real) |
| [Tráfico, capa `188`](https://geoportal.valencia.es/server/rest/services/OPENDATA/Trafico/MapServer/188) | intensidad | capturada; el modelo no la usa | [CC BY 4.0](https://opendata.vlci.valencia.es/dataset/intensitat-transit-trams-intensidad-trafico-tramos) |
| [GTFS estático de la EMT](https://opendata.vlci.valencia.es/dataset/google-transit-lines-stops-bus-schedules) | rutas, paradas, horarios teóricos | referencia de horario | [CC BY 4.0](https://opendata.vlci.valencia.es/dataset/google-transit-lines-stops-bus-schedules) |
| [Renfe Cercanías, `flota.json`](https://tiempo-real.renfe.com/renfe-visor/flota.json), núcleo 40 | posición y retraso ya calculado | respaldo (plan B); sin uso en los resultados | no publicada (2) |
| [Valenbisi, capa `228`](https://geoportal.valencia.es/server/rest/services/OPENDATA/Trafico/MapServer/228) | disponibilidad de bicicletas | contexto | [CC BY 4.0](https://opendata.vlci.valencia.es/dataset/valenbisi-disponibilitat-valenbisi-dsiponibilidad) |
| [Clima, capa `157`](https://geoportal.valencia.es/server/rest/services/OPENDATA/MedioAmbiente/MapServer/157) | estaciones meteorológicas | contexto | [CC BY 4.0](https://opendata.vlci.valencia.es/dataset/estacions-atmosferiques-estaciones-atmosfericas) |

Los enlaces abren la fuente, no los datos del trabajo: las capas en tiempo real muestran
lo que hay ahora, y el portal del GTFS, la versión vigente. Para ver los datos de una
capa se le añade una consulta; por ejemplo, [los autobuses en este
momento](https://geoportal.valencia.es/server/rest/services/EMT/Seguimiento_EMT/MapServer/384/query?where=1%3D1&outFields=*&outSR=4326&f=json).

Licencias consultadas el 29/12/2026 en la ficha oficial de cada conjunto de datos.
(1) El servicio es público, pero no declara licencia ni aparece con ficha propia en el
portal de datos abiertos. (2) Es el fichero que alimenta el
[mapa de trenes de Renfe](https://tiempo-real.renfe.com/) y no declara licencia; su portal
de datos sí publica la [ubicación de los vehículos](https://data.renfe.com/dataset/ubicacion-vehiculos)
con CC BY 4.0, en otro formato.

**Volumen:** captura continua desde el 15/08. El pipeline prepara **121 días,
29,5 M de posiciones y 3,12 M de pasos por parada** (`metrics/prepare.json`); el
corpus entero son 31,7 M de filas en 57 días (bitácora 056; medidor solo en
`develop`). Los datos van
versionados con DVC, **que en `main` no tiene remoto**: se puede leer el código y
ejecutar los tests, no `dvc repro`. En `develop`, en la copia con datos, `uv run dvc
status` daba `Data and pipelines are up to date.` en `develop@7d3ab3b`, el
21/12/2026.

### Lo que las fuentes hacen mal

Es la parte menos visible del trabajo y la que más cifras cambia. Un fallo de
estas capas no lanza excepción: da resultados plausibles. Cada uno tiene una ficha
con su guardia en [`.claude/trampas/`](.claude/trampas/README.md):

- **`gid` no identifica al vehículo** (trampa 001). La tabla de la EMT se trunca y
  se reinserta entera en cada refresco, así que la intersección de `gid` entre dos
  sondeos es cero. Agrupar por `gid` da 65.000 trayectorias de un punto. La
  identidad de cada bus hay que inferirla.
- **La convención horaria alterna** (002). El sello de tiempo de la EMT viene a
  veces en UTC y a veces en hora local sellada como UTC, de un sondeo al
  siguiente: 342 alternancias en las primeras 10 h 40 min de captura (1.236
  sondeos). Corregir con un desfase fijo arregla el 79 % y deja el 21 % restante
  desplazado 2 h.
- **El payload de error parecía un sondeo** (018). El geoportal responde
  `{"error": …}` y el colector, que guarda siempre el crudo antes de parsear, lo
  escribe como uno más. Contando líneas, el 13/10 salía completo con 3 h 45 min sin
  posiciones, y el día entró en la prueba.
- **Un corte de luz deja gzip cortado** (023). El crudo es un miembro gzip por
  sondeo: un corte a mitad de escritura deja cinco ficheros cortados entre el 36 y
  el 45 % del día, y 25 bloques a ceros, inocuos pero cuyo sondeo se perdía sin
  que nadie lo contase. Se lee miembro a
  miembro y se cuenta en `metrics/curar.json`.
- **El trayecto alterna a mitad de ruta** (014). La capa publica durante 1-4
  sondeos el trayecto contrario para un bus que sigue su marcha (entre el 6,9 y el 9,0 %
  de los pasos de la 25, en agosto) y parte cada trayectoria en tres.

El registro completo son 23 fichas (índice en
[`.claude/trampas/README.md`](.claude/trampas/README.md)). Lo medido, descartado o
aceptado durante el desarrollo, con la cifra y el comando que la reproduce, está
en la [bitácora](docs/bitacora/README.md) (71 entradas): es la mejor puerta de
entrada para seguir el razonamiento.

### El recorrido de los datos

De la captura al servicio, con el código de cada etapa (rutas relativas a
[`src/project/`](src/project)) y las trampas que resuelve. Las cajas discontinuas quedan fuera del
pipeline de DVC; los cilindros son datos. Las 23 trampas están repartidas entre las
etapas donde se arreglan.

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 450, "nodeSpacing": 60, "rankSpacing": 48}}}%%
flowchart TD
    fuentes[/"Fuentes en vivo<br/>buses EMT · tráfico municipal · Valenbisi · Renfe · meteorología"/]

    captura["<b>1 · Captura</b><br/>ingest/collect.py · ingest/sources.py<br/>guarda el crudo antes de interpretarlo<br/><i>3 trampas</i>"]:::fuera
    crudo[("crudo")]:::dato
    gtfs[("GTFS<br/>horario y trazados")]:::dato
    meteo[("meteorología<br/>solo en el crudo, aún no es variable")]:::dato

    subgraph dvc["Pipeline reproducible (DVC)"]
        curado["<b>2 · Curado</b><br/>ingest/reprocesar.py · ingest/sources.py<br/>interpreta y deduplica cada sondeo<br/><i>8 trampas</i>"]
        buses[("posiciones de bus<br/>sin identidad")]:::dato
        trafico[("estado del tráfico")]:::dato
        etiquetado["<b>3 · Identidad y etiquetado</b><br/>prepare.py · tracking.py<br/>gtfs.py · mapmatching.py · etiquetado.py<br/>reconstruye cada bus, lo sitúa en su ruta<br/>y mide el retraso en cada parada<br/><i>10 trampas</i>"]
        pasos[("paso por parada<br/>con su retraso")]:::dato
        disponibilidad["<b>4 · Disponibilidad y cobertura</b><br/>features.py · trafico.py<br/>cuándo se supo cada paso<br/>y qué sensores cubren cada ruta<br/><i>1 trampa</i>"]
        variables["<b>5 · Variables</b><br/>features.py · trafico.py<br/>solo lo que ya se sabía<br/>partición temporal por días"]
        tablas[("entrenamiento · prueba")]:::dato
        modelos["<b>6 · Entrenamiento y evaluación</b><br/>train.py · predict.py · evaluate.py · explicar.py<br/>XGBoost sin tráfico, con tráfico y más de 5 min<br/>frente a los baselines, IC 95 % por viajes y por días<br/>explicación SHAP"]
    end

    servicio["<b>7 · Servicio</b><br/>services/ · api/ · ui/app.py<br/>API REST: retraso y más de 5 min<br/>interfaz web sobre la API<br/>demo en vivo por parada, que no es un resultado<br/><i>1 trampa</i>"]:::fuera

    fuentes --> captura
    captura --> crudo --> curado
    captura -.->|revisado a mano| gtfs
    captura -.-> meteo
    crudo -.->|el de hoy, cada 40 s| servicio
    curado --> buses --> etiquetado
    curado --> trafico
    gtfs --> etiquetado
    etiquetado --> pasos --> disponibilidad
    buses -->|hora de llegada| disponibilidad
    gtfs --> disponibilidad
    captura -.->|geometría de los tramos| disponibilidad
    pasos --> variables
    disponibilidad --> variables
    trafico --> variables
    variables --> tablas --> modelos
    gtfs -->|frecuencia de paso| modelos
    modelos -- modelos --> servicio
    gtfs -.->|copia propia de la demo| servicio

    classDef dato fill:#fff8e1,stroke:#b8860b,color:#5a4500
    classDef fuera stroke-dasharray:5 4
```

Renfe, Valenbisi y la capa 188 se capturan y se curan, pero ninguna variable del
modelo sale de ellas.

---

## 4. Cómo se fabrica la etiqueta

Es el núcleo del trabajo. La EMT no publica identificador de vehículo ni
`trip_id`; el ETL reconstruye:

1. **Identidad** ([`tracking.py`](src/project/tracking.py)): empareja posiciones
   entre sondeos con un coste con predicción y una puerta física de velocidad.
2. **Viajes y paso por parada** ([`etiquetado.py`](src/project/etiquetado.py)):
   proyecta cada posición sobre la geometría del trazado
   ([`mapmatching.py`](src/project/mapmatching.py)) e interpola el instante de
   paso por cada parada. La abscisa se proyecta: el `shape_dist_traveled` del feed
   no es distancia sino el horario reescalado (trampa 010).
3. **Viaje programado y retraso:** se elige la versión del GTFS por fecha de
   servicio ([`gtfs.py`](src/project/gtfs.py), [docs/09_gtfs_emt.md](docs/09_gtfs_emt.md))
   y el retraso es el paso observado menos el programado.
4. **El «ahora» de una fila** es cuándo se supo su retraso (`t_disp`, unos 81 s
   después del paso, mediana), no cuándo ocurrió. Ninguna variable cuenta lo que
   aún no había llegado (trampa 017, ADR-022).

Cada etapa se valida contra una flota simulada con verdad conocida
([`tests/conftest.py`](tests/conftest.py)): sin verdad conocida no se distingue
«60 trayectorias» de «60 trayectorias correctas».

---

## 5. Cómo está comprobado

- **Tests sin red** sobre payloads reales con sus rarezas dentro
  ([`tests/fixtures.json`](tests/fixtures.json)).
  `uv run pytest`: 435 pasan y 5 son `xfail`, límites conocidos y declarados.
- **Flota simulada con verdad conocida** para el tracker y el etiquetado
  ([`tests/test_tracking.py`](tests/test_tracking.py),
  [`tests/test_etiquetado.py`](tests/test_etiquetado.py)).
- **Trampas con guardia:** una ficha no pasa a `cerrada` sin un test que la guarde
  ([`.claude/tests/test_trampas.py`](.claude/tests/test_trampas.py)).
- **Auditoría de mutantes:** cada invariante se rompe a propósito y se comprueba
  que algún test cae ([`auditoria/`](auditoria/README.md),
  [docs/11_auditoria_tests.md](docs/11_auditoria_tests.md)).
  De 222 mutantes aplicados a esta versión (`develop@7160d42`, sin contar los dos
  de control), 214 se detectan, y siempre cae el test que el catálogo declara, si
  declara uno. Los 8 que sobreviven estaban previstos: uno es inalcanzable (005) y
  dos son reglas sin test, que la línea llegue intacta del parser (071) y que una
  trayectoria se corte en viajes (073). Otros 26 mutantes del catálogo tocan
  ficheros que solo están en `develop`
  ([`main.json`](auditoria/resultados/main.json)).
- **Split temporal**, nunca aleatorio: con series de posiciones un reparto
  aleatorio filtra el futuro. Baselines obligatorios: horario teórico y
  persistencia (con y sin el sesgo del tramo).
- **Prueba prerregistrada y usada una vez.** Una mejora es una diferencia sobre
  los mismos viajes cuyo IC del 95 %, remuestreando viajes y días, no contiene el
  cero.

---

## 6. Limitaciones conocidas

- **La asignación pliega al viaje siguiente** el 3-4 % de los viajes, y el 52 % de
  los que salen con más de 5 min de retraso (bitácora 038, issue #21; medidor solo en `develop`). Se pierden
  justo los retrasos grandes. Relacionado, el giro en cabecera (issue #20).
- **El 10,9 % del entrenamiento** estaba etiquetado con el horario de verano en
  días en que regía otro (bitácora 037, issue #33; la consulta sobre la tabla de entrenamiento no se
  publica).
- **Una sola ventana de prueba, de 12 días** (issue #38): el veredicto sobre la capa
  192 cambia con el día que el criterio descarta (bitácora 057), y las versiones
  posteriores del GTFS contradicen del 8 al 47 % de la prueba (bitácora 058;
  medidor solo en `develop`).
- **El servido en tiempo real es pendiente** (ADR-016): la API recibe el vector de
  variables ya calculado.

### Demo en vivo por parada

Una parada, los buses que van hacia ella y su retraso predicho, con un marcador
de lo que se acertó. **Es una demo, no un resultado del TFM:** no entra en
ninguna cifra de arriba. [`services/vivo.py`](src/project/services/vivo.py) relee
el crudo de hoy cada 40 s y la sirve por `GET /vivo/paradas` y
`GET /vivo/parada/{stop_id}`; la página está en
[`ui/app.py`](src/project/ui/app.py). Corre en el PC con su propia carpeta de datos.
Guion de montaje: <https://github.com/Oppen-OC/TFM/blob/develop/docs/13_guion_demo.md>
(solo en `develop`).

---

## 7. Repositorio y cómo ejecutarlo

```text
.
├── src/project/
│   ├── config.py        # Pydantic Settings (.env): única fuente de configuración
│   ├── ingest/          # captura y parseo; fuera del grafo de DVC
│   ├── tracking.py      # identidad de vehículo
│   ├── gtfs.py · mapmatching.py · etiquetado.py · prepare.py
│   ├── features.py      # compartido entre entrenamiento e inferencia
│   ├── train.py · predict.py · evaluate.py · explicar.py
│   └── api/ · services/ · ui/
├── tests/               # sin red; fixtures con los payloads reales
├── auditoria/           # auditoría de mutantes
├── docs/                # alcance, viabilidad, decisiones (ADR), bitácora
├── metrics/ · figuras/  # cifras y SHAP versionados
└── dvc.yaml · params.yaml
```

Dirección de dependencias, nunca al revés: `ui/ ─HTTP→ api/ → services/ →
predict / train / features → config`. `ingest/` no importa de aguas abajo (corre
en una Raspberry sin sklearn ni FastAPI) y la UI nunca carga el modelo.

Requisitos: Python ≥ 3.10 y [uv](https://docs.astral.sh/uv/). Referencia: Windows
con PowerShell.

```powershell
uv sync
uv run pytest
uv run ruff format --check . ; uv run ruff check .
```

La CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) ejecuta esas
comprobaciones. Con datos (solo en `develop`, `main` no tiene remoto de DVC):

```powershell
uv run dvc repro                                         # el pipeline entero
uv run uvicorn project.api.main:app --port 8000          # API; Swagger en /docs
uv run python -m project.ui.app                          # UI en http://localhost:8080
```

Variables de entorno en [`.env.example`](.env.example), la fuente de verdad. Los
modelos (`models/*.pkl`) los versiona DVC: en `main` no están y la API arranca
sin predecir.

---

## 8. Ramas

- **`main`** es la versión revisada: el código, las pruebas, las métricas, la
  bitácora y las fichas de trampas, sin el material de trabajo.
- **`develop`** es el trabajo en curso y contiene todo `main` más: los medidores
  de análisis (`src/project/analysis/medir_*` y sus tests), los notebooks de
  exploración, el dashboard de la ingesta, el despliegue de la Raspberry
  (`deploy_pi/`), los planes y diseños de cada tarea y los resultados completos de
  la auditoría.

**Algunas referencias de `main` apuntan a material que solo está en `develop`:**
las entradas de la bitácora citan el medidor que produjo cada cifra, y esos
medidores no se publican en `main`. La cifra y el comando están escritos; para
reproducirlos hay que ir a `develop`.

---

**Daniel Alpeñes.** Sin licencia declarada: uso académico. Datos: Ajuntament de
València, EMT València y Renfe; enlaces y licencia de cada fuente en el
[apartado 3](#3-los-datos).
