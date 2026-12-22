# SPDX-License-Identifier: MPL-2.0
"""COCO person detection, per-box RTMPose-X and temporal association."""
import hashlib
from itertools import groupby
from pathlib import Path

import av
import cv2
import duckdb
import numpy as np
import torch
from mmpose.apis import inference_topdown
from torchvision.models.detection import fasterrcnn_mobilenet_v3_large_320_fpn

from drawing import overlay, write_png
from echo import Tracker, observation
from persistence import restore_tracks, filter_tracks
from batch import OUT, load_model, prepare
from coordinates import shoulder_coordinates

DETECTOR_SHA = "907ea3f91ff92242bc1baea8049276a3e76bca48ce7560bd268cc029f37977b5"


def detector():
    path = Path("/detector/person.pth")
    if hashlib.sha256(path.read_bytes()).hexdigest() != DETECTOR_SHA:
        raise ValueError("Detector SHA-256 mismatch")
    model = fasterrcnn_mobilenet_v3_large_320_fpn(weights=None, weights_backbone=None, box_nms_thresh=.5)
    model.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
    return model.eval()


@torch.inference_mode()
def detect(net, pose, image, threshold, max_people=0):
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    output = net([torch.from_numpy(rgb).permute(2, 0, 1) / 255])[0]
    keep = (output["labels"] == 1) & (output["scores"] >= threshold)
    boxes = output["boxes"][keep].numpy()
    scores = output["scores"][keep].numpy()
    if max_people:
        order = np.argsort(-scores, kind="stable")[:max_people]
        boxes, scores = boxes[order], scores[order]
    if not len(boxes):
        return []  # MMPose interprets an empty list as a full-frame request.
    people = []
    for start in range(0, len(boxes), 4):
        batch = boxes[start:start+4]
        results = inference_topdown(pose, image, bboxes=batch, bbox_format="xyxy")
        for box, sample in zip(batch, results, strict=True):
            pred = sample.pred_instances
            xy = pred.keypoints[0]
            conf, vis = pred.keypoint_scores[0], pred.keypoints_visible[0]
            if (xy.shape != (133, 2) or conf.shape != (133,) or vis.shape != (133,)
                    or not all(np.isfinite(v).all() for v in (xy, conf, vis, box))):
                raise ValueError("Invalid prediction")
            people.append(dict(box=box.astype(float), score=float(scores[len(people)]),
                               xy=xy, conf=conf, vis=vis))
    return people


def schema(db, meta):
    db.execute("""CREATE TABLE IF NOT EXISTS frame_index(
        video VARCHAR, frame INTEGER, sha256 VARCHAR, seconds DOUBLE, width INTEGER, height INTEGER,
        people INTEGER, threshold DOUBLE, PRIMARY KEY(video,frame))""")
    create_frames(db)
    if "max_people" not in db.table("frame_index").columns:
        db.execute("ALTER TABLE frame_index ADD COLUMN max_people INTEGER DEFAULT 0")
    prepare(db, meta, multi=True)
    db.execute("INSERT OR REPLACE INTO s2d_metadata VALUES ('tracker','echo_pattern_v1.1')")


def create_frames(db):
    db.execute("""CREATE TABLE IF NOT EXISTS frames(
        video VARCHAR, frame INTEGER, person_id INTEGER, track_id INTEGER,
        bbox DOUBLE[4], bbox_score DOUBLE, match_distance DOUBLE, velocity DOUBLE[2],
        x FLOAT[133], y FLOAT[133], confidence FLOAT[133], visibility FLOAT[133],
        seconds DOUBLE, width INTEGER, height INTEGER,
        x_tilde DOUBLE[133], y_tilde DOUBLE[133],
        PRIMARY KEY(video,frame,person_id), UNIQUE(video,frame,track_id))""")


def saved_person(box, x, y, confidence):
    return dict(box=np.asarray(box), xy=np.column_stack((x, y)), conf=np.asarray(confidence))


def migrate_tracker(db):
    """Replay legacy detections after restoring the local cache, before filtering."""
    rows = db.execute("""SELECT video,frame,person_id,bbox,x[:23],y[:23],confidence[:23],track_id
                         FROM frames ORDER BY video,frame,person_id""").fetchall()
    assignments = []
    changed = set()
    for video, sequence in groupby(rows, lambda r: r[0]):
        tracker = Tracker()
        for frame, batch in groupby(sequence, lambda r: r[1]):
            entries = list(batch)
            if [r[2] for r in entries] != list(range(len(entries))):
                raise ValueError("Incomplete detections. Restore the original tracking cache.")
            people = tracker.step(frame, [saved_person(*r[3:7]) for r in entries])
            for j, p in enumerate(people):
                assignments.append((video, frame, j, p["track"], p["match_distance"],
                                    p["velocity"].tolist()))
                if p["track"] != entries[j][7]:
                    changed.add((video, frame))
    db.begin()
    db.execute("""CREATE TEMP TABLE assignments(video VARCHAR, frame INT, person_id INT,
                   track_id INT, match_distance DOUBLE, velocity DOUBLE[2])""")
    if assignments:
        db.executemany("INSERT INTO assignments VALUES (?,?,?,?,?,?)", assignments)
    # Rebuild under the original uniqueness constraints. Direct ID swaps can collide.
    db.execute("DROP VIEW IF EXISTS keypoints")
    db.execute("ALTER TABLE frames RENAME TO previous_frames")
    create_frames(db)
    db.execute("""INSERT INTO frames SELECT f.video,f.frame,f.person_id,a.track_id,
                  f.bbox,f.bbox_score,a.match_distance,a.velocity,f.x,f.y,f.confidence,
                  f.visibility,f.seconds,f.width,f.height,f.x_tilde,f.y_tilde
                  FROM previous_frames f JOIN assignments a USING(video,frame,person_id)""")
    if db.execute("SELECT count(*) FROM frames").fetchone()[0] != len(rows):
        raise ValueError("Tracking migration lost detections")
    db.execute("DROP TABLE previous_frames")
    db.execute("DROP TABLE assignments")
    db.commit()
    return changed


