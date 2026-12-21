# Sense2Data · S2D

Sense2Data extrae poses COCO WholeBody de vídeos MP4 y escribe directamente en DuckDB.
El modo multipersona detecta personas por fotograma y asigna pistas dentro
de cada vídeo. No hace falta saber cuántas personas aparecen.

[Instalación](#instalación-en-linux-x86_64) · [Primera prueba](#primera-prueba) · [Licencia](#licencia)

## Instalación en Linux x86_64

[Inventario de dependencias, descargas y pesos](docs/dependencias.md)

Requisito en el equipo anfitrión: Podman con permisos de usuario. Ejecuta los
comandos desde la raíz de este proyecto. La primera instalación necesita acceso
a Internet. Los modelos y las dependencias se quedan dentro de Podman.

```sh
podman --version
./procesar.sh --install --multi
./procesar.sh --test
```

Para instalar solo el modelo de pose usa `./procesar.sh --install`.
La imagen es `localhost/s2d-vision:cpu`. Los pesos se guardan en los volúmenes
`s2d-x-test` y `s2d-detector`. Las descargas se comprueban con SHA-256.
La inferencia se ejecuta en CPU sin red. No requiere instalar Python ni R en el equipo.

## Primera prueba

Coloca los MP4 en `hopper/`. La carpeta se monta en modo de solo lectura.
Podman aplica etiquetas SELinux privadas a las carpetas montadas con `:Z`.

```sh
./procesar.sh --multi --limit 40 --png --overlay
./estudio.sh --multi
```

El comando de procesamiento ejecuta `echo()` en Python dentro de Podman.
El visor lee `echo_r` desde DuckDB y muestra **Echo r** junto al selector de
pista. Elige una pista (IP1, IP2…) y avanza con las flechas. El primer fotograma de una
pista muestra un guion porque aún no hay una pose anterior con la que comparar.
El coeficiente mide similitud estructural, no probabilidad de identidad.

El visor local muestra la pista seleccionada y las cajas de las demás personas.
Si la pista desaparece, deja un hueco. Los PNG limpios sirven de fondo.
El HTML contiene datos personales derivados de los vídeos y queda fuera de Git.

### Cómo leer el visor

- **IP** identifica una pista dentro del vídeo. El color enlaza su caja y su curva.
- **T** identifica un periodo con un número constante de detecciones, incluido cero.
  Si una persona entra y otra sale en el mismo fotograma, el recuento puede permanecer igual.
- **V** identifica una toma. Usa «Marcar corte de cámara» en el primer fotograma
  de la nueva toma. El corte inicia otro periodo e interrumpe las curvas durante
  la sesión. Al recargar el HTML se pierden las marcas manuales.

Prepara y revisa los vídeos antes de colocarlos en `hopper/`. El detector puede
incluir a personas del fondo. La exclusión de Git de `hopper/` y `output/`
evita subirlos por accidente, pero los archivos locales conservan imágenes y datos.

## Lote completo y reanudación

```sh
./procesar.sh --background --multi --threads 6 --png --overlay
./procesar.sh --status
podman logs -f s2d-lote
```

Al terminar, ejecuta de nuevo `./estudio.sh --multi` para actualizar la vista.
Si interrumpes el lote, repite el comando. Se recuperan los últimos estados
de seguimiento y se omiten los fotogramas confirmados, incluso si tenían cero
personas. Los registros de un fotograma se confirman juntos. El contenedor se
elimina al terminar. Los datos permanecen en `output/`.

| Opción de procesar.sh | Efecto |
|---|---|
| `--help`, `-h` | Imprime la ayuda |
| `--install [--multi]` | Prepara la imagen y los pesos sin procesar vídeos |
| `--multi` | Activa el detector y el seguimiento |
| `--threshold 0.60` | Umbral de puntuación del detector de personas, de 0,05 a 1 |
| `--max-people 0` | Conserva todas las detecciones admitidas por el detector. Un entero positivo conserva las N de mayor puntuación por fotograma |
| `--limit 40` | Procesa los primeros 40 fotogramas de cada vídeo. El valor predeterminado 0 incluye todos |
| `--video archivo.mp4` | Selecciona un archivo. Repetible. Si se omite, procesa todos los MP4 |
| `--threads 6` | Hilos de PyTorch, 6 por defecto |
| `--png` | Guarda fotografías en `output/frames/` |
| `--overlay` | Guarda imágenes anotadas en `output/overlay_multi/` o `output/overlay/` |
| `--background` | Primera opción para iniciar en segundo plano |
| `--status` | Muestra las últimas líneas del proceso activo |
| `--test` | Pruebas sintéticas aisladas |
| `--check`, `--check --sample` | Valida el lote individual completo y opcionalmente repite una muestra de inferencias |

El visor se abre en Mozilla Firefox. Admite `--no-open` para generar el HTML sin abrir el navegador.
Sin `--multi`, los dos comandos conservan el modo de pose única sobre la imagen
completa, con `output/poses.duckdb` y `output/estudio.html`.

### Límite opcional antes de empezar

```sh
./procesar.sh --multi --max-people 4 --threshold 0.70 --video ejemplo.mp4
```

Utiliza ese límite solo si interesa restringir el coste. Puede descartar personas
y provocar pérdidas de pista. El grupo interno de cuatro cajas regula la memoria
de RTMPose. Con siete detecciones procesa cuatro y luego tres. Faster R-CNN
tiene sus propios límites internos. Para cambiar el umbral o el máximo en un
vídeo ya iniciado, conserva la base anterior en otra carpeta y comienza un lote
nuevo. S2D rechaza mezclar configuraciones o cambiar los bytes de un vídeo con
el mismo nombre.

## DuckDB multipersona

En `output/poses_multi.duckdb`, `frame_index` contiene una fila por fotograma,
incluidos los que tienen cero detecciones. `frames` contiene una fila por
persona y fotograma. `keypoints` ofrece 133 filas por pose. El diccionario y
las conexiones proceden del modelo. La macro `s2d_coordinates` aplica los
cambios de base a cada pista por separado.

```sql
SELECT video, min(people), max(people), count(*) AS frames
FROM frame_index GROUP BY video;

SELECT video, frame, person_id, track_id, bbox, bbox_score, echo_r
FROM frames ORDER BY video, frame, person_id LIMIT 20;
```

- `person_id` empieza en 0 y solo ordena detecciones dentro del fotograma.
- `track_id` empieza en 1 en cada vídeo. Usa siempre el par `video, track_id`.
- `bbox` contiene los límites izquierdo, superior, derecho e inferior en píxeles.
- `bbox_score` es la puntuación del detector. `confidence` y `visibility` describen cada punto.

## Seguimiento y limitaciones

Faster R-CNN MobileNet V3 Large 320 FPN de Torchvision detecta personas.
RTMPose-X estima los 133 puntos por caja. La adaptación de Echo Pattern usa
el estadístico de Mantel (correlación de Pearson entre distancias euclídeas
internas) sobre puntos corporales 0–16 con confianza y visibilidad de al menos
0,30 en ambas poses. No calcula permutaciones ni valores p. Se implementa
en Python sin importar código R. `echo_r` puede ser NULL para pistas nuevas,
menos de tres puntos comunes o distancias constantes.

La asociación uno a uno combina 45 % de pérdida de solapamiento, 35 % de
distancia entre centros con predicción de movimiento y 20 % de diferencia
estructural. Si falta la correlación, el componente estructural toma un coste
neutro. Se admiten hasta ocho fotogramas ausentes. Los cruces, las oclusiones
y poses parecidas pueden intercambiar identificadores. Son pistas temporales
y no acreditan identidad personal. Estos parámetros iniciales requieren
evaluación con secuencias anotadas.

### Hecho Pattern y Sense2Data

**Jorge y Brian Herreño Jiménez son coautores de la investigación de
[Hecho Pattern (Echo Pattern TE)](https://github.com/TabErrans/echo_pattern_TE).**
En ese proyecto independiente de TabErrans desarrollan y evalúan la idea de
comparar la estructura de los esqueletos para seguir a una persona entre
fotogramas. Jorge también participa en el desarrollo de Sense2Data.
La investigación original continúa en paralelo en Hecho Pattern bajo GPL-3.0.

Para las primeras pruebas de generación de bases DuckDB, S2D incorpora una
[adaptación experimental en Python](vision/echo.py) de la función en R
`echo_pattern()` de Hecho Pattern (`echo_pattern_functions.R`). La versión
de S2D, `echo()`, calcula la similitud estructural (`echo_r`). El seguimiento combina
ese valor con el movimiento y el solapamiento de las detecciones para asignar
`track_id`, el identificador de cada pista dentro de un vídeo.

Sigue pendiente acordar con Jorge la autorización para incorporar una versión
concreta de Hecho Pattern bajo MPL-2.0.

[Detalles de visión y geometría](vision/README.md) · [Licencias](LICENSING.md).
Los modelos y dependencias conservan sus licencias respectivas.

## Licencia

Sense2Data es un proyecto de código abierto con licencia pública
[GPL-3.0-only](LICENSE). El contrato firmado
concede una licencia alternativa MPL-2.0 no exclusiva e irrevocable exclusivamente
a Alignerr, The Client y las filiales de The Client, sin perjuicio de los
derechos reconocidos a sus usuarios en ese contrato. La concesión no constituye
una oferta pública bajo MPL-2.0. Otros terceros podrán negociar acuerdos específicos.
Se respetan los derechos y compromisos anteriores y no se concederán derechos
exclusivos. Consulta la [política de licencias y procedencia](LICENSING.md).
