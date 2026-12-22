[Sense2Data](../../README.md) / [Documentation](../README.md)

# Using S2D Studio

**[Watch the 19-second walkthrough](../videos/studio-tour.mp4)** · The recording uses only the synthetic clip. If GitHub shows a download button, save the MP4 and open it locally.

1. Run `./execution_scripts/studio.sh`. On a desktop with Zenity, choose a trusted S2D DuckDB file. Cancel to leave the last snapshot untouched. Only the chosen database supplies observations.
2. Select a video and a **Track**. Choose **Right elbow** and inspect **10 · right_wrist**. Switch on **Keypoints** and **Trail** to follow the wrist over the last 30 frames.
3. Press **Play** or Space. Use the speed selector beside Play, the arrow keys for individual frames, or click the angle curve to jump to a time. The vertical line marks the current frame.
4. Compare the pixel view on the left with the shoulder-centered view on the right. Click a marker to inspect it or Shift-click to set the origin. Display settings leave the database unchanged.

**Which person am I seeing?** An IP is a track within a single video. Its color links the box and angle curve. A track can change identity. A period (T) groups consecutive frames with the same detection count, including zero. Simultaneous arrivals and departures may leave the count unchanged.

- When your selected IP disappears and one other person is visible, **Preview** names that person. Studio keeps the selected curve and resumes the original IP when it returns.
- If several people are visible, choose an IP shown on the image using **Track** or its colored button above the timeline. Selecting a visible IP keeps the current frame. Selecting an absent IP jumps to its first observation.
- With no detections, the timeline remains available. Missing measurements leave gaps. Lower **Minimum visibility** to inspect weaker estimates.

