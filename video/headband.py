"""Keep the forehead ribbon and its two leaves rigid under the moving bangs."""
import cv2 as cv
import numpy as np
from geom19 import motion, project
from stabilize import grid, mix, s, warp

# Coordinates in the portrait crop before the sky is added.
area = np.s_[505:1005, 260:778]
# Hair part, ribbon ends and knot. Avoid the pattern and the loose bangs.
anchors = np.float32([(137, 151), (180, 166), (136, 308), (192, 327),
                      (231, 290), (238, 192), (149, 414), (335, 176), (393, 228)])
center = anchors.mean(0)
radial = anchors - center
normal = np.c_[-radial[:, 1], radial[:, 0]]


def strand_x(gray, transform):
    # Sample the fine dark strand below the right edge, outside the ribbon.
    y = np.arange(276, 291, dtype='f')[:, None]
    x = 350 + .64 * (y - 280) + np.arange(-10, 11, dtype='f')
    u = transform[0, 0]*x + transform[0, 1]*y + transform[0, 2]
    v = transform[1, 0]*x + transform[1, 1]*y + transform[1, 2]
    strip = cv.remap(gray, u, v, cv.INTER_LINEAR)
    ink = np.maximum(0, 195 - strip.astype('f'))
    return float((ink * x).sum() / max(1, ink.sum()))


class Headband:
    def __init__(self, frame):
        self.ref = frame[area].copy()
        self.gray = cv.cvtColor(self.ref, cv.COLOR_BGR2GRAY)
        self.strand = strand_x(self.gray, np.eye(2, 3, dtype='f'))
        self.x, self.y = grid(*self.gray.shape)
        # Feather outside the double ink line, never through either leaf.
        outline = np.int32([(124, 292), (188, 256), (213, 205), (236, 178),
                            (258, 199), (303, 175), (338, 167), (378, 198),
                            (403, 233), (382, 244), (371, 285), (339, 288),
                            (316, 277), (273, 301), (226, 313), (200, 356),
                            (150, 424), (128, 377), (120, 326)])
        outside = np.ones_like(self.gray)
        cv.fillPoly(outside, [outline], 0)
        self.alpha = s(1 - cv.distanceTransform(outside, cv.DIST_L2, 5) / 13)

    def apply(self, frame, n):
        live = frame[area]
        gray = cv.cvtColor(live, cv.COLOR_BGR2GRAY)
        # Start at the tracked face pose, then refine translation and rotation
        # at the attachment points. No scale, shear or frame-to-frame drift.
        origin = np.float32([130, -200])
        guess = (project(motion[n], anchors + origin) - origin).astype('f')
        pts, ok, _ = cv.calcOpticalFlowPyrLK(
            self.gray, gray, anchors, guess.copy(), winSize=(31, 31),
            maxLevel=2, flags=cv.OPTFLOW_USE_INITIAL_FLOW)
        valid = ok.ravel().astype(bool) & (np.linalg.norm(pts - guess, axis=1) < 5)
        pts[~valid] = guess[~valid]
        angle = np.arctan2((normal * pts).sum(), (radial * pts).sum())
        a, b = np.cos(angle), np.sin(angle)
        rot = np.float32([[a, -b], [b, a]])
        pose = np.column_stack((rot, pts.mean(0) - rot @ center))
        inv = cv.invertAffineTransform(pose)
        x = inv[0, 0]*self.x + inv[0, 1]*self.y + inv[0, 2]
        y = inv[1, 0]*self.x + inv[1, 1]*self.y + inv[1, 2]
        alpha = cv.remap(self.alpha, x, y, cv.INTER_LINEAR)
        # Let the strand slide back into its live position below the seam.
        shift = np.clip(strand_x(gray, pose) - self.strand, -6., 6.)
        below = s((y - 256 + .47*(x - 335)) / 34)
        x -= shift * below * s((36 - abs(x - 350 - .64*(y - 280))) / 20)
        live[:] = mix(live, warp(self.ref, x, y), alpha)
