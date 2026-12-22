[Sense2Data](../../README.md) / [Documentation](../README.md)

# Echo Pattern v1.1 tracking

S2D detects people with Faster R-CNN MobileNet V3 Large 320 FPN and estimates each pose with RTMPose-X. The [Python tracker](../../pipeline/echo_pattern/echo.py) follows the [Echo Pattern v1.1](https://github.com/TabErrans/echo_pattern_TE/blob/840b481/echo_pattern_function_v1.1.R) point comparison and the tracking rules in the R distribution’s `scripts/track_all_ids.R`.

## Comparing poses

For each candidate pair, S2D compares corresponding points in the `general/pose` group (indices 0–22). It uses the [shoulder-centered coordinates](mathematics.md) of each observation. Let $K$ contain the points with finite coordinates in both poses. With at least three shared points, the mean distance is

$$
d = \frac{1}{|K|} \sum_{k \in K} \sqrt{(\tilde x_{k,1}-\tilde x_{k,2})^2 + (\tilde y_{k,1}-\tilde y_{k,2})^2}.
$$

DuckDB stores this value as `match_distance` in shoulder widths. Zero means identical normalized positions. Smaller values indicate closer poses. Distances can exceed one. The field is NULL for new tracks and fallback assignments.

## Assigning tracks

1. Keep each track eligible for a frame difference of at most 30 since its last detection. Retain its most recent usable pose for the same maximum interval.
2. Build the detection-by-track cost matrix. For a usable pose, the cost is $d/(1+d) + 0.05g/31$, where $g$ is the frame difference since the last detection.
3. If the pose comparison is unavailable, substitute the pixel distance between median body positions and add 2 to the cost. The median uses finite, nonzero coordinate pairs with confidence of at least 0.20. Without spatial evidence, use $4+g/31$ plus 0.01 if the frame-local detection IDs differ.
4. Use the Hungarian algorithm to minimize the total cost of one-to-one assignments, as in the R tracker’s [solve_LSAP](https://rdrr.io/cran/clue/man/solve_LSAP.html) call. Only detections in excess of active tracks receive new IDs. Reusing an ID does not guarantee identity across a cut or a change of people.
5. Apply the [track filters](processing.md#full-batch-and-resumption) after association. Velocity describes box-center motion and does not enter the assignment cost.

The pipeline replays stored detections when upgrading a working database that contains the older correlation field. Keep the matching local track cache for this step. The bundled study is for analysis only.

## Python continuity experiment

Run the [experimental comparison](../../pipeline/vision/test/continuity.py) after installation. The first command uses synthetic poses. The second requires a closed multi-person database and opens it read-only.

```sh
./execution_scripts/compare.sh --test
./execution_scripts/compare.sh
```

The experiment keeps a track eligible up to 30 frames after its last detection. It centers each pose on its box and divides by the box diagonal. It compares corresponding points by mean Euclidean distance, falling back to center distance when fewer than three reliable points overlap. A global assignment reuses as many active IDs as possible before creating more.

CSV columns compare stored and experimental track counts. Short tracks contain at most five observations. Videos with detections are numbered in filename order. A lower count can hide identity switches, particularly across cuts or when one person replaces another. Validate identities against annotated footage before adopting this policy. The experiment leaves the production tracker and stored assignments unchanged.

## Reviewing short tracks

Run the [read-only track diagnostic](../../pipeline/vision/test/track_evidence.sql) against a completed database with the DuckDB CLI.

```sh
duckdb -readonly output/databases/poses_multi.duckdb < pipeline/vision/test/track_evidence.sql
```

This separate diagnostic uses a three-point criterion for review only. The query flags tracks observed in fewer than five distinct frames. It also counts frames with at least three of the 17 body keypoints at or above 0.30 for both confidence and visibility. Observations need not be consecutive.

Brief appearances can be genuine, and a photograph can produce a persistent detection. The query leaves all observations and track assignments intact.
