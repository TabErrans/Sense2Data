#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p output
dir=$(mktemp -d output/example.XXXXXX)
podman run --rm -i --network none --read-only --cap-drop=all --userns=keep-id \
  -v "$PWD/$dir:/example:Z" localhost/s2d-vision:cpu python - <<'PY'
from pathlib import Path
from shutil import copyfile
from unittest.mock import patch

import duckdb
import batch
from test_generator import GeneratorTest, prediction

fixture = GeneratorTest("test_roundtrip")
try:
    fixture.setUp()
    with patch.object(batch, "inference_topdown", side_effect=[prediction(i) for i in range(3)]):
        batch.process(fixture.args, fixture.root)
    path = Path("/example/poses.duckdb")
    copyfile(fixture.db, path)
    with duckdb.connect(str(path), read_only=True) as db:
        assert db.execute("SELECT count(*) FROM keypoints").fetchone()[0] == 399
        print(db.sql("""
            SELECT frame, seconds, keypoint_name, x, y,
                   round(confidence, 2) AS confidence, round(visibility, 4) AS visibility
            FROM keypoints WHERE keypoint = 10 ORDER BY frame
        """))
finally:
    fixture.doCleanups()
PY
printf 'Database saved to %s/poses.duckdb\n' "$dir"
