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

For a specific file, run `./execution_scripts/studio.sh --database output/databases/poses_multi.duckdb`. Without Zenity or with `--no-open`, the default is `poses_multi.duckdb`. Each run replaces the local snapshot at `output/studio/s2d_studio.html`. Refresh the browser after regeneration.

**Photos are optional.** Studio looks for `frames/<video stem>/000000.png` beside the HTML. In an unprotected session, use **Choose frames folder** to select another matching directory of PNGs. Confirm that the images match your recording. The skeleton and measurements work without photographs.

## Protected photos in Studio

Run `./execution_scripts/studio.sh --serve` from the project root to open the existing viewer. Keep the terminal open. The local server binds to 127.0.0.1 and stops with Ctrl+C. When you select a database with the regular launcher and an archive exists, the server starts automatically.

- Click **Unlock photos** and enter the passphrase. The viewer reads encrypted frames from `photos.s2d` on demand. **Lock photos** clears access. Reopening the page requires unlocking again. Studio does not store the passphrase.
- Opening the HTML directly via `file://` still requires selecting the archive manually. This fallback works offline without a server.
- Only images from the verified `reach.mp4` and optional `climb.mp4` demos are open in the protected viewer. The latter covers frames 592–741 of sample 005, renumbered 0–149 without audio.
- The HTML exposes filenames, source hashes, keypoints, timestamps and trajectories. The database and all local working images remain unencrypted. Never distribute the entire working directory.

To create the archive once, complete the batch with `--png` and run `./execution_scripts/package.sh`. Enter a unique passphrase twice in the local dialogs. Node.js 22 runs the local server and packaging code. Packaging also requires Zenity and FFmpeg. Back up the archive and its index before replacing either file.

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
