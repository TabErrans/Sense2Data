# Usa DBI y duckdb sin instalar paquetes ni cambiar las rutas de la sesión.
local({
  anteriores <- .libPaths()
  on.exit(.libPaths(anteriores))
  .libPaths(c(anteriores, file.path("~/R", paste0(R.version$platform, "-library"), "4.5")))
  library(DBI)
  library(duckdb)
})

s2d_dir <- if (file.exists("output/poses.duckdb")) {
  normalizePath(".")
} else {
  normalizePath("~/Projects/Sense2Data", mustWork = TRUE)
}

# DuckDB bloquea la base durante la escritura. Copiamos la base y el registro
# WAL a una carpeta temporal privada y descartamos la copia si hubo cambios.
copia_s2d <- function(destino) {
  base <- file.path(s2d_dir, "output", "poses.duckdb")
  if (!file.exists(base)) stop("Todavía no existe poses.duckdb")
  archivos <- function() {
    rutas <- c(base, paste0(base, ".wal"))
    rutas[file.exists(rutas)]
  }
  for (intento in 1:6) {
    origen <- archivos()
    antes <- tools::md5sum(origen)
    carpeta <- file.path(destino, intento)
    dir.create(carpeta, mode = "0700")
    copia <- file.path(carpeta, basename(origen))
    if (all(file.copy(origen, copia)) &&
        !anyNA(antes) &&
        identical(unname(antes), unname(tools::md5sum(copia))) &&
        identical(antes, tools::md5sum(archivos()))) return(copia[1])
    Sys.sleep(0.2)
  }
  stop("La base seguía cambiando. Repite actualizar().")
}

con_s2d <- function(consulta) {
  db <- file.path(s2d_dir, "output", "poses.duckdb")
  if (!file.exists(db)) stop("No se encuentra la base en ", db)
  en_proceso <- file.exists(paste0(db, ".wal"))
  if (en_proceso) {
    dir <- tempfile("s2d-")
    dir.create(dir, mode = "0700")
    on.exit(unlink(dir, recursive = TRUE))
    db <- copia_s2d(dir)
  }
  con <- DBI::dbConnect(duckdb::duckdb(), dbdir = db, read_only = !en_proceso)
  on.exit(DBI::dbDisconnect(con, shutdown = TRUE), add = TRUE, after = FALSE)
  consulta(con)
}

# Filtra en DuckDB antes de cargar los resultados en R.
# frame acepta índices concretos, por ejemplo 0:30. NULL conserva todos.
leer_s2d <- function(video = NULL, frame = NULL, keypoint_type = NULL,
                     keypoint_name = NULL, visibility_min = NULL,
                     confidence_min = NULL) {
  if (!is.null(frame) && (!is.numeric(frame) || any(!is.finite(frame)) ||
                          any(frame < 0 | frame != floor(frame)))) {
    stop("frame debe contener índices enteros desde cero")
  }
  con_s2d(function(con) {
    condiciones <- character()
    filtros <- list(video = video, frame = frame, keypoint_type = keypoint_type,
                    keypoint_name = keypoint_name)
    for (nombre in names(filtros)) {
      valores <- filtros[[nombre]]
      if (is.null(valores)) next
      if (!length(valores) || anyNA(valores) ||
          (nombre != "frame" && !is.character(valores))) stop("Filtro inválido en ", nombre)
      lista <- paste(DBI::dbQuoteLiteral(con, unique(valores)), collapse = ", ")
      condiciones <- c(condiciones, sprintf("%s IN (%s)", nombre, lista))
    }
    umbrales <- list(visibility = visibility_min, confidence = confidence_min)
    for (nombre in names(umbrales)) {
      valor <- umbrales[[nombre]]
      if (is.null(valor)) next
      if (!is.numeric(valor) || length(valor) != 1L || !is.finite(valor)) {
        stop("Umbral inválido en ", nombre)
      }
      condiciones <- c(condiciones, paste(nombre, ">=", DBI::dbQuoteLiteral(con, valor)))
    }
    sql <- "SELECT *, keypoint_name AS punto,
            (x >= 0 AND x < width AND y >= 0 AND y < height) AS en_imagen FROM keypoints"
    if (length(condiciones)) sql <- paste(sql, "WHERE", paste(condiciones, collapse = " AND "))
    DBI::dbGetQuery(con, paste(sql, "ORDER BY video, frame, keypoint"))
  })
}

anatomia_s2d <- function() {
  con_s2d(function(con) list(
    keypoint_dictionary = DBI::dbGetQuery(con, "SELECT * FROM keypoint_dictionary ORDER BY keypoint"),
    skeleton_links = DBI::dbGetQuery(con, "SELECT * FROM skeleton_links ORDER BY link_id")
  ))
}

dibujar_s2d <- function(d, links = anatomia_s2d()$skeleton_links) {
  if (!nrow(d) || length(unique(d$video)) != 1L || length(unique(d$frame)) != 1L) {
    stop("Selecciona un solo vídeo y un solo fotograma con puntos")
  }
  a <- match(links$start_keypoint, d$keypoint)
  b <- match(links$end_keypoint, d$keypoint)
  ok <- !is.na(a) & !is.na(b) & d$en_imagen[a] & d$en_imagen[b]
  plot(NA_real_, NA_real_, xlim = c(0, d$width[1]), ylim = c(d$height[1], 0), asp = 1,
       xlab = "x (px)", ylab = "y (px)", main = paste(d$video[1], d$frame[1]))
  if (any(ok)) segments(d$x[a[ok]], d$y[a[ok]], d$x[b[ok]], d$y[b[ok]], col = "steelblue")
  colores <- ifelse(is.na(d$visibility), "grey60",
                    ifelse(d$visibility >= 0.5, "seagreen", "darkorange"))
  idx <- d$en_imagen
  points(d$x[idx], d$y[idx], pch = 16, col = colores[idx])
  legend("topright", c("Visibilidad ≥ 0,5", "Visibilidad < 0,5", "Pendiente"),
         col = c("seagreen", "darkorange", "grey60"), pch = 16, bty = "n", cex = 0.7)
  invisible(d)
}
