# Sense2Data · Vision

Follow the [installation and batch instructions](../../README.md#quick-start) from the project root on Linux x86_64. The scripts use Podman.

## Check the runtime

Run `./pipeline/vision/test/test_export.sh` to build the image and test export. The first build requires internet access. Repeat the test offline with the following command.

```sh
podman run --rm --network none --read-only --cap-drop=all localhost/s2d-vision:cpu
```

The test exports a randomly initialized RTMPose Tiny model to a temporary ONNX file. It compares both outputs from PyTorch and MMDeploy with ONNX Runtime on CPU using absolute and relative tolerances of 0.0001. It checks compatibility using synthetic input. The build context is limited to `pipeline/vision/`, `pipeline/echo_pattern/` and `pipeline/transformations/` and this test has no access to `pipeline/hopper/`.

## Preview input video

Run `./execution_scripts/preview.sh` and open `preview.html`. Regenerate the page whenever the input set changes. The container reads `pipeline/hopper/` and decodes each frame with OpenCV. The browser uses relative paths to the original files and needs compatible codecs. This preview skips pose estimation and creates no video copies.

## Query keypoints

The [keypoints view](keypoints.sql) expands each pose into 133 rows. Point IDs start at zero.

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

The batch enables `model.head.decoder.decode_visibility`. SimCC produces both confidence and visibility from the same model outputs. Visibility alone cannot establish that a point is in frame or unobstructed.

`keypoint_dictionary` stores the model’s 133 names. Prefixes determine left and right. The nose is labeled center and the 68 numbered facial landmarks have null laterality. The 65 model connections in `skeleton_links` reference the dictionary through `start_keypoint` and `end_keypoint`.

## Local coordinates

The [Python transformation](../transformations/coordinates.py) computes the stored `x_tilde` and `y_tilde` using the shoulder midpoint, a single shoulder-width scale and positive Y upward. The [coordinate macro](../transformations/coordinates.sql) computes `u` and `v` at query time for each pose. Check `status` before using the results. See the [worked example](../../README.md#linear-algebra) and [illustrated PDF](../../docs/pdf/S2D-coordinates.pdf).

## Validation

- `./execution_scripts/process.sh --test` runs isolated synthetic tests.
- `./execution_scripts/process.sh --check` verifies hashes, dimensions, timestamps, point coverage, Cartesian reconstruction and connections after the multi-person database closes.
- `./execution_scripts/process.sh --check --sample` repeats inference at the beginning, middle and end of each video. It compares 133 points per pose with absolute tolerance 0.0001. Anatomical accuracy requires annotated references.
- `./execution_scripts/compare.sh --test` checks track recovery, one-to-one assignment and expiration with synthetic poses. See the [comparison protocol](../../README.md#tracking-experiment).

## Motion review

Run `./execution_scripts/studio.sh` for `output/studio/s2d_studio.html`. The HTML file embeds private coordinates and scores. The viewer loads available images from `output/studio/frames/` without a server. Regenerate the HTML after database changes.

Use Space to play and the arrow keys to step. Click a point to inspect it or Shift-click to set the origin. In the Display panel, turn on **Keypoints** for marker visibility. Select A, B and C for a custom angle with B as the vertex. Except in translation mode, shoulder width defines scale. Alignment rotates the 6 → 5 direction onto the x-axis. Trails use the last 30 positions in each frame’s reference system. The visibility slider affects rendering and curves only.

In multi-person mode each IP track has a matching box and curve color. Gaps interrupt the curve. If the selected track is absent and only one person is detected, both panels preview that person until the selected track returns. The timeline keeps its original selection. With several alternatives, choose a visible track explicitly. Periods (T) group consecutive frames with equal detection counts. Studio reads only the selected database. See the [Studio guide](../../README.md#using-s2d-studio) for optional frame folders and protected exports.

To hide photographs in Studio and omit files from the basic preview, add one exact filename per line to `output/pose_only.txt` and regenerate both viewers. Original files, PNGs, derived data and previous copies remain sensitive.
