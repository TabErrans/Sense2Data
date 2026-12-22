"""Local viewer. Load frames on demand from frames/."""
import base64
import json
import struct
import sys
from pathlib import Path

import duckdb

def open_data(path):
    if "--snapshot" not in sys.argv:
        return duckdb.connect(str(path), read_only=True)
    import shutil
    import tempfile
    import time
    wal = Path(str(path) + ".wal")
    import atexit
    def state():
        return [(f, f.stat().st_size, f.stat().st_mtime_ns) for f in (path, wal) if f.exists()]

    for _ in range(10):
        temp = tempfile.TemporaryDirectory()
        try:
            before = state()
            for source, _, _ in before:
                shutil.copyfile(source, Path(temp.name)/source.name)
            if state() == before:
                result = duckdb.connect(str(Path(temp.name)/path.name))
                atexit.register(temp.cleanup)
                atexit.register(result.close)
                return result
        except FileNotFoundError:
            pass
        temp.cleanup()
        time.sleep(.1)
    raise RuntimeError("Database is changing. Retry the read")


db = open_data(Path(sys.argv[1]))
multi = "frame_index" in {r[0] for r in db.execute("SHOW TABLES").fetchall()}
src = "frame_index" if multi else "frames"
names = db.execute("SELECT keypoint_name FROM keypoint_dictionary ORDER BY keypoint").fetchall()
links = db.execute("SELECT start_keypoint,end_keypoint FROM skeleton_links ORDER BY link_id").fetchall()
videos = db.execute(f"SELECT DISTINCT video FROM {src} ORDER BY video").fetchall()
if len(names) != 133 or not videos:
    raise ValueError("Expected a COCO WholeBody batch")
privacy = Path("/output/pose_only.txt")
if not privacy.exists():
    privacy = Path("/output/solo_pose.txt")
hidden = set(privacy.read_text().splitlines()) if privacy.is_file() else set()
policy = Path("/output/tracks.json")
if not policy.exists():
    policy = Path("/output/pistas.json")
allowed = json.loads(policy.read_text()) if policy.exists() else {}
hidden.update(allowed)
series = []
for (name,) in videos:
    if name in allowed and not multi:
        continue
    timeline = db.execute(f"SELECT frame,seconds,width,height FROM {src} WHERE video=? ORDER BY frame", [name]).fetchall()
    if any(i != r[0] or r[1] is None for i, r in enumerate(timeline)):
        raise ValueError(f"Incomplete timeline in {name}")
    processed = len(timeline)
    digest = db.execute(f"SELECT sha256 FROM {src} WHERE video=? LIMIT 1", [name]).fetchone()[0]
    payload = bytearray()
    index = [{} for _ in timeline]
    tracking = "1,NULL,NULL"
    if multi:
        metric = "match_distance" if "match_distance" in db.table("frames").columns else "NULL"
        tracking = "track_id,bbox," + metric
    rows = db.execute(f"""SELECT frame,{tracking},x,y,confidence,visibility FROM frames
                          WHERE video=? ORDER BY frame,2""", [name]).fetchall()
    for i, track, box, distance, x, y, score, vis in rows:
        if name in allowed and (not multi or track not in allowed[name]):
            continue
        if vis is None:
            raise ValueError(f"Missing visibility in {name}, frame {i}")
        index[i][track] = [len(payload), box, distance]
        payload.extend(struct.pack("<532f", *x, *y, *score, *vis))
    series.append(dict(name=name, sha256=digest, private=name in hidden, processed=processed, stem=Path(name).stem, timeline=timeline, index=index,
                       data=base64.b64encode(payload).decode("ascii")))
if not series:
    raise ValueError("No videos available for this mode")
data = dict(names=[n[0] for n in names], links=links, videos=series, multi=multi)
directory = Path("/output/studio")
if (directory / "photos.json").is_file() or (directory / "photos.s2d").exists():
    manifest = json.loads((directory / "photos.json").read_text())
    data["archive"] = manifest["archive"]
    for v in series:
        saved = manifest["videos"].get(v["name"])
        if not saved or saved["sha256"] != v["sha256"]:
            v["private"] = True
        elif saved["photos"] is not None:
            v["photos"] = saved["photos"]
print(json.dumps(data).replace("<", r"\u003c"))
