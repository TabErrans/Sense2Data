CREATE OR REPLACE VIEW keypoints AS
SELECT f.video, f.frame, f.seconds, /*person_fields*/ d.keypoint,
       f.x[d.keypoint+1] AS x, f.y[d.keypoint+1] AS y,
       f.confidence[d.keypoint+1] AS confidence,
       d.keypoint_type, f.width, f.height,
       f.visibility[d.keypoint+1] AS visibility, d.keypoint_name, d.side, f.x_tilde[d.keypoint+1] AS x_tilde, f.y_tilde[d.keypoint+1] AS y_tilde
FROM frames f CROSS JOIN keypoint_dictionary d;
