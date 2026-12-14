# Guion de la presentación SIAT-Pamplona (15 minutos)

Reparto sugerido, se puede cambiar:

| Expositor | Temas | Tiempo |
|---|---|---|
| 1 | Apertura, problemática y cómo se pensaba solucionar | 3 min 20 s |
| 2 | Datos, cómo se obtuvieron, entrenamiento y resultados | 6 min |
| 3 | APIs y añadidos, limitaciones y puntos de mejora | 6 min 15 s |

Donde dice [Nombre 2] o [Nombre 3], digan el nombre de quien sigue. Leído tal cual son unos 15 min 30 s; si van largos, acorten "Cómo se obtuvieron" o "Open-Meteo".

## Expositor 1

### Apertura (unos 20 segundos)

Saludo y presentación del equipo. "Nuestro proyecto es SIAT-Pamplona: un sistema que usa aprendizaje automático para estimar dónde es más probable que haya avenidas torrenciales y derrumbes en la cuenca alta del río Pamplonita, y que además avisa cuándo la lluvia sube ese riesgo. Primero les cuento el problema, luego [Nombre 2] explica los datos y el modelo, y [Nombre 3] cierra con lo que agregamos y las limitaciones."

### La problemática (1 min 30 s)

"Monteadentro es una subcuenca del río Pamplonita, junto al casco urbano. Es muy empinada: 51 % de pendiente media y un Índice de Melton de 4,23, que la clasifica como torrencial. Cuando llueve fuerte, el agua llega al cauce en unos 23 minutos, así que casi no hay tiempo para avisar. La subcuenca tiene 10,75 km² y ya ha tenido inundaciones, crecientes y derrumbes registrados en el SIT-NORTE. El estudio que existía usaba un método de ponderación manual: se le pone un peso a cada parámetro y se suman. El problema es que dejó las nueve microcuencas en la misma categoría, Media, y a La Piñuela hubo que subirla a Alta a mano después de que ocurrió un evento. O sea, no discrimina y depende de quién pone los pesos."

### Cómo se pensaba solucionar (1 min 30 s)

"Nuestra propuesta fue separar dos preguntas. La primera es dónde: qué zonas son más propensas por su forma, su pendiente, su cobertura y cuánta gente y vías hay cerca. Eso lo responde un modelo de aprendizaje supervisado que aprende de los eventos que ya ocurrieron. La segunda es cuándo: la lluvia de los días anteriores, que es lo que dispara los eventos. Eso lo responde otro modelo. Al cruzarlos sale una alerta tipo semáforo, como la que usa el Servicio Geológico. Todo esto se ve en una página web. Y lo importante frente al método manual: los pesos salen de los datos y cada predicción se explica con SHAP, que dice qué variable empujó el resultado. Ahora [Nombre 2] les cuenta con qué datos lo hicimos."

## Expositor 2

### Con qué datos (1 min 30 s)

"No teníamos un conjunto de datos listo, así que lo construimos. Todo viene de fuentes públicas. El relieve sale del modelo de elevación Copernicus de 30 metros; queríamos el de 5 metros de CORPONOR pero no lo conseguimos. Los eventos salen de una capa pública de puntos críticos del SIT-NORTE en ArcGIS, 164 en Pamplona con coordenadas. La lluvia es de la estación del IDEAM en el ISER, desde 1981, y los huecos se llenaron con NASA POWER. La cobertura del suelo es de la Agencia Espacial Europea, las vías y edificaciones de OpenStreetMap y la geología del Servicio Geológico Colombiano."

### Cómo se obtuvieron y se armó el dataset (1 min 30 s)

"Con esos datos armamos la tabla para el modelo. Primero cortamos la cuenca en unidades: con el modelo de elevación trazamos los cauces y dividimos la cuenca en subcuencas entre confluencias, de 0,2 a 1 kilómetro cuadrado. Salieron 160 unidades en 80,8 km². Después medimos cada una: los parámetros morfométricos clásicos como pendiente, Melton, densidad de drenaje y tiempo de concentración, y además cobertura, vías, edificaciones y tipo de roca. En total 23 variables. Por último la etiqueta: contamos cuántos eventos cayeron dentro de cada unidad. Cero es Baja, uno es Media, dos o más es Alta. Quedaron 119, 23 y 18. Fíjense que hay muy pocas Alta: ese desbalance es el reto principal del entrenamiento."

### Cómo se entrenó el modelo (1 min 30 s)

"Para entrenar probamos 18 combinaciones: tres versiones del dataset, de solo terreno a terreno más cobertura y vías; tres algoritmos, regresión logística, Random Forest y XGBoost; y dos formas de manejar el desbalance, darle más peso a las clases raras o crear ejemplos sintéticos con SMOTE. La clave es cómo se valida. Si mezclamos unidades al azar, el modelo se evalúa con vecinas de las que aprendió y las cifras salen infladas. Por eso usamos validación espacial: se deja por fuera una microcuenca completa y se evalúa ahí. Lo repetimos 10 veces. Y no medimos exactitud, porque diciendo siempre Baja se acierta el 74 %; medimos F1 macro y cuántas Alta detecta."

### Resultados (1 min 30 s)

