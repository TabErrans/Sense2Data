-- COCO IDs start at zero. DuckDB array indices start at one.
CREATE OR REPLACE MACRO s2d_coordinates(origin_id, i_id, j_id := NULL, mode := 'center') AS TABLE
WITH anchors AS (
    SELECT video, frame, /*track_field*/
           x[origin_id+1]::DOUBLE AS ox, y[origin_id+1]::DOUBLE AS oy,
           x[i_id+1]::DOUBLE - ox AS a_x, oy - y[i_id+1]::DOUBLE AS a_y,
           x[j_id+1]::DOUBLE - ox AS b_x, oy - y[j_id+1]::DOUBLE AS b_y
    FROM frames
), axes AS (
    SELECT *, sqrt(a_x*a_x+a_y*a_y) AS unit_px, sqrt(b_x*b_x+b_y*b_y) AS length_j,
           a_x*b_y-a_y*b_x AS det
    FROM anchors
), basis AS (
    SELECT *, CASE
        WHEN mode IS NULL OR mode NOT IN ('center','ortho','basis') THEN error('Expected center, ortho or basis')
        WHEN NOT coalesce(origin_id BETWEEN 0 AND 132 AND i_id BETWEEN 0 AND 132
             AND origin_id = floor(origin_id) AND i_id = floor(i_id), false)
          OR (mode <> 'center' AND NOT coalesce(j_id BETWEEN 0 AND 132 AND j_id = floor(j_id), false))
             THEN error('Expected integer keypoint IDs from 0 to 132')
        WHEN unit_px IS NULL OR unit_px <= 1e-8 THEN 'zero_scale'
        WHEN mode <> 'center' AND (length_j IS NULL OR length_j <= 1e-8
             OR abs(det) <= 1e-6 * unit_px * length_j) THEN 'degenerate_basis'
        ELSE 'ok' END AS status
    FROM axes
), offsets AS (
    SELECT k.*, b.* EXCLUDE(video,frame/*track_key*/), k.x-ox AS dx, oy-k.y AS dy
    FROM keypoints k JOIN basis b USING (video,frame/*track_key*/)
)
SELECT * EXCLUDE(dx,dy,length_j), mode AS coordinate_mode,
    CASE WHEN status='ok' THEN CASE mode
        WHEN 'center' THEN dx/unit_px
        WHEN 'ortho' THEN (a_x*dx+a_y*dy)/(unit_px*unit_px)
        WHEN 'basis' THEN (b_y*dx-b_x*dy)/det END END AS u,
    CASE WHEN status='ok' THEN CASE mode
        WHEN 'center' THEN dy/unit_px
        WHEN 'ortho' THEN sign(det)*(a_x*dy-a_y*dx)/(unit_px*unit_px)
        WHEN 'basis' THEN (a_x*dy-a_y*dx)/det END END AS v
FROM offsets;
