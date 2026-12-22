-- Read-only diagnostic. Count observed frames, including nonconsecutive ones.
WITH evidence AS (
    SELECT video, frame, track_id,
           count(*) FILTER (WHERE confidence >= 0.30 AND visibility >= 0.30) AS reliable_points
    FROM keypoints
    WHERE keypoint BETWEEN 0 AND 16
    GROUP BY video, frame, track_id
)
SELECT video, track_id, min(frame) AS first_frame, max(frame) AS last_frame,
       count(*) AS observed_frames,
       count(*) FILTER (WHERE reliable_points >= 3) AS supported_frames,
       count(*) < 5 AS short_track,
       count(*) FILTER (WHERE reliable_points >= 3) < 5 AS limited_evidence
FROM evidence
GROUP BY video, track_id
ORDER BY video, track_id;