"En resultados, elegimos Random Forest con pesos de clase: en promedio de 10 repeticiones dio F1 macro de 0,44, AUC de 0,70 y detectó el 41 % de las unidades Alta. XGBoost tiene un F1 un poquito mayor, 0,46, pero encuentra menos unidades de riesgo alto, el 34 %, y aquí el error más caro es no ver una zona peligrosa. Con pesos de clase siempre fue mejor que con SMOTE. El AUC de 0,70 es moderado, pero es honesto porque viene de validación espacial. Algo que aprendimos: con solo terreno ningún modelo pasó de 0,65; lo que más ayudó fue agregar vías, construcciones y cobertura. Y la comparación que importa: el método manual deja 159 de 160 unidades en Media; el modelo las separa en 113 Baja, 24 Media y 23 Alta. Ahora [Nombre 3] les cuenta cómo agregamos el cuándo y lo demás."

## Expositor 3

### Añadido 1: el modelo del cuándo (lluvia) (1 min 15 s)

"El modelo de susceptibilidad dice dónde, pero no cuándo. Descubrimos que la lluvia que tenía el dataset era la misma para todas las unidades, porque solo hay una estación, así que el modelo no la usaba. Entonces hicimos un segundo modelo, una regresión logística que mira la lluvia acumulada de los últimos 1, 3, 7, 15 y 30 días. Los datos lo confirman: antes de un evento, en tres días llovían unos 22 mm; en un día normal, 3. Probamos también redes LSTM como vimos en clase, pero no le ganaron a la logística. Los umbrales salen de la historia: el 10 % de días más riesgosos es Amarillo, el 3 % Naranja y el 1 % Rojo. Y la alerta final cruza las dos cosas en una matriz: por ejemplo, una zona Alta con lluvia Naranja ya está en Rojo, y una zona Baja necesita lluvia Rojo para llegar a Naranja."

### Añadido 2: Open-Meteo, monitoreo y simulador (1 min 15 s)

"Con eso el sistema se puede alimentar solo. Conectamos la API de Open-Meteo, que es gratuita y no pide llave. Calculamos una sola vez el centroide de cada unidad en la base de datos, y con eso consultamos la lluvia de los últimos 30 días y el pronóstico de los próximos 7. El mapa se pinta con la alerta de hoy; por ejemplo, el 12 de diciembre salieron 137 unidades en verde y 23 en amarillo. También ajustamos el simulador como pidió el profesor: la pendiente y la forma de la cuenca no cambian de un día para otro, así que quedaron fijas, y la lluvia solo se puede mover hasta el máximo registrado, 76 mm en un día, para no pedirle al modelo algo que nunca vio."

### Añadido 3: reportes ciudadanos y Ambee (1 min)

"El problema de fondo es que hay pocos eventos registrados. Por eso agregamos reportes ciudadanos: cualquiera puede marcar en el mapa dónde vio un derrumbe o una creciente. El reporte no entra directo al modelo: queda en la base de datos como pendiente de revisión. Un analista lo ve cruzado con la unidad y la lluvia de ese día y decide. Con los aprobados se reentrena el modelo y se guarda una versión nueva sin borrar la anterior, para comparar y escoger. También conectamos Ambee, una API de desastres con plan gratuito, que trae eventos recientes cerca de Pamplona para la misma revisión."

### Añadido 4: asistente con Gemini (1 min)

"El último añadido es el asistente, siguiendo lo que vimos de agentes de IA. No entrenamos a Gemini con nuestros datos. Le damos contexto: qué es el sistema, sus métricas y qué unidad está mirando el usuario. Y le damos herramientas: funciones que leen los datos reales, como la ficha de una unidad con su SHAP, el ranking o la alerta del día. Así, cuando alguien pregunta cuáles son las unidades más peligrosas, consulta el ranking y responde con las cifras de verdad: U0282, U0263 y U0362, todas sobre el 91 %. Usamos una llave gratuita propia, guardada fuera del repositorio."

### Limitaciones (1 min)

"Somos claros con las limitaciones. Primero, hay pocos eventos, solo 18 unidades en Alta, y se reportan más donde vive la gente; el modelo aprende parte de ese sesgo, por eso las vías pesan tanto. Segundo, el relieve es de 30 metros, no de 5. Tercero, la lluvia es de una sola estación y de modelos globales. Y cuarto, con un AUC de 0,70 y sin validación en campo, esto no reemplaza las alertas oficiales: es una herramienta de apoyo. Además, el asistente depende de un servicio externo que a veces se satura."

### Puntos de mejora y cierre (45 s)

"Para mejorar: conseguir el relieve de 5 metros y el inventario de CORPONOR, y tener pluviómetros en la subcuenca para calibrar los umbrales con lluvia local. Que la comunidad reporte más, porque cada evento aprobado mejora el modelo. Y para que se pueda usar de verdad: guardar las predicciones en la base de datos, terminar el reporte PDF, poner usuarios reales con HTTPS y validarlo con la Alcaldía. En resumen: pasamos de un método que ponía todo en Media a un sistema que dice dónde y cuándo, explica por qué y aprende de la comunidad. Gracias, ¿preguntas?"
