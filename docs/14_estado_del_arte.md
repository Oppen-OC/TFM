# 14 · Estado del arte: material para la memoria

_Búsqueda del 29/12/2026. Reúne lo encontrado, lo leído y lo que falta por leer. La
sección de la memoria sale de aquí; el registro de la primera búsqueda está en la
[bitácora 071](bitacora/071-cruzar-gps-de-autobuses-y-trafico-no-es-nuevo-en-valencia-no-se-ha-encontrado.md)._

**Regla de uso:** ninguna cifra pasa a la memoria si la columna «Leído» dice
«ficha» o «extracto». Un trabajo leído solo en resumen se cita por lo que dice su
resumen, nada más.

## 1. Conclusiones

1. **Combinar posiciones de autobuses con tráfico no es nuevo.** Se hace al menos
   desde 2009 en Melbourne, y en España en A Coruña y Madrid.
2. **En València no se ha encontrado ningún trabajo** que use ambas fuentes para
   predecir el retraso. Es «no se ha encontrado», no «no existe»: ver el apartado 7.
3. **Que el tráfico aporte poco cuando ya se conoce el retraso tiene precedente.**
   Mazloumi et al. (2009, 2011) califican la mejora de menor. Donde el tráfico ayuda
   mucho (BusTr, DeepTRANS), en lo leído el modelo no recibe el retraso del autobús.
4. **Reconstruir trayectorias sin identificador de vehículo tampoco es nuevo**
   (Meegahapola et al., 2019). No se ha encontrado el paso completo hasta una
   etiqueta de retraso contra el horario.

## 2. València

| Trabajo | Qué hace | Relación con este TFM | Leído |
|---|---|---|---|
| Rubio (2021), TFG, UPV | Predice en tiempo real la hora de llegada de autobuses con aprendizaje automático y datos internos de «una entidad de transporte» | El más parecido en objetivo. No se sabe qué entidad es ni si usa tráfico: el resumen no lo menciona | Resumen; texto de acceso cerrado |
| Folgado et al. (2022) | Predice el flujo de tráfico de la ciudad con LSTM y unas 3.500 espiras, datos de 2016-2017 | Mismo tráfico municipal, sin autobuses | Resumen |
| SmartVia VLC, UPV | Predice la congestión a una hora en 144 tramos con LightGBM | Lo mismo; encuentra que casi toda la señal es el estado reciente del propio tramo | Parte del README |
| Bosch (2024), TFM, UPV | Indicadores de movilidad: puntualidad y velocidad de la EMT, y espiras | Usa ambas fuentes como indicadores separados; no predice | Parcial |
| `valencia-live` | Mapa con autobuses y tráfico en directo | Junta las fuentes, sin histórico ni predicción | Parte del README |
| `emt-valencia-pwa` | Planificador de rutas de la EMT con un factor de congestión del tráfico municipal | Podría estimar tiempos con tráfico. **No verificable:** el repositorio da 404 | Extracto del buscador |

Dos TFM de la UPV sobre datos de gestión de flota tratan incidencias operativas, no
retrasos, y son de acceso cerrado: Feijoo (2024) y López Navarro (2026). Gomariz
(2025), también de la UPV, usa datos de la EMT de **Madrid** para alertas operativas.

## 3. Otras ciudades españolas

| Trabajo | Datos | Objetivo y modelo | ¿Con y sin tráfico? | Leído |
|---|---|---|---|---|
| Montero-Lamas et al. (2026), A Coruña | Gestión de flota, espiras (1 min) y Bluetooth (3 min); 18.530 viajes de 2019 en cuatro corredores | Tiempo de viaje por km; regresión lineal, ANN, SVR y RF; partición cronológica | No | Casi completo |
| Montero-Lamas et al. (2023), A Coruña | Las mismas fuentes; 21.591 viajes en un corredor | Tiempo de viaje; regresión lineal, R² 0,644 | No visto | Resumen y fragmentos |
| `Proyecto_puntualidad_emt`, Madrid, en curso | Llegadas estimadas de la EMT, GTFS y sensores municipales | Irregularidad entre autobuses y exceso de espera; RF y LightGBM | **Sí** | README, métricas y parte del código |
| Garrido (2026), Bizkaibus, informe sin revisión por pares | Posición GPS y horario | Hora de llegada en tiempo real | El resumen no cita tráfico | Resumen |
| Fuentes-Almoguera et al. (2025), GPBus | No comprobado | Retraso; programación genética | No comprobado | Ficha |

**Montero-Lamas et al. (2026) explica, no anticipa.** El tráfico se mide *durante* el
recorrido del autobús y los viajeros son los que suben en ese mismo viaje: nada de eso
se conoce al predecir. No incluye el retraso actual. El tráfico pesa cerca de la mitad
de los coeficientes estandarizados en tres corredores y dos tercios en el cuarto; eso
es importancia dentro del modelo, no mejora de la predicción. R² de prueba: de 0,37 a
0,69 por corredor y 0,77-0,78 en el modelo conjunto.