For a specific file, run `./execution_scripts/studio.sh --database output/databases/poses_multi.duckdb`. Without Zenity or with `--no-open`, the default is `poses_multi.duckdb`. The default snapshot is `output/studio/s2d_studio.html`. [Custom studies](processing.md#process-your-own-videos) each have a separate snapshot in `output/runs/<study>/studio/`. Refresh the browser after regeneration.

**What makes the HTML file large?** The [viewer template](../../pipeline/vision/studio.html) contains the interface. The [snapshot generator](../../pipeline/vision/studio.py) embeds the timeline, track assignments and Base64-encoded landmark data in `output/studio/s2d_studio.html` so you can explore the study offline. GitHub excludes this generated file from language statistics through [`.gitattributes`](../../.gitattributes). Edit the template when changing the viewer.

**Photos are optional.** Studio looks for `frames/<video stem>/000000.png` beside the HTML. In an unprotected session, use **Choose frames folder** to select another matching directory of PNGs. Confirm that the images match your recording. The skeleton and measurements work without photographs.

## Protected photos in Studio

Run `./execution_scripts/studio.sh --serve` from the project root to open the existing viewer. Keep the terminal open. The local server binds to 127.0.0.1 and stops with Ctrl+C. When you select a database with the regular launcher and an archive exists, the server starts automatically.

- Click **Unlock photos** and enter the passphrase. The viewer reads encrypted frames from `photos.s2d` on demand. **Lock photos** clears access. Reopening the page requires unlocking again. Studio does not store the passphrase.
- If you opened the HTML from disk, **Unlock photos** switches to the running local Studio session and restores the video, track and frame. Start `./execution_scripts/studio.sh --serve` if needed. Keep `photos.s2d` beside the HTML. The launcher creates a temporary local shortcut and never asks you to browse for the archive.
- Only images from the verified `reach.mp4` and optional `climb.mp4` demos are open in the protected viewer. The latter covers frames 592–741 of sample 005, renumbered 0–149 without audio.
- The HTML exposes filenames, source hashes, keypoints, timestamps and trajectories. The database and all local working images remain unencrypted. Never distribute the entire working directory.

To create the archive once, complete the batch with `--png` and run `./execution_scripts/package.sh`. Enter a unique passphrase twice in the local dialogs. Node.js 24 runs the local server and packaging code. Packaging also requires Zenity and FFmpeg. Back up the archive and its index before replacing either file.

## Download encrypted photos

The [study-v1 release](https://github.com/TabErrans/Sense2Data/releases/tag/study-v1) contains two encrypted archive parts. To download them, use an authenticated GitHub CLI account with repository access. Allow 5 GB of free space during assembly. From the repository root on Linux, run

```sh
./execution_scripts/download_photos.sh
./execution_scripts/studio.sh --serve
```

The Bash script checks both parts and the reconstructed archive against [versioned SHA-256 checksums](../../execution_scripts/photos.sha256). It leaves an existing archive untouched and reports a mismatch if its contents differ. For offline assembly, place both parts in one directory and run `./execution_scripts/download_photos.sh --from-dir /path/to/parts`.

Enter the passphrase only in **Unlock photos**. Access to the release and the passphrase are separate. The repository includes the Studio snapshot, photo index, study database and PNGs for reach and climb. Keep local working frames, overlays, caches and original recordings out of Git. Review changes to tracked snapshots before committing them.

## From an MP4 to Studio

Try the included [three-second synthetic clip](../../pipeline/hopper/reach.mp4) after installation. These commands run actual detection and pose estimation on the video. Run them in a fresh checkout to see only the demo in Studio.

```sh
./execution_scripts/process.sh --video reach.mp4 --png
./execution_scripts/studio.sh
```

| Input frame | Studio after inference |
|:---:|:---:|
| <img src="../images/reach.png" alt="Synthetic character raising one hand" width="220"> | [![Studio showing the original frame, shoulder-centered skeleton and right elbow angle over time](../images/studio.png)](../images/studio.png) |

On the tested CPU setup, the 60 frames yielded one track and 7,980 keypoint rows. S2D Studio shows the original image with the estimated pose on the left and shoulder-centered coordinates on the right. The curve below follows the angle at the right elbow. Click the screenshot to enlarge it.

This original 3D animation uses no recorded footage. It exercises the full pipeline without establishing pose accuracy on real people. The synthetic clip and its two images above are distributed under [MPL-2.0](../../LICENSE).

## Reading Studio with a real recording

[![Studio showing a headstand with estimated keypoints, a shoulder-centered pose and the right elbow angle over time](../images/studio-headstand.png)](../images/studio-headstand.png)

### Data card · Frame 214

At **7.1513 s**, the right ankle is above the shoulder midpoint and the right wrist is below it. Their stored `y_tilde` values are **+4.374** and **−0.927** respectively. The two panels show the same upside-down posture and the same **84.2°** projected elbow angle.

| Studio panel | What to inspect |
|---|---|
| Controls | Choose **Shoulder midpoint**, **Center and scale** and **Positive Y up** to match the stored coordinates. **Align shoulders** adds a rotation that can make a headstand look upright. |
| Original | The box marks the selected track. Pixel Y increases downward. The orange arc measures the right elbow angle and the ring marks the right wrist. |
| Local coordinates | The shoulder midpoint is the origin. One unit spans 89.28 pixels. Positive Y points upward. Toggling the axis changes the display only. |
| Timeline | The vertical cursor links the frame to the angle curve. The screenshot covers the first 240 frames of this recording. Check spikes against the image. |

The examples below come from frame 214 of the headstand recording in [study.duckdb](../../output/databases/study.duckdb). Values are rounded for display.

#### Recording and frame

Each row of `frame_index` describes one video frame, including frames with zero detections.

| Field | Example | Meaning |
|---|---|---|
| `video` | Headstand (alias) | Source MP4 filename. The alias is used here for readability. |
| `frame` | 214 | Zero-based frame index within the video. |
| `seconds` | 7.1513 | Presentation time in seconds. |
| `sha256` | Omitted here | SHA-256 digest of the input file. |
| `width` | 478 | Image width in pixels. |
| `height` | 850 | Image height in pixels. |
| `people` | 1 | Number of retained detections in this frame. |
| `threshold` | 0.60 | Minimum person detector score. |
| `max_people` | 0 | Maximum detections per frame. Zero removes the cap. |

#### Detection and tracking

Each row of `frames` describes one person detected in one frame.

| Field | Example | Meaning |
|---|---|---|
| `person_id` | 0 | Zero-based detection index within this frame. |
| `track_id` | 1 | Identifier linking detections across frames of this video. |
| `bbox` | [63.40, 123.97, 343.70, 656.50] | Left, top, right and bottom edges of the detection box in image pixels. |
| `bbox_score` | 0.9937 | Detector score for the person box. |
| `velocity` | [−0.019, +0.368] | Change in box center [Δx, Δy] divided by the number of frames since the previous match, in pixels per frame. Right and down are positive. A new track starts at [0, 0]. |
| `match_distance` | 0.05354 | Mean Euclidean distance between corresponding normalized body points, in shoulder widths. Lower values indicate closer matches. NULL for a new track or fallback. |

**Reading this match.** From frame 213 to 214, the box center moved 0.019 pixels left and 0.368 pixels down. Relative to the shoulders, the mean point displacement was about 5.35% of a shoulder width. The [tracker](tracking.md) uses the pose distance in its Hungarian assignment. It records box velocity separately after matching.

#### Right wrist

The `keypoints` view expands each pose into 133 rows using `keypoint_dictionary`. This row describes the right wrist of track 1.

| Field | Example | Meaning |
|---|---|---|
| `keypoint` | 10 | Zero-based COCO WholeBody point index. |
| `keypoint_name` | `right_wrist` | Anatomical name. |
| `keypoint_type` | `general/pose` | Anatomical group. |
| `side` | `right` | Anatomical side of the person. |
| `x` | 316.227 | Pixels right of the image origin. |
| `y` | 632.924 | Pixels below the image origin. |
| `x_tilde` | +1.121 | Horizontal displacement from the shoulder midpoint in shoulder widths, positive right. |
| `y_tilde` | −0.927 | Vertical displacement from the shoulder midpoint in shoulder widths, positive up. |
| `confidence` | 0.6445 | Model score for the estimated point location. |
| `visibility` | 0.5102 | Model score for point visibility. |

#### Skeleton and dataset settings

The right forearm is defined once in `skeleton_links` and shared across frames.

| Field | Example | Meaning |
|---|---|---|
| `link_id` | 11 | Identifier of the skeleton connection. |
| `start_keypoint` | 8 | Right elbow. |
| `end_keypoint` | 10 | Right wrist. |

The `s2d_metadata` table stores dataset settings as name–value pairs.

| Name | Stored value | Meaning |
|---|---|---|
| `tracker` | `echo_pattern_v1.1` | Euclidean pose matching and Hungarian assignment. |
| `coordinates` | `shoulder_midpoint_y_up_v1` | Stored [coordinate convention](mathematics.md). |
| `min_track_frames` | 5 | Minimum observed frames per retained track. |
| `track_evidence` | `both_shoulders_0.30` | Track confirmation requires both shoulders to meet the 0.30 score threshold together. |

The original recordings are available **by specific request**, subject to individual review. They are excluded from this repository. The photographic content of this screenshot is outside the software license. Use [the synthetic clip](#from-an-mp4-to-studio) for automated tests and reproducible runs.
