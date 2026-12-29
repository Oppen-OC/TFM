# 14 · Estado del arte: material para la memoria

_Dos búsquedas del 29/12/2026, en fuentes abiertas. Reúne lo encontrado, lo leído y lo que falta por leer. La
sección de la memoria sale de aquí; el registro de la primera búsqueda está en la
[bitácora 071](bitacora/071-cruzar-gps-de-autobuses-y-trafico-no-es-nuevo-en-valencia-no-se-ha-encontrado.md)._

**Regla de uso:** ninguna cifra pasa a la memoria si la columna «Leído» dice
«ficha» o «extracto». Un trabajo leído solo en resumen se cita por lo que dice su
resumen, nada más.

## 1. Conclusiones

1. **Combinar posiciones de autobuses con tráfico no es nuevo.** Se hace al menos
   desde 2009 en Melbourne, y en España en A Coruña y Madrid.
2. **En València no se ha encontrado ningún trabajo** que use ambas fuentes para
   predecir el retraso. Es «no se ha encontrado», no «no existe»: ver el apartado 9.
3. **Que el tráfico aporte poco cuando ya se conoce el retraso tiene precedente.**
   Mazloumi et al. (2009, 2011, 2012) califican la mejora de menor; los tres trabajos son
   del mismo grupo y con una línea de Melbourne, así que cuentan como **una** evidencia. Donde el tráfico ayuda
   mucho (BusTr, DeepTRANS), en lo leído el modelo no recibe el retraso del autobús.
4. **Reconstruir trayectorias sin identificador de vehículo tampoco es nuevo**
   (Meegahapola et al., 2019). No se ha encontrado el paso completo hasta una
   etiqueta de retraso contra el horario.
5. **A corto plazo, la persistencia es difícil de batir**, también en Estocolmo
   (Rodriguez-Deniz y Villani, 2022): ver el apartado 7.

## 2. València

| Trabajo | Qué hace | Relación con este TFM | Leído |
|---|---|---|---|
| Rubio (2021), TFG, UPV | Predice en tiempo real la hora de llegada de autobuses con aprendizaje automático y datos internos de «una entidad de transporte» | El más parecido en objetivo. Ver debajo | Ficha pública completa; texto de acceso cerrado |
| Folgado et al. (2022) | Predice el flujo de tráfico de la ciudad con LSTM y unas 3.500 espiras, datos de 2016-2017 | Mismo tráfico municipal, sin autobuses | Resumen |
| SmartVia VLC, UPV | Predice la congestión a una hora en 144 tramos con LightGBM | Lo mismo; encuentra que casi toda la señal es el estado reciente del propio tramo | Parte del README |
| Bosch (2024), TFM, UPV | Indicadores de movilidad: puntualidad y velocidad de la EMT, y espiras | Usa ambas fuentes como indicadores separados; no predice | Parcial |
| `valencia-live` | Mapa con autobuses y tráfico en directo | Junta las fuentes, sin histórico ni predicción | Parte del README |
| `emt-valencia-pwa` | Planificador de rutas de la EMT con un factor de congestión del tráfico municipal | Podría estimar tiempos con tráfico. **No verificable:** el repositorio da 404 | Extracto del buscador |

**Qué dice la ficha pública de Rubio (2021)** (RiuNet, resumen en español e inglés):

- Trabajo de grado en Ingeniería Informática (ETSINF), 67 páginas, acceso cerrado.
- Predice **horas de llegada** en tiempo real con datos internos de la entidad: horas de
  llegada y salida, itinerarios, retrasos y posiciones, «entre otros».
- Los modelos tienen en cuenta «variables de carácter temporal».
- Es parte de un proyecto mayor con varios sistemas, y la parte que ocupa la memoria se
  desarrolla sobre todo en **Java**; las palabras clave incluyen «Backend» y «Java».
- **No menciona** tráfico, ni la EMT, ni València como ámbito, ni resultados.

