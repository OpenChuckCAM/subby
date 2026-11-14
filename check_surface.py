# SPDX-License-Identifier: AGPL-3.0-or-later
"""Measure how far a Subby STEP file's hull is from the formula it was made from.

Casts rays from the rotary axis at sample stations and angles away from the
features, and reports the radial error of the first hit.

    python check_surface.py full|lite
"""
import math
import sys
from pathlib import Path

import cadquery as cq
from OCP.BRepIntCurveSurface import BRepIntCurveSurface_Inter
from OCP.gp import gp_Dir, gp_Lin, gp_Pnt

import subby_cq as s

HERE = Path(__file__).resolve().parent


def radial_hit(shape, x, t):
    """The largest radius at which the ray from the axis at (x, t) meets the shape."""
    hit = BRepIntCurveSurface_Inter()
    hit.Init(shape.wrapped, gp_Lin(gp_Pnt(x, 0, 0), gp_Dir(0, math.cos(t), math.sin(t))), 1e-7)
    best = None
    while hit.More():
        p = hit.Pnt()
        r = math.hypot(p.Y(), p.Z())
        if hit.W() > 0 and (best is None or r > best):
            best = r
        hit.Next()
    return best


def main(version):
    end_x = 70.0 if version == "full" else 60.0
    shape = cq.importers.importStep(str(HERE / "models" / f"subby_{version}.step")).val()
    worst, where, n = 0.0, None, 0
    errors = []
    xs = [0.6, 1, 2, 4, 8, 12, 15, 17, 19, 41, 45, 46.3, 47, 50, 53, 56, 57.9, 59, 66, end_x - 1.5]
    for x in xs:
        for k in range(72):
            t = 2 * math.pi * k / 72
            deg = math.degrees(t)
            if 46.3 < x < 58:  # the rope band
                continue
            if 17 <= x <= 44 and 60 < deg < 120 and version == "full":  # tower
                continue
            if 58.5 < x < 67.5 and version == "full":  # blades
                continue
            if 20 <= x <= 40 and 240 < deg < 300:  # keel
                continue
            if any(abs(x - hx) < 2 and abs(deg - ht) < 12 for hx, ht in s.HOLES):
                continue
            if 22 < x < 46 and 290 < deg < 340 and version == "full":  # name
                continue
            r = radial_hit(shape, x, t)
            if r is None:
                continue
            err = r - s.hull_r(x, t, end_x)
            n += 1
            errors.append(abs(err))
            if abs(err) > abs(worst):
                worst, where = err, (x, round(deg, 1))
    bb = shape.BoundingBox(tolerance=1e-4)
    errors.sort()
    print(f"{version}: {n} rays, worst radial error {worst:+.4f} mm at X, theta {where}; "
          f"median {errors[len(errors) // 2]:.4f}, 99th percentile {errors[int(len(errors) * 0.99)]:.4f}")
    print(f"  tight bounds: X {bb.xmin:.3f} to {bb.xmax:.3f}, Y {bb.ymin:.3f} to {bb.ymax:.3f}, "
          f"Z {bb.zmin:.3f} to {bb.zmax:.3f}")


if __name__ == "__main__":
    for v in sys.argv[1:] or ["full", "lite"]:
        main(v)