## 4. Trabajos internacionales que combinan autobuses y tráfico

| Trabajo | Datos | Objetivo y modelo | Con frente a sin tráfico | Leído |
|---|---|---|---|---|
| Mazloumi et al. (2009), Melbourne | GPS de una línea y espiras SCATS | Tiempo de viaje entre puntos de control; ANN | Mejora menor en 3 de 4 tramos (apartado 5) | Casi completo |
| Mazloumi et al. (2011), Melbourne | Lo mismo | Media y variabilidad del tiempo de viaje; dos ANN | «Mejoras menores» frente a variables temporales | Resumen |
| Lei et al. (2017) | GPS y flujo de tráfico en tiempo real | Hora de llegada; modelo híbrido | Afirma más precisión, sin cifra en el resumen | Resumen |
| Ma et al. (2019) | Tráfico en tiempo real | Tiempo de viaje | No comprobado | Ficha |
| Barnes et al. (2020), BusTr, Google | Previsión de tráfico | Tiempo de viaje; red neuronal | MAPE 13,24 → 15,44 al quitar el tráfico (+16 %) | Secciones clave |
| Tran et al. (2020), DeepTRANS, Los Ángeles | Autobuses y sensores de tráfico | Tiempo de viaje; red neuronal con previsión de tráfico | 21 % más preciso con tráfico | Fragmentos |

## 5. ¿Aporta el tráfico si ya se conoce el retraso?

Es la pregunta de este TFM y donde hay menos literatura.

**Mazloumi et al. (2009)** es el antecedente directo. Sus dos modelos reciben el
retraso actual (*schedule adherence*); uno añade la saturación de las espiras y el
otro la hora, el día y el mes. Error relativo absoluto medio (MARE):

| Tramo | Con tráfico | Con calendario | Horario |
|---|---|---|---|
| Clifton Hill – Johnston | 20,1 | 21,2 | 23,5 |
| Johnston – Bridge | 19,4 | 20,1 | 21,9 |
| Bridge – Toorak | 16,8 | 19,8 | 35,4 |
| Toorak – St Kilda | 18,4 | **18,0** | 29,8 |

Con tráfico normal los dos se comportan de forma parecida; el de tráfico gana cuando
hay un aumento anómalo. Límites: partición **aleatoria**, unas 350 filas de prueba por
tramo, sin intervalos, y el tráfico *sustituye* al calendario en vez de sumarse.

**`Proyecto_puntualidad_emt` (Madrid)**, MAE de prueba en segundos:

| Objetivo | GTFS | GTFS + tráfico | + meteorología |
|---|---|---|---|
| Desviación del intervalo entre autobuses | 225,19 | 223,84 | 224,46 |
| Exceso de espera | 160,20 | 164,78 | 166,53 |

No predice el retraso contra el horario, no se vio el retraso actual entre sus
variables y no da intervalos. El repositorio cambia cada semana: son las cifras de
`models/metricas_comparativas.json` en el commit `1792b1d`.

**Estocolmo.** Zhang et al. (2024) encuentran que los factores principales del retraso
son operativos: el retraso en las paradas anteriores, la parada, el horario, la
congestión recurrente y el tráfico del momento (resumen). Rodriguez-Deniz y Villani
(2022) predicen el retraso con los retrasos recientes de la propia red (resumen y
fragmentos).

**Este TFM:** con *h* = 5, la capa 192 cambia el MAE en −0,13 s, IC del 95 %
remuestreando días [−0,30, +0,01]
([ADR-024](07_decisiones.md),
[bitácora 057](bitacora/057-la-capa-192-no-aporta-en-la-prueba-y-el-veredicto-cambia-con-el-dia-que-el-criterio-descarta.md)). Es compatible con Mazloumi, y se mide con partición
temporal, sobre los mismos viajes y sumando el tráfico a un modelo que ya tiene lo demás.

**Hipótesis, no medida:** BusTr está pensado para redes sin seguimiento en tiempo
real, donde el tráfico es la única señal del día. Cuando el modelo ya ve el retraso
del autobús y de los anteriores, parte de esa señal ya está dentro.

## 6. Etiquetas sin identificador de vehículo o de viaje

| Trabajo | Qué falta en sus datos | Qué reconstruye | Leído |
|---|---|---|---|
| Meegahapola et al. (2019), Singapur y Londres | Identificador de autobús | Trayectorias individuales a partir de tiempos estimados de llegada. Contrasta con la frecuencia programada; no se vio una etiqueta de retraso por viaje | Parcial |
| Osang et al. (2019), LiveTraVeL, Nueva York | La ruta; **sí** hay identificador de vehículo | La ruta que sirve cada vehículo | Parcial |