| | Rubio (2021), según su ficha | Este TFM |
|---|---|---|
| Datos | Internos de la entidad | Públicos, sin identificador de vehículo ni de viaje |
| Objetivo | Hora de llegada | Segundos de retraso y más de 5 min tarde |
| Tráfico | No lo menciona | Se mide su aportación, con y sin él |
| Aportación visible | Sistema de predicción integrado en una plataforma | Reconstrucción de etiquetas y evaluación con intervalos |

La ficha solo permite decir «no lo menciona», nunca «no lo usa».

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
| García-Mauriño et al. (2023), Madrid y París | Histórico de llegadas estimadas de las API públicas | Corrige los errores sistemáticos de la estimación oficial; aprendizaje automático | No usa tráfico propio; dice que la estimación oficial puede llevarlo dentro | Resumen |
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
| Mazloumi et al. (2012), Melbourne | Una línea, con flujo de tráfico | Tiempo de viaje; ANN | «Mejoras menores» frente a variables temporales; el horario es lo peor | Resumen |
| Lei et al. (2017) | GPS y flujo de tráfico en tiempo real | Hora de llegada; modelo híbrido | Afirma más precisión, sin cifra en el resumen | Resumen |
| Ma et al. (2019), Xi'an | Taxis y autobuses en tiempo real | Tiempo de viaje, separando parada y circulación | Mejora a los métodos existentes, sobre todo con tráfico anómalo; el resumen no aísla la parte del tráfico | Resumen (búsqueda del autor) |
| Barnes et al. (2020), BusTr, Google | Previsión de tráfico | Tiempo de viaje; red neuronal | MAPE 13,24 → 15,44 al quitar el tráfico (+16 %) | Secciones clave |
| Feng (2014), tesis, Portland | Autobuses, fases de semáforo e intensidad de tráfico en cruces | Tiempo entre paradas; regresión lineal, explicativa | El efecto del tráfico varía mucho según el cruce y la hora; lo que más explica la variabilidad es el semáforo | Resumen |
| Larsen et al. (2020), São Paulo | Posición de la flota y tráfico actual y previsto de Google Maps | Tiempo de viaje; ANN | MAPE 8,97 % con todo salvo meteorología; el resumen no da la cifra sin tráfico | Resumen |
| Elliott (2020), tesis, Auckland | GTFS en tiempo real; el tráfico se estima con los propios autobuses | Hora de llegada; filtros de partículas y de Kalman | No consta | Resumen (búsqueda del autor) |
| Luo et al. (2021) | Taxis y autobuses en tiempo real | Hora de llegada; métodos kernel o redes | Más preciso con los taxis, sin cifra en el resumen | Resumen |
| Li et al. (2023), Tucson | GTFS y velocidades de tráfico de origen colaborativo; una línea, diez días | Hora de llegada; *Interaction Networks* | No consta; MAPE 13,5-14 % | Resumen |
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
(2022) predicen el retraso sin datos de tráfico (apartado 7).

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

## 7. Predicción del retraso sin datos de tráfico

| Trabajo | Datos | Modelo | Resultado | Leído |
|---|---|---|---|---|
| Rodriguez-Deniz y Villani (2022), Estocolmo | Llegadas de 2017, línea de alta frecuencia | Regresión bayesiana con los retrasos recientes del autobús y de los dos anteriores | MAE de prueba en una parada: **persistencia 41,08 s**, modelos 42,10-43,35, media histórica 75,55 | Secciones clave |
| Boudabbous et al. (2026), Montreal, *preprint* | Seis meses de GTFS-RT de toda la red, y meteorología | LSTM, XGBoost y transformers; validación temporal | RMSE por viaje: LSTM 1,85 min, XGBoost 1,95. No se vio comparación con la persistencia | Secciones clave |
| Matseliukh et al. (2025) | Más de 700.000 registros y meteorología | XGBoost y SHAP | MAE 250 s, R² 0,72. No se vio en el texto cómo se separa la prueba | Secciones clave |
| Andreadis et al. (2026), Salónica | Una línea, con meteorología | XGBoost, tres niveles de retraso | Acierto del 91,5 % y el 89,7 % según el sentido | Resumen y fragmentos |
| Germano y Campelo (2026), Niterói | Trazas GPS casadas con el horario | XGBoost frente a autocodificador; pliegues por día | AUC 0,846 y 0,838: la representación aprendida no mejora la simple | Secciones clave |

