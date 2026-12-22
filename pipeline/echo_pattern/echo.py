# SPDX-License-Identifier: MPL-2.0
"""Echo Pattern v1.1 association for S2D body observations."""
import numpy as np

from coordinates import shoulder_coordinates


def hungarian(cost):
    """Minimum-cost rectangular assignment. Match every row on the smaller side."""
    rows, cols = cost.shape
    if rows > cols:
        return [(j, i) for i, j in hungarian(cost.T)]
    # Column zero holds the next unmatched row. Potentials maintain nonnegative
    # reduced costs while we grow and then augment an alternating path.
    u, v = np.zeros(rows + 1), np.zeros(cols + 1)
    owner = [0] * (cols + 1)
    for row in range(1, rows + 1):
        owner[0] = row
        j = 0
        used = set()
        slack = np.full(cols + 1, np.inf)
        parent = [0] * (cols + 1)
        while owner[j]:
            used.add(j)
            i = owner[j]
            delta = np.inf
            for k in range(1, cols + 1):
                if k in used:
                    continue
                reduced = cost[i-1, k-1] - u[i] - v[k]
                if reduced < slack[k]:
                    slack[k], parent[k] = reduced, j
                if slack[k] < delta:
                    delta, target = slack[k], k
            for k in used:
                u[owner[k]] += delta
                v[k] -= delta
            slack -= delta
            j = target
        while j:
            owner[j] = owner[parent[j]]
            j = parent[j]
    return [(owner[j]-1, j-1) for j in range(1, cols+1) if owner[j]]


def observation(person, frame, person_id):
    xy = np.asarray(person["xy"][:23], dtype=float)
    local = person.get("normalized")
    if local is None:
        x, y = shoulder_coordinates(*xy.T)
        local = np.column_stack((x, y)) if x is not None else np.full_like(xy, np.nan)
    valid = np.isfinite(xy).all(axis=1) & (person["conf"][:23] >= .2) & (xy != 0).any(axis=1)
    return dict(frame=frame, person_id=person_id, box=np.asarray(person["box"]),
                center=np.median(xy[valid], axis=0) if valid.any() else None,
                local=local, valid=np.isfinite(local).all(axis=1))


def echo(a, b):
    """Average Euclidean distance across corresponding finite pose points."""
    common = a["valid"] & b["valid"]
    if common.sum() < 3:
        return None
    return float(np.linalg.norm(a["local"][common] - b["local"][common], axis=1).mean())


class Tracker:
    def __init__(self, last_id=0, max_gap=30, max_distance=np.inf):
        self.last_id = last_id
        self.max_gap = max_gap
        self.max_distance = max_distance
        self.active = {}

    def remember(self, key, current):
        # Keep the last usable pose through gaps in normalized coordinates.
        reference = current
        if key in self.active and current["valid"].sum() < 3:
            reference = self.active[key][1]
        self.active[key] = current, reference

    def cost(self, key, current):
        last, ref = self.active[key]
        gap = current["frame"] - last["frame"]
        recent = gap / (self.max_gap + 1)
        if current["frame"] - ref["frame"] <= self.max_gap:
            d = echo(ref, current)
            if d is not None and d <= self.max_distance:
                return d / (1 + d) + .05 * recent, d
        if last["center"] is not None and current["center"] is not None:
            d = np.linalg.norm(last["center"] - current["center"])
            return 2 + d / (1 + d) + .05 * recent, None
        return 4 + recent + .01 * (last["person_id"] != current["person_id"]), None

    def step(self, frame, people):
        self.active = {k: v for k, v in self.active.items()
                       if frame - v[0]["frame"] <= self.max_gap}
        keys = sorted(self.active)
        observations = [observation(p, frame, j) for j, p in enumerate(people)]
        pairs = {}
        if keys and people:
            scores = [[self.cost(k, obs) for k in keys] for obs in observations]
            costs = np.array([[s[0] for s in row] for row in scores])
            for j, i in hungarian(costs):
                pairs[j] = keys[i], scores[j][i][1]
        for j, (person, obs) in enumerate(zip(people, observations)):
            if j in pairs:
                key, distance = pairs[j]
                old = self.active[key][0]
                delta = obs["box"] - old["box"]
                velocity = (delta[:2] + delta[2:]) / (2 * (frame - old["frame"]))
            else:
                self.last_id += 1
                key, distance, velocity = self.last_id, None, np.zeros(2)
            person.update(track=key, match_distance=distance, velocity=velocity, frame=frame)
            self.remember(key, obs)
        return people
