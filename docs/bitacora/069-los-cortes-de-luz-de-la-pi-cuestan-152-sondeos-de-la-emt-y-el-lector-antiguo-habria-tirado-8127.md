---
id: 069
titulo: Los cortes de luz de la Pi cuestan 152 sondeos de la EMT en 121 días (0,05 %), lo que tarda en volver a arrancar; el lector antiguo habría tirado 8.127 más por los cinco miembros gzip que dejaron cortados
fecha: 2026-12-18
tipo: medicion
capa: fuentes
capitulo: calidad-dato
impacto: medio
estado: aceptado
evidencia: uv run python -m project.analysis.auditar_persistencia --sources emt_buses trafico_estado trafico_intensidad valenbisi renfe_cercanias --csv auditoria.csv; uv run python -m project.analysis.medir_cortes_pi; uv run python -m project.ingest.reprocesar --dry-run (crudo traído de la Pi el 18/12, 15/08-17/12)
trampa: 023
---

## Qué se observó

Sobre los **608** ficheros del crudo, del 15/08 al 17/12 (cinco fuentes, 752.094
miembros gzip íntegros), hay dos clases de daño:

- **5 miembros cortados a mitad de fichero**: EMT el 17/11 y el 07/12, Renfe el
  17/11, el 24/11 y el 07/12. `gzip.open`, el lector anterior, se paraba con
  `zlib.error` habiendo leído entre el **36 y el 45 %** de esos días.
- **35 bloques a cero**, en 33 ficheros, y ningún byte de basura no nula.
  `gzip.open` los saltaba sin avisar.

Leyendo todo el corpus, `gzip.open` habría devuelto **743.967** sondeos de
752.094: **8.127 perdidos (1,08 %)**, todos en esos cinco días. Leyendo miembro a
miembro (trampa 023), lo único que no se recupera es el sondeo que el corte dejó
a medias.

Ninguna de las dos huellas está sola. Cada daño coincide con un **hueco de
captura** entre el sondeo anterior y el siguiente:

| fuente | daños | sondeos que faltan |
|---|---|---|
| EMT | 15 | 152 de 332.425 (0,046 %) |
| Renfe | 17 | 1.413 (1.255 son del 21/08) |
| tráfico, estado | 3 | 6 |
| tráfico, intensidad | 2 | 2 |
| Valenbisi | 3 | 6 |

En la EMT el hueco mediano es de **217 s (3,6 min)**. El más largo, de 949 s, es
el del 29/10, y en total suman 85 min. Las fuentes caen juntas y en el mismo
instante: son unos **15 cortes** de la Pi. Hay dos daños solo de Renfe. El del
22/08 deja un hueco de 2,9 min. El del 21/08 abarca de 01:54 a 12:28 UTC y cubre
el silencio nocturno legítimo de Renfe (bitácora 061): no es un corte de 10 h.

Los bloques a cero son **más pequeños** que un miembro: 447 B frente a una
mediana de 8.898 B en Renfe el 02/11, y 692 B frente a 4.533 B en la EMT. Lo que
el sistema de ficheros dejó sin escribir es un append a medias, no un sondeo
entero puesto a cero.

## Cómo se midió

```
uv run python -m project.analysis.auditar_persistencia --sources emt_buses trafico_estado trafico_intensidad valenbisi renfe_cercanias --csv auditoria.csv
uv run python -m project.analysis.medir_cortes_pi
uv run python -m project.ingest.reprocesar --dry-run
```

- `auditar_persistencia` cuenta, fichero a fichero, los miembros íntegros, los
  rotos y los huecos a cero, y lo que devuelve `gzip.open`.
- `medir_cortes_pi` mide el hueco entre los sondeos que rodean cada daño. Lo
  convierte en sondeos perdidos con el paso mediano del fichero: 30 s en la EMT
  y en Renfe, 300 s en el estado del tráfico y en Valenbisi, 900 s en la
  intensidad.
- Los cinco recuentos «por miembros» coinciden con los del issue #36 (2.832,
  2.814, 2.425, 2.827 y 2.814).
- `reprocesar --dry-run` recorre el corpus entero sin excepción y cuenta los
  mismos 5 cortados y 35 bloques.
- **El instrumento antes que lo medido.** Antes de contar cada daño como un
  sondeo, se comparó el tamaño de los bloques a cero con el de los miembros
  vecinos. Resultaron más pequeños, y por eso la pérdida se mide en tiempo y no
  en miembros. Un miembro vacío en `trafico_intensidad` del 18/08, que
  `read_raw` ya saltaba, tumbaba la primera versión del medidor.

## Por qué importa

La pérdida real por los cortes de luz es pequeña: el 0,046 % de los sondeos de
la EMT, en huecos de unos 4 min que el tracker ya trata como sondeos perdidos.
Lo que habría hecho daño es el lector:

- **Sin tolerancia de cola**, `curar` no corría, y el pipeline se quedaba en el
  crudo del 17/11.
- **Con tolerancia de cola**, como lee la demo en vivo, se perdían 8.127
  sondeos: medio día en cinco días, unas 230 veces lo que costaron esos cinco
  cortes (35 sondeos, 7 cada uno), y sin ningún error.

`gzip -t` no sirve para separar unos ficheros de otros: marca 30, de los que solo
5 tumbaban el lector.

Los cortes no se reparten por igual: 2 en agosto (22 y 24/08), ninguno hasta el
29/10 y 13 entre el 29/10 y el 15/12.

## Qué se hizo / qué queda abierto

- `read_raw` lee miembro a miembro (issue #36, trampa 023). `metrics/curar.json`
  cuenta `miembros_cortados` y `bloques_ceros` por fuente.
- Queda abierto proteger la Pi: un SAI, o un `fsync` en `append_raw`. Ninguna de
  las dos evita el hueco, que es lo que cuesta sondeos. Lo que haría falta es
  que la Pi no se apagase.
- No hay test que guarde la cifra. Es una medición del corpus, no un invariante.

## Para la memoria

> El colector escribe el dato crudo en ficheros diarios comprimidos, con un bloque
> gzip independiente por consulta. Entre agosto y diciembre de 2026, el equipo de
> captura sufrió unos quince cortes de suministro eléctrico. Cada uno dejó en el
> crudo un bloque a medio escribir, cortado o relleno de ceros, y un hueco de
> captura de 3,6 minutos de mediana, el tiempo que el equipo tarda en arrancar de
> nuevo. En la flota de la EMT se perdieron así 152 de 332.425 consultas, el
> 0,05 % del corpus. Ese hueco es irrecuperable, porque ninguna fuente guarda
> histórico. El efecto del bloque dañado, en cambio, dependía del lector. Un
> descompresor que trata el fichero como un único flujo se detiene en el primer
> bloque cortado, y en cinco días de captura habría descartado entre el 55 y el
> 64 % del día, 8.127 consultas en total, unas 230 veces lo que costaron esos
> cinco cortes, y en el modo tolerante sin emitir ningún error. Leyendo bloque a bloque y
> reanudando en el siguiente bloque íntegro, la pérdida queda en la consulta
> interrumpida, y cada bloque descartado se contabiliza en las métricas de la
> etapa de curado.
