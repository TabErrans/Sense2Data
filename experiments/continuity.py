# SPDX-License-Identifier: GPL-3.0-only
"""Read-only comparison of stored tracks and experimental continuity assignments."""
import argparse
from collections import Counter
from itertools import groupby

import duckdb
import numpy as np
from scipy.optimize import linear_sum_assignment


def pose(box, x, y, confidence, visibility):
    box = np.asarray(box)
    center = (box[:2] + box[2:]) / 2
    scale = np.linalg.norm(box[2:] - box[:2])
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError("Invalid detection box")
    xy = (np.column_stack((x, y)) - center) / scale
    valid = (np.minimum(confidence, visibility) >= .3) & np.isfinite(xy).all(axis=1)
    return center, xy, valid


def cost(old, new, gap):
    common = old[2] & new[2]
    if common.sum() >= 3:
        distance = np.linalg.norm(old[1][common] - new[1][common], axis=1).mean()
        penalty = 0
    else:
        distance = np.linalg.norm(old[0] - new[0])
        penalty = 2
    return penalty + distance / (1 + distance) + .05 * gap / 31


class Continuity:
    def __init__(self):
        self.active = {}
        self.last_id = 0

    def assign(self, frame, poses):
        self.active = {k: v for k, v in self.active.items() if frame - v[0] <= 30}
        ids = list(self.active)
        pairs = {}
        if ids and poses:
            costs = [[cost(old, p, frame - seen) for p in poses]
                     for seen, old in self.active.values()]
            rows, cols = linear_sum_assignment(costs)
            pairs = {j: ids[i] for i, j in zip(rows, cols)}
        result = []
        for j, p in enumerate(poses):
            if j not in pairs:
                self.last_id += 1
                pairs[j] = self.last_id
            key = pairs[j]
            self.active[key] = (frame, p)
            result.append(key)
        return result


def compare(db):
    print("video_index,stored,experimental,stored_short,experimental_short")
    cursor = db.execute("""
        SELECT video, frame, track_id, bbox, x[:17], y[:17],
               confidence[:17], visibility[:17]
        FROM frames ORDER BY video, frame, person_id
    """)
    rows = iter(cursor.fetchone, None)
    for index, (_, video) in enumerate(groupby(rows, lambda r: r[0]), 1):
        tracker = Continuity()
        before, after = Counter(), Counter()
        for frame, batch in groupby(video, lambda r: r[1]):
            people = list(batch)
            before.update(row[2] for row in people)
            after.update(tracker.assign(frame, [pose(*row[3:]) for row in people]))
        print(index, len(before), len(after), sum(n <= 5 for n in before.values()),
              sum(n <= 5 for n in after.values()), sep=",")


def self_test():
    p = pose([0, 0, 10, 10], [1, 2, 3], [3, 5, 6], [1]*3, [1]*3)
    q = pose([20, 0, 30, 10], [21, 22, 23], [3, 5, 6], [0]*3, [0]*3)
    t = Continuity()
    assert t.assign(0, [p]) == [1]
    assert t.assign(30, [q, p]) == [2, 1]
    assert t.assign(31, [p, q]) == [1, 2]
    assert t.assign(62, [p]) == [3]
    print("Synthetic continuity checks passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", nargs="?")
    args = parser.parse_args()
    if args.database:
        with duckdb.connect(args.database, read_only=True) as db:
            compare(db)
    else:
        self_test()
