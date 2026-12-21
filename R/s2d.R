# Load DBI and duckdb without changing session library paths.
local({
  previous_paths <- .libPaths()
  on.exit(.libPaths(previous_paths))
  .libPaths(c(previous_paths, file.path("~/R", paste0(R.version$platform, "-library"), "4.5")))
  library(DBI)
  library(duckdb)
})

s2d_dir <- normalizePath(".")
s2d_database <- function() {
  paths <- file.path(s2d_dir, "output", c("poses_multi.duckdb", "poses.duckdb"))
  if (file.exists(paths[1])) paths[1] else paths[2]
}

# Copy the database and WAL together. Retry if the writer changes either.
snapshot_s2d <- function(destination) {
  base <- s2d_database()
  if (!file.exists(base)) stop("No pose database found")
  source_files <- function() {
    paths <- c(base, paste0(base, ".wal"))
    paths[file.exists(paths)]
  }
  for (attempt in 1:6) {
    source_paths <- source_files()
    before <- tools::md5sum(source_paths)
    folder <- file.path(destination, attempt)
    dir.create(folder, mode = "0700")
    copies <- file.path(folder, basename(source_paths))
    if (all(file.copy(source_paths, copies)) &&
        !anyNA(before) &&
        identical(unname(before), unname(tools::md5sum(copies))) &&
        identical(before, tools::md5sum(source_files()))) return(copies[1])
    Sys.sleep(0.2)
  }
  stop("The database changed during the snapshot. Try again.")
}

with_s2d <- function(query) {
  db <- s2d_database()
  if (!file.exists(db)) stop("Database missing at ", db)
  writing <- file.exists(paste0(db, ".wal"))
  if (writing) {
    dir <- tempfile("s2d-")
    dir.create(dir, mode = "0700")
    on.exit(unlink(dir, recursive = TRUE))
    db <- snapshot_s2d(dir)
  }
  con <- DBI::dbConnect(duckdb::duckdb(), dbdir = db, array = "matrix", read_only = !writing)
  on.exit(DBI::dbDisconnect(con, shutdown = TRUE), add = TRUE, after = FALSE)
  query(con)
}

# Filter in DuckDB before loading results into R.
# Use frame indices such as 0:30 or NULL for all frames.
read_s2d <- function(video = NULL, frame = NULL, keypoint_type = NULL,
                     keypoint_name = NULL, visibility_min = NULL,
                     confidence_min = NULL, track_id = NULL) {
  if (!is.null(frame) && (!is.numeric(frame) || any(!is.finite(frame)) ||
                          any(frame < 0 | frame != floor(frame)))) {
    stop("Frame indices must be nonnegative integers")
  }
  with_s2d(function(con) {
    conditions <- character()
    multi <- DBI::dbExistsTable(con, "frame_index")
    if (!is.null(track_id)) {
      if (!multi || !is.numeric(track_id) || length(track_id) != 1L ||
          !is.finite(track_id) || track_id < 1 || track_id != floor(track_id))
        stop("Expected one positive track ID in a multi-person database")
      conditions <- sprintf("track_id = %d", as.integer(track_id))
    }
    filters <- list(video = video, frame = frame, keypoint_type = keypoint_type,
                    keypoint_name = keypoint_name)
    for (name in names(filters)) {
      values <- filters[[name]]
      if (is.null(values)) next
      if (!length(values) || anyNA(values) ||
          (name != "frame" && !is.character(values))) stop("Invalid filter for ", name)
      literals <- paste(DBI::dbQuoteLiteral(con, unique(values)), collapse = ", ")
      conditions <- c(conditions, sprintf("%s IN (%s)", name, literals))
    }
    thresholds <- list(visibility = visibility_min, confidence = confidence_min)
    for (name in names(thresholds)) {
      value <- thresholds[[name]]
      if (is.null(value)) next
      if (!is.numeric(value) || length(value) != 1L || !is.finite(value)) {
        stop("Invalid threshold for ", name)
      }
      conditions <- c(conditions, paste(name, ">=", DBI::dbQuoteLiteral(con, value)))
    }
    sql <- "SELECT *, keypoint_name AS point,
            (x >= 0 AND x < width AND y >= 0 AND y < height) AS in_frame FROM keypoints"
    if (length(conditions)) sql <- paste(sql, "WHERE", paste(conditions, collapse = " AND "))
    DBI::dbGetQuery(con, paste(sql, if (multi) "ORDER BY video, frame, track_id, keypoint" else "ORDER BY video, frame, keypoint"))
  })
}

anatomy_s2d <- function() {
  with_s2d(function(con) list(
    keypoint_dictionary = DBI::dbGetQuery(con, "SELECT * FROM keypoint_dictionary ORDER BY keypoint"),
    skeleton_links = DBI::dbGetQuery(con, "SELECT * FROM skeleton_links ORDER BY link_id")
  ))
}

plot_s2d <- function(d, links = anatomy_s2d()$skeleton_links) {
  if (!nrow(d) || length(unique(d$video)) != 1L || length(unique(d$frame)) != 1L) {
    stop("Select one video and one frame with keypoints")
  }
  if ("track_id" %in% names(d) && length(unique(d$track_id)) > 1L)
    stop("Select a single track with track_id before plotting")
  a <- match(links$start_keypoint, d$keypoint)
  b <- match(links$end_keypoint, d$keypoint)
  ok <- !is.na(a) & !is.na(b) & d$in_frame[a] & d$in_frame[b]
  plot(NA_real_, NA_real_, xlim = c(0, d$width[1]), ylim = c(d$height[1], 0), asp = 1,
       xlab = "x (px)", ylab = "y (px)", main = paste(d$video[1], d$frame[1]))
  if (any(ok)) segments(d$x[a[ok]], d$y[a[ok]], d$x[b[ok]], d$y[b[ok]], col = "steelblue")
  colors <- ifelse(is.na(d$visibility), "grey60",
                    ifelse(d$visibility >= 0.5, "seagreen", "darkorange"))
  idx <- d$in_frame
  points(d$x[idx], d$y[idx], pch = 16, col = colors[idx])
  legend("topright", c("Visibility ≥ 0.5", "Visibility < 0.5", "Pending"),
         col = c("seagreen", "darkorange", "grey60"), pch = 16, bty = "n", cex = 0.7)
  invisible(d)
}
