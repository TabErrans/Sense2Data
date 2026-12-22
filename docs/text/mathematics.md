[Sense2Data](../../README.md) / [Documentation](../README.md)

# Linear algebra

## From frames to keypoints

For one video, let $\mathcal{F}$ be its set of processed frame indices. Each $f\in\mathcal{F}$ has a set $\mathcal{P}_f$ of detected people, possibly empty. In multi-person mode $p\in\mathcal{P}_f$ is the zero-based `person_id` within frame $f$. A separate `track_id` associates detections across frames. The geometry below uses only one pair $(f,p)$ at a time.

The set $\mathcal{K}^{(f,p)}$ contains 133 keypoints. Each $k_{i,\tau}^{(f,p)}$ has coordinates $(x_i,y_i)$ and structural type $\tau\in\mathcal{T}$. S2D uses a global index $i$ from 0 to 132. Its four types are `general/pose`, `face`, `hand_left` and `right_hand`.

The observation matrix $M^{(f,p)}$ has 133 rows and four numeric columns. Row $i$ holds $(x_i,y_i,c_i,w_i)$, where $c_i$ is confidence and $w_i$ is visibility. The `keypoints` view adds names, types and identifiers. Over the whole video its row count is

$$
N=133\sum_{f\in\mathcal{F}} |\mathcal{P}_f|.
$$

## Affine transformation for computer vision data

For every detected pose, use the shoulder midpoint $O=(x_o,y_o)$ and the shoulder span $s$. Both are measured in pixels from keypoints 5 and 6. The writer stores `x_tilde` and `y_tilde` before committing the frame. The image origin is at the top left. The transformed origin is at the shoulders, with right and up positive.

$$
\tilde{x}=\frac{x-x_o}{s},\qquad \tilde{y}=\frac{y_o-y}{s}
$$

With fixed shoulders at $y_o=300$ and $s=100$, moving a wrist from pixel row 400 to 300 to 200 produces $-1,0,+1$. Both transformed values are null when $s\leq 10^{-8}$ pixels. Raw observations are preserved. Existing databases are upgraded on the next processing run.

## Optional coordinate systems

The `s2d_coordinates` macro accepts reference IDs $o,i,j$ and computes `u` and `v` at query time. Its origin is the chosen keypoint $O=k_o$. The stored shoulder-midpoint coordinates remain unchanged. Let $I=k_i$, $J=k_j$ and $P=(x,y)$ be points of the same person in the same frame. Apply the same reflection $R(x,y)=(x,-y)$ to every displacement.

$$
d=R(P-O)=(\Delta x,\Delta y)=(x-x_o,y_o-y)
$$

$$
\mathbf{v}_i=R(I-O),\qquad \mathbf{v}_j=R(J-O),\qquad s=\|\mathbf{v}_i\|_2
$$

For fixed references, the transformation is affine in $P$ and linear in $d$. **Center and scale** returns $(u,v)=d/s$.

**Orthonormal alignment.** Let $a=\mathbf{v}_i$, $b=\mathbf{v}_j$ and $D=a_x b_y-a_y b_x$. For $D\ne 0$, orient the perpendicular axis toward the side containing $J$.

$$
e_1=\frac{a}{s},\qquad e_2=\frac{D}{|D|}\frac{(-a_y,a_x)}{s}
$$

$$
u=\frac{d\cdot e_1}{s},\qquad v=\frac{d\cdot e_2}{s}
$$

This preserves angles and length ratios. A negative determinant introduces a reflection.

**General change of basis.** The columns of the basis matrix $M_t$ are $\mathbf{v}_i$ and $\mathbf{v}_j$. Solve $d=u\,\mathbf{v}_i+v\,\mathbf{v}_j$ using Cramer's rule for $D\ne 0$.

$$
u=\frac{\Delta x\,v_{j_y}-\Delta y\,v_{j_x}}{D},\qquad
v=\frac{v_{i_x}\,\Delta y-v_{i_y}\,\Delta x}{D}
$$

Here $I$ maps to $(1,0)$ and $J$ to $(0,1)$. An oblique basis can change angles and length ratios.

For example, take $O=(2,1)$, $I=(5,5)$, $J=(1,3)$ and $P=(3,4)$. Then $d=(1,-3)$, $s=5$ and $D=-10$. The three modes give $(0.2,-0.6)$, $(0.6,0.2)$ and $(0.5,0.5)$ respectively.

Run this example on the multi-person database from `reach.mp4` to measure the right wrist relative to the shoulders and right hip.

```sql
SELECT video, frame, seconds, person_id, track_id, keypoint, u, v, status
FROM s2d_coordinates(6, 5, 12, 'ortho')
WHERE video = 'reach.mp4' AND frame = 10 AND keypoint = 10;
```

Use `s2d_coordinates(6,5)` for centering or replace `'ortho'` with `'basis'` for the general system. Check `status` before analysis. Coincident anchors yield `zero_scale` and nearly collinear axes yield `degenerate_basis`. Both produce null coordinates. See the [illustrated guide](../pdf/S2D-coordinates.pdf) and [SQL implementation](../../pipeline/transformations/coordinates.sql).
