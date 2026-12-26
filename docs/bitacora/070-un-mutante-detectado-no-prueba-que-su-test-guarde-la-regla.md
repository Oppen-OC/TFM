---
id: 070
titulo: Un mutante detectado no prueba que su test guarde la regla; en la primera auditoría entera, 11 de 201 mutantes con detector declarado no lo hacían caer, y en 5 de ellos la regla no tenía ningún test que la ejercitara a propósito
fecha: 2026-12-26
tipo: anomalia
capa: pipeline
capitulo: metodologia
impacto: medio
estado: resuelto
evidencia: git worktree add --detach ../t d084cf8 && cd ../t && uv run python auditoria/mutar.py --solo 014 019 020 023 058 (campo esperado_cae); después del arreglo, auditoria/resultados/mutantes_4119407.json
trampa: —
---

## Qué se observó

La auditoría entera del 22/12 sobre el árbol de `main` (24b8ffe) ejecutó 224 de
los 250 mutantes del catálogo; los otros 26 tocan ficheros que `main` no lleva.
De los 224, **201 declaran un detector**, el test que debe caer. En **11 de los
201** no caía todo lo declarado, y aun así 10 de esos 11 salían `detectado`,
porque caía otro test. El undécimo, el 005, es equivalente.

Mirados uno a uno (issue #40), en cinco el catálogo estaba desfasado y la regla
sí tenía su test (001, 004, 016, 018 y 123). En **otros cinco no lo tenía**:

| mutante | regla | test declarado, en verde | por qué no la ejercitaba |
|---|---|---|---|
| 058 | no interpolar un paso a través de un hueco | `test_un_hueco_de_sondeos_no_se_interpola` | en 5 min a 4 m/s el bus recorre 1.200 m y el tracker lo parte antes (`SALTO_MAX_M` = 800) |
| 020 | el puente de huecos se acota en segundos | `test_el_puente_se_acota_en_segundos_y_no_en_sondeos` | a los buses rápidos ya los cortaba la puerta física |
| 023 | un candidato emparejado deja de competir | `test_un_vehicle_id_no_se_repite_dentro_de_un_snapshot` | ningún escenario tenía un bus que entrara a mitad |
| 019 | ida y vuelta no se emparejan entre sí | `test_lineas_distintas_no_se_mezclan` | separaba líneas, no sentidos |
| 014 | la distancia se calcula con las latitudes | `test_velocidades_dentro_del_rango_simulado` | solo mira la velocidad mediana, entre 2 y 32 km/h |

En los tres primeros el nombre del test describe la regla, y quien lo lee en
verde la da por guardada. El 037 (issue #39) es el caso extremo: la puerta física
del suavizado no tenía detector declarado ni caía ningún test.

## Cómo se midió

```bash
git worktree add --detach ../t d084cf8 && cd ../t
uv run python auditoria/mutar.py --solo 014 019 020 023 058
```

El campo `esperado_cae` del JSON es `false` en los cinco. Repetido el 26/12
ejecutando solo los tests declarados contra cada mutante: en d084cf8 los cinco de
la tabla quedan en verde (del 058 cae su segundo detector, el de los desvíos); en
4119407 caen todos. Los recuentos de la auditoría entera salen de contar
`esperados` y `esperado_cae` en su JSON, incluido el control positivo.

## Por qué importa

El veredicto `detectado` responde a «¿cae algún test?», no a «¿cae el que guarda
esta regla?». Si cae de rebote, la protección depende de un test escrito para
otra cosa: basta con que ese test cambie para que la regla quede sin vigilar, sin
que la suite ni el veredicto lo digan hasta la auditoría siguiente.

El mecanismo se repite: **dos defensas en serie, y el escenario se queda en la
primera**. En el 058 y el 020, la puerta física del tracker rechazaba el caso
antes de que actuara la regla que se quería probar. Es lo mismo que en la
entrada 012, donde la guardia de la trampa 008 iba a velocidad constante. No hubo
etiquetas mal calculadas: el código era correcto y lo que faltaba era la prueba.

## Qué se hizo / qué queda abierto

- 058, 020 y 023: el escenario se ajusta para llegar a la regla. El del 058
  comprueba además que el tracker no ha partido el bus.
- 019 y 014: test propio, `test_sentidos_opuestos_no_se_mezclan` y
  `test_haversine_da_distancias_conocidas`.
- 037: `test_el_suavizado_no_acepta_un_intercambio_fuera_de_la_puerta`, que falla
  también si el escenario deja de necesitar la puerta.
- `huecos_nuevos` (`scripts/publicar_main.py`) ya cuenta como hueco un mutante
  cuyo detector declarado no cae. Es lo que destapó los once.

**Límite:** un mutante sin detector declarado que cae de rebote no se señala.

## Para la memoria

> La validación de las pruebas por mutación considera detectado un mutante cuando
> falla al menos una prueba. Ese criterio resultó insuficiente. En la primera
> auditoría completa del catálogo ampliado, 201 de los mutantes ejecutados tenían
> asociada la prueba que debía detectarlos, y en 11 de ellos esa prueba, o alguna
> de las asociadas, no falló, aunque en 10 casos sí lo hizo otra escrita con un
> propósito distinto. El examen individual mostró un mutante equivalente, cinco
> asociaciones desactualizadas y cinco reglas que ninguna prueba ejercitaba de
> forma deliberada. En dos de estas últimas, el escenario simulado era rechazado
> por una comprobación anterior, de modo que la regla que se pretendía verificar
> no llegaba a aplicarse. Se corrigieron los escenarios, se añadieron pruebas
> específicas y se exigió que cada mutante fuera detectado por la prueba que
> declara guardarlo, y no por cualquiera. El código afectado era correcto en todos
> los casos: el defecto estaba en la evidencia de su corrección.