Aquí faltan las dos cosas, vehículo y viaje, y se llega hasta el retraso por parada.

## 7. Qué no se ha podido consultar

- **Scopus y Web of Science:** no consultadas; requieren suscripción.
- **TRID** rechazó la conexión e **IEEE Xplore** no cargó resultados.
- **TESEO y RODERIC:** solo a través de buscadores web.
- **Dialnet:** una consulta. **Google Scholar:** primera página de tres consultas.
- **Sin texto completo:** Rubio, Feijoo, López Navarro, Ma, Mazloumi (2011), GPBus.

## 8. Dónde se sitúa este TFM

| | Mazloumi 2009 | Montero-Lamas 2026 | Madrid | Este TFM |
|---|---|---|---|---|
| Objetivo | Tiempo de viaje | Tiempo de viaje | Irregularidad y espera | Retraso por parada |
| Conoce el retraso actual | Sí | No | No visto | Sí |
| Solo usa lo sabido al predecir | Tráfico previo a la salida | No | No comprobado | Sí (`t_disp`, ADR-022) |
| Partición | Aleatoria | Cronológica | Cronológica | Temporal |
| Con y sin tráfico | Sí | No | Sí | Sí |
| Intervalo de la diferencia | No | No | No | Por viajes y por días |

**Lo que no se debe afirmar:** «nadie había cruzado estas fuentes», «es el primer
trabajo sin identificador de vehículo» o «la literatura demuestra que el tráfico
siempre mejora la predicción».

## 9. Borrador para la memoria

> La predicción del tiempo de viaje de autobuses con medidas de tráfico cuenta con
> antecedentes desde al menos 2009. Mazloumi et al. (2009) combinaron posiciones GPS
> de una línea de Melbourne con detectores de aforo y obtuvieron una mejora menor
> frente a un modelo basado en variables temporales, en el que también figuraba el
> retraso del autobús; la ventaja se concentraba en los episodios de congestión
> anómala. A mayor escala, Barnes et al. (2020) observaron que prescindir de la
> previsión de tráfico empeoraba el MAPE un 16 %, en un sistema concebido para redes
> sin seguimiento en tiempo real.
>
> En España, Montero-Lamas et al. (2026) modelaron el tiempo de viaje en cuatro
> corredores de A Coruña con datos de flota, espiras y sensores Bluetooth. Su enfoque
> está orientado a la planificación: emplea el tráfico simultáneo al recorrido, no
> disponible en el momento de predecir. En València, Rubio (2021) desarrolló un
> sistema de predicción de llegadas en tiempo real cuyo texto es de acceso cerrado y
> cuyo resumen no menciona datos de tráfico.
>
> En la búsqueda realizada en diciembre de 2026 no se localizó ningún trabajo que
> combinara las posiciones de los autobuses de la EMT de València con el estado del
> tráfico municipal para predecir su retraso, si bien no se consultaron Scopus ni Web
> of Science. Este trabajo aborda ese caso y mide, con partición temporal e intervalos
> de confianza, cuánto añade el tráfico a un modelo que ya conoce el retraso.

## 10. Pendiente

- [ ] Repetir la búsqueda en Scopus y Web of Science con el acceso de la UPV.
- [ ] Pedir a la biblioteca o a los autores el texto de Rubio (2021).
- [ ] Leer completos Ma et al. (2019) y Mazloumi et al. (2011).
- [ ] Leer Feng et al. (Portland, espiras y AVL), citado por Montero-Lamas et al. (2026).
- [ ] Añadir lo que esta búsqueda no cubre: métodos (XGBoost, SHAP) y predicción de
      retrasos sin tráfico. Una sección de estado del arte los necesita.

## 11. Referencias

