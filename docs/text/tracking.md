[Sense2Data](../../README.md) / [Documentation](../README.md)

# Tracking experiment

## S2D study database

The default tracker uses Faster R-CNN MobileNet V3 Large 320 FPN and RTMPose-X. It combines overlap loss (45%), predicted center distance (35%) and structural difference (20%) in a one-to-one assignment. Tracks tolerate eight missing frames.

The [S2D tracker](../../pipeline/echo_pattern/echo.py) computes all pairwise Euclidean distances within each pose, then correlates the two distance vectors using Pearson’s r. It uses body points 0–16 with confidence and visibility of at least 0.30 in both poses. New tracks, fewer than three shared points or constant distances can yield a null `echo_r`. Missing correlations have neutral cost. Higher `echo_r` means greater structural similarity.

## Echo Pattern v1.1

[Echo Pattern v1.1](https://github.com/TabErrans/echo_pattern_TE/blob/840b481/echo_pattern_function_v1.1.R) compares the same point across poses. For example, it measures the distance from the earlier right wrist to the current right wrist. It averages these Euclidean distances over matched points with finite coordinates. Smaller distances indicate closer matches.

The R tracking script `scripts/track_all_ids.R` requires at least three matched points for this comparison. It builds a cost matrix with a recency penalty and fallback rules, then calls [clue::solve_LSAP](https://rdrr.io/cran/clue/man/solve_LSAP.html) to find a one-to-one assignment with minimum total cost using the Hungarian method. The returned `match_distance` is distinct from S2D’s `echo_r`.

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

Before filtering in sample 002, IP6 appeared in frames 695 and 701. IP2 appeared in 15 frames but never had three reliable points. IP1 met the point threshold in all 1,462 frames. These flags help prioritize review. Brief appearances can be genuine, and a photograph can produce a persistent detection. The query leaves all observations and track assignments intact.
