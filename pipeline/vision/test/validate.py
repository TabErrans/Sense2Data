"""Read-only verification against video frames and model predictions."""
import hashlib
from pathlib import Path

import av
import duckdb
import numpy as np


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(db, paths, output, model=None, net=None):
    multi = "frame_index" in {r[0] for r in db.execute("SHOW TABLES").fetchall()}
    source = "frame_index" if multi else "frames"
    require(paths, "No videos found")
    points, valid = db.execute("""
        SELECT count(*), count(*) FILTER (WHERE isfinite(x) AND isfinite(y)
            AND isfinite(confidence) AND isfinite(visibility) AND visibility BETWEEN 0 AND 1)
        FROM keypoints""").fetchone()
    require(points == valid == 133 * db.execute("SELECT count(*) FROM frames").fetchone()[0],
            "Missing or invalid keypoints")
    # Round-trip all stored points to pixels, including the sign of vertical motion.
    invalid = db.execute("""
        WITH poses AS (
          SELECT *, (x[6]::DOUBLE+x[7])/2 AS ox, (y[6]::DOUBLE+y[7])/2 AS oy,
                 sqrt((x[6]::DOUBLE-x[7])^2 + (y[6]::DOUBLE-y[7])^2) AS span
          FROM frames
        ), points AS (
          SELECT ox,oy,span,unnest(x) AS px,unnest(y) AS py,
                 unnest(x_tilde) AS tx,unnest(y_tilde) AS ty FROM poses
        )
        SELECT count(*) FROM points WHERE
          CASE WHEN span <= 1e-8 THEN tx IS NOT NULL OR ty IS NOT NULL
          ELSE tx IS NULL OR ty IS NULL OR NOT isfinite(tx) OR NOT isfinite(ty)
            OR abs(ox+tx*span-px)>1e-6 OR abs(oy-ty*span-py)>1e-6 END
    """).fetchone()[0]
    require(not invalid, "Stored Cartesian coordinates disagree with pixels")
    names = db.execute("SELECT keypoint,keypoint_name FROM keypoint_dictionary ORDER BY keypoint").fetchall()
    links = db.execute("SELECT start_keypoint,end_keypoint FROM skeleton_links ORDER BY link_id").fetchall()
    require([i for i, _ in names] == list(range(133)), "Invalid keypoint IDs")
    require(len(links) == 65 and all(a != b and 0 <= a < 133 and 0 <= b < 133 for a, b in links),
            "Invalid skeleton links")
    if model is not None:
        require(dict(names) == model.dataset_meta["keypoint_id2name"], "Keypoint names differ from model metadata")
        require(links == [tuple(pair) for pair in model.dataset_meta["skeleton_links"]],
                "Skeleton links differ from model metadata")
    if multi:
        from persistence import cache_path
        minimum = db.execute("SELECT value FROM s2d_metadata WHERE name='min_track_frames'").fetchone()
        if minimum:
            require(not db.execute("SELECT 1 FROM frames GROUP BY video,track_id HAVING count(DISTINCT frame) < ? LIMIT 1", [int(minimum[0])]).fetchone(), "Short track retained")
        if db.execute("SELECT 1 FROM s2d_metadata WHERE name='track_evidence'").fetchone():
            unsupported = db.execute("""
                WITH evidence AS (
                    SELECT video, track_id, frame, count(*) FILTER (
                        WHERE confidence >= .30 AND visibility >= .30) AS n
                    FROM keypoints WHERE keypoint IN (5,6) GROUP BY ALL
                )
                SELECT 1 FROM evidence GROUP BY video, track_id HAVING max(n) < 2 LIMIT 1
            """).fetchone()
            require(not unsupported, "Track lacks simultaneous reliable shoulders")
        if model is not None:
            raw = db.table("frames")
            path = cache_path(db, output)
            if path:
                raw = raw.union(db.read_parquet(str(path)))
            db.execute("CREATE TEMP TABLE raw_predictions AS SELECT * FROM raw")
        mismatch = db.execute("""SELECT count(*) FROM frame_index i FULL OUTER JOIN
             (SELECT video,frame,count(*) AS n FROM frames GROUP BY video,frame) f
             USING(video,frame) WHERE i.people IS DISTINCT FROM coalesce(f.n,0)""").fetchone()[0]
        require(not mismatch, "Detection counts disagree with frame_index")
    for path in paths:
        digest = hashlib.sha256()
        with path.open("rb") as src:
            for chunk in iter(lambda: src.read(1048576), b""):
                digest.update(chunk)
        sha = digest.hexdigest()
        rows = db.execute(f"""SELECT frame, seconds, width, height, sha256 FROM {source}
                             WHERE video=? ORDER BY frame""", [path.name]).fetchall()
        require(rows, f"Missing {path.name}")
        samples = {0, len(rows)//2, len(rows)-1}
        with av.open(str(path)) as video:
            count = 0
            for i, frame in enumerate(video.decode(video=0)):
                label = f"{path.name} · frame {i}"
                require(i < len(rows) and rows[i] == (i, frame.time, frame.width, frame.height, sha), label)
                if model is not None and i in samples:
                    image = frame.to_ndarray(format="bgr24")
                    if multi:
                        compare_multi(db, model, net, path.name, i, image)
                    else:
                        compare(db, model, path.name, i, image)
                count += 1
        require(count == len(rows), f"Invalid frame count in {path.name}")
        for folder in ("frames", "overlay_multi" if multi else "overlay"):
            directory = output / "studio" / folder / path.stem
            if directory.exists():
                require(all((directory / f"{i:06}.png").is_file() for i in range(count)),
                        f"Incomplete PNG set in {directory}")
        print(f"{path.name} · {count} frames verified", flush=True)
    print(f"DuckDB · {points} keypoints verified")


def compare_multi(db, model, net, video, frame, image):
    from multi import detect
    settings = db.execute("SELECT threshold,max_people FROM frame_index WHERE video=? AND frame=?",
                          [video, frame]).fetchone()
    predicted = detect(net, model, image, *settings)
    rows = db.execute("""SELECT x,y,confidence,visibility FROM raw_predictions
                         WHERE video=? AND frame=? ORDER BY person_id""", [video, frame]).fetchall()
    require(len(rows) == len(predicted), f"{video} frame {frame}: detection count changed")
    for row, person in zip(rows, predicted):
        expected = np.column_stack((person["xy"], person["conf"], person["vis"]))
        np.testing.assert_allclose(np.column_stack(row), expected, rtol=0, atol=1e-4,
                                   equal_nan=False, err_msg=f"{video} frame {frame}")


def compare(db, model, video, frame, image):
    from mmpose.apis import inference_topdown
    prediction = inference_topdown(model, image)[0].pred_instances
    expected = np.column_stack((prediction.keypoints[0], prediction.keypoint_scores[0],
                                prediction.keypoints_visible[0]))
    stored = db.execute("""SELECT x,y,confidence,visibility FROM keypoints
                           WHERE video=? AND frame=? ORDER BY keypoint""", [video, frame]).fetchall()
    np.testing.assert_allclose(stored, expected, rtol=0, atol=1e-4, equal_nan=False,
                               err_msg=f"{video} · frame {frame}")


if __name__ == "__main__":
    import sys
    multi = "--multi" in sys.argv
    model = net = None
    if "--sample" in sys.argv:
        from batch import load_model, torch
        torch.set_num_threads(6)
        model = load_model()
        if multi:
            from multi import detector
            net = detector()
    output = Path("/output")
    paths = sorted(p for p in Path("/hopper").iterdir()
                   if p.suffix.lower() == ".mp4" and not p.is_symlink() and p.is_file())
    with duckdb.connect(str(output / "databases" / ("poses_multi.duckdb" if multi else "poses.duckdb")), read_only=True) as db:
        validate(db, paths, output, model, net)
