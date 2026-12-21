# Sense2Data · Visión

Desde la raíz del proyecto, ejecuta `./vision/probar.sh` con Podman en Linux x86_64.
La primera construcción necesita red. Para repetir solo la prueba sin conexión ejecuta

```sh
podman run --rm --network none --read-only --cap-drop=all localhost/s2d-vision:cpu
```

La imagen ejecuta RTMPose Tiny con pesos aleatorios y una entrada sintética.
Exporta el modelo a ONNX temporalmente y compara sus dos salidas en PyTorch
y MMDeploy con ONNX Runtime en CPU (tolerancias absoluta y relativa de 0,0001).
Verifica la integración, sin medir precisión ni procesar vídeos.
El contexto de construcción se limita a vision/. El contenedor no monta hopper/.

## Del Hopper al visor

Ejecuta `./vision/visor.sh` desde la raíz y abre `visor.html` en el navegador.
Vuelve a ejecutar el comando al cambiar los vídeos. El contenedor monta
`hopper/` en modo de solo lectura y decodifica todos los fotogramas con OpenCV.
El HTML usa rutas relativas a los originales. La reproducción depende de los
códecs del navegador. No se generan copias ni se estiman poses en este paso.

## Puntos en DuckDB

El lote crea la vista persistente `keypoints` en `output/poses.duckdb` con
`vision/keypoints.sql`. Cada fotograma aporta 133 filas. Los índices empiezan
en cero. El campo `keypoint_type` agrupa cuerpo y pies (0–22, `general/pose`),
cara (23–90, `face`), mano izquierda (91–111, `hand_left`) y mano derecha
(112–132, `right_hand`). Las muñecas corporales 9 y 10 pertenecen a
`general/pose`. El script de R lee la clasificación directamente de la vista.

```sql
SELECT keypoint_type, count(*) AS puntos
FROM keypoints
WHERE video = 'ejemplo.mp4' AND frame = 0
GROUP BY keypoint_type;
```

## Visibilidad y anatomía

El lote activa `model.head.decoder.decode_visibility = True` en RTMPose-X.
`frames.visibility` guarda 133 valores de SimCC por fotograma. La vista
`keypoints` muestra cada valor junto a `confidence`, `keypoint_name` y `side`.
SimCC calcula ambas puntuaciones a partir de las mismas salidas del modelo.
La visibilidad no certifica que el punto esté en el encuadre ni que esté libre
de oclusiones. Durante la actualización de una base antigua, NULL indica un
fotograma pendiente. Ejecutar `./procesar.sh` reanuda el cálculo sin modificar
las coordenadas ni la confianza existentes.

`keypoint_dictionary` contiene los 133 nombres de `model.dataset_meta`.
La lateralidad se deduce de los prefijos left y right, con center para la nariz
y NULL para los 68 puntos faciales numerados. `skeleton_links` guarda las 65
conexiones oficiales. Sus columnas `start_keypoint` y `end_keypoint` referencian
los índices del diccionario. Los identificadores empiezan en cero.

## Consultas desde R

Desde la raíz de Sense2Data, carga solo las funciones para consultar una parte
del lote. Los filtros se aplican en DuckDB antes de transferir filas a R.

```r
source("R/s2d.R")
video <- "ejemplo.mp4"
munecas <- leer_s2d(video = video, frame = 0:99,
                    keypoint_name = c("left_wrist", "right_wrist"))
manos <- leer_s2d(video = video, keypoint_type = c("hand_left", "right_hand"),
                  visibility_min = 0.5, confidence_min = 0.4)
meta <- anatomia_s2d()
dibujar_s2d(leer_s2d(video = video, frame = 100), meta$skeleton_links)
```

Sin filtros se conservan todos los puntos. Un mínimo de visibilidad excluye los
valores pendientes. Para cargar todas las tablas en Positron sigue disponible
`source("abrir_s2d.R")`, seguido de `actualizar()` y `ver_pose(100)`.

## Coordenadas locales

`s2d_coordinates(origen, i)` centra y divide por la distancia al punto i.
Con una tercera referencia, usa `s2d_coordinates(6,5,12,'ortho')` para ejes
ortonormales o `s2d_coordinates(6,5,12,'basis')` para coeficientes de una base
oblicua. Los índices se toman de `keypoint_dictionary`. Las columnas `u` y `v`
son calculadas al consultar. Revisa `status` antes de interpretarlas. Véase
[la guía en inglés](../docs/S2D-coordinates.pdf).

## Validación

- `./procesar.sh --test` ejecuta pruebas aisladas con un vídeo sintético.
- `./procesar.sh --check` comprueba hashes, dimensiones, marcas de tiempo,
  cobertura de puntos y conexiones tras cerrar la base.
- `./procesar.sh --check --sample` también repite la inferencia al principio,
  mitad y final de cada vídeo. Compara los 133 puntos por fotograma con una
  tolerancia absoluta de 0,0001. Esta prueba verifica la reproducción del
  resultado. La precisión anatómica requiere referencias anotadas.

## Estudio de movimiento

Desde la raíz, ejecuta `./estudio.sh` tras finalizar el lote y abre
`output/estudio.html` en el navegador. El archivo contiene las coordenadas
y puntuaciones de los vídeos locales. Trátalo como datos privados. El visor
carga las fotos de `output/frames/` si están disponibles y no requiere servidor.
Vuelve a ejecutar el comando cuando cambie la base.

Pulsa espacio para reproducir y las flechas para cambiar de fotograma. Un clic
selecciona un punto y Mayús + clic cambia el origen. Para ángulos personalizados
elige A, B y C, con B como vértice. La escala es el ancho de hombros salvo en
el modo de traslación. La alineación rota la dirección 6 → 5 hacia el eje X.
La trayectoria muestra las últimas 30 posiciones en la referencia de cada
fotograma. La visibilidad mínima afecta al dibujo y a la curva, sin alterar DuckDB.

En modo multipersona, la curva inferior reúne todas las pistas. Cada color
corresponde a una pista y coincide con su caja. Los tramos separados por
ausencias no se unen. Durante el lote, vuelve a ejecutar
`./estudio.sh --multi` para ver una instantánea actualizada. Si están disponibles
los PNG y la base individual del mismo vídeo, también se puede recorrer la
parte aún pendiente de seguimiento.

En el estudio, T identifica periodos consecutivos con el mismo número de
detecciones, incluso cero. IP indica la pista de seguimiento. Se puede marcar
un cambio de toma manual en el fotograma inicial de la nueva toma. Es un corte
visual de sesión que interrumpe las curvas y trayectorias, sin modificar los
identificadores de la base ni reentrenar el detector.

Para ocultar fotografías en el estudio y omitir vídeos del visor básico, incluye
un nombre exacto de archivo por línea en `output/solo_pose.txt` y regenera los
visores. Esto no anonimiza originales, PNG, resultados de pose o copias anteriores.