- Barnes, R. et al. (2020). BusTr: Predicting Bus Travel Times from Real-Time Traffic. *KDD 2020*. <https://doi.org/10.1145/3394486.3403376> · <https://arxiv.org/abs/2007.00882>
- Bosch Checa, C. (2024). *UPPER: evaluación de indicadores de movilidad urbana sostenible mediante técnicas geoespaciales*. TFM, UPV. <https://riunet.upv.es/handle/10251/207406>
- Feijoo Rodríguez, G. (2024). *Optimización de la supervisión operativa en redes de autobuses urbanos*. TFM, UPV. <https://riunet.upv.es/handle/10251/208827>
- Folgado, M. G., Sanz, V., Hirn, J., Lorenzo, E. G. y Urchueguia, J. F. (2022). Predicting the traffic flux in the city of Valencia with Deep Learning. arXiv:2210.01630. <https://arxiv.org/abs/2210.01630>
- Fuentes-Almoguera, Á., García-Martínez, C. y Luque, G. (2025). GPBus: Genetic Programming Based Automated Machine Learning for Bus Delay Prediction. *Applications of Evolutionary Computation*, 288-302. <https://doi.org/10.1007/978-3-031-90065-5_18>
- Garrido, Y. (2026). *Predicción de llegadas de autobuses con posiciones en tiempo real y horarios interpolados*. Zenodo. <https://doi.org/10.5281/zenodo.24041571>
- Gomariz Pérez, Á. (2025). *Modelo predictivo en el transporte urbano*. TFM, UPV. <https://riunet.upv.es/handle/10251/223439>
- Lei, J. et al. (2017). A Bus Arrival Time Prediction Method Based on GPS Position and Real-Time Traffic Flow. *IEEE DASC/PiCom/DataCom/CyberSciTech*, 178-184. <https://doi.org/10.1109/dasc-picom-datacom-cyberscitec.2017.42>
- López Navarro, A. I. (2026). *Detección y clasificación de incidencias operativas en autobuses mediante modelos de aprendizaje automático*. TFM, UPV. <https://riunet.upv.es/handle/10251/240459>
- Ma, J., Chan, J., Ristanoski, G., Rajasegarar, S. y Leckie, C. (2019). Bus travel time prediction with real-time traffic information. *Transportation Research Part C*, 105, 536-549. <https://doi.org/10.1016/j.trc.2019.06.008>
- Mazloumi, E., Currie, G., Rose, G. y Sarvi, M. (2009). Using SCATS data to predict bus travel time. *Australasian Transport Research Forum*. <https://australasiantransportresearchforum.org.au/wp-content/uploads/2022/03/2009_Mazloumi_Currie_Rose_Sarvi.pdf>
- Mazloumi, E., Rose, G., Currie, G. y Sarvi, M. (2011). An Integrated Framework to Predict Bus Travel Time and Its Variability Using Traffic Flow Data. *Journal of Intelligent Transportation Systems*, 15(2), 75-90. <https://doi.org/10.1080/15472450.2011.570109>
- Meegahapola, L., Athaide, N., Jayarajah, K., Xiang, S. y Misra, A. (2019). Inferring Accurate Bus Trajectories from Noisy Estimated Arrival Time Records. arXiv:1907.08483. <https://arxiv.org/abs/1907.08483>
- Montero-Lamas, Y., Novales, M., Orro, A. y Currie, G. (2023). A New Big Data Approach to Understanding General Traffic Impacts on Bus Passenger Delays. *Journal of Advanced Transportation*, 2023, 4082587. <https://doi.org/10.1155/2023/4082587>
- Montero-Lamas, Y., Fernandez, A., Gestal, M., Novales, M. y Orro, A. (2026). Bus travel time prediction in mixed traffic: a multisource big data approach with multiple modelling strategies. *European Transport Research Review*, 18, 57. <https://doi.org/10.1186/s12544-026-00815-3>
- Osang, G., Cook, J., Fabrikant, A. y Gruteser, M. (2019). LiveTraVeL: Real-time matching of transit vehicle trajectories to transit routes at scale. <https://www.falsifian.org/papers/2019_livetravel.pdf>
- Rodriguez-Deniz, H. y Villani, M. (2022). Robust Real-Time Delay Predictions in a Network of High-Frequency Urban Buses. arXiv:2106.13576v2. <https://arxiv.org/abs/2106.13576>
- Rubio Rubio, J. (2021). *Desarrollo de un sistema para la predicción de horarios de autobuses en tiempo real*. TFG, UPV. <https://riunet.upv.es/handle/10251/173621>
- Tran, L., Mun, M. Y., Lim, M., Yamato, J., Huh, N. y Shahabi, C. (2020). DeepTRANS. *Proceedings of the VLDB Endowment*, 13(12), 2957-2960. <https://doi.org/10.14778/3415478.3415518>
- Zhang, Q., Ma, Z., Zhang, P., Ling, Y. y Jenelius, E. (2024). Real-time bus arrival delays analysis using seemingly unrelated regression model. *Transportation*. <https://doi.org/10.1007/s11116-024-10507-3>

Repositorios, consultados el 29/12/2026:
[`HerasDuarte/Proyecto_puntualidad_emt`](https://github.com/HerasDuarte/Proyecto_puntualidad_emt) ·
[`jiale203/SmartVia-VLC---Valencia-Traffic-Predictor`](https://github.com/jiale203/SmartVia-VLC---Valencia-Traffic-Predictor) ·
[`meneeses/valencia-live`](https://github.com/meneeses/valencia-live) ·
`hbelsan/emt-valencia-pwa` (404).
