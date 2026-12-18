---
id: 023
titulo: Un miembro gzip cortado a mitad de fichero tira el resto del día, y un bloque a ceros se pierde en silencio
estado: cerrada
capa: fuentes
detectada: 2026-12-18
test: tests/test_persistencia.py::test_read_raw_salta_un_miembro_cortado_a_mitad_de_fichero
---

## Síntoma

Con el crudo traído de la Pi el 18/12, `curar` revienta con `zlib.error:
invalid distance too far back` en `emt_buses` del 17/11. `gzip.open` sobre el
fichero entero había leído 1.007 de los 2.832 sondeos de ese día. Pasa lo mismo
en otros cuatro ficheros (EMT 07/12 y Renfe 17/11, 24/11 y 07/12), que se cortan
entre el 36 % y el 45 % del día. Con `tolerar_cola=True` no hay error: se pierde
medio día sin avisar. Otros 25 ficheros tienen un bloque de 600-2.600 bytes a
cero en lugar de un miembro: `gzip.open` lo salta sin excepción y el sondeo de
ese bloque se pierde sin que nadie lo cuente (issue #36).

## Causa

`append_raw` escribe **un miembro gzip por sondeo**, en modo append. Un corte de
luz a media escritura puede dejar dos rastros. El primero es un miembro cortado
con el sondeo siguiente justo detrás: el descompresor sigue leyendo a través de
la frontera y falla. El segundo es el bloque asignado sin escribir, todo a ceros
(ext4). `read_raw` recorre ahora el fichero miembro a miembro
(`sources.miembros_gzip`). Si un miembro está roto, salta a la siguiente
cabecera que descomprime con un CRC válido. Cuenta los cortados y los bloques a
cero en `metrics/curar.json`. Un miembro roto **al final** sigue siendo la cola
que el colector está escribiendo, así que da `EOFError`.

## Por qué se vuelve a caer aquí

`gzip.open` es lo que pide un `.gz`, y lee bien los ficheros de varios miembros.
Además ya salta el relleno de ceros, de lo que este corpus depende desde agosto
(bitácora 011). Por eso el día dañado parece un problema de cola y se tolera,
cuando a mitad de fichero no lo es. `gzip -t` tampoco ayuda: marca igual los
25 bloques de ceros, que son inocuos, y los 5 cortes, que no lo son.

## Guardia

`tests/test_persistencia.py::test_read_raw_salta_un_miembro_cortado_a_mitad_de_fichero`:
corta un miembro a mitad del fichero y exige los N−1 sondeos restantes, en
orden, con `cortados == 1`. El test hermano `…_cuenta_el_miembro_sustituido_por_ceros`
cubre los bloques a cero. La pone en rojo el mutante 242 (`read_raw` vuelve a
`gzip.open`). El mutante 232, que toma un miembro roto a mitad de fichero por la
cola, lo detecta `test_elegir_capturas_salta_un_miembro_corrupto_a_mitad_de_fichero`.
