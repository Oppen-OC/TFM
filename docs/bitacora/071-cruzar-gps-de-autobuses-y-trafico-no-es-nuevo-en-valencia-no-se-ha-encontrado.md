---
id: 071
titulo: Cruzar GPS de autobuses y tráfico no es nuevo (Melbourne 2009, Google 2020, A Coruña 2026); no se ha encontrado ningún trabajo que lo haga en València para predecir el retraso, y la frase «nadie había cruzado las dos fuentes» se retira
fecha: 2026-12-29
tipo: descarte
capa: fuentes
capitulo: metodologia
impacto: alto
estado: aceptado
evidencia: "búsqueda del 29/12/2026 en la web, OpenAlex y GitHub; https://doi.org/10.1186/s12544-026-00815-3; https://arxiv.org/abs/2007.00882; https://github.com/meneeses/valencia-live"
trampa: —
---

## Qué se observó

El README afirmaba que nadie había cruzado las posiciones de la EMT con el estado
del tráfico, sin ninguna búsqueda detrás. Se buscó con intención de desmentirlo.

**La idea general está hecha**, y también en España:

| trabajo | qué cruza | qué se ha leído |
|---|---|---|
| [Mazloumi et al., 2009](https://www.worldtransitresearch.info/research/3255), Melbourne | GPS de una línea y detectores SCATS; el modelo con tráfico supera al histórico y al horario | resumen |
| [Mazloumi, Currie y Rose](https://wctrs-society.com/wp-content/uploads/abstracts/lisbon/general/03377.pdf), Melbourne | lo mismo, con intervalos de predicción | parte del texto |
| [Lei et al., 2017](https://doi.org/10.1109/dasc-picom-datacom-cyberscitec.2017.42) | posición GPS y flujo de tráfico en tiempo real | resumen |
| [Ma et al., 2019](https://doi.org/10.1016/j.trc.2019.06.008) | tiempo de viaje del autobús con tráfico en tiempo real | solo la ficha |
| [Barnes et al., 2020](https://arxiv.org/abs/2007.00882) (BusTr, Google) | previsión de tráfico de Google Maps; sin ella el MAPE empeora un 16 % | secciones de resultados |
| [Montero-Lamas et al., 2026](https://doi.org/10.1186/s12544-026-00815-3), A Coruña | gestión de flota y sensores viarios en cuatro corredores; predice tiempo de viaje | resumen |

**En València** no se ha encontrado ningún trabajo que prediga el retraso con las
dos fuentes. Lo más cercano:

- [`valencia-live`](https://github.com/meneeses/valencia-live), repositorio creado
  el 23/12/2026: enseña a la vez autobuses y tráfico en un mapa. Según su
  README no guarda histórico, y no menciona predicción. Basta para que «nadie las había cruzado» sea falso.
- [Rubio, 2021](https://riunet.upv.es/handle/10251/173621), TFG de la UPV: predice
  llegadas de autobús en tiempo real. El resumen no nombra la entidad de transporte
  ni menciona datos de tráfico. **Falta leer el texto completo.**
- Un [TFM de la UPV](https://riunet.upv.es/server/api/core/bitstreams/5d43cc79-6e50-461b-9284-bfdc09b984c2/content)
  predice el tráfico de la ciudad con redes neuronales, sin autobuses.

En Málaga, [GPBus](https://doi.org/10.1007/978-3-031-90065-5_18) predice retrasos de
autobús; en lo consultado no aparecen sensores de tráfico.

## Cómo se midió

Once búsquedas web en español e inglés, tres consultas a OpenAlex y tres a
GitHub, sobre: EMT València y retraso; GPS y detectores; otras ciudades españolas;
y estudios donde el tráfico no mejora la predicción.

```bash
curl -G https://api.openalex.org/works --data-urlencode "search=bus Valencia Spain traffic delay GPS prediction"
curl -G https://api.openalex.org/works --data-urlencode 'filter=title_and_abstract.search:bus AND (delay OR "arrival time" OR "travel time") AND Valencia AND Spain'
gh search repos "emt valencia bus delay"
```

**Lo que no cubre:** Scopus, Web of Science, TESEO y los repositorios de otras
universidades. No encontrar un trabajo no prueba que no exista.

## Por qué importa

La originalidad no puede apoyarse en la fusión de fuentes: un miembro del tribunal
la desmiente con una búsqueda. Sí se sostienen el caso de València, la etiqueta
reconstruida sin identificador de vehículo y la medida del aporte del tráfico
sobre un listón que ya conoce el retraso del propio autobús.

Además, BusTr encuentra que el tráfico ayuda, y aquí no (ADR-024, bitácora 057).
Pero Mazloumi et al. (2009), cuyos dos modelos conocen el retraso del autobús,
obtienen una mejora menor y en un tramo ninguna: el resultado de aquí tiene
precedente (corregido el 29/12/2026 tras leer el texto). No es una contradicción directa: BusTr está pensado para
redes **sin** seguimiento en tiempo real, donde el tráfico es la única señal del
día. Que la diferencia se deba a eso es una hipótesis, no algo medido.

## Qué se hizo / qué queda abierto

- El README ya no dice «nadie había cruzado las dos fuentes».
- Leído casi completo el mismo día, el artículo de A Coruña explica y no anticipa. El TFG
  de Rubio es de acceso cerrado y no se ha podido leer.
- Repetida el mismo día en OpenAlex, Crossref, Google Scholar y RiuNet: tampoco aparece
  ninguno para València. Scopus y Web of Science siguen sin consultar, por falta de acceso.
- Pendiente: `docs/00` dice que la fusión «no está publicada para València». Se
  sostiene como «no se ha encontrado».

## Para la memoria

> La combinación de posiciones de autobuses con medidas de tráfico cuenta con
> antecedentes desde al menos 2009, tanto con detectores de aforo como con
> previsiones de tráfico a gran escala, y en España se ha aplicado recientemente a
> corredores de A Coruña. En la búsqueda realizada en diciembre de 2026 no se
> encontró ningún trabajo que utilizara ambas fuentes para predecir el retraso de
> los autobuses de València, si bien no se consultaron las bases de datos de
> suscripción. La aportación de este trabajo no reside, por tanto, en la idea de
> combinar ambas fuentes, sino en construir la etiqueta de retraso a partir de
> datos abiertos que no identifican al vehículo y en medir, con un criterio fijado
> antes de evaluar, cuánto añade el tráfico a un modelo que ya conoce el retraso
> del autobús.
