# Guion de la presentación SIAT-Pamplona (15 minutos)

Reparto por rol:

| Orden | Quién | Temas | Tiempo |
|---|---|---|---|
| 1 | Frontend | Apertura y problemática | 1 min 30 s |
| 2 | Modelo | Idea de solución, datos, cómo se obtuvieron, entrenamiento, resultados y modelo de lluvia | 6 min |
| 3 | Frontend | Recorrido por la página (en vivo) | 2 min 30 s |
| 4 | Backend | API y base de datos, APIs externas, reportes y reentrenamiento, asistente, limitaciones, mejoras y cierre | 5 min |
| | | **Total** | **15 min** |

El de frontend habla dos veces: abre con el problema y vuelve después del modelo para mostrar la página, porque así el público ya entiende qué está viendo. Donde dice [Nombre], digan el nombre de quien sigue. Leído a ritmo tranquilo son unos 13 minutos, y el resto es margen para la demo en vivo y los cambios de expositor. Si van largos, recorten "Con qué datos" (modelo) o "Reportes ciudadanos" (backend).

Antes de empezar: dejen abiertas las dos ventanas de comandos y la página en http://localhost:5173, en la pantalla Mapa.

---

## 1. Frontend: apertura y problemática (1 min 30 s)

### Apertura (20 s)

"Buenos días. Somos [nombres] y nuestro proyecto es SIAT-Pamplona: un sistema que usa aprendizaje automático para estimar dónde es más probable que haya avenidas torrenciales y derrumbes en la cuenca alta del río Pamplonita, y que avisa cuándo la lluvia sube ese riesgo. Yo les cuento el problema y luego les muestro la página; [Nombre] explica el modelo y [Nombre] el backend."

### La problemática (1 min 10 s)

"Monteadentro es una subcuenca del río Pamplonita, junto al casco urbano. Tiene 10,75 km² y es muy empinada: 51 % de pendiente media y un Índice de Melton de 4,23, que la clasifica como torrencial. Cuando llueve fuerte, el agua llega al cauce en unos 23 minutos, así que casi no hay tiempo para avisar, y ya ha tenido inundaciones, crecientes y derrumbes registrados en el SIT-NORTE.

El estudio que existía usaba un método de ponderación manual: a cada parámetro del terreno se le pone un peso a criterio y se suman. El problema es que dejó las nueve microcuencas en la misma categoría, Media, y a La Piñuela hubo que subirla a Alta a mano después de que ocurrió un evento. O sea, no discrimina y depende de quién pone los pesos. Para resolverlo construimos un modelo, y eso se lo explica [Nombre]."

---

## 2. Modelo (6 min)

### La idea de solución (40 s)

"Separamos el problema en dos preguntas. La primera es dónde: qué zonas son más propensas por su pendiente, su forma, su cobertura y cuántas vías y casas hay cerca. Eso lo responde un modelo supervisado que aprende de los eventos que ya ocurrieron. La segunda es cuándo: la lluvia de los días anteriores, que es lo que dispara los eventos. Al cruzar las dos sale una alerta tipo semáforo. Y frente al método manual, los pesos salen de los datos y cada predicción se explica con SHAP."

### Con qué datos (1 min)

"No había un conjunto de datos listo, así que lo construimos con fuentes públicas y gratuitas. El relieve sale del modelo de elevación Copernicus de 30 metros; queríamos el de 5 metros de CORPONOR pero no lo conseguimos. Los eventos salen de una capa pública de puntos críticos del SIT-NORTE en ArcGIS: 164 en Pamplona con coordenadas. La lluvia es de la estación del IDEAM en el ISER, completada con NASA POWER desde 1981. La cobertura del suelo es de la Agencia Espacial Europea, las vías y edificaciones de OpenStreetMap y la geología del Servicio Geológico Colombiano."

### Cómo se armó el dataset (1 min)