**Lo que más importa es Estocolmo.** Los autores llaman «paseo aleatorio» a repetir el
último retraso conocido, que es la persistencia de este TFM. Con el dato recién llegado
es la mejor predicción puntual; al alejarse de la llegada empeora, y sus modelos aportan
sobre todo una mejor distribución de probabilidad. Aquí el patrón es parecido: a una
parada el modelo no anticipa y la mejora aparece de 2 a 14 min por delante
([bitácora 047](bitacora/047-con-antelacion-real-el-modelo-anticipa-de-2-a-14-minutos-un-4-por-ciento-mejor.md)). No son cifras comparables: allí es
una sola parada, sin intervalos.

**Las revisiones** señalan el problema de comparar. Reich et al. (2019) concluyen que la
disparidad de métricas y la falta frecuente de un modelo de referencia impiden una
comparación objetiva entre trabajos. Es el argumento para informar siempre de la
persistencia y del horario. Abdi y Amrit (2021) clasifican los métodos de tiempo de
viaje y de llegada por carretera (leído el resumen).

## 8. Métodos

- **XGBoost** (Chen y Guestrin, 2016): árboles potenciados por gradiente con
  regularización y tratamiento propio de los valores ausentes. Encaja con datos
  tabulares con huecos, como los de aquí.
- **SHAP** (Lundberg y Lee, 2017) reparte cada predicción entre las variables, y
  Lundberg et al. (2020) dan la versión para árboles (leída solo la ficha). Explica el
  modelo, **no la causa del retraso**.
- **Importancia no es aportación.** Que el tráfico pese en un modelo (Montero-Lamas, 2026)
  no dice cuánto empeora al quitarlo. Por eso aquí se mide con y sin él.

## 9. Qué no se ha podido consultar

- **Scopus y Web of Science: no consultadas.** El autor lo intentó el 29/12/2026 y el
  acceso disponible no incluía la búsqueda (perfil gratuito, sin *Core Collection*).
- **TRID** rechazó la conexión e **IEEE Xplore** no cargó resultados.
- **TESEO y RODERIC:** solo a través de buscadores web.
- **Dialnet:** una consulta. **Google Scholar:** primera página de tres consultas.
- **Sin texto completo:** Rubio, Feijoo, López Navarro, Ma, Mazloumi (2011), GPBus.

**Segunda búsqueda, del autor, el 29/12/2026.** Veredicto: no se ha encontrado nada que
desmienta la conclusión 2 en las fuentes consultadas.

| Fuente | Consultas | Resultados | Nota |
|---|---|---|---|
| OpenAlex, título y resumen, València y EMT | 6 | 3-88 por consulta, todos revisados | La consulta larga, con sinónimos de predicción, dio 0 |
| OpenAlex, España | 2 | 4 y 9, todos revisados | |
| OpenAlex, autobús + predicción + sensores de tráfico | 1 | 89 | El autor revisó 50; los 89 títulos se repasaron después: ninguno es de València |
| OpenAlex, identificación de viajes | 1 | 4, todos revisados | |
| OpenAlex, búsqueda general | 5 | 7-974 | Hasta 25 títulos por consulta |
| Crossref | 5 | 35-40 títulos por consulta | No aplica booleanos: el total no informa |
| Google Scholar | 8 | 1-33 | Español, valenciano e inglés |
| RiuNet | 1 | 13 | 10 revisados |

