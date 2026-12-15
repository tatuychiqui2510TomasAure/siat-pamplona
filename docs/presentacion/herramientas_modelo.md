# Herramientas del modelo: qué se usó en cada paso

Chuleta para responder si el profesor pregunta. Todo está en Python 3.12, en un entorno de conda llamado `siat-pamplona`, y se trabajó con cuadernos de Jupyter y scripts en la carpeta `src/`.

## Resumen rápido

| Paso | Herramienta | Para qué |
|---|---|---|
| Leer y recortar mapas (relieve, cobertura) | **rasterio** | Abre los archivos ráster (GeoTIFF), los recorta a la cuenca y los reproyecta |
| Trazar cauces y cortar unidades | **NumPy** (código propio) | Dirección de flujo D8 y acumulación de flujo |
| Polígonos de unidades, eventos y vías | **GeoPandas**, **Shapely** y **pyproj** | Geometrías, cruces espaciales y cambio de coordenadas |
| Descargar eventos, geología y vías | **urllib** (de Python) | Consultas a servicios ArcGIS (SIT-NORTE y SGC) y a OpenStreetMap |
| Armar la tabla del dataset | **pandas** | Una fila por unidad con sus 23 variables y su etiqueta |
| Clasificación (dónde) | **scikit-learn** (Random Forest y regresión logística) y **XGBoost** | Predecir Baja, Media o Alta |
| Desbalance de clases | **imbalanced-learn** (SMOTE) y `class_weight` de scikit-learn | Compensar que hay pocas unidades Alta |
| Validación espacial | **GroupKFold** de scikit-learn | Dejar por fuera microcuencas completas |
| Métricas | **scikit-learn** (F1, AUC, PR-AUC, matriz de confusión) | Medir el modelo |
| Explicación | **SHAP** (TreeExplainer) | Qué variable subió o bajó cada predicción |
| Agrupamiento | **KMeans** de scikit-learn, con StandardScaler | Grupos de terreno parecido |
| Modelo de lluvia (cuándo) | **LogisticRegression** de scikit-learn | Probabilidad de evento según la lluvia previa |
| Redes que se probaron | **TensorFlow / Keras** (SimpleRNN y LSTM) | Comparar con la logística; no le ganaron |
| Guardar los modelos | **joblib** | Archivos `.joblib` que la API carga al arrancar |
| Asistente | **LangChain** + **Gemini** (`langchain-google-genai`) | Agente con 6 herramientas |

## Explicación por parte del guion

### 1. Los datos

- **Relieve:** modelo de elevación **Copernicus GLO-30** (30 m), leído y recortado con **rasterio**.
- **Eventos:** capa pública de puntos críticos del **SIT-NORTE** en ArcGIS. Se descargó por su servicio web con `urllib` y se cargó con **GeoPandas**: 164 puntos en Pamplona. Se sumaron 3 eventos de La Piñuela del estudio anterior.
- **Lluvia:** estación del **IDEAM** en el ISER (descargada de DHIME), completada con **NASA POWER** desde 1981. Se unieron con **pandas** en una serie diaria.
- **Cobertura:** **ESA WorldCover** (10 m), con rasterio.
- **Vías y edificaciones:** **OpenStreetMap**.
- **Geología:** servicio de unidades cronoestratigráficas del **SGC**, agrupadas en ígneas, metamórficas, sedimentarias y depósitos.

### 2. Las 160 unidades

- La herramienta típica (pysheds) no instalaba, así que la hidrología se programó a mano con **NumPy**:
  1. Se rellenan los huecos del relieve.
  2. Se calcula hacia dónde corre el agua en cada celda (**dirección D8**: el vecino más bajo de los 8).
  3. Se calcula cuánta agua se acumula (**acumulación de flujo**). Donde se acumula mucho, hay un cauce.
  4. La cuenca se corta entre confluencias en pedazos de 0,2 a 1 km².
- Los polígonos se sacan con `rasterio.features.shapes` y se manejan con **GeoPandas** y **Shapely**.
- Las fórmulas morfométricas (Melton, Gravelius, Horton, Kirpich, densidad de drenaje) son las mismas del estudio anterior, programadas en `src/datos/morfometria.py`.
- **Etiqueta:** con GeoPandas se cuenta cuántos eventos caen dentro de cada unidad (0 es Baja, 1 es Media, 2 o más es Alta).

### 3. Entrenamiento

- **Algoritmos:**
  - Regresión logística y **Random Forest**, de scikit-learn.
  - **XGBoost**, de la librería xgboost.
  - El modelo elegido es un Random Forest con 300 árboles y `class_weight="balanced"`.
- **Pesos de clase vs. SMOTE:**
  - Con `class_weight="balanced"`, equivocarse en una unidad Alta "cuesta" más.
  - **SMOTE** (de imbalanced-learn) crea unidades Alta sintéticas interpolando entre vecinas. Se mete dentro de un *pipeline* para que solo se aplique al entrenamiento, nunca a la prueba.
  - Ganaron los pesos de clase.