"Primero cortamos la cuenca en unidades: con el modelo de elevación trazamos los cauces y la dividimos en subcuencas de 0,2 a 1 km². Salieron 160 unidades en 80,8 km². Luego medimos cada una: los parámetros morfométricos clásicos, como pendiente, Melton, densidad de drenaje y tiempo de concentración, y además cobertura, vías, edificaciones y tipo de roca; 23 variables en total. La etiqueta sale de contar los eventos dentro de cada unidad: cero es Baja, uno es Media, dos o más es Alta. Quedaron 119, 23 y 18. Hay muy pocas Alta, y ese desbalance es el reto principal."

### Cómo se entrenó (1 min)

"Probamos 18 combinaciones: tres versiones del dataset, tres algoritmos (regresión logística, Random Forest y XGBoost) y dos formas de manejar el desbalance, dar más peso a las clases raras o crear ejemplos sintéticos con SMOTE. La clave es cómo se valida: si se mezclan unidades al azar, el modelo se evalúa con vecinas de las que aprendió y las cifras salen infladas. Por eso usamos validación espacial: se deja por fuera una microcuenca completa y se evalúa ahí, repetido 10 veces. Y no medimos exactitud, porque diciendo siempre Baja se acierta el 74 %; medimos F1 macro y cuántas Alta detecta."

### Resultados (1 min 20 s)

"Elegimos Random Forest con pesos de clase: en promedio dio F1 macro de 0,44, AUC de 0,70 y detectó el 41 % de las unidades Alta. XGBoost tiene un F1 un poco mayor, 0,46, pero encuentra menos zonas de riesgo alto, el 34 %, y aquí el error más caro es no ver una zona peligrosa. Los pesos de clase siempre le ganaron a SMOTE. Un AUC de 0,70 es moderado, pero honesto, porque viene de validación espacial. También aprendimos que con solo terreno ningún modelo pasó de 0,65: lo que más ayudó fue agregar vías, construcciones y cobertura. Y la comparación que importa: el método manual deja 159 de 160 unidades en Media; el modelo las separa en 113 Baja, 24 Media y 23 Alta."

### El modelo de lluvia: el cuándo (1 min)

"El modelo anterior dice dónde, pero no cuándo. Como solo hay una estación, la lluvia era igual en todas las unidades y el Random Forest no la usaba. Por eso hicimos un segundo modelo, una regresión logística con la lluvia acumulada de 1, 3, 7, 15 y 30 días, entrenada con 45 años de datos. Los datos lo respaldan: en los tres días antes de un evento llovían unos 22 mm, contra 3 mm en un día normal. Probamos redes LSTM como vimos en clase, pero no le ganaron. Los umbrales salen de la historia: el 10 % de días más riesgosos es Amarillo, el 3 % Naranja y el 1 % Rojo. La alerta final cruza ambos modelos: una zona Alta con lluvia Naranja ya está en Rojo. Ahora [Nombre] les muestra cómo se ve todo esto en la página."

---

## 3. Frontend: recorrido por la página (2 min 30 s)

Mostrarlo en vivo mientras se habla. La página está hecha en React con TypeScript, y el mapa es propio, dibujado en SVG.

"**Mapa.** Esta es la pantalla principal. Cada pedazo es una de las 160 unidades, pintada con la susceptibilidad que predice el modelo: verde Baja, naranja Media y rojo Alta. Los puntos negros son los eventos históricos. Se puede arrastrar y acercar, y al lado explicamos qué significa cada color. Si cambio la vista a Método manual se ve casi todo igual, y en k-means se ven los grupos de terreno que encuentra el aprendizaje no supervisado. Abajo está la lista de unidades ordenadas por probabilidad de Alta.

**Ficha.** Si hago clic en una unidad, por ejemplo la U0282, se abre su ficha con la explicación SHAP: qué variables subieron o bajaron su riesgo.