Descartados tras mirarlos, según esa búsqueda: Belloch Esparza (2026, TFG, UPV), asignación
de flota; Rodríguez Sorní (2026), planificación de la red de la EMT; Sanchez-Medina (2026),
reconstrucción de viajes con GPS en Tenerife, sin predicción.

## 10. Dónde se sitúa este TFM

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

## 11. Borrador para la memoria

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
> disponible en el momento de predecir. En la Universitat Politècnica de València,
> Rubio (2021) desarrolló un sistema de predicción de horas de llegada en tiempo real con los datos internos de una
> entidad de transporte; el texto es de acceso cerrado y su resumen no menciona datos de
> tráfico.
>
> Sin datos de tráfico, el retraso reciente es ya un predictor fuerte. En una parada de
> Estocolmo, Rodriguez-Deniz y Villani (2022) obtuvieron el menor error puntual
> repitiendo el último retraso conocido, aunque esa ventaja se pierde al alejarse de la
> llegada. Reich et al. (2019) advierten, además, de que la falta de modelos de
> referencia impide comparar los trabajos del área. Por ambas razones, aquí todo modelo
> se compara con el horario y con la persistencia.
>
> En la búsqueda realizada en diciembre de 2026 no se localizó ningún trabajo que
> combinara las posiciones de los autobuses de la EMT de València con el estado del
> tráfico municipal para predecir su retraso, si bien no se consultaron Scopus ni Web
> of Science. Este trabajo aborda ese caso y mide, con partición temporal e intervalos
> de confianza, cuánto añade el tráfico a un modelo que ya conoce el retraso.

## 12. Pendiente

- [ ] Opcional: leer completos Ma et al. (2019) y Mazloumi et al. (2011, 2012); no se ha
      encontrado versión abierta. Mientras tanto se citan por su ficha o su resumen.

Hecho: Rubio (2021) se da por no accesible y se cita por su ficha pública; métodos y
predicción sin tráfico, en los apartados 7 y 8; Portland, en el 4.

## 13. Referencias