def restore(db, video, next_frame):
    last = db.execute("SELECT coalesce(max(track_id),0) FROM frames WHERE video=?", [video]).fetchone()[0]
    tracker = Tracker(last)
    rows = db.execute("""SELECT frame,track_id,person_id,bbox,x[:23],y[:23],confidence[:23]
        FROM frames WHERE video=? AND frame>=? ORDER BY frame,person_id""",
        [video, next_frame-tracker.max_gap]).fetchall()
    for i, k, j, *fields in rows:
        tracker.remember(k, observation(saved_person(*fields), i, j))
    return tracker


def draw(image, people, target):
    canvas = image.copy()
    for p in people:
        canvas = overlay(canvas, p["xy"], p["conf"])
        x, y, u, v = map(int, p["box"])
        color = (80, 225, 255)
        cv2.rectangle(canvas, (x, y), (u, v), color, 2)
        cv2.putText(canvas, f"IP{p['track']}", (x+3, y+20), cv2.FONT_HERSHEY_SIMPLEX, .6, color, 2)
    write_png(target, canvas)


def process_video(db, path, args, net, pose):
    video = path.name
    sha = hashlib.sha256()
    with path.open("rb") as src:
        for chunk in iter(lambda: src.read(1048576), b""):
            sha.update(chunk)
    digest = sha.hexdigest()
    n, last, mismatch = db.execute("""SELECT count(*), max(frame), count(*) FILTER
        (WHERE sha256<>? OR threshold<>? OR max_people<>?) FROM frame_index WHERE video=?""",
        [digest, args.threshold, args.max_people, video]).fetchone()
    if mismatch or (n and last != n-1):
        raise ValueError(f"{video}: input, threshold, detection cap or continuity changed. Cannot resume")
    tracker = restore(db, video, n)
    with av.open(str(path)) as clip:
        expected = clip.streams.video[0].frames
        seen = 0
        for i, frame in enumerate(clip.decode(video=0)):
            if args.limit and i >= args.limit:
                break
            seen += 1
            png = OUT / "studio" / "frames" / path.stem / f"{i:06}.png"
            marked = OUT / "studio" / "overlay_multi" / path.stem / png.name
            if i < n and not (args.overlay and not marked.exists() or args.png and not png.exists()):
                continue
            image = frame.to_ndarray(format="bgr24")
            if args.png and not png.exists():
                write_png(png, image)
            if i < n:
                rows = db.execute("""SELECT track_id,bbox,x,y,confidence FROM frames
                                   WHERE video=? AND frame=?""", [video, i]).fetchall()
                people = [dict(track=k,box=b,xy=np.column_stack((x,y)),conf=c) for k,b,x,y,c in rows]
            else:
                people = tracker.step(i, detect(net, pose, image, args.threshold, args.max_people))
                db.begin()
                db.execute("INSERT INTO frame_index VALUES (?,?,?,?,?,?,?,?,?)",
                           [video,i,digest,frame.time,frame.width,frame.height,len(people),args.threshold,args.max_people])
                for j, p in enumerate(people):
                    db.execute("INSERT INTO frames VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                               [video,i,j,p["track"],p["box"].tolist(),p["score"],p["match_distance"],
                                p["velocity"].tolist(),p["xy"][:,0].tolist(),p["xy"][:,1].tolist(),
                                p["conf"].tolist(),p["vis"].tolist(),frame.time,frame.width,frame.height, *shoulder_coordinates(*p["xy"].T)])
                db.commit()
            if args.overlay:
                draw(image, people, marked)
            if i % 32 == 0:
                print(f"{video} {i+1}/{expected} · detections: {len(people)}")
        target = min(args.limit,expected) if args.limit else expected
        if not seen or (target and seen != target):
            raise ValueError(f"Incomplete video read for {video}")
        print(f"{video} · {seen} frames verified")


def run(args, files):
    torch.set_num_threads(args.threads)
    cv2.setNumThreads(1)
    (OUT / "databases").mkdir(parents=True, exist_ok=True)
    net, pose = detector(), load_model()
    with duckdb.connect(str(OUT / "databases" / "poses_multi.duckdb"), config={"threads":2}) as db:
        changed = set()
        if db.execute("SELECT 1 FROM information_schema.columns WHERE table_name='frames' AND column_name='echo_r'").fetchone():
            changed.update(restore_tracks(db, OUT))
            changed.update(migrate_tracker(db))
        schema(db, pose.dataset_meta)
        changed.update(restore_tracks(db, OUT))
        for path in files:
            process_video(db, path, args, net, pose)
        changed.update(filter_tracks(db, OUT, args.min_track_frames))
        for video, i in sorted(changed):
            name = Path(video).stem
            target = OUT / "studio" / "overlay_multi" / name / f"{i:06}.png"
            if not target.is_file():
                continue
            clean = OUT / "studio" / "frames" / name / target.name
            if clean.exists():
                image = cv2.imread(str(clean))
            else:
                with av.open(str(Path("/hopper") / video)) as clip:
                    image = next(f for j, f in enumerate(clip.decode(video=0)) if j == i).to_ndarray(format="bgr24")
            rows = db.execute("""SELECT track_id,bbox,x,y,confidence FROM frames
                                 WHERE video=? AND frame=? ORDER BY person_id""", [video, i]).fetchall()
            draw(image, [dict(track=k, box=b, xy=np.column_stack((x,y)), conf=c)
                         for k,b,x,y,c in rows], target)