**Monitoreo.** Aquí el sistema se alimenta solo con la lluvia real y el pronóstico de 7 días, y pinta el mapa con el semáforo del día. Hoy casi todo está en verde porque diciembre es seco, y las zonas Alta quedan en amarillo, que es lo esperado. Debajo explicamos qué significa cada nivel y qué hacer.

**Simulador.** Para ver que reacciona, escojo una unidad Alta y subo la lluvia: con 40 mm en el día y 180 en el mes, la alerta llega a Rojo. El terreno no se puede mover, solo la lluvia, y solo hasta el máximo que se ha registrado.

**Reportar y asistente.** Cualquier persona puede reportar un evento marcándolo en el mapa, y abajo a la derecha está el asistente, al que se le puede preguntar en lenguaje normal. Cómo funciona todo eso por dentro se lo explica [Nombre]."

---

## 4. Backend (5 min)

### Arquitectura y base de datos (1 min)

"Detrás de la página hay una API hecha en Python con FastAPI. Ella carga el modelo entrenado, calcula las predicciones y las explicaciones SHAP, y le entrega los datos al frontend. Los datos viven en PostgreSQL con PostGIS, que es la extensión para datos geográficos: ahí están las unidades con su geometría, los eventos, los modelos y los reportes. Las consultas son públicas, pero lo delicado, como aprobar reportes, entrenar o activar un modelo, pide iniciar sesión como analista. Cuando el analista activa otro modelo, la API recalcula las clases del mapa sin reiniciar nada. Todo tiene 109 pruebas automáticas."

### APIs externas (1 min)

"Conectamos tres servicios, todos con plan gratuito. Open-Meteo no pide llave: calculamos una sola vez el centroide de cada unidad en la base de datos, y con eso consultamos la lluvia de los últimos 30 días y el pronóstico de 7; la respuesta se guarda una hora para no saturar el servicio. Ambee es una API de desastres que trae eventos recientes cerca de Pamplona. Y Gemini, de Google, para el asistente. Las llaves de Ambee y Gemini son propias y están en un archivo aparte que nunca se sube a GitHub."

### Reportes ciudadanos y reentrenamiento (50 s)

"El problema de fondo es que hay pocos eventos. Los reportes de la gente, y los que trae Ambee, no entran directo al modelo: se guardan en la base de datos como pendientes de revisión. El analista ve cada uno cruzado con su unidad y la lluvia de ese día, y lo aprueba o rechaza. Con los aprobados se reentrena el modelo y se guarda una versión nueva sin borrar la anterior, para comparar y escoger cuál queda activa."

### El asistente (40 s)

"El asistente es un agente de LangChain con Gemini, como vimos en clase. No lo entrenamos con nuestros datos: le damos contexto y seis herramientas que leen los datos reales, como la ficha con SHAP, el ranking o la alerta del día. Así, si alguien pregunta cuáles son las unidades más peligrosas, consulta el ranking y responde con las cifras de verdad. Si Gemini está saturado, pasa a un modelo de respaldo."

### Limitaciones (50 s)

"Tenemos claras las limitaciones. Hay pocos eventos, solo 18 unidades en Alta, y se reportan más donde vive la gente, así que el modelo aprende parte de ese sesgo; por eso las vías pesan tanto. El relieve es de 30 metros y no de 5. La lluvia viene de una sola estación y de modelos globales. Con un AUC de 0,70 y sin validación en campo, no reemplaza las alertas oficiales del IDEAM, el SGC y la UNGRD: es una herramienta de apoyo. Y el asistente depende de un servicio externo que a veces se satura."

### Mejoras y cierre (30 s)

"Como mejoras: conseguir el relieve de 5 metros y el inventario de CORPONOR, poner pluviómetros en la subcuenca para calibrar los umbrales, sumar más reportes de la comunidad y, para usarlo de verdad, usuarios reales con HTTPS y validarlo con la Alcaldía. En resumen, pasamos de un método que ponía todo en Media a un sistema que dice dónde y cuándo, explica por qué y aprende de la comunidad. Muchas gracias. ¿Preguntas?"
