# SPDX-License-Identifier: MPL-2.0
"""Render three poses from the actual CI database as GitHub Markdown."""
import duckdb
from drawing import BODY


def skeleton(points):
    grid = [[" "] * 27 for _ in range(18)]
    xy = [(round(x / 480 * 26), round(y / 640 * 17)) for x, y, *_ in points]

    def mark(x, y, char):
        if 0 <= x < 27 and 0 <= y < 18:
            grid[y][x] = char

    for a, b in BODY:
        if b >= 17 or a < 5:
            continue
        x, y = xy[a]
        dx, dy = xy[b][0] - x, xy[b][1] - y
        steps = max(abs(dx), abs(dy))
        for t in range(1, steps):
            mark(round(x + dx*t/steps), round(y + dy*t/steps), "·")
    for k in [0, *range(5, 17)]:
        mark(*xy[k], "O" if k == 0 else "*" if k == 10 else "o")
    return ["".join(row) for row in grid]


with duckdb.connect("/output/databases/poses_multi.duckdb", read_only=True) as db:
    count, tracks = db.execute("SELECT count(*), count(DISTINCT track_id) FROM keypoints").fetchone()
    frames = (0, 30, 59)
    samples = []
    for frame in frames:
        points = db.execute("""
            SELECT x, y, seconds, x_tilde, y_tilde, confidence
            FROM keypoints WHERE video='reach.mp4' AND frame=? AND keypoint < 17
            ORDER BY track_id, keypoint LIMIT 17
        """, [frame]).fetchall()
        assert len(points) == 17, f"Missing pose at frame {frame}"
        samples.append(points)

print("## Reach · synthetic motion study")
print(f"60 frames · {count:,} keypoint observations · {tracks} distinct track ID(s)\n")
print("Right wrist marked with `*`. Each pose comes from this run's DuckDB file.\n")
print("```text")
print("".join(f"{'Frame ' + str(i):^27}" for i in frames))
for row in zip(*(skeleton(points) for points in samples)):
    print("".join(row).rstrip())
print("```\n")
print("### Right wrist · keypoint 10")
print("| Frame | Time (s) | X (px) | Y (px) | X local | Y local | Confidence |")
print("|---:|---:|---:|---:|---:|---:|---:|")
for frame, points in zip(frames, samples):
    x, y, seconds, u, v, score = points[10]
    print(f"| {frame} | {seconds:.2f} | {x:.1f} | {y:.1f} | {u:.3f} | {v:.3f} | {score:.3f} |")
print("\nLocal coordinates use shoulder widths with positive Y upward. Pixel Y increases downward.")
print("\nDownload **reach-study**, extract it and open `studio/s2d_studio.html` to play all 60 frames.")
