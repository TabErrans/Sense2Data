# Run source("open_s2d.R") from the project root.
source("R/s2d.R")

refresh_s2d <- function() {
  d <- read_s2d()
  stopifnot(nrow(d) %% 133L == 0L)
  meta <- anatomy_s2d()
  keypoint_dictionary <<- meta$keypoint_dictionary
  skeleton_links <<- meta$skeleton_links
  observations <<- d
  wrists <<- d[d$keypoint %in% c(9L, 10L), ]
  pose_summary <<- as.data.frame(table(d$video), responseName = "keypoints")
  names(pose_summary)[1] <<- "video"
  pose_summary$poses <<- pose_summary$keypoints %/% 133L
  print(pose_summary, row.names = FALSE)
  invisible(d)
}

# Pixel origin is top left. Frame and keypoint indices start at zero.
view_pose <- function(frame_id = 0, video_id = observations$video[1], track_id = NULL) {
  d <- observations[observations$video == video_id & observations$frame == frame_id, ]
  if (!is.null(track_id)) d <- d[d$track_id == track_id, ]
  if (!nrow(d)) stop("Frame or track unavailable")
  plot_s2d(d, skeleton_links)
}

refresh_s2d()
# View(observations)
# View(wrists)
# view_pose(100)
