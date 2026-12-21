"""Prueba del recorrido desde pred_instances hasta una base cerrada y reabierta."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import av
import duckdb
import numpy as np

import lote


def prediction(offset):
    ids = np.arange(133, dtype=np.float32)
    result = SimpleNamespace(
        keypoints=np.stack((ids - 10 + offset, 200 - ids), axis=1)[None],
        keypoint_scores=((ids + 1) / 100)[None],
        keypoints_visible=((133 - ids) / 256)[None])
    return [SimpleNamespace(pred_instances=result)]


class GeneratorTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = str(self.root / "poses.duckdb")
        with av.open(str(self.root / "test.mp4"), "w") as stream:
            track = stream.add_stream("mpeg4", rate=25)
            track.width, track.height = 64, 48
            for i in range(3):
                frame = av.VideoFrame.from_ndarray(np.full((48, 64, 3), i, np.uint8), format="bgr24")
                stream.mux(track.encode(frame))
            stream.mux(track.encode())
        names = {i: f"p{i}" for i in range(133)}
        names.update({9: "left_wrist", 10: "right_wrist", 91: "left_hand_root", 112: "right_hand_root"})
        model = SimpleNamespace(dataset_meta={"keypoint_id2name": names, "skeleton_links": [(9, 7), (10, 8)]})
        patches = patch.multiple(lote, OUT=self.root, load_model=lambda: model)
        patches.start()
        self.addCleanup(patches.stop)
        self.args = SimpleNamespace(threads=1, video=[], png=False, overlay=False, limit=0)

    def test_roundtrip(self):
        with patch.object(lote, "inference_topdown", side_effect=[prediction(i) for i in range(3)]) as infer:
            self.args.limit = 1
            lote.process(self.args, self.root)
            self.args.limit = 0
            lote.process(self.args, self.root)
            lote.process(self.args, self.root)
            self.assertEqual(infer.call_count, 3)
        with duckdb.connect(self.db, read_only=True) as db:
            rows = db.execute("""SELECT frame,seconds,keypoint,x,y,confidence,visibility,keypoint_type
                                 FROM keypoints ORDER BY frame,keypoint""").fetchall()
            self.assertEqual(len(rows), 399)
            for n, row in enumerate(rows):
                f, i = divmod(n, 133)
                self.assertEqual(row[:5], (f, f/25, i, i-10+f, 200-i))
                self.assertAlmostEqual(row[5], (i+1)/100, places=6)
                self.assertEqual(row[6], (133-i)/256)
                group = ("general/pose" if i <= 22 else "face" if i <= 90 else
                         "hand_left" if i <= 111 else "right_hand")
                self.assertEqual(row[7], group)
            self.assertEqual(db.execute("SELECT * FROM skeleton_links ORDER BY link_id").fetchall(),
                             [(0, 9, 7), (1, 10, 8)])
            self.assertEqual(db.execute("SELECT side FROM keypoint_dictionary WHERE keypoint IN (9,10) ORDER BY keypoint").fetchall(),
                             [("left",), ("right",)])
        # Una base anterior sin visibilidad debe conservar las coordenadas.
        with duckdb.connect(self.db) as db:
            db.execute("DROP VIEW keypoints")
            db.execute("ALTER TABLE frames DROP COLUMN visibility")
        with patch.object(lote, "inference_topdown", return_value=prediction(900)):
            lote.process(self.args, self.root)
        with duckdb.connect(self.db, read_only=True) as db:
            self.assertEqual(rows, db.execute("""SELECT frame,seconds,keypoint,x,y,confidence,visibility,keypoint_type
                                                  FROM keypoints ORDER BY frame,keypoint""").fetchall())

    def test_coordinates(self):
        sample = prediction(0)
        sample[0].pred_instances.keypoints[0, :5] = [
            [2, 1], [5, 5], [1, 3], [3, 4], [8, 9]]
        self.args.limit = 1
        with patch.object(lote, "inference_topdown", return_value=sample):
            lote.process(self.args, self.root)
        with duckdb.connect(self.db, read_only=True) as db:
            def coords(args):
                return db.execute(f"SELECT u,v,status FROM s2d_coordinates({args}) WHERE keypoint=3").fetchone()
            for args, expected in [("0,1", (.2, .6)), ("0,1,2,'ortho'", (.6, .2)),
                                   ("0,1,2,'basis'", (.5, .5)), ("0,1,3,'ortho'", (.6, .2))]:
                u, v, status = coords(args)
                self.assertEqual(status, "ok")
                np.testing.assert_allclose([u,v], expected)
            self.assertEqual(coords("0,0"), (None, None, "zero_scale"))
            self.assertEqual(coords("0,1,4,'basis'"), (None, None, "degenerate_basis"))
            self.assertEqual(coords("0,1,4,'ortho'"), (None, None, "degenerate_basis"))
            with self.assertRaises(duckdb.Error):
                coords("0,133")

    def test_invalid_point(self):
        bad = prediction(0)
        bad[0].pred_instances.keypoints[0, 10, 0] = np.nan
        with patch.object(lote, "inference_topdown", return_value=bad), self.assertRaises(ValueError):
            lote.process(self.args, self.root)


if __name__ == "__main__":
    unittest.main()