- Abdi, A. y Amrit, C. (2021). A review of travel and arrival-time prediction methods on road networks: classification, challenges and opportunities. *PeerJ Computer Science*, 7, e689. <https://doi.org/10.7717/peerj-cs.689>
- Andreadis, I. M., Georgiadis, G. y Politis, I. (2026). Optimizing Public Transport Infrastructure Through AI-Driven Reliability Prediction: A Data-Driven Approach. *Smart Cities*, 9(6), 99. <https://doi.org/10.3390/smartcities9060099>
- Barnes, R. et al. (2020). BusTr: Predicting Bus Travel Times from Real-Time Traffic. *KDD 2020*. <https://doi.org/10.1145/3394486.3403376> · <https://arxiv.org/abs/2007.00882>
- Bosch Checa, C. (2024). *UPPER: evaluación de indicadores de movilidad urbana sostenible mediante técnicas geoespaciales*. TFM, UPV. <https://riunet.upv.es/handle/10251/207406>
- Boudabbous, E., Karaa, M., Sboui, L., Montecinos, J. y Alam, O. (2026). Scalable Transit Delay Prediction at City Scale: A Systematic Approach with Multi-Resolution Feature Engineering and Deep Learning. arXiv:2601.18521. <https://arxiv.org/abs/2601.18521>
- Chen, T. y Guestrin, C. (2016). XGBoost: A Scalable Tree Boosting System. *KDD 2016*, 785-794. <https://doi.org/10.1145/2939672.2939785>
- Elliott, T. (2020). *Improving the prediction of bus arrival using real-time network state*. Tesis, University of Auckland. <https://hdl.handle.net/2292/53123>
- Feijoo Rodríguez, G. (2024). *Optimización de la supervisión operativa en redes de autobuses urbanos*. TFM, UPV. <https://riunet.upv.es/handle/10251/208827>
- Feng, W. (2014). *Analyses of Bus Travel Time Reliability and Transit Signal Priority at the Stop-To-Stop Segment Level*. Tesis doctoral, Portland State University. <https://doi.org/10.15760/etd.1831>
- Folgado, M. G., Sanz, V., Hirn, J., Lorenzo, E. G. y Urchueguia, J. F. (2022). Predicting the traffic flux in the city of Valencia with Deep Learning. arXiv:2210.01630. <https://arxiv.org/abs/2210.01630>
- Fuentes-Almoguera, Á., García-Martínez, C. y Luque, G. (2025). GPBus: Genetic Programming Based Automated Machine Learning for Bus Delay Prediction. *Applications of Evolutionary Computation*, 288-302. <https://doi.org/10.1007/978-3-031-90065-5_18>
- Garrido, Y. (2026). *Predicción de llegadas de autobuses con posiciones en tiempo real y horarios interpolados*. Zenodo. <https://doi.org/10.5281/zenodo.24041571>. Versión en inglés: <https://doi.org/10.5281/zenodo.24285540>
- Germano, M. y Campelo, C. E. C. (2026). Detecting bus delays and service anomalies in Niterói with autoencoder latent feature representations. arXiv:2610.35710. <https://arxiv.org/abs/2610.35710>
- García-Mauriño, C., Zufiria, P. J. y Jarabo-Peñas, A. (2023). Improving bus arrival time predictors using only public transport API data. *Transportation Letters*, 16(8), 804-813. <https://doi.org/10.1080/19427867.2023.2245994>
- Gomariz Pérez, Á. (2025). *Modelo predictivo en el transporte urbano*. TFM, UPV. <https://riunet.upv.es/handle/10251/223439>
- Larsen, G. H., Yoshioka, L. R. y Marte, C. L. (2020). Bus Travel Times Prediction based on Real-Time Traffic Data Forecast using Artificial Neural Networks. *ICECCE 2020*, 1-6. <https://doi.org/10.1109/icecce49384.2020.9179382>
- Lei, J. et al. (2017). A Bus Arrival Time Prediction Method Based on GPS Position and Real-Time Traffic Flow. *IEEE DASC/PiCom/DataCom/CyberSciTech*, 178-184. <https://doi.org/10.1109/dasc-picom-datacom-cyberscitec.2017.42>
- Li, X., Cottam, A. y Wu, Y.-J. (2023). Transit Arrival Time Prediction Using Interaction Networks. *IEEE Transactions on Intelligent Transportation Systems*, 24(4), 3833-3844. <https://doi.org/10.1109/tits.2023.3238289>
- López Navarro, A. I. (2026). *Detección y clasificación de incidencias operativas en autobuses mediante modelos de aprendizaje automático*. TFM, UPV. <https://riunet.upv.es/handle/10251/240459>
- Lundberg, S. M. y Lee, S.-I. (2017). A Unified Approach to Interpreting Model Predictions. *NeurIPS 2017*. arXiv:1705.07874. <https://arxiv.org/abs/1705.07874>
- Lundberg, S. M. et al. (2020). From local explanations to global understanding with explainable AI for trees. *Nature Machine Intelligence*, 2(1), 56-67. <https://doi.org/10.1038/s42256-019-0138-9>
- Luo, X., Fu, H. y Han, S. (2021). Bus Arrival Time Prediction Model Based on Multi-Resource Data. *CICTP 2021*, 32-42. <https://doi.org/10.1061/9780784483565.004>
- Ma, J., Chan, J., Ristanoski, G., Rajasegarar, S. y Leckie, C. (2019). Bus travel time prediction with real-time traffic information. *Transportation Research Part C*, 105, 536-549. <https://doi.org/10.1016/j.trc.2019.06.008>
- Matseliukh, Y., Lytvyn, V., Hu, Z. y Bublyk, M. (2025). Predictive Modelling and Factor Analysis of Public Transport Delays in Smart City Using Interpretable Machine Learning. *International Journal of Information Technology and Computer Science*, 17(6), 1-28. <https://doi.org/10.5815/ijitcs.2025.06.01>
- Mazloumi, E., Currie, G., Rose, G. y Sarvi, M. (2009). Using SCATS data to predict bus travel time. *Australasian Transport Research Forum*. <https://australasiantransportresearchforum.org.au/wp-content/uploads/2022/03/2009_Mazloumi_Currie_Rose_Sarvi.pdf>
- Mazloumi, E., Rose, G., Currie, G. y Sarvi, M. (2011). An Integrated Framework to Predict Bus Travel Time and Its Variability Using Traffic Flow Data. *Journal of Intelligent Transportation Systems*, 15(2), 75-90. <https://doi.org/10.1080/15472450.2011.570109>
- Mazloumi, E., Moridpour, S., Currie, G. y Rose, G. (2012). Exploring the Value of Traffic Flow Data in Bus Travel Time Prediction. *Journal of Transportation Engineering*, 138(4), 436-446. <https://doi.org/10.1061/(asce)te.1943-5436.0000329>
- Meegahapola, L., Athaide, N., Jayarajah, K., Xiang, S. y Misra, A. (2019). Inferring Accurate Bus Trajectories from Noisy Estimated Arrival Time Records. arXiv:1907.08483. <https://arxiv.org/abs/1907.08483>
- Montero-Lamas, Y., Novales, M., Orro, A. y Currie, G. (2023). A New Big Data Approach to Understanding General Traffic Impacts on Bus Passenger Delays. *Journal of Advanced Transportation*, 2023, 4082587. <https://doi.org/10.1155/2023/4082587>
- Montero-Lamas, Y., Fernandez, A., Gestal, M., Novales, M. y Orro, A. (2026). Bus travel time prediction in mixed traffic: a multisource big data approach with multiple modelling strategies. *European Transport Research Review*, 18, 57. <https://doi.org/10.1186/s12544-026-00815-3>
- Osang, G., Cook, J., Fabrikant, A. y Gruteser, M. (2019). LiveTraVeL: Real-time matching of transit vehicle trajectories to transit routes at scale. <https://www.falsifian.org/papers/2019_livetravel.pdf>
- Reich, T., Budka, M., Robbins, D. y Hulbert, D. (2019). Survey of ETA prediction methods in public transport networks. arXiv:1904.05037. <https://arxiv.org/abs/1904.05037>
- Rodriguez-Deniz, H. y Villani, M. (2022). Robust Real-Time Delay Predictions in a Network of High-Frequency Urban Buses. *IEEE Transactions on Intelligent Transportation Systems*, 23(9), 16304-16317. <https://doi.org/10.1109/tits.2022.3149656> · <https://arxiv.org/abs/2106.13576>
- Rubio Rubio, J. (2021). *Desarrollo de un sistema para la predicción de horarios de autobuses en tiempo real*. TFG, UPV. <https://riunet.upv.es/handle/10251/173621>
- Tran, L., Mun, M. Y., Lim, M., Yamato, J., Huh, N. y Shahabi, C. (2020). DeepTRANS. *Proceedings of the VLDB Endowment*, 13(12), 2957-2960. <https://doi.org/10.14778/3415478.3415518>
- Zhang, Q., Ma, Z., Zhang, P., Ling, Y. y Jenelius, E. (2024). Real-time bus arrival delays analysis using seemingly unrelated regression model. *Transportation*. <https://doi.org/10.1007/s11116-024-10507-3>

Repositorios, consultados el 29/12/2026:
[`HerasDuarte/Proyecto_puntualidad_emt`](https://github.com/HerasDuarte/Proyecto_puntualidad_emt) ·
[`jiale203/SmartVia-VLC---Valencia-Traffic-Predictor`](https://github.com/jiale203/SmartVia-VLC---Valencia-Traffic-Predictor) ·
[`meneeses/valencia-live`](https://github.com/meneeses/valencia-live) ·
`hbelsan/emt-valencia-pwa` (404).
