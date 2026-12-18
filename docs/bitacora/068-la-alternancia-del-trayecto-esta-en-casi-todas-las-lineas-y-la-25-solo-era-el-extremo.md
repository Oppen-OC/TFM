---
id: 068
titulo: La alternancia del trayecto está en casi todas las líneas y la 25 solo era el extremo; ~1.000 cambios de sentido con vuelta al día frente a ~30 por azar, y desde septiembre la peor es la 67
fecha: 2026-12-18
tipo: medicion
capa: fuentes
capitulo: calidad-dato
impacto: medio
estado: mitigado
evidencia: uv run python -m project.analysis.medir_alternancia 2026-08-20 2026-08-27 2026-09-24 2026-10-15
trampa: 014
---

## Qué se observó

La ficha 014 y las entradas 026 y 029 tratan la alternancia como un fenómeno
sobre todo de la 25, «también en la 99 y en otras». Medida sin el tracker, con
el recuento de buses por (línea, trayecto) en cada sondeo, está en casi todas
las líneas:

- **Transferencias con vuelta** (un sentido pierde 1 bus, el otro gana 1 y los
  dos recuentos vuelven en 1-4 sondeos): 1.076, 1.072, 828 y 866 el 20/08,
  27/08, 24/09 y 15/10, sobre 307.377, 315.102, 278.237 y 259.188 posiciones.
- **Control** (la serie del otro sentido desplazada en el tiempo): 35, 26, 17
  y 27. **Bus extra** (un sentido gana 1 sin que el otro pierda y vuelve), lo
  que daría otro vehículo y no un cambio de texto: 105, 113, 118 y 88.
- **Por línea**, neto del control por 1.000 posiciones, media de los cuatro
  días: de 38 líneas, 5 pasan de 5, 23 están entre 1 y 5, y 10 por debajo de 1
  (100, 7, 6, 60 y 14 en cero).
- **La 25 era el extremo y dejó de serlo**: 27,9 y 22,6 en agosto, 0,6 el 24/09
  y sin publicar el 15/10 (entrada 025). La 67 pasa de 1,8 y 1,5 en agosto a
  12,5 y 8,7. La 35 es estable (6,1 · 5,8 · 4,7 · 4,6), la 31 también (≈1,1).

## Cómo se midió

```
uv run python -m project.analysis.medir_alternancia 2026-08-20 2026-08-27 2026-09-24 2026-10-15
```

El medidor lee `data/curated/source=emt_buses`,
ordena los sondeos por `ts_ingest_utc` y cuenta, por línea, los patrones de
arriba en las dos direcciones. No usa `rastrear`, ni orden de filas ni
emparejamiento, así que no le afectan las trampas 004, 012 ni 022.

Límites del instrumento, que hacen de la cifra una **cota inferior**:

- quedan fuera las líneas que ese día publican más de dos textos de
  `trayecto` (variantes): el 20,3 %, 12,0 %, 21,6 % y 9,1 % de las posiciones;
- solo cuenta cambios limpios de ±1: dos buses que cambian a la vez, o un giro
  real coincidente, se escapan o caen en el control.

Lo motivó una revisión adversarial (sesión del 17-18/12) que partía de que la
fuente publica bien el sentido. Además de lo anterior, comprobó que la capa
solo trae `gid`, `linea`, `trayecto` y `fecha` (no hay campo que contraste), y
que las F no se concentran en sondeos con filas anómalas (trampa 011) ni con la
convención `YA_EN_UTC` (trampa 002: 7,4 % de los eventos frente al 8,5 %). Una
prueba cinemática con vecino más cercano sobre la 25 del 20/08 —F avanza entre
A y C en 14 de 16 eventos con ≤4 buses en la línea y en el 74,8 % de 147 con
≤5— se reprodujo, pero su script no está versionado: no se cita como cifra.

## Por qué importa

- El sesgo que la 026 describía como «las costeras se pierden» es en parte un
  coste repartido: del orden de un millar de cortes potenciales de trayectoria
  al día, frente a las ~6.200 trayectorias diarias de la 029. El cosido de la
  029 es general (no filtra por línea), así que ya los trata; lo que cambia es
  la lectura, no el pipeline.
- Las pruebas de la 029 —«la 25 mejora, el resto ±0,8 %»— se hicieron con la
  25 en su máximo. Con la alternancia desplazada a la 67, la 35 o la 95, la
  eficacia del cosido en esas líneas no está medida.
- Que la intensidad cambie de línea en semanas (25 → 67) sugiere que depende
  del equipo embarcado o del vehículo asignado, no de la línea. No comprobado:
  la capa no publica identificador de vehículo (trampa 001).

## Qué se hizo / qué queda abierto

Hecho: el medidor, esta entrada y la causa de la ficha 014 corregida.

Abierto:

- Qué texto es el verdadero se infiere por mayoría (A y C coinciden) y por la
  cinemática; no hay campo ni dato externo que lo confirme. Si el tribunal lo
  pregunta, esa es la respuesta y su límite.
- Medir el efecto del cosido (pasos recuperados) por línea en octubre, no solo
  en la 25 de agosto.
- Contar también las líneas con variantes, emparejando los textos por sentido.

## Para la memoria

> La fuente de posiciones publica en ocasiones el sentido contrario para un
> vehículo que mantiene su marcha, durante uno a cuatro sondeos. El fenómeno se
> midió sin intervención del seguimiento, a partir del número de vehículos
> publicados en cada sentido y sondeo: un sentido pierde un vehículo, el opuesto
> lo gana y ambos recuentos se restablecen en menos de dos minutos. En cuatro
> jornadas entre agosto y octubre se registraron entre 828 y 1.076 episodios
> diarios, frente a entre 17 y 35 esperables por coincidencia, estimados
> desplazando en el tiempo la serie de uno de los sentidos. El patrón alternativo
> que produciría un vehículo adicional resultó entre siete y diez veces menos frecuente. La
> anomalía afecta a 28 de las 38 líneas medidas con al menos un episodio por cada
> mil posiciones, con una intensidad muy desigual: la línea más afectada en
> agosto, con 23-28 episodios por mil posiciones, descendió a 0,6 en septiembre,
> mientras otra línea pasó de menos de 2 a más de 12. La cifra constituye una cota
> inferior, al excluir las líneas que publican más de dos denominaciones de
> sentido (entre el 9 y el 22 % de las posiciones según el día). La corrección
> aplicada en el seguimiento no distingue por línea, por lo que trata la anomalía
> donde se produzca; la denominación correcta se infiere de la coincidencia del
> sentido antes y después del episodio y de la continuidad del movimiento, ya que
> la fuente no publica ningún otro campo que permita contrastarla.
