# Guion de la presentación SIAT-Pamplona (15 minutos)

El guion sigue el orden de la rúbrica, así el profesor encuentra cada criterio donde lo espera.

| Orden | Quién | Criterio de la rúbrica | Qué dice | Tiempo |
|---|---|---|---|---|
| 1 | Frontend | 1. Definición del problema (15 %) | Problema, objetivos y requerimientos | 2:00 |
| 2 | Backend | 2. Diseño de la solución (20 %) | Arquitectura, modelo de datos, roles y casos de uso | 3:00 |
| 3 | Modelo | 3. Aplicación de IA (30 %) | Técnicas, por qué se eligieron, herramientas, datos, entrenamiento, resultados e integración | 6:00 |
| 4 | Frontend | 4. Prototipo funcional (25 %) | Interfaces y un caso de uso completo en vivo | 2:45 |
| 5 | Backend | 5. Conclusiones y trabajos futuros (10 %) | Resultados, limitaciones, mejoras y cierre | 1:15 |
| | | | **Total** | **15:00** |

Leído con calma son unos 13 minutos y medio; el resto es margen para la demo y los cambios de turno. Si van largos, recorten "Con qué datos" (modelo). Donde dice [Nombre], digan el nombre de quien sigue.

Antes de empezar: las dos ventanas de comandos abiertas y la página en http://localhost:5173, en la pantalla Mapa. Abran una vez el Monitoreo antes de exponer para que la consulta a Open-Meteo quede guardada y cargue rápido.

---

## 1. Frontend: definición del problema (2 min)

### Apertura (15 s)

"Buenos días. Somos [nombres] y les presentamos SIAT-Pamplona, un sistema inteligente que estima dónde es más probable que haya avenidas torrenciales y derrumbes en la cuenca alta del río Pamplonita, y avisa cuándo la lluvia sube ese riesgo."

### El problema (50 s)

"Monteadentro es una subcuenca del río Pamplonita, junto al casco urbano de Pamplona. Tiene 10,75 km² y es muy empinada: 51 % de pendiente media y un Índice de Melton de 4,23, que la clasifica como torrencial. Cuando llueve fuerte, el agua llega al cauce en unos 23 minutos, así que casi no hay tiempo para avisar. El estudio que existía usaba un método de ponderación manual: a cada parámetro del terreno se le pone un peso a criterio y se suman. Ese método dejó las nueve microcuencas en la misma categoría, Media, y a La Piñuela hubo que subirla a Alta a mano después de un evento. No discrimina y depende de quién pone los pesos."

### Objetivo y requerimientos (55 s)

"Nuestro objetivo general fue desarrollar un prototipo que, con aprendizaje automático, estime la susceptibilidad de cada parte de la cuenca a partir de su terreno, su clima, su cobertura y los eventos que ya ocurrieron, como una alternativa objetiva y actualizable al método manual.

Para eso definimos 17 requerimientos funcionales. Los principales son: construir el conjunto de datos y entrenar y comparar modelos; predecir la susceptibilidad y mostrarla en un mapa; explicar cada predicción; compararla con el método manual; simular escenarios de lluvia; monitorear la alerta del día con lluvia real; recibir reportes de la comunidad para reentrenar; y responder preguntas con un asistente. Y como requerimientos no funcionales: acceso por roles, contraseñas cifradas y solo servicios gratuitos. [Nombre] les explica cómo diseñamos la solución."

---

## 2. Backend: diseño de la solución (3 min)

### Arquitectura (1 min)

"El sistema tiene tres capas. Arriba, la página web, hecha en React con TypeScript. En el medio, una API en Python con FastAPI, que es la que carga los modelos de inteligencia artificial, calcula las predicciones y sus explicaciones, y habla con los servicios externos. Abajo, la base de datos PostgreSQL con PostGIS, la extensión para datos geográficos. La página nunca toca la base ni los modelos directamente: todo pasa por la API. Afuera conectamos tres servicios gratuitos: Open-Meteo para la lluvia real y el pronóstico, Ambee para eventos de desastre recientes, y Gemini de Google para el asistente. Las llaves están en un archivo aparte que nunca se sube a GitHub, y el sistema tiene 109 pruebas automáticas."

### Modelo de datos (50 s)

