---
id: 029
tema: puerta · issue #39, mutante 037
fecha: 2026-12-22
fuentes: src/project/tracking.py (_dentro_de_la_puerta, _suavizar_intercambios), auditoria/mutar.py (clasificar), trampas/008, bitacora/012, bitacora/015
estado: corregido
ronda: 2
nota: 0/1
---

## P1 · la puerta física del suavizado
<!-- concepto: el-instrumento-miente-primero -->

El mutante 037 quita la comprobación física del suavizado de intercambios. La
suite sigue en verde y la sonda, que compara la salida del tracker sobre la flota
simulada con y sin mutante, tampoco cambia: la auditoría lo da por `equivalente`.
(1) ¿Por qué ese `equivalente` no demuestra que la comprobación sobre, y qué
tendría que pasar en los datos para que importara? (2) El emparejamiento ya
respeta la puerta física antes del suavizado. ¿Por qué no basta con eso para que
la salida final también la respete?

**Respuesta:**

> no lo se, guiame

**Veredicto:** fallada

_Rondas._ Ronda 1, en blanco. Pistas: para (1), qué mide un `equivalente` y sobre
qué escenarios, con la sección «Guardia» de la ficha 008; para (2), escribir los
desplazamientos nuevos tras cambiar A2 por B2 y ver si alguien los comprobó, y
qué busca el suavizado al elegir un cambio.

**Respuesta (ronda 2):**

> un equivalente no demuestra la copmrobacion porque un nan == nan sale a false
> por lo que hay qeu añadir un condicoinal extra. Porque puede existir un error
> de etiquetado

**Veredicto (ronda 2):** fallada

_Respuesta completa._

- **(1)** `equivalente` solo dice que ningún test cae y que la sonda da lo mismo
  **sobre los escenarios que se ejecutaron**. No interviene ningún `nan`. Si en
  la flota simulada nunca hay un intercambio más suave que además sea imposible,
  la comprobación no llega a rechazar nada y quitarla no se nota. Importa cuando
  coinciden las dos cosas: el cambio regulariza la velocidad y deja un
  desplazamiento por encima del tope.
- **(2)** El emparejamiento comprueba A1→A2 y B1→B2. El suavizado cambia A2 por
  B2 y crea A1→B2 y B1→A2, que nadie había comprobado. Además elige por
  regularidad de la velocidad, no por si el movimiento es posible: un bus a
  velocidad constante de 77 km/h es muy regular. El etiquetado viene después:
  hereda el error, no lo causa.
