[Sense2Data](../../README.md) / [Documentation](../README.md)

# Run S2D

## Explore the included study

With Node.js 22 installed, run `./execution_scripts/studio.sh --serve`. Studio opens the included snapshot in Firefox without running inference. If Firefox is unavailable, Studio looks for Google Chrome and then Chromium. Choose **reach** for the synthetic arm movement or **climb** for the 150-frame climbing sequence. The five other recordings show skeletons and measurements with their photographs locked.

The [study database](../../output/databases/study.duckdb) contains 1,053,094 keypoint observations across seven videos. Open it read-only for analysis. To rebuild the viewer from this database with Podman, run `./execution_scripts/studio.sh --database output/databases/study.duckdb`. New processing runs use a separate working database, `output/databases/poses_multi.duckdb`.

## Process your own videos

The CPU image is `localhost/s2d-vision:cpu`. Initial downloads include RTMPose-X (~227 MB) and the multi-person detector (~78 MB). Downloads are checked against SHA-256 digests and stored in `s2d-x-test` and `s2d-detector`. See the [dependency inventory](dependencies.md).

Place your own MP4 files in `pipeline/hopper/`. Only the synthetic input is tracked by Git. The local climbing excerpt is optional. Reserve `reach.mp4` and `climb.mp4` for the two demonstration inputs. Podman mounts the input directory read-only and uses private SELinux labels (`:Z`). Inference runs offline.

```sh
./execution_scripts/process.sh --limit 40 --png --overlay
./execution_scripts/studio.sh
```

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

In `output/databases/poses_multi.duckdb`, `frame_index` includes every processed frame. The `frames` table holds one row per detection. The `keypoints` view expands each pose into 133 rows. Its first five columns are `video`, `frame`, `seconds`, `person_id` and `track_id`.

```sql
-- Follow the right wrist in the bundled demo.
SELECT frame, seconds, track_id, x, y, x_tilde, y_tilde, confidence, visibility
FROM keypoints
WHERE video = 'reach.mp4' AND keypoint = 10
ORDER BY frame, track_id;

SELECT video, min(people), max(people), count(*) AS frames
FROM frame_index GROUP BY video;

SELECT video, frame, seconds, person_id, track_id, bbox, bbox_score, match_distance
FROM frames ORDER BY video, frame, person_id LIMIT 20;
```

`person_id` is a zero-based detection index within a frame. Use `(video, track_id)` to follow a track across frames. Track IDs start at one. `bbox` contains left, top, right and bottom pixel coordinates. `bbox_score` describes the detection. Each point has its own confidence and visibility.