"La base de datos guarda la cuenca y sus 160 unidades de análisis con su geometría y sus parámetros del terreno; los eventos históricos y su relación con las unidades; la etiqueta de cada unidad y la clase del método manual; los modelos entrenados con sus métricas y su versión; las predicciones con sus probabilidades y su SHAP; los grupos de k-means; los usuarios con su rol; y los reportes ciudadanos, que entran como pendientes de revisión. Todo está en el sistema de coordenadas oficial de Colombia, y con PostGIS calculamos, por ejemplo, el centroide de cada unidad para pedir la lluvia en ese punto."

### Roles y casos de uso (1 min 10 s)

"Hay cuatro tipos de usuario. El ciudadano, sin cuenta, consulta el mapa y reporta un evento. El usuario de consulta, por ejemplo un funcionario de la Alcaldía, ve mapas, fichas, monitoreo y reportes. El analista de riesgo hace todo eso y además revisa los reportes, entrena y activa modelos. Y el administrador gestiona los usuarios. Las funciones delicadas piden iniciar sesión con un token, y las contraseñas se guardan cifradas.

En total son 16 casos de uso. Los centrales son: consultar el mapa, ver la ficha y la explicación de una unidad, simular un escenario, consultar el monitoreo, reportar un evento, revisar reportes y reentrenar, y preguntarle al asistente. La inteligencia artificial que hay detrás de todo esto se la explica [Nombre]."

---

## 3. Modelo: aplicación de inteligencia artificial (6 min)

### Las técnicas y por qué (1 min)

"Usamos cuatro técnicas, cada una para una pregunta distinta. Primero, clasificación supervisada para el dónde: qué tan propensa es cada unidad, en Baja, Media o Alta, aprendiendo de los eventos que ya pasaron. Segundo, aprendizaje no supervisado con k-means, para agrupar unidades de terreno parecido sin mirar los eventos y detectar unidades raras. Tercero, un modelo temporal para el cuándo, con la lluvia de los días anteriores. Y cuarto, IA generativa: un asistente con Gemini que responde preguntas con los datos del sistema. Las herramientas fueron scikit-learn, XGBoost, imbalanced-learn y SHAP para los modelos, TensorFlow para las redes que probamos, y LangChain para el asistente."

### Con qué datos (50 s)

"Construimos el conjunto de datos con fuentes públicas. El relieve, del modelo de elevación Copernicus de 30 metros, porque el de 5 metros de CORPONOR no estuvo disponible. Los eventos, de los puntos críticos del SIT-NORTE: 164 en Pamplona con coordenadas. La lluvia, de la estación del IDEAM en el ISER, completada con NASA POWER desde 1981. Y la cobertura de la Agencia Espacial Europea, las vías de OpenStreetMap y la geología del Servicio Geológico."

### El dataset (50 s)

"Con el modelo de elevación trazamos los cauces y cortamos la cuenca en 160 unidades de 0,2 a 1 km², en total 80,8 km². A cada una le medimos 23 variables: pendiente, Melton, densidad de drenaje, tiempo de concentración, cobertura, vías, edificaciones y tipo de roca. La etiqueta sale de contar los eventos dentro de cada unidad: cero es Baja, uno es Media, dos o más es Alta. Quedaron 119, 23 y 18. Hay muy pocas Alta, y ese desbalance fue el reto principal."

### Entrenamiento (55 s)

"Probamos 18 combinaciones: tres versiones del dataset, tres algoritmos (regresión logística, Random Forest y XGBoost) y dos formas de manejar el desbalance, dar más peso a las clases raras o crear ejemplos sintéticos con SMOTE. Validamos con validación espacial: se deja por fuera una microcuenca completa y se evalúa ahí, repetido 10 veces, porque si se mezclan unidades vecinas las cifras salen infladas. Y no medimos exactitud, porque diciendo siempre Baja se acierta el 74 %; medimos F1 macro y cuántas unidades Alta detecta."

### Resultados y justificación (1 min)

"Elegimos Random Forest con pesos de clase: F1 macro de 0,44, AUC de 0,70 y detecta el 41 % de las unidades Alta. XGBoost tiene un F1 un poco mayor, 0,46, pero detecta menos zonas de riesgo alto, el 34 %, y aquí el error más caro es no ver una zona peligrosa. Los pesos de clase siempre le ganaron a SMOTE. Con solo terreno ningún modelo pasó de 0,65 de AUC: lo que más ayudó fue sumar vías, construcciones y cobertura. Y frente al método manual, que deja 159 de 160 unidades en Media, el modelo las separa en 113 Baja, 24 Media y 23 Alta. Cada predicción se explica con SHAP, así que se ve qué variable subió o bajó el riesgo. Con k-means salieron dos grupos de terreno y 12 unidades anómalas para revisar en campo."