- **Validación espacial:** **GroupKFold** de scikit-learn, donde el grupo es la microcuenca. Todas las unidades de una microcuenca quedan juntas en entrenamiento o en prueba, nunca separadas. Se repitió 10 veces con distinto orden.
- **Métricas:** F1 macro (promedio del F1 de las tres clases), AUC, recall de la clase Alta y PR-AUC. Todo con `sklearn.metrics`.
- **Script:** `src/modelo/comparar.py` corre las 18 combinaciones y guarda `models/comparacion_final.csv`.

### 4. Explicación con SHAP

- Se usa la librería **SHAP**:
  - Para Random Forest y XGBoost se usa `TreeExplainer`.
  - Para la regresión logística se usa `LinearExplainer`.
- Para cada unidad da cuánto empujó cada variable la probabilidad hacia arriba o hacia abajo. Es lo que se ve en la ficha.
- Se comparó el orden de importancia SHAP con los pesos del método manual. La correlación de rangos (Spearman) fue 0,21, o sea que el modelo y el experto le dan importancia a cosas distintas.

### 5. K-means y anomalías

- **KMeans** de scikit-learn con k = 2, usando solo variables del terreno estandarizadas con `StandardScaler`.
- La calidad se midió con el **coeficiente de silueta**: 0,27, una separación moderada.
- Se comparó con el agrupamiento jerárquico de **Ward** para ver si daba grupos parecidos.
- **Qué es una anomalía (ojo, no es "una unidad rara"):** una unidad que está en el grupo de terreno **menos empinado** pero que **sí tuvo eventos**. Su terreno parece tranquilo y aun así pasó algo, por eso hay que revisarla en campo. Salieron 12.
- También se marcan unidades de **vigilancia**: unidades del grupo más empinado, sin eventos registrados, a las que el modelo les da 50 % o más de probabilidad de evento. Puede que sí haya pasado algo y no se reportó.

### 6. Modelo de lluvia (el cuándo)

- **LogisticRegression** de scikit-learn con `class_weight="balanced"` y `StandardScaler`.
- **Variables:**
  - Lluvia acumulada de 1, 3, 7, 15 y 30 días.
  - Humedad del suelo de NASA POWER.
  - La época del año, codificada con seno y coseno.
- **Datos:** la serie diaria de 1981 a 2026, con 16.770 días de los cuales 89 tuvieron evento. Se entrenó con 1981-2010, se ajustó con 2011-2016 y se probó con 2017-2026.
- **Métrica:** PR-AUC de 0,029. Parece bajo, pero es unas 4 veces lo que daría el azar, porque los días con evento son muy pocos.
- **Redes:** con **TensorFlow/Keras** se probaron SimpleRNN y LSTM, como en los cuadernos de clase. Dieron menos: 0,016 y 0,019.
- **Umbrales:** salen de la historia. Amarillo cubre el 10 % de días más riesgosos (percentil 90), Naranja el 3 % (P97) y Rojo el 1 % (P99).
- **En tiempo real:** la humedad del suelo de NASA POWER no está disponible al día, así que se estima con una regresión lineal a partir de la lluvia.

### 7. Integración y asistente

- Los modelos se guardan con **joblib**. La API en **FastAPI** los carga al arrancar y calcula predicciones, SHAP y alertas.
- **Asistente:** `create_agent` de **LangChain** con el modelo **Gemini 3.5 Flash** (a través de `langchain-google-genai`). Si falla, pasa a Flash-Lite.
- El agente tiene 6 herramientas (funciones de Python marcadas con `@tool`) que leen los datos reales:
  - ficha de una unidad
  - ranking
  - métricas
  - importancia de variables
  - diccionario de variables
  - alerta por lluvia
- No se entrenó a Gemini: se le da contexto y herramientas. Esto es lo que en clase se vio como agente con herramientas.
- **Reentrenamiento:** `src/modelo/reentrenar.py` agrega los reportes aprobados al dataset, entrena de nuevo y guarda una versión nueva del modelo (v2.1, v2.2…) sin borrar la anterior.

## Preguntas probables

- **¿Por qué Random Forest y no XGBoost?** XGBoost tiene un F1 apenas mayor (0,46 contra 0,44), pero detecta menos unidades Alta (34 % contra 41 %). En gestión del riesgo es peor no ver una zona peligrosa que dar una falsa alarma.
- **¿Por qué no usaron exactitud?** Porque el 74 % de las unidades son Baja. Un modelo que diga siempre Baja tendría 74 % de exactitud y no serviría para nada.
- **¿Por qué validación espacial?** Unidades vecinas se parecen mucho. Si una queda en entrenamiento y su vecina en prueba, el modelo "hace trampa" y las cifras salen infladas.
- **¿Por qué no LSTM si se vio en clase?** Se probó. Con solo 89 días con evento en 45 años, la red no tiene suficientes ejemplos y la logística le ganó.
- **¿El AUC de 0,70 no es bajo?** Es moderado, pero es honesto: viene de validación espacial y de pocos eventos. Con solo terreno no pasaba de 0,65.
- **¿Por qué el dataset v2 y no el v3?** El v3 agregó lluvia por unidad con datos satelitales (CHIRPS), pero esa lluvia casi no cambia entre unidades y no mejoró de forma clara. Se prefirió el dataset más simple. *(Pónganse de acuerdo con esta respuesta antes de exponer.)*
- **¿El asistente puede inventar?** Responde con lo que devuelven sus herramientas, que leen los datos reales. Si no tiene el dato, se le pidió que lo diga.
