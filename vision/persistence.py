"""Filter completed tracks while keeping local resume data outside DuckDB."""
from uuid import uuid4


def cache_path(db, root):
    row = db.execute("SELECT value FROM s2d_metadata WHERE name='track_cache'").fetchone()
    if row:
        from uuid import UUID
        return root / ".cache" / (UUID(row[0]).hex + ".parquet")


def recount(db):
    db.execute("""UPDATE frame_index AS i SET people=(
        SELECT count(*) FROM frames f WHERE f.video=i.video AND f.frame=i.frame)""")


def restore_tracks(db, root):
    path = cache_path(db, root)
    changed = set()
    if path:
        if not path.is_file():
            raise ValueError("Missing local track cache. Restore it or start a fresh batch.")
        db.begin()
        changed.update(db.execute("SELECT video,frame FROM read_parquet(?)", [str(path)]).fetchall())
        db.execute("INSERT INTO frames SELECT * FROM read_parquet(?)", [str(path)])
        recount(db)
        db.execute("DELETE FROM s2d_metadata WHERE name IN ('track_cache','min_track_frames','min_body_points','track_evidence')")
        db.commit()
        path.unlink()
    return changed


def filter_tracks(db, root, minimum):
    if minimum < 1:
        raise ValueError("Expected a positive minimum track length")
    db.begin()
    db.execute("""CREATE TEMP TABLE rejected AS
        SELECT video,track_id FROM frames GROUP BY video,track_id
        HAVING count(DISTINCT frame) < ?
            OR count(*) FILTER (WHERE confidence[6] >= .30 AND visibility[6] >= .30
                AND confidence[7] >= .30 AND visibility[7] >= .30) = 0
        """, [minimum])
    changed = set(db.execute("SELECT video,frame FROM frames JOIN rejected USING(video,track_id)").fetchall())
    if changed:
        directory = root / ".cache"
        directory.mkdir(exist_ok=True, mode=0o700)
        key = uuid4().hex
        db.execute("COPY (SELECT f.* FROM frames f JOIN rejected USING(video,track_id)) TO ? (FORMAT PARQUET)",
                   [str(directory / (key + ".parquet"))])
        db.execute("INSERT INTO s2d_metadata VALUES ('track_cache',?)", [key])
        db.execute("""DELETE FROM frames USING rejected r
                      WHERE frames.video=r.video AND frames.track_id=r.track_id""")
        recount(db)
    db.execute("INSERT OR REPLACE INTO s2d_metadata VALUES ('min_track_frames',?)", [str(minimum)])
    db.execute("INSERT OR REPLACE INTO s2d_metadata VALUES ('track_evidence','both_shoulders_0.30')")
    db.execute("DROP TABLE rejected")
    db.commit()
    return changed
