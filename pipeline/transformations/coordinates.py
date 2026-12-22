# SPDX-License-Identifier: GPL-3.0-only
"""Stored shoulder coordinates and migration of earlier databases."""
import numpy as np


def shoulder_coordinates(x, y):
    """Return Cartesian offsets (right and up positive) in shoulder widths for one pose."""
    xy = np.asarray([x, y], dtype=np.float64)
    span = np.linalg.norm(xy[:, 5] - xy[:, 6])
    if not np.isfinite(span) or span <= 1e-8:
        return None, None
    local = (xy - xy[:, 5:7].mean(axis=1, keepdims=True)) / span
    return local[0].tolist(), (-local[1]).tolist()


def upgrade_coordinates(db):
    """Backfill existing poses once, including any earlier image-axis prototype."""
    for column in ("x_tilde", "y_tilde"):
        if column not in db.table("frames").columns:
            db.execute(f"ALTER TABLE frames ADD COLUMN {column} DOUBLE[133]")
    db.execute("CREATE TABLE IF NOT EXISTS s2d_metadata (name VARCHAR PRIMARY KEY, value VARCHAR)")
    version = db.execute("SELECT value FROM s2d_metadata WHERE name='coordinates'").fetchone()
    if version:
        if version[0] != "shoulder_midpoint_y_up_v1":
            raise ValueError("Unknown coordinate convention")
        return
    # SQL arrays start at one. Use the original pixels even if a prototype
    # already populated the derived columns with a downward-positive axis.
    db.execute("""
        UPDATE frames SET
          x_tilde = CASE WHEN sqrt((x[6]::DOUBLE-x[7])^2 + (y[6]::DOUBLE-y[7])^2) > 1e-8
            THEN list_transform(x, z -> (z - (x[6]::DOUBLE+x[7])/2) /
              sqrt((x[6]::DOUBLE-x[7])^2 + (y[6]::DOUBLE-y[7])^2)) END,
          y_tilde = CASE WHEN sqrt((x[6]::DOUBLE-x[7])^2 + (y[6]::DOUBLE-y[7])^2) > 1e-8
            THEN list_transform(y, z -> ((y[6]::DOUBLE+y[7])/2 - z) /
              sqrt((x[6]::DOUBLE-x[7])^2 + (y[6]::DOUBLE-y[7])^2)) END
    """)
    db.execute("INSERT INTO s2d_metadata VALUES ('coordinates','shoulder_midpoint_y_up_v1')")
