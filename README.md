# ![Sense2Data (S2D)](docs/images/header.svg)

[**Install**](#1-install) · [**Run tests**](#2-test) · [**Study v1**](https://github.com/TabErrans/Sense2Data/releases/tag/study-v1) · [**Licensing**](LICENSING.md)

Sense2Data (S2D) explores how to turn signals such as video and audio into research datasets. The central question is what we can measure from a recording and how to keep each measurement linked to its source and time.

## Quick start

Run both commands from the repository root on Linux x86_64 with rootless Podman. The first install needs internet access.

### 1. Install

```sh
./execution_scripts/process.sh --install
```

### 2. Test

```sh
./execution_scripts/process.sh --test
```

The synthetic tests run offline inside the container. Look for `OK` at the end of the test summary.

[Open the included study](#explore-the-included-study) · [Process your own videos](#process-your-own-videos)

## First application · Human motion from video

The first release focuses on vision. S2D estimates 133 COCO WholeBody keypoints for each detected person in each video frame and writes the observations directly to DuckDB. Each observation includes pixel and body-centered coordinates, confidence and visibility. Tracking links detections across frames.

The dataset keeps the original measurements separate from the choice of coordinate system. For example, researchers can study a wrist movement in image pixels or relative to the shoulders using the same observations. They can change the reference points without running pose estimation again or opening the viewer.

![Hopper receives MP4 files, MMPose estimates poses, Echo Pattern supports tracking, an affine transform precedes DuckDB storage and Studio displays motion](docs/images/workflow.svg)

[Quick start](#quick-start) · [Studio guide](#using-s2d-studio) · [Video tutorial](docs/videos/studio-tour.mp4) · [Tracking experiment](#tracking-experiment) · [Linear algebra](#linear-algebra) · [Vision](pipeline/vision/README.md) · [Licensing](#licensing)

## Repository layout

- `execution_scripts/` contains the shell commands for building, processing, validating and opening Studio.
- `pipeline/` contains the video inputs in `hopper/` and the implementation in `vision/`, `echo_pattern/` and `transformations/`.
- `output/` includes the reviewed study snapshot alongside ignored local processing results.
- `docs/` contains documentation, figures and the coordinate reference.

## Run S2D

### Explore the included study

With Node.js 22 and Firefox installed, run `./execution_scripts/studio.sh --serve`. The included snapshot opens without running inference. Choose **reach** for the synthetic arm movement or **climb** for the 150-frame climbing sequence. The five other recordings show skeletons and measurements with their photographs locked.

The [study database](output/databases/study.duckdb) contains 1,008,539 keypoint observations across seven videos. Open it read-only for analysis. To rebuild the viewer from this database with Podman, run `./execution_scripts/studio.sh --database output/databases/study.duckdb`. New processing runs use a separate working database, `output/databases/poses_multi.duckdb`.

### Process your own videos

The CPU image is `localhost/s2d-vision:cpu`. Initial downloads include RTMPose-X (~227 MB) and the multi-person detector (~78 MB). Downloads are checked against SHA-256 digests and stored in `s2d-x-test` and `s2d-detector`. See the [dependency inventory](docs/text/dependencies.md).

Place your own MP4 files in `pipeline/hopper/`. Only the synthetic input is tracked by Git. The local climbing excerpt is optional. Reserve `reach.mp4` and `climb.mp4` for the two demonstration inputs. Podman mounts the input directory read-only and uses private SELinux labels (`:Z`). Inference runs offline.

```sh
./execution_scripts/process.sh --limit 40 --png --overlay
./execution_scripts/studio.sh
```

## Using S2D Studio

**[Watch the 19-second walkthrough](docs/videos/studio-tour.mp4)** · The recording uses only the synthetic clip. If GitHub shows a download button, save the MP4 and open it locally.

1. Run `./execution_scripts/studio.sh`. On a desktop with Zenity, choose a trusted S2D DuckDB file. Cancel to leave the last snapshot untouched. Only the chosen database supplies observations.
2. Select a video and a **Track**. Choose **Right elbow** and inspect **10 · right_wrist**. Switch on **Keypoints** and **Trail** to follow the wrist over the last 30 frames.
3. Press **Play** or Space. Use the speed selector beside Play, the arrow keys for individual frames, or click the angle curve to jump to a time. The vertical line marks the current frame.
4. Compare the pixel view on the left with the shoulder-centered view on the right. Click a marker to inspect it or Shift-click to set the origin. Display settings leave the database unchanged.

**Which person am I seeing?** An IP is a track within a single video. Its color links the box and angle curve. A track can change identity. A period (T) groups consecutive frames with the same detection count, including zero. Simultaneous arrivals and departures may leave the count unchanged.

- When your selected IP disappears and one other person is visible, **Preview** names that person. Studio keeps the selected curve and resumes the original IP when it returns.
- If several people are visible, choose an IP shown on the image using **Track** or its colored button above the timeline. Selecting a visible IP keeps the current frame. Selecting an absent IP jumps to its first observation.
- With no detections, the timeline remains available. Missing measurements leave gaps. Lower **Minimum visibility** to inspect weaker estimates.

For a specific file, run `./execution_scripts/studio.sh --database output/databases/poses_multi.duckdb`. Without Zenity or with `--no-open`, the default is `poses_multi.duckdb`. Each run replaces the local snapshot at `output/studio/s2d_studio.html`. Refresh Firefox after regeneration.

**Photos are optional.** Studio looks for `frames/<video stem>/000000.png` beside the HTML. In an unprotected session, use **Choose frames folder** to select another matching directory of PNGs. Confirm that the images match your recording. The skeleton and measurements work without photographs.

### Protected photos in Studio

Run `./execution_scripts/studio.sh --serve` from the project root to open the existing viewer in Firefox. Keep the terminal open. The local server binds to 127.0.0.1 and stops with Ctrl+C. When you select a database with the regular launcher and an archive exists, the server starts automatically.

- Click **Unlock photos** and enter the passphrase. The viewer reads encrypted frames from `photos.s2d` on demand. **Lock photos** clears access. Reopening the page requires unlocking again. Studio does not store the passphrase.
- Opening the HTML directly via `file://` still requires selecting the archive manually. This fallback works offline without a server.
- Only images from the verified `reach.mp4` and optional `climb.mp4` demos are open in the protected viewer. The latter covers frames 592–741 of sample 005, renumbered 0–149 without audio.
- The HTML exposes filenames, source hashes, keypoints, timestamps and trajectories. The database and all local working images remain unencrypted. Never distribute the entire working directory.

To create the archive once, complete the batch with `--png` and run `./execution_scripts/package.sh`. Enter a unique passphrase twice in the local dialogs. Node.js 22 runs the local server and packaging code. Packaging also requires Zenity and FFmpeg. Back up the archive and its index before replacing either file.

### Download encrypted photos

The [study-v1 release](https://github.com/TabErrans/Sense2Data/releases/tag/study-v1) contains two encrypted archive parts. To download them, use an authenticated GitHub CLI account with repository access. Allow 5 GB of free space during assembly. From the repository root on Linux, run

```sh
./execution_scripts/download_photos.sh
./execution_scripts/studio.sh --serve
```

The Bash script checks both parts and the reconstructed archive against [versioned SHA-256 checksums](execution_scripts/photos.sha256). It leaves an existing archive untouched and reports a mismatch if its contents differ. For offline assembly, place both parts in one directory and run `./execution_scripts/download_photos.sh --from-dir /path/to/parts`.

Enter the passphrase only in **Unlock photos**. Access to the release and the passphrase are separate. The repository includes the Studio snapshot, photo index, study database and PNGs for reach and climb. Keep local working frames, overlays, caches and original recordings out of Git. Review changes to tracked snapshots before committing them.

## From an MP4 to Studio

Try the included [three-second synthetic clip](pipeline/hopper/reach.mp4) after installation. These commands run actual detection and pose estimation on the video. Run them in a fresh checkout to see only the demo in Studio.

```sh
./execution_scripts/process.sh --video reach.mp4 --png
./execution_scripts/studio.sh
```

| Input frame | Studio after inference |
|:---:|:---:|
| <img src="docs/images/reach.png" alt="Synthetic character raising one hand" width="220"> | [![Studio showing the original frame, shoulder-centered skeleton and right elbow angle over time](docs/images/studio.png)](docs/images/studio.png) |

On the tested CPU setup, the 60 frames yielded one track and 7,980 keypoint rows. S2D Studio shows the original image with the estimated pose on the left and shoulder-centered coordinates on the right. The curve below follows the angle at the right elbow. Click the screenshot to enlarge it.

This original 3D animation uses no recorded footage. It exercises the full pipeline without establishing pose accuracy on real people. The synthetic clip and its two images above are distributed under [MPL-2.0](LICENSE).

## Reading Studio with a real recording

[![Studio showing a headstand with estimated keypoints, a shoulder-centered pose and the right elbow angle over time](docs/images/studio-headstand.png)](docs/images/studio-headstand.png)

### Data card · Frame 214

At **7.1513 s**, the right ankle is above the shoulder midpoint and the right wrist is below it. Their stored `y_tilde` values are **+4.374** and **−0.927** respectively. The two panels show the same upside-down posture and the same **84.2°** projected elbow angle.

| Studio panel | What to inspect |
|---|---|
| Controls | Choose **Shoulder midpoint**, **Center and scale** and **Positive Y up** to match the stored coordinates. **Align shoulders** adds a rotation that can make a headstand look upright. |
| Original | The box marks the selected track. Pixel Y increases downward. The orange arc measures the right elbow angle and the ring marks the right wrist. |
| Local coordinates | The shoulder midpoint is the origin. One unit spans 89.28 pixels. Positive Y points upward. Toggling the axis changes the display only. |
| Timeline | The vertical cursor links the frame to the angle curve. The screenshot covers the first 240 frames of this recording. Check spikes against the image. |

The following values come from the same multi-person run and frame as the screenshot. Numbers are rounded for display. The source filename and digest are withheld.

| DuckDB field | Example | Meaning |
|---|---|---|
| `video`, `sha256` | Headstand (display alias), digest withheld | Input filename and SHA-256 of the MP4 |
| `frame`, `seconds` | 214, 7.1513 | Zero-based frame index and presentation time |
| `width`, `height` | 478, 850 | Image dimensions in pixels |
| `people`, `threshold`, `max_people` | 1, 0.60, 0 | Detection count, score cutoff and optional cap (0 means uncapped) |
| `person_id`, `track_id` | 0, 1 | Detection within the frame and track within the video |
| `bbox`, `bbox_score` | [63.40, 123.97, 343.70, 656.50], 0.9937 | Left, top, right, bottom in pixels and detection score |
| `velocity`, `echo_r` | [−0.019, 0.368], 0.99999 | Box center displacement per frame in image pixels and structural correlation |
| `keypoint`, `keypoint_name` | 10, `right_wrist` | Global point index and anatomical name |
| `keypoint_type`, `side` | `general/pose`, `right` | Structural group and anatomical side |
| `x`, `y` | 316.227, 632.924 | Original image position in pixels |
| `x_tilde`, `y_tilde` | +1.121, −0.927 | Stored Cartesian position in shoulder widths |
| `confidence`, `visibility` | 0.6445, 0.5102 | Per-point model scores |
| `link_id`, `start_keypoint`, `end_keypoint` | 11, 8, 10 | Right elbow to right wrist in `skeleton_links` |

`frame_index` records input provenance and detector settings. `frames` stores pose arrays. `keypoints` joins these arrays to `keypoint_dictionary`. The `coordinates` entry in `s2d_metadata` identifies the convention as `shoulder_midpoint_y_up_v1`. The optional coordinate macro returns additional fields for the requested basis.

The original recordings are available **by specific request**, subject to individual review. They are excluded from this repository. The photographic content of this screenshot is outside the software license. Use [the synthetic clip](#from-an-mp4-to-studio) for automated tests and reproducible runs.

## Full batch and resumption

```sh
./execution_scripts/process.sh --background --threads 6 --png --overlay
./execution_scripts/process.sh --status
podman logs -f s2d-batch
```

Run `./execution_scripts/studio.sh` again to refresh the snapshot. Repeat the processing command after interruption. The database commits each frame together with its detections, including empty frames. The container is removed when finished. Results remain in `output/`.

| Flag | Action |
|---|---|
| `--help`, `-h` | Print usage |
| `--install` | Prepare the image and weights without processing video |
| `--multi` | Explicitly select the default multi-person mode |
| `--threshold 0.60` | Minimum detector score, allowed range 0.05–1 |
| `--min-track-frames 5` | Keep tracks seen in at least five distinct frames per video. Set 1 to disable the duration cutoff |
| `--max-people 0` | Keep all accepted detections. A positive cap keeps the highest scores per frame |
| `--video clip.mp4` | Select a file by name. Repeat for more files. Default is all MP4s |
| `--limit 40` | First 40 frames per video. Default 0 processes all frames |
| `--threads 6` | PyTorch CPU threads, default 6 |
| `--png` | Save clean frames in `output/studio/frames/` |
| `--overlay` | Write annotated copies to `output/studio/overlay_multi/` |
| `--background` | Start detached. Place this option first |
| `--status` | Inspect the running batch |
| `--test` | Run isolated synthetic tests |
| `--check [--sample]` | Validate a finished batch and optionally repeat sampled inference |

For example, `./execution_scripts/process.sh --max-people 4 --threshold 0.70 --video clip.mp4` caps detections at four. A cap can discard real people. Internal batches of four pose crops only control memory. The detector has its own limits. Archive previous outputs and start a fresh batch when changing detector settings or replacing a video under the same name.

A track must also show both shoulders together in at least one frame. Each shoulder (COCO indices 5 and 6) needs confidence and visibility of at least 0.30. There is no minimum shoulder distance or third landmark requirement. Once confirmed, a track keeps its observations during partial occlusions.

At the end of each run, filtering applies to the whole database, including previously processed videos. It counts observations across gaps, preserves frame numbers and updates detection counts, including zero. It never joins different IDs. Brief appearances can be genuine.

To change the cutoff, run `./execution_scripts/process.sh --min-track-frames 10`, then `./execution_scripts/studio.sh`. Keep the private `output/.cache/` directory alongside the database locally. It stores excluded predictions for resuming, changing the cutoff and validating raw inference. The finished DuckDB file is sufficient for analysis. Refresh Studio after processing finishes to see the filtered tracks.

Processing and Studio use the multi-person database even when one person is visible.

## Query the observations

In `output/databases/poses_multi.duckdb`, `frame_index` includes every processed frame. The `frames` table holds one row per detection. The `keypoints` view expands each pose into 133 rows.

```sql
-- Follow the right wrist in the bundled demo.
SELECT frame, seconds, track_id, x, y, x_tilde, y_tilde, confidence, visibility
FROM keypoints
WHERE video = 'reach.mp4' AND keypoint = 10
ORDER BY frame, track_id;

SELECT video, min(people), max(people), count(*) AS frames
FROM frame_index GROUP BY video;

SELECT video, frame, person_id, track_id, bbox, bbox_score, echo_r
FROM frames ORDER BY video, frame, person_id LIMIT 20;
```

`person_id` is a zero-based detection index within a frame. Use `(video, track_id)` to follow a track across frames. Track IDs start at one. `bbox` contains left, top, right and bottom pixel coordinates. `bbox_score` describes the detection. Each point has its own confidence and visibility.

## Tracking experiment

The default tracker uses Faster R-CNN MobileNet V3 Large 320 FPN and RTMPose-X. It combines overlap loss (45%), predicted center distance (35%) and structural difference (20%) in a one-to-one assignment. Tracks tolerate eight missing frames.

[Echo](pipeline/echo_pattern/echo.py) computes the Pearson correlation between corresponding within-pose distance vectors, the Mantel statistic without a permutation test. It uses body points 0–16 with confidence and visibility of at least 0.30 in both poses. New tracks, fewer than three shared points or constant distances can yield a null `echo_r`. Missing correlations have neutral cost. Echo r measures structural similarity.

Run the [experimental comparison](pipeline/vision/test/continuity.py) after installation. The first command uses synthetic poses. The second requires a closed multi-person database and opens it read-only.

```sh
./execution_scripts/compare.sh --test
./execution_scripts/compare.sh
```

The experiment keeps a track eligible up to 30 frames after its last detection. It centers each pose on its box and divides by the box diagonal. It compares corresponding points by mean Euclidean distance, falling back to center distance when fewer than three reliable points overlap. A global assignment reuses as many active IDs as possible before creating more.

CSV columns compare stored and experimental track counts. Short tracks contain at most five observations. Videos with detections are numbered in filename order. A lower count can hide identity switches, particularly across cuts or when one person replaces another. Validate identities against annotated footage before adopting this policy. The experiment leaves the production tracker and stored assignments unchanged.

### Reviewing short tracks

Run the [read-only track diagnostic](pipeline/vision/test/track_evidence.sql) against a completed database with the DuckDB CLI.

```sh
duckdb -readonly output/databases/poses_multi.duckdb < pipeline/vision/test/track_evidence.sql
```

This separate diagnostic uses a three-point criterion for review only. The query flags tracks observed in fewer than five distinct frames. It also counts frames with at least three of the 17 body keypoints at or above 0.30 for both confidence and visibility. Observations need not be consecutive.

Before filtering in sample 002, IP6 appeared in frames 695 and 701. IP2 appeared in 15 frames but never had three reliable points. IP1 met the point threshold in all 1,462 frames. These flags help prioritize review. Brief appearances can be genuine, and a photograph can produce a persistent detection. The query leaves all observations and track assignments intact.

### Research credit

[@George9g](https://github.com/George9g) and [@bHerreno](https://github.com/bHerreno) co-developed the underlying research in [Echo Pattern TE](https://github.com/TabErrans/echo_pattern_TE). @George9g also contributes to Sense2Data. The original research continues independently under GPL-3.0. S2D adapts the R function `echo_pattern()` in Python. The separate continuity experiment draws on `track_all_ids()` from version 1.1 and uses its own normalization and scoring. Authorization from @George9g for an MPL-2.0 release of a specific Echo Pattern version remains pending.

## Linear algebra

### From frames to keypoints

For one video, let $\mathcal{F}$ be its set of processed frame indices. Each $f\in\mathcal{F}$ has a set $\mathcal{P}_f$ of detected people, possibly empty. In multi-person mode $p\in\mathcal{P}_f$ is the zero-based `person_id` within frame $f$. A separate `track_id` associates detections across frames. The geometry below uses only one pair $(f,p)$ at a time.

The set $\mathcal{K}^{(f,p)}$ contains 133 keypoints. Each $k_{i,\tau}^{(f,p)}$ has coordinates $(x_i,y_i)$ and structural type $\tau\in\mathcal{T}$. S2D uses a global index $i$ from 0 to 132. Its four types are `general/pose`, `face`, `hand_left` and `right_hand`.

The observation matrix $M^{(f,p)}$ has 133 rows and four numeric columns. Row $i$ holds $(x_i,y_i,c_i,w_i)$, where $c_i$ is confidence and $w_i$ is visibility. The `keypoints` view adds names, types and identifiers. Over the whole video its row count is

$$
N=133\sum_{f\in\mathcal{F}} |\mathcal{P}_f|.
$$

### Affine transformation for computer vision data

For every detected pose, use the shoulder midpoint $O=(x_o,y_o)$ and the shoulder span $s$. Both are measured in pixels from keypoints 5 and 6. The writer stores `x_tilde` and `y_tilde` before committing the frame. The image origin is at the top left. The transformed origin is at the shoulders, with right and up positive.

$$
\tilde{x}=\frac{x-x_o}{s},\qquad \tilde{y}=\frac{y_o-y}{s}
$$

With fixed shoulders at $y_o=300$ and $s=100$, moving a wrist from pixel row 400 to 300 to 200 produces $-1,0,+1$. Both transformed values are null when $s\leq 10^{-8}$ pixels. Raw observations are preserved. Existing databases are upgraded on the next processing run.

### Optional coordinate systems

The `s2d_coordinates` macro accepts reference IDs $o,i,j$ and computes `u` and `v` at query time. Its origin is the chosen keypoint $O=k_o$. The stored shoulder-midpoint coordinates remain unchanged. Let $I=k_i$, $J=k_j$ and $P=(x,y)$ be points of the same person in the same frame. Apply the same reflection $R(x,y)=(x,-y)$ to every displacement.

$$
d=R(P-O)=(\Delta x,\Delta y)=(x-x_o,y_o-y)
$$

$$
\mathbf{v}_i=R(I-O),\qquad \mathbf{v}_j=R(J-O),\qquad s=\|\mathbf{v}_i\|_2
$$

For fixed references, the transformation is affine in $P$ and linear in $d$. **Center and scale** returns $(u,v)=d/s$.

**Orthonormal alignment.** Let $a=\mathbf{v}_i$, $b=\mathbf{v}_j$ and $D=a_x b_y-a_y b_x$. For $D\ne 0$, orient the perpendicular axis toward the side containing $J$.

$$
e_1=\frac{a}{s},\qquad e_2=\frac{D}{|D|}\frac{(-a_y,a_x)}{s}
$$

$$
u=\frac{d\cdot e_1}{s},\qquad v=\frac{d\cdot e_2}{s}
$$

This preserves angles and length ratios. A negative determinant introduces a reflection.

**General change of basis.** The columns of the basis matrix $M_t$ are $\mathbf{v}_i$ and $\mathbf{v}_j$. Solve $d=u\,\mathbf{v}_i+v\,\mathbf{v}_j$ using Cramer's rule for $D\ne 0$.

$$
u=\frac{\Delta x\,v_{j_y}-\Delta y\,v_{j_x}}{D},\qquad
v=\frac{v_{i_x}\,\Delta y-v_{i_y}\,\Delta x}{D}
$$

Here $I$ maps to $(1,0)$ and $J$ to $(0,1)$. An oblique basis can change angles and length ratios.

For example, take $O=(2,1)$, $I=(5,5)$, $J=(1,3)$ and $P=(3,4)$. Then $d=(1,-3)$, $s=5$ and $D=-10$. The three modes give $(0.2,-0.6)$, $(0.6,0.2)$ and $(0.5,0.5)$ respectively.

Run this example on the multi-person database from `reach.mp4` to measure the right wrist relative to the shoulders and right hip.

```sql
SELECT video, frame, person_id, track_id, keypoint, u, v, status
FROM s2d_coordinates(6, 5, 12, 'ortho')
WHERE video = 'reach.mp4' AND frame = 10 AND keypoint = 10;
```

Use `s2d_coordinates(6,5)` for centering or replace `'ortho'` with `'basis'` for the general system. Check `status` before analysis. Coincident anchors yield `zero_scale` and nearly collinear axes yield `degenerate_basis`. Both produce null coordinates. See the [illustrated guide](docs/pdf/S2D-coordinates.pdf) and [SQL implementation](pipeline/transformations/coordinates.sql).

## Models and references

- **Pose estimation.** The batch runs RTMPose-X at 384 × 288 with [OpenMMLab MMPose](https://github.com/open-mmlab/mmpose) 1.3.2 and PyTorch. See Jiang et al. (2023), [RTMPose: Real-Time Multi-Person Pose Estimation based on MMPose](https://arxiv.org/abs/2303.07399). The [download inventory](docs/text/dependencies.md) links to the exact WholeBody checkpoint. The [installer](execution_scripts/process.sh) verifies its SHA-256 digest.
- **Landmark definitions.** Jin et al. (ECCV 2020), [Whole-Body Human Pose Estimation in the Wild](https://github.com/jin-s13/COCO-WholeBody), describes the COCO-WholeBody convention for body, feet, face and hands.
- **Person detection.** Multi-person mode uses [Torchvision Faster R-CNN MobileNetV3 Large 320 FPN](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.detection.fasterrcnn_mobilenet_v3_large_320_fpn.html) before estimating each pose. S2D performs temporal association separately.
- **Export check.** [OpenMMLab MMDeploy](https://github.com/open-mmlab/mmdeploy) is used in the separate [ONNX compatibility test](pipeline/vision/README.md#check-the-runtime).

## Licensing

Original S2D software and documentation are licensed under the [Mozilla Public License 2.0](LICENSE). Four tracking and test files remain under GPL-3.0-only pending permission. [Licensing and provenance](LICENSING.md) lists these files and explains the separate terms for study materials and third-party dependencies.
