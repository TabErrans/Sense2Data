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


db = open_data(Path("/output/databases") / sys.argv[1])
multi = "frame_index" in {r[0] for r in db.execute("SHOW TABLES").fetchall()}
src = "frame_index" if multi else "frames"
names = db.execute("SELECT keypoint_name FROM keypoint_dictionary ORDER BY keypoint").fetchall()
links = db.execute("SELECT start_keypoint,end_keypoint FROM skeleton_links ORDER BY link_id").fetchall()
videos = db.execute(f"SELECT DISTINCT video FROM {src} ORDER BY video").fetchall()
if len(names) != 133 or not videos:
    raise ValueError("Expected a COCO WholeBody batch")
original = None
if multi and Path("/output/databases/poses.duckdb").is_file():
    original = duckdb.connect("/output/databases/poses.duckdb", read_only=True)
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
    if original:
        digest = db.execute("SELECT sha256 FROM frame_index WHERE video=? LIMIT 1", [name]).fetchone()[0]
        full = original.execute("""SELECT frame,seconds,width,height FROM frames
                                   WHERE video=? AND sha256=? ORDER BY frame""", [name,digest]).fetchall()
        if full[:processed] == timeline and all(i == r[0] and r[1] is not None for i,r in enumerate(full)):
            timeline = full
    payload = bytearray()
    index = [{} for _ in timeline]
    tracking = "track_id,bbox,echo_r" if multi else "1,NULL,NULL"
    rows = db.execute(f"""SELECT frame,{tracking},x,y,confidence,visibility FROM frames
                          WHERE video=? ORDER BY frame,2""", [name]).fetchall()
    for i, track, box, echo, x, y, score, vis in rows:
        if name in allowed and (not multi or track not in allowed[name]):
            continue
        if vis is None:
            raise ValueError(f"Missing visibility in {name}, frame {i}")
        index[i][track] = [len(payload), box, echo]
        payload.extend(struct.pack("<532f", *x, *y, *score, *vis))
    series.append(dict(name=name, private=name in hidden, processed=processed, stem=Path(name).stem, timeline=timeline, index=index,
                       data=base64.b64encode(payload).decode("ascii")))
if not series:
    raise ValueError("No videos available for this mode")
print(json.dumps(dict(names=[n[0] for n in names], links=links, videos=series, multi=multi)).replace("<", r"\u003c"))
