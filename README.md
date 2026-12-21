# Sense2Data · S2D

Sense2Data turns MP4 video into queryable motion data. It estimates 133 COCO WholeBody keypoints per pose, writes them directly to DuckDB and builds a local viewer for comparing motion in image and body coordinates.

![Hopper receives MP4 files, Vision estimates poses, DuckDB stores observations and Studio displays motion](docs/workflow.svg)

[Quick start](#quick-start) · [Tracking experiment](#tracking-experiment) · [Linear algebra](#linear-algebra) · [Vision and R](vision/README.md) · [Licensing](#licensing)

## Quick start

Run these commands from the repository root on Linux x86_64 with rootless Podman.
The first installation needs internet access. Python and the inference dependencies run inside the container.

```sh
podman --version
./procesar.sh --install --multi
./procesar.sh --test
```

The CPU image is `localhost/s2d-vision:cpu`. Initial downloads include RTMPose-X (~227 MB) and the multi-person detector (~78 MB). Downloads are checked against SHA-256 digests and stored in `s2d-x-test` and `s2d-detector`. See the [dependency inventory](docs/dependencias.md).

Place your own MP4 files in `hopper/`. Podman mounts the input directory read-only and uses private SELinux labels (`:Z`). Inference runs offline.

```sh
./procesar.sh --multi --limit 40 --png --overlay
./estudio.sh --multi
```

Open `output/estudio_multi.html` in Firefox. Use `--no-open` to generate it without launching a browser. The HTML embeds pose data and loads clean PNGs from `output/frames/`. Keep them together. Inputs and outputs are excluded from Git. Treat both as private.

| Studio label | Meaning |
|---|---|
| IP | A track within one video. The same color identifies its box and angle curve. A track can change identity. |
| T | A consecutive period with a constant detection count, including zero. A simultaneous entry and exit can leave the count unchanged. |
| V | A camera view. Mark the first frame of a new shot to split the displayed curves and start a period. Manual cuts last for the current session. |

Use the arrow keys to step through frames and Space to play. Select a track to inspect it. Missing measurements leave gaps. The **Puntos** control reveals individual markers. Studio omits ear-to-shoulder lines while retaining the anatomical dictionary.

## From an MP4 to Studio

Try the included [three-second synthetic clip](examples/reach.mp4) after installation. These commands run actual detection and pose estimation on the video. Run them in a fresh checkout to see only the demo in Studio.

```sh
cp -n examples/reach.mp4 hopper/reach.mp4
./procesar.sh --multi --video reach.mp4 --png
./estudio.sh --multi
```

| Input frame | Studio after inference |
|:---:|:---:|
| <img src="docs/reach.png" alt="Synthetic character raising one hand" width="220"> | [![Studio showing the original frame, shoulder-aligned skeleton and right elbow angle over time](docs/studio.png)](docs/studio.png) |

On the tested CPU setup, the 60 frames yielded one track and 7,980 keypoint rows. Studio shows the original image with the estimated pose on the left and shoulder-aligned coordinates on the right. The curve below follows the angle at the right elbow. Click the screenshot to enlarge it.

This [original 3D animation](examples/reach.cpp) uses no recorded footage. It exercises the full pipeline without establishing pose accuracy on real people. The clip and demonstration images are distributed under [GPL-3.0-only](LICENSE).

## Full batch and resumption

```sh
./procesar.sh --background --multi --threads 6 --png --overlay
./procesar.sh --status
podman logs -f s2d-lote
```

Run `./estudio.sh --multi` again to refresh the snapshot. Repeat the processing command after interruption. The database commits each frame together with its detections, including empty frames. The container is removed when finished. Results remain in `output/`.

| Flag | Action |
|---|---|
| `--help`, `-h` | Print usage |
| `--install [--multi]` | Prepare the image and weights without processing video |
| `--multi` | Detect and track people without specifying a count |
| `--threshold 0.60` | Minimum detector score, allowed range 0.05–1 |
| `--max-people 0` | Keep all accepted detections. A positive cap keeps the highest scores per frame |
| `--video clip.mp4` | Select a file by name. Repeat for more files. Default is all MP4s |
| `--limit 40` | First 40 frames per video. Default 0 processes all frames |
| `--threads 6` | PyTorch CPU threads, default 6 |
| `--png` | Save clean frames in `output/frames/` |
| `--overlay` | Write annotated copies to `output/overlay_multi/` or `output/overlay/` |
| `--background` | Start detached. Place this option first |
| `--status` | Inspect the running batch |
| `--test` | Run isolated synthetic tests |
| `--check [--sample]` | Validate a finished single-person batch and optionally repeat sampled inference |

For example, `./procesar.sh --multi --max-people 4 --threshold 0.70 --video clip.mp4` caps detections at four. A cap can discard real people. Internal batches of four pose crops only control memory. The detector has its own limits. Archive previous outputs and start a fresh batch when changing detector settings or replacing a video under the same name.

Omit `--multi` from installation, processing and Studio commands for a single full-frame pose. This creates `output/poses.duckdb` and `output/estudio.html`.

## Generate a sample DuckDB file

After installation, run [the offline example](examples/duckdb.sh) from the project root.

```sh
./examples/duckdb.sh
```

The example creates three synthetic frames at 25 fps and supplies deterministic test predictions to the single-person database writer. It runs without a camera, model inference or access to `hopper/`. It prints the path to a fresh `output/example.XXXXXX/poses.duckdb` and reopens the file to check the result.

The writer stores one pose per frame in `frames`. The `keypoints` view expands the three poses into 399 rows (3 × 133). Run this query on the generated file to follow the right wrist.

```sql
SELECT frame, seconds, keypoint_name, x, y,
       round(confidence, 2) AS confidence, round(visibility, 4) AS visibility
FROM keypoints WHERE keypoint = 10 ORDER BY frame;
```

| frame | seconds | keypoint_name | x | y | confidence | visibility |
|---:|---:|---|---:|---:|---:|---:|
| 0 | 0.00 | right_wrist | 0 | 190 | 0.11 | 0.4805 |
| 1 | 0.04 | right_wrist | 1 | 190 | 0.11 | 0.4805 |
| 2 | 0.08 | right_wrist | 2 | 190 | 0.11 | 0.4805 |

These artificial coordinates test storage and retrieval. They can fall outside the synthetic image.

## Query the observations

In `output/poses_multi.duckdb`, `frame_index` includes every processed frame. The `frames` table holds one row per detection. The `keypoints` view expands each pose into 133 rows.

```sql
SELECT video, min(people), max(people), count(*) AS frames
FROM frame_index GROUP BY video;

SELECT video, frame, person_id, track_id, bbox, bbox_score, echo_r
FROM frames ORDER BY video, frame, person_id LIMIT 20;
```

`person_id` is a zero-based detection index within a frame. Use `(video, track_id)` to follow a track across frames. Track IDs start at one. `bbox` contains left, top, right and bottom pixel coordinates. `bbox_score` describes the detection. Each point has its own confidence and visibility.

## Tracking experiment

The default tracker uses Faster R-CNN MobileNet V3 Large 320 FPN and RTMPose-X. It combines overlap loss (45%), predicted center distance (35%) and structural difference (20%) in a one-to-one assignment. Tracks tolerate eight missing frames.

[Echo](vision/echo.py) computes the Pearson correlation between corresponding within-pose distance vectors, the Mantel statistic without a permutation test. It uses body points 0–16 with confidence and visibility of at least 0.30 in both poses. New tracks, fewer than three shared points or constant distances can yield a null `echo_r`. Missing correlations have neutral cost. Echo r measures structural similarity.

Run the [experimental comparison](experiments/continuity.py) after installation. The first command uses synthetic poses. The second requires a closed multi-person database and opens it read-only.

```sh
./experiments/compare.sh --test
./experiments/compare.sh
```

The experiment keeps a track eligible up to 30 frames after its last detection. It centers each pose on its box and divides by the box diagonal. It compares corresponding points by mean Euclidean distance, falling back to center distance when fewer than three reliable points overlap. A global assignment reuses as many active IDs as possible before creating more.

CSV columns compare stored and experimental track counts. Short tracks contain at most five observations. Videos with detections are numbered in filename order. A lower count can hide identity switches, particularly across cuts or when one person replaces another. Validate identities against annotated footage before adopting this policy. The experiment leaves the production tracker and stored assignments unchanged.

### Research credit

**Jorge and Brian Herreño Jiménez** co-developed the underlying research in [Hecho Pattern (Echo Pattern TE)](https://github.com/TabErrans/echo_pattern_TE). Jorge also contributes to Sense2Data. The original research continues independently under GPL-3.0. S2D adapts the R function `echo_pattern()` in Python. The separate continuity experiment draws on `track_all_ids()` from version 1.1 and uses its own normalization and scoring. Authorization from Jorge for an MPL-2.0 release of a specific Hecho Pattern version remains pending.

## Linear algebra

### Body-centered coordinates

Choose a body landmark $O$ as the origin and a second landmark $I$ to define one unit of length. For example, use the right shoulder as the origin and the left shoulder as the unit point. A wrist position then describes its displacement from the right shoulder in shoulder widths. Uniformly resizing the image leaves these coordinates unchanged. Foreshortening and camera perspective can still affect the measurements.

For a keypoint $P$, let $d=P-O$. The primary basis vector is $v_i=I-O$ and the scale factor is $s=\sqrt{v_{ix}^2+v_{iy}^2}$. When orientation matters, choose a third landmark $J$ to define the secondary basis vector $v_j=J-O$. Translation makes the full transformation affine. The change of basis applied to $d$ is linear.

**Center and scale** divides both displacement components by the same scale factor. The result is $d/s$. Image axes are preserved, with positive $y$ pointing down.

**Orthonormal alignment** makes the primary vector horizontal. Write $a=v_i$, $b=v_j$ and $D=a_x b_y-a_y b_x$. For independent vectors, choose the perpendicular direction that places $J$ on the positive side of the second axis.

$$
e_1=\frac{a}{s},\qquad e_2=\frac{D}{|D|}\frac{(-a_y,a_x)}{s}
$$

$$
u=\frac{d\cdot e_1}{s},\qquad v=\frac{d\cdot e_2}{s}
$$

This preserves angles and length ratios. The choice of side can reflect the image.

**General change of basis** expresses the displacement as $d=ua+vb$. The two scalar equations are

$$
a_x u+b_x v=d_x,\qquad a_y u+b_y v=d_y.
$$

For a nonzero determinant $D$, Cramer's rule gives

$$
u=\frac{d_x b_y-d_y b_x}{D},\qquad v=\frac{a_x d_y-a_y d_x}{D}.
$$

In this system $I$ maps to $(1,0)$ and $J$ maps to $(0,1)$. An oblique basis can change angles and proportions.

For example, take $O=(10,20)$, $I=(13,24)$, $J=(8,24)$ and $P=(11,28)$. Then $a=(3,4)$, $b=(-2,4)$ and $d=(1,8)=a+b$. The three modes return $(0.2,1.6)$, $(1.4,0.8)$ and $(1,1)$ respectively.

```sql
-- Right shoulder (6), left shoulder (5), right hip (12)
SELECT video, frame, keypoint, u, v, status
FROM s2d_coordinates(6, 5, 12, 'ortho')
WHERE keypoint = 10
LIMIT 20;
```

Use `s2d_coordinates(6,5)` for centering or replace `'ortho'` with `'basis'` for the general system. Check `status` before analysis. Coincident anchors yield `zero_scale` and nearly collinear axes yield `degenerate_basis`. Both produce null coordinates. See the [illustrated guide](docs/S2D-coordinates.pdf) and [SQL implementation](vision/coordinates.sql).

## Models and references

- **Pose estimation.** The batch runs RTMPose-X at 384 × 288 with [OpenMMLab MMPose](https://github.com/open-mmlab/mmpose) 1.3.2 and PyTorch. See Jiang et al. (2023), [RTMPose: Real-Time Multi-Person Pose Estimation based on MMPose](https://arxiv.org/abs/2303.07399). The [download inventory](docs/dependencias.md) links to the exact WholeBody checkpoint. The [installer](procesar.sh) verifies its SHA-256 digest.
- **Landmark definitions.** Jin et al. (ECCV 2020), [Whole-Body Human Pose Estimation in the Wild](https://github.com/jin-s13/COCO-WholeBody), describes the COCO-WholeBody convention for body, feet, face and hands.
- **Person detection.** Multi-person mode uses [Torchvision Faster R-CNN MobileNetV3 Large 320 FPN](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.detection.fasterrcnn_mobilenet_v3_large_320_fpn.html) before estimating each pose. S2D performs temporal association separately.
- **Export check.** [OpenMMLab MMDeploy](https://github.com/open-mmlab/mmdeploy) is used in the separate [ONNX compatibility test](vision/README.md#check-the-runtime).

## Licensing

The public license is [GPL-3.0-only](LICENSE). Under the signed agreement, a non-exclusive, irrevocable MPL-2.0 alternative is granted specifically to Alignerr, The Client and The Client’s affiliates, preserving user rights under that agreement. This contractual grant does not offer MPL-2.0 to the public. Other parties may negotiate separate non-exclusive terms. Prior commitments remain in force. No exclusive rights will be granted. Component rights and pending permissions are detailed in [LICENSING.md](LICENSING.md). Dependencies and models retain their own licenses.
