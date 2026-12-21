# Sense2Data · Vision

Follow the [installation and batch instructions](../README.md#quick-start) from the project root on Linux x86_64. The scripts use Podman.

## Check the runtime

Run `./vision/probar.sh` to build the image and test export. The first build requires internet access. Repeat the test offline with the following command.

```sh
podman run --rm --network none --read-only --cap-drop=all localhost/s2d-vision:cpu
```

The test exports a randomly initialized RTMPose Tiny model to a temporary ONNX file. It compares both outputs from PyTorch and MMDeploy with ONNX Runtime on CPU using absolute and relative tolerances of 0.0001. It checks compatibility using synthetic input. The build context is limited to `vision/` and this test has no access to `hopper/`.

## Preview input video

Run `./vision/visor.sh` and open `visor.html`. Regenerate the page whenever the input set changes. The container reads `hopper/` and decodes each frame with OpenCV. The browser uses relative paths to the original files and needs compatible codecs. This preview skips pose estimation and creates no video copies.

## Query keypoints

The [keypoints view](keypoints.sql) expands each pose into 133 rows in both database modes. Point IDs start at zero.

| IDs | keypoint_type | Anatomy |
|---|---|---|
| 0–22 | `general/pose` | Body and feet, including wrists 9 and 10 |
| 23–90 | `face` | Facial landmarks |
| 91–111 | `hand_left` | Left hand |
| 112–132 | `right_hand` | Right hand |

```sql
SELECT keypoint_type, count(*) AS points
FROM keypoints
WHERE video = 'clip.mp4' AND frame = 0
GROUP BY keypoint_type;
```

The batch enables `model.head.decoder.decode_visibility`. SimCC produces both confidence and visibility from the same model outputs. Visibility alone cannot establish that a point is in frame or unobstructed. When upgrading an earlier single-person database, a null visibility value can indicate pending work. Resume with `./procesar.sh`.

`keypoint_dictionary` stores the model’s 133 names. Prefixes determine left and right. The nose is labeled center and the 68 numbered facial landmarks have null laterality. The 65 model connections in `skeleton_links` reference the dictionary through `start_keypoint` and `end_keypoint`.

## Optional R analysis

Run from the project root with DBI and duckdb installed in R. The helper queries the single-person database and applies filters in DuckDB before transferring rows. Substitute your filename for `clip.mp4`.

```r
source("R/s2d.R")
video <- "clip.mp4"
wrists <- leer_s2d(video = video, frame = 0:99,
                   keypoint_name = c("left_wrist", "right_wrist"))
hands <- leer_s2d(video = video, keypoint_type = c("hand_left", "right_hand"),
                  visibility_min = 0.5, confidence_min = 0.4)
meta <- anatomia_s2d()
dibujar_s2d(leer_s2d(video = video, frame = 0), meta$skeleton_links)
```

Without filters the query retains all points. A minimum visibility excludes pending values. For an interactive session use `source("abrir_s2d.R")`, then `actualizar()` and `ver_pose(0)`.

## Local coordinates

The [coordinate macro](coordinates.sql) computes `u` and `v` at query time for each pose. Check `status` before using the results. See the [worked example](../README.md#linear-algebra) and [illustrated PDF](../docs/S2D-coordinates.pdf).

## Validation

- `./procesar.sh --test` runs isolated synthetic tests.
- `./procesar.sh --check` verifies hashes, dimensions, timestamps, point coverage and connections after the single-person database closes.
- `./procesar.sh --check --sample` repeats inference at the beginning, middle and end of each video. It compares 133 points per frame with absolute tolerance 0.0001. Anatomical accuracy requires annotated references.
- `./experiments/compare.sh --test` checks track recovery, one-to-one assignment and expiration with synthetic poses. See the [comparison protocol](../README.md#tracking-experiment).

## Motion review

Run `./estudio.sh` for `output/estudio.html` or `./estudio.sh --multi` for `output/estudio_multi.html`. Each HTML file embeds private coordinates and scores. The viewer loads available images from `output/frames/` without a server. Regenerate the HTML after database changes.

Use Space to play and the arrow keys to step. Click a point to inspect it or Shift-click to set the origin. Turn on **Puntos** for marker visibility. Select A, B and C for a custom angle with B as the vertex. Except in translation mode, shoulder width defines scale. Alignment rotates the 6 → 5 direction onto the x-axis. Trails use the last 30 positions in each frame’s reference system. The visibility slider affects rendering and curves only.

In multi-person mode each IP track has a matching box and curve color. Gaps interrupt the curve. Periods (T) group consecutive frames with equal detection counts. Mark a new view (V) at a camera cut. These session-only cuts leave stored IDs intact. A snapshot generated during processing may include additional untracked frames when images and single-person results are available.

To hide photographs in Studio and omit files from the basic preview, add one exact filename per line to `output/solo_pose.txt` and regenerate both viewers. Original files, PNGs, derived data and previous copies remain sensitive.