### El cuándo e integración (1 min 10 s)

"La lluvia era igual en todas las unidades, porque solo hay una estación, así que el Random Forest no la usaba. Por eso hicimos un segundo modelo, una regresión logística con la lluvia acumulada de 1, 3, 7, 15 y 30 días, entrenada con 45 años de datos. En los tres días antes de un evento llovían unos 22 mm, contra 3 en un día normal. Probamos redes LSTM, como vimos en clase, pero no le ganaron. Los umbrales salen de la historia: el 10 % de días más riesgosos es Amarillo, el 3 % Naranja y el 1 % Rojo, y la alerta final cruza ambos modelos en una matriz.

Todo esto está integrado en la API: los modelos se guardan como archivos, la API los carga al arrancar y con ellos calcula las predicciones, el SHAP y las alertas que ve la página. El asistente es un agente de LangChain con seis herramientas que leen esos mismos datos, así responde con cifras reales y no inventa. Y con los reportes aprobados se reentrena y se guarda una versión nueva del modelo. [Nombre] les muestra todo esto funcionando."

---

## 4. Frontend: prototipo funcional (2 min 45 s)

En vivo. Caso de uso: **"Un analista quiere saber dónde vigilar y qué pasa si llueve fuerte."**

"Vamos a seguir un caso real: un analista de la Alcaldía quiere saber qué zonas vigilar y qué pasaría con un aguacero.

**Paso 1, el mapa.** Ve las 160 unidades pintadas con la susceptibilidad que predice el modelo: verde Baja, naranja Media y rojo Alta. Los puntos negros son los eventos históricos. Al lado se explica cada color. Si cambio a Método manual, todo queda casi igual; en k-means se ven los dos grupos de terreno. Abajo está la lista ordenada por probabilidad de Alta: la más riesgosa es la U0282, con 92 %.

**Paso 2, la ficha.** Hago clic en la U0282 y el sistema explica con SHAP por qué es Alta: qué variables subieron su riesgo. Esto es lo que el método manual no podía dar.

**Paso 3, el monitoreo.** Aquí la página se alimenta sola con la lluvia real y el pronóstico de 7 días. Hoy casi todo está en verde porque diciembre es seco, y las zonas Alta quedan en amarillo, que es lo esperado. Debajo dice qué significa cada nivel y qué hacer.

**Paso 4, el simulador.** Ahora simulo el aguacero sobre una unidad Alta: 40 mm en el día y 180 en el mes. La alerta sube a Rojo. El terreno no se puede cambiar, solo la lluvia, y hasta el máximo registrado.

**Paso 5, el asistente.** Le pregunto: '¿cuáles son las tres unidades más peligrosas?'. Consulta el ranking y responde con los datos reales. Puede tardar unos segundos.

**Paso 6, el reporte.** Por último, un ciudadano puede marcar en el mapa dónde vio un derrumbe, y ese reporte queda para que el analista lo revise y reentrene. Así se cumplen los requerimientos: predice, explica, compara, simula, monitorea y aprende de la comunidad. Cierra [Nombre]."

---

## 5. Backend: conclusiones y trabajos futuros (1 min 15 s)

"Como conclusión, cumplimos el objetivo: pasamos de un método que ponía todo en Media a un sistema que dice dónde y cuándo, explica por qué y se puede actualizar con nuevos datos.

Las limitaciones: hay pocos eventos, solo 18 unidades Alta, y se reportan más donde vive la gente, así que el modelo aprende parte de ese sesgo. El relieve es de 30 metros y la lluvia viene de una sola estación. Con un AUC de 0,70 y sin validación en campo, no reemplaza las alertas oficiales del IDEAM, el SGC y la UNGRD: es una herramienta de apoyo. Y el asistente depende de un servicio externo que a veces se satura.

Como trabajos futuros: conseguir el relieve de 5 metros y el inventario de CORPONOR, poner pluviómetros en la subcuenca para calibrar los umbrales, sumar más reportes de la comunidad y, para usarlo de verdad, desplegarlo con usuarios reales, HTTPS y validación de la Alcaldía. Muchas gracias. ¿Preguntas?"
