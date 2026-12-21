# En Positron, abre Sense2Data y ejecuta source("abrir_s2d.R").
# Repite actualizar() para ver los últimos bloques confirmados.
source(if (file.exists("R/s2d.R")) "R/s2d.R" else "~/Projects/Sense2Data/R/s2d.R")

actualizar <- function() {
  d <- leer_s2d()
  stopifnot(nrow(d) %% 133L == 0L)
  meta <- anatomia_s2d()
  keypoint_dictionary <<- meta$keypoint_dictionary
  skeleton_links <<- meta$skeleton_links
  datos <<- d
  munecas <<- d[d$keypoint %in% c(9L, 10L), ]
  resumen <<- as.data.frame(table(d$video), responseName = "puntos")
  names(resumen)[1] <<- "video"
  resumen$frames <<- resumen$puntos %/% 133L
  print(resumen, row.names = FALSE)
  invisible(d)
}

# Coordenadas en píxeles desde arriba a la izquierda. Frame y keypoint empiezan en 0.
ver_pose <- function(frame_id = 0, video_id = datos$video[1]) {
  d <- datos[datos$video == video_id & datos$frame == frame_id, ]
  if (!nrow(d)) stop("Fotograma no disponible en esta copia")
  dibujar_s2d(d, skeleton_links)
}

actualizar()
# View(datos)
# View(munecas)
# ver_pose(100)
