# SPDX-License-Identifier: MPL-2.0
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import duckdb
import numpy as np
import torch

from echo import Tracker, hungarian
from multi import detect, restore, schema


def person(x):
    xy = np.column_stack([np.arange(133, dtype=float)+x, np.arange(133)**2])
    if x > 50:
        xy[10, 1] += 25
    return dict(box=np.array([x, 0., x+30, 60.]), conf=np.ones(133),
                xy=xy)


class MultiTest(unittest.TestCase):
    def test_display_links(self):
        from drawing import BODY
        edges = {tuple(sorted(pair)) for pair in BODY}
        self.assertFalse(edges.intersection({(3, 5), (4, 6)}))
        self.assertTrue({(1, 3), (2, 4), (5, 6)} <= edges)

    def test_association(self):
        tracker = Tracker()
        first = tracker.step(0, [person(0),person(100)])
        second = tracker.step(1, [person(98),person(2)])
        self.assertEqual([p["track"] for p in second], [2,1])
        self.assertIsNone(first[0]["match_distance"])
        self.assertAlmostEqual(second[1]["match_distance"], 0.)
        tracker.step(2, [])
        self.assertEqual(tracker.step(3,[person(6)])[0]["track"], 1)
        self.assertEqual(tracker.step(34,[person(6)])[0]["track"], 3)

    def test_hungarian(self):
        cost = np.array([[1., 2., 9.], [2., 8., 9.]])
        for matrix in (cost, cost.T):
            self.assertEqual(set(hungarian(matrix)), {(0, 1), (1, 0)})

    def test_mean_distance_and_recovery(self):
        tracker = Tracker()
        tracker.step(0, [person(0)])
        missing = person(0)
        missing["xy"][6] = missing["xy"][5]
        self.assertIsNone(tracker.step(1, [missing])[0]["match_distance"])
        current = person(0)
        current["xy"][10] += [3, 4]
        result = tracker.step(30, [current])[0]
        self.assertEqual(result["track"], 1)
        self.assertAlmostEqual(result["match_distance"], 5 / np.sqrt(122) / 23)
        self.assertEqual(tracker.step(61, [person(0)])[0]["track"], 2)

    def test_spatial_fallback(self):
        tracker = Tracker()
        tracker.step(0, [person(0), person(100)])
        people = [person(99), person(1)]
        for p in people:
            p["xy"][6] = p["xy"][5]
        tracker.step(1, people)
        self.assertEqual([p["track"] for p in people], [2, 1])
        self.assertTrue(all(p["match_distance"] is None for p in people))

    def test_resume(self):
        with duckdb.connect(":memory:") as db:
            names = {i:f"point_{i}" for i in range(133)}
            names.update({91:"left_hand_root",112:"right_hand_root"})
            schema(db, dict(keypoint_id2name=names, skeleton_links=[(5,6)]))
            for k, x in enumerate([0,100]):
                db.execute("""INSERT INTO frames VALUES ('v',0,?,?,?,.9,NULL,[0,0],
                           ?,?,?,?,0,320,240,NULL,NULL)""", [k,k+1,person(x)["box"].tolist(),
                           *person(x)["xy"].T.tolist(),[1]*133,[1]*133])
            tracks = restore(db, "v", 1).step(1,[person(99),person(2)])
            self.assertEqual([p["track"] for p in tracks],[2,1])
            self.assertEqual(db.execute("SELECT count(*) FROM s2d_coordinates(6,5)").fetchone()[0],266)

    def test_tracker_migration(self):
        from multi import migrate_tracker
        with duckdb.connect(":memory:") as db:
            names = {i:f"point_{i}" for i in range(133)}
            names.update({91:"left_hand_root", 112:"right_hand_root"})
            meta = dict(keypoint_id2name=names, skeleton_links=[(5, 6)])
            schema(db, meta)
            db.execute("DROP VIEW keypoints")
            db.execute("ALTER TABLE frames RENAME COLUMN match_distance TO echo_r")
            db.execute("CREATE VIEW keypoints AS SELECT * FROM frames")
            for f, order in enumerate(([0, 100], [100, 0])):
                for j, x in enumerate(order):
                    p = person(x)
                    db.execute("""INSERT INTO frames VALUES ('v',?,?,?,?,1,.999,[0,0],
                                 ?,?,?,?,0,320,240,NULL,NULL)""", [f, j, j+1, p["box"].tolist(),
                                 *p["xy"].T.tolist(), [1]*133, [1]*133])
            self.assertEqual(migrate_tracker(db), {("v", 1)})
            schema(db, meta)
            self.assertNotIn("echo_r", db.table("keypoints").columns)
            self.assertEqual(db.execute("""SELECT track_id,match_distance FROM frames
                                          ORDER BY frame,person_id""").fetchall(),
                             [(1, None), (2, None), (2, 0.), (1, 0.)])

    def test_detector_batch(self):
        def net(_):
            return [dict(labels=torch.ones(7), boxes=torch.ones(7,4),
                         scores=torch.linspace(.61,.99,7))]
        def pose(_, image, bboxes, bbox_format):
            p = SimpleNamespace(keypoints=np.ones((1,133,2)), keypoint_scores=np.ones((1,133)),
                                keypoints_visible=np.ones((1,133)))
            return [SimpleNamespace(pred_instances=p) for _ in bboxes]
        image = np.zeros((24,24,3), np.uint8)
        with patch("multi.inference_topdown",side_effect=pose) as infer:
            self.assertEqual(detect(net,None,image,1.),[])
            infer.assert_not_called()
            self.assertEqual(len(detect(net,None,image,.6)),7)
            self.assertEqual(infer.call_count,2)
            result = detect(net,None,image,.6,2)
            self.assertEqual(len(result),2)
            self.assertAlmostEqual(result[0]["score"],.99)

    def test_minimum_track_frames(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from persistence import filter_tracks, restore_tracks
        with TemporaryDirectory() as tmp, duckdb.connect(":memory:") as db:
            root = Path(tmp)
            db.execute("CREATE TABLE s2d_metadata(name VARCHAR PRIMARY KEY, value VARCHAR)")
            db.execute("CREATE TABLE frames(video VARCHAR, frame INT, track_id INT, confidence FLOAT[], visibility FLOAT[])")
            db.execute("CREATE TABLE frame_index(video VARCHAR, frame INT, people INT)")
            db.execute("INSERT INTO frames SELECT 'a', 2*i, 1, repeat([1],17), repeat([1],17) FROM range(5) t(i)")
            db.execute("INSERT INTO frames SELECT 'b', i, 1, repeat([1],17), repeat([1],17) FROM range(4) t(i)")
            db.execute("INSERT INTO frame_index SELECT video,frame,1 FROM frames")
            self.assertEqual(len(filter_tracks(db, root, 5)), 4)
            self.assertEqual(db.execute("SELECT DISTINCT video FROM frames").fetchall(), [('a',)])
            self.assertEqual(db.execute("SELECT count(*),sum(people) FROM frame_index").fetchone(), (9,5))
            self.assertEqual(len(restore_tracks(db, root)), 4)
            self.assertFalse(filter_tracks(db, root, 1))
            self.assertEqual(db.execute("SELECT count(*) FROM frames").fetchone()[0], 9)
            # Exactly two reliable shoulders in one frame qualify, even at the boundary.
            # Alternating visible shoulders across frames cannot confirm a track.
            db.execute("UPDATE frames SET visibility=repeat([0],17) WHERE video='a' AND frame>0")
            db.execute("UPDATE frames SET confidence=[0,0,0,0,0,.3,.3] WHERE video='a' AND frame=0")
            db.execute("""UPDATE frames SET visibility=list_transform(range(17),
                       i -> IF(i=5+frame%2,0,1)) WHERE video='b'""")
            self.assertEqual(len(filter_tracks(db, root, 1)), 4)
            self.assertEqual(db.execute("SELECT count(*) FROM frames WHERE video='a'").fetchone()[0], 5)
