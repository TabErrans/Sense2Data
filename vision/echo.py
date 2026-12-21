# SPDX-License-Identifier: GPL-3.0-only
"""Seguimiento local por vídeo. La correlación describe forma, no identidad."""
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import pdist


def echo(a, b):
    # Estadístico r de Mantel sin prueba de significación. COCO body 0..16.
    valid = (a["quality"][:17] >= .3) & (b["quality"][:17] >= .3)
    if valid.sum() < 3:
        return None
    da, db = (pdist(p["xy"][:17][valid]) for p in (a, b))
    if min(da.std(), db.std()) < 1e-8:
        return None
    return float(np.corrcoef(da, db)[0, 1])


def center(box):
    return (box[:2] + box[2:]) / 2


def match_cost(a, b, frame):
    gap = frame - a["frame"]
    shift = a["velocity"] * min(gap, 4)
    left = a["box"] + np.tile(shift, 2)
    right = b["box"]
    overlap = np.maximum(0, np.minimum(left[2:], right[2:]) - np.maximum(left[:2], right[:2]))
    intersection = overlap.prod()
    areas = [np.prod(x[2:] - x[:2]) for x in (left, right)]
    iou = intersection / max(1, sum(areas) - intersection)
    distance = np.linalg.norm(center(left) - center(right)) / max(1, np.sqrt(max(areas)))
    if distance > .85 or min(areas) < .2 * max(areas):
        return 2., None
    r = echo(a, b)
    cost = .45 * (1 - iou) + .35 * distance + .2 * (.5 if r is None else (1-r)/2)
    return cost, r


class Tracker:
    def __init__(self, last_id=0, max_gap=8):
        self.last_id = last_id
        self.max_gap = max_gap
        self.active = {}

    def step(self, frame, people):
        self.active = {k: v for k, v in self.active.items() if frame-v["frame"] <= self.max_gap+1}
        keys = sorted(self.active)
        pairs = {}
        if keys and people:
            scores = [[match_cost(self.active[k], p, frame) for p in people] for k in keys]
            costs = np.array([[s[0] for s in row] for row in scores])
            # Una columna ficticia por pista permite rechazar correspondencias.
            matrix = np.column_stack((costs, np.full((len(keys), len(keys)), .68)))
            for i, j in zip(*linear_sum_assignment(matrix)):
                if j < len(people) and costs[i, j] < .68:
                    pairs[j] = (keys[i], scores[i][j][1])
        for j, p in enumerate(people):
            velocity = np.zeros(2)
            if j in pairs:
                key, r = pairs[j]
                old = self.active[key]
                velocity = (center(p["box"]) - center(old["box"])) / (frame - old["frame"])
            else:
                self.last_id += 1
                key, r = self.last_id, None
            p.update(track=key, echo=r, velocity=velocity, frame=frame)
            self.active[key] = p
        return people
