---
id: 017
tema: puerta · issue #14, predicciones hacia la última parada del viaje
fecha: 2026-12-19
fuentes: src/project/services/vivo.py (candidatos, Marcador, _resultado), src/project/etiquetado.py (_asignar_tramo 325, conflictos 519-528, cruces 127), src/project/tracking.py (rastrear), bitácora 066, issue #14
estado: corregido
ronda: 2
nota: 0/1
---

## P1 · la última parada depende del trip_id de este ciclo
<!-- concepto: trip-id-se-reasigna-cada-ciclo -->

El arreglo decide que la parada objetivo es «la última del viaje» con el patrón
del `trip_id` que el bus tiene en este ciclo (`paradas_de(feed_version,
shape_id, trip_id)`, máximo de `stop_sequence`), y cada ciclo reetiqueta el día
entero. Un bus A tiene en un ciclo un `trip_id` cuyo patrón no acaba en la 2277
y se congela su predicción hacia ella; dos ciclos después le toca otro `trip_id`
cuyo patrón sí acaba ahí. (1) ¿Por qué puede cambiar de `trip_id` un bus entre
ciclos? Nombra el mecanismo de `etiquetado.py`. (2) ¿Qué pasa con la congelada
si el filtro actúa solo al congelar? ¿Y si actúa también al mostrar?

**Respuesta:**

> porque se clasifico erroneamente en el ciclio anterior, ya sea por un cambio
> de direccion o por algun corte inesperado, el mecanismo si no me equivoco es
> el de AFC. No lo se, dimelo

**Veredicto:** fallada

_Rondas._ Ronda 1, fallada: no hay AFC en el repo; (2) en blanco. Pista: el
`trip_id` no viene en el payload, lo elige el etiquetado cada ciclo con el
prefijo visto; mirar `etiquetado.py:325` (`_asignar_tramo`) y `:519-528`. Para
(2), qué necesita `Marcador.verificar` y con qué `trip_id` decidiría el filtro
al mostrar.

**Respuesta (ronda 2):**

> El criterio se basa en el algoritmo, hungaro, comparando la posicion actual
> con la posicion predicha, pero tambien hay mecanismos para verificar a
> posteriori si esa posicion es correcta o se invirtio una ruta. Si el prefijo
> crece normalmente se crean nuevas lineas de bus, si dos buses quieren el
> mismo trip_id no se bien que pasa, dimelo. No se que pasa con la congelada,
> dimelo

**Veredicto (ronda 2):** fallada

_Respuesta completa._

- **Húngaro no es esto.** El emparejamiento de Hungarian con posición predicha
  es `tracking.rastrear`: da el `viaje_id`, la identidad física del bus. El
  `trip_id`, el viaje programado, lo pone después `etiquetado._asignar_tramo`.
- **(1) Asignación por coste sobre el prefijo.** `_asignar_tramo` puntúa los
  trazados (cobertura, avance) y, entre los aptos, se queda el viaje programado
  de menor `coste_s`, la desviación frente al horario, con los pasos vistos
  hasta el ciclo. Con más pasos cambian la cobertura y el coste: el mejor
  ajuste puede pasar a una variante (otro `shape_id`, otro final) o a una
  salida cercana. No crea líneas: cambia de viaje programado.
- **Conflictos** (`etiquetado.py:519-528`): si dos `viaje_id` reclaman el mismo
  (`fecha_servicio`, `trip_id`), gana el de menor `coste_s`; el otro queda
  `motivo = "conflicto"` y **sus pasos salen**. Ese bus desaparece de `sabidos`
  ese ciclo, y el ganador puede cambiar al ciclo siguiente.
- **(2) Solo al congelar.** Lo congelado antes del cambio sigue en el
  `Marcador` y en pantalla (el bucle «lo ya congelado sigue a la vista»): queda
  en «⏳» para siempre, igual que hoy. Además su `stop_sequence` es la del patrón
  viejo; `verificar` casa por (`fecha`, `viaje_id`, `stop_sequence`) y con otro
  patrón la numeración cambia: huérfana, o casada con otra parada.
- **También al mostrar.** Habría que decidir con el `trip_id` de ahora (el del
  último paso sabido) o guardar la decisión en la `Prediccion` al congelar. Con
  el de ahora, la fila cambia de estado entre ciclos sin que el bus se mueva;
  guardado, es estable pero puede quedar viejo.
- Ninguno da error: el caso es raro (bitácora 066, 0/109 en la muestra) y se ve
  en pantalla; basta con nombrarlo como techo conocido.

## Por qué importa

El «final del viaje» no es un hecho del bus, es una propiedad del `trip_id`
asignado, y el `trip_id` se reasigna en cada ciclo. Todo filtro que dependa de
él hereda esa inestabilidad.
