# SPDX-License-Identifier: AGPL-3.0-or-later
"""Engrave the release version on Subby, e.g. "v1.2.0".

Kept out of subby_cq.py so the two don't compete over the same lines. The mark sits
on the +Y side of the hull (theta 0, the crest of a lobe), between the dive planes
and the stern taper, clear of the portholes (theta 45/135), the name (theta 315)
and the tagline (theta 225). It is 0.15 mm deep, like the name.

subby_cq.py calls stamp() when the SUBBY_VERSION environment variable is set.
"""
import math

import cadquery as cq

V = cq.Vector

MARK_X, MARK_T, MARK_DEPTH, MARK_HEIGHT = 37.0, 0.0, 0.15, 3.0
MARK_X0, MARK_X1 = 28.0, 46.0  # the text must stay within this span


def _ring(hull_r, x, end_x, offset, n=120):
    pts = []
    for k in range(n):
        t = 2 * math.pi * k / n
        r = hull_r(x, t, end_x, offset)
        pts.append(V(x, r * math.cos(t), r * math.sin(t)))
    return cq.Wire.assembleEdges([cq.Edge.makeSpline(pts, periodic=True)])


def _letters(label, end_x, hull_r):
    n = V(0, math.cos(math.radians(MARK_T)), math.sin(math.radians(MARK_T)))
    plane = cq.Plane(origin=V(MARK_X, 0, 0) + n * 8, xDir=V(-1, 0, 0), normal=n)
    text = (cq.Workplane(plane).text(label, MARK_HEIGHT, 9, kind="bold", font="Arial",
                                     halign="center", valign="center").val())
    bb = text.BoundingBox()
    if bb.xmin < MARK_X0 or bb.xmax > MARK_X1:
        raise ValueError(f"version mark {label!r} is {bb.xlen:.1f} mm long; it must fit in "
                         f"X {MARK_X0} to {MARK_X1}")
    inner = cq.Solid.extrudeLinear(
        cq.Face.makeFromWires(_ring(hull_r, MARK_X0 - 1, end_x, -MARK_DEPTH)),
        V(MARK_X1 - MARK_X0 + 2, 0, 0))
    # makeFromWires on a spline ring at one X plus a straight extrusion is only
    # right where the section doesn't change; it is constant over 16 to 46.
    return text.cut(inner)


KEEPOUT_MARGIN = 1.0


def keepout_zone():
    """The region reserved for the mark: its span in X and its height in Z, plus a
    margin, on the +Y side of the axis. Nothing but plain hull may be in it."""
    h = MARK_HEIGHT / 2 + KEEPOUT_MARGIN
    return cq.Solid.makeBox(MARK_X1 - MARK_X0 + 2 * KEEPOUT_MARGIN, 25.0, 2 * h,
                            pnt=V(MARK_X0 - KEEPOUT_MARGIN, 5.0, -h))


def stamp(part, label, end_x, hull_r):
    """Return part with label engraved into the hull.

    No clean() after the cut: it merges faces elsewhere on the part, such as the
    split flat bottoms of the tagline grooves, whose centre lines edge following
    needs."""
    return part.cut(_letters(label, end_x, hull_r))


def is_mark_face(bb, t_c):
    """True for a face of the engraving, by its bounding box and polar angle."""
    return (MARK_X0 - 0.1 < bb.xmin and bb.xmax < MARK_X1 + 0.1 and bb.xlen < MARK_X1 - MARK_X0
            and (t_c < 12 or t_c > 348) and bb.ylen < 1.0 and bb.zlen < MARK_HEIGHT + 0.5)
