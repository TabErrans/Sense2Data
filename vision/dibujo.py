"""COCO WholeBody. Puntos y conexiones sobre una copia de la imagen."""
import cv2
import numpy as np

BODY = [(0,1),(0,2),(1,3),(2,4),(3,5),(4,6),(5,6),(5,7),(7,9),
        (6,8),(8,10),(5,11),(6,12),(11,12),(11,13),(13,15),(12,14),(14,16),
        (15,17),(15,18),(15,19),(16,20),(16,21),(16,22)]
HANDS = []
for root in (91, 112):
    for finger in range(5):
        start = root + 1 + 4 * finger
        HANDS.append((root, start))
        HANDS.extend((i, i+1) for i in range(start, start+3))


def overlay(image, xy, scores):
    canvas = image.copy()
    pts = np.rint(xy).astype(np.int32)
    for a, b in BODY + HANDS:
        if min(scores[a], scores[b]) < 0.2:
            continue
        width = 2 if a < 23 else 1
        if width == 2:
            cv2.line(canvas, pts[a], pts[b], (20, 20, 20), 4, cv2.LINE_AA)
        cv2.line(canvas, pts[a], pts[b], (250, 215, 55), width, cv2.LINE_AA)
    for i in reversed(range(133)):
        radius = 4 if i < 17 else 1
        color = (120, 255, 60) if scores[i] >= 0.5 else (30, 145, 255)
        cv2.circle(canvas, pts[i], radius+1, (15, 15, 15), -1, cv2.LINE_AA)
        cv2.circle(canvas, pts[i], radius, color, -1, cv2.LINE_AA)
    return canvas


def write_png(path, image):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp.png")
    if not cv2.imwrite(str(tmp), image, [cv2.IMWRITE_PNG_COMPRESSION, 1]):
        raise IOError(tmp)
    tmp.replace(path)
