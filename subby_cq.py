# SPDX-License-Identifier: AGPL-3.0-or-later
"""Subby, a 4th-axis benchy test piece, as STEP (CadQuery).

X runs along the rotary axis from the nose, away from the chuck. The polar angle
theta runs from +Y towards +Z, so theta 90 faces up at A 0. Millimetres. The
retaining tab belongs to the setup, not to this model.

    python subby_cq.py [full|lite ...]

writes models/subby_<version>.step, a preview models/subby_<version>.stl and
models/subby_<version>.ids.json: the face and edge IDs of each feature, numbered as
OpenChuckCAM's importer numbers them (TopExp order of the file as read back).
"""
import json
import math
import os
import sys
from pathlib import Path

import cadquery as cq
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
from OCP.TopExp import TopExp
from OCP.TopTools import TopTools_IndexedDataMapOfShapeListOfShape, TopTools_IndexedMapOfShape

from version_mark import is_mark_face, stamp

HERE = Path(__file__).resolve().parent
MODELS = HERE / "models"
V = cq.Vector

# ---------------------------------------------------------------- hull


def profile(x, end_x):
    if x < 16:
        return 12 * math.sqrt(max(0.0, 1 - ((16 - x) / 16) ** 2))
    if x <= 46:
        return 12.0
    if x <= 58:
        u = (x - 46) / 12
        return 12 - 7 * (3 * u * u - 2 * u ** 3)
    if x <= end_x - 2:
        return 5.0
    return 5 * math.sqrt(max(0.0, 1 - ((x - (end_x - 2)) / 2) ** 2))


def section_scale(x, end_x):
    if x < 16:
        return profile(x, end_x) / 12
    if x <= 46:
        return 1.0
    if x <= 58:
        return (profile(x, end_x) - 5) / 7
    return 0.0


def section(t):
    return math.cos(2 * t) + 1.25 * math.cos(4 * t)


def hull_r(x, t, end_x, offset=0.0):
    return profile(x, end_x) + section_scale(x, end_x) * section(t) + offset


def ring(x, end_x, offset=0.0, n=120):
    pts = []
    for k in range(n):
        t = 2 * math.pi * k / n
        r = hull_r(x, t, end_x, offset)
        pts.append(V(x, r * math.cos(t), r * math.sin(t)))
    return cq.Wire.assembleEdges([cq.Edge.makeSpline(pts, periodic=True)])


def hull(end_x):
    """The hull in pieces: one large lofted face is too much for the importer's
    tessellation, and an exact prism and cylinder are better than a loft."""
    nose = [0.5] + [16 * (1 - math.cos(math.radians(a / 2))) for a in range(30, 181, 5)]
    stern = [46 + 0.5 * i for i in range(0, 25)]
    dome = [end_x - 2] + [end_x - 2 + 2 * math.sin(math.radians(a)) for a in (20, 40, 55, 68, 78)]
    pieces = [
        cq.Solid.makeLoft([ring(x, end_x) for x in nose], False),
        cq.Solid.extrudeLinear(cq.Face.makeFromWires(ring(16.0, end_x)), V(30, 0, 0)),
        cq.Solid.makeLoft([ring(x, end_x) for x in stern], False),
        cq.Solid.makeCylinder(5, end_x - 2 - 58, pnt=V(58, 0, 0), dir=V(1, 0, 0)),
        cq.Solid.makeLoft([cq.Wire.makeCircle(profile(x, end_x), V(x, 0, 0), V(1, 0, 0))
                           for x in dome], False),
    ]
    return pieces[0].fuse(*pieces[1:]).clean()


# ---------------------------------------------------------------- features


def radial(t_deg):
    t = math.radians(t_deg)
    return V(0, math.cos(t), math.sin(t))


KEEL_Z = -11.25  # about 6.4 wide, wider than the 6 mm flat that finishes it


def keel_cut():
    return cq.Solid.makeBox(20, 20, 10, pnt=V(20, -10, KEEL_Z - 10))


def rope_band(end_x):
    """Right-hand helical groove on the stern: pitch 6, section R2, 1 deep."""
    pts = []
    for deg in range(30, 691, 5):
        t = math.radians(deg)
        x = 46 + 6 * deg / 360
        r = hull_r(x, t, end_x) + 1
        pts.append(V(x, r * math.cos(t), r * math.sin(t)))
    path = cq.Wire.assembleEdges([cq.Edge.makeSpline(pts)])
    start = path.startPoint()
    tangent = path.tangentAt(0)
    circle = cq.Wire.makeCircle(2, start, tangent)
    pipe = cq.Solid.sweep(circle, [], path, True, True)
    caps = [cq.Solid.makeSphere(2, path.startPoint()), cq.Solid.makeSphere(2, path.endPoint())]
    return pipe.fuse(*caps).clean()


HOLES = [(20, 45), (28, 45), (36, 45), (44, 45), (32, 135)]


def portholes(end_x):
    cuts = []
    for x, t in HOLES:
        n = radial(t)
        r = hull_r(x, math.radians(t), end_x)
        cuts.append(cq.Solid.makeCylinder(1.5, 8, pnt=V(x, 0, 0) + n * (r - 3), dir=n))
    return cuts


TOWER_TOP = 16.0


def tower():
    lift = 7.0
    grow = 2 * lift * math.tan(math.radians(10))
    return (cq.Workplane("XY").workplane(offset=TOWER_TOP - lift).center(32, 0)
            .rect(14 + grow, 6 + grow).extrude(lift, taper=10).val())


def dive_planes():
    return [cq.Solid.makeBox(8, 5.5, 1, pnt=V(18, 12, -0.5)),
            cq.Solid.makeBox(8, 5.5, 1, pnt=V(18, -17.5, -0.5))]


def periscope():
    return cq.Solid.makeCone(1.375, 1.0, 5, pnt=V(34, 0, TOWER_TOP - 1), dir=V(0, 0, 1))


PITCH, BLADE_X0, BLADE_X1 = 44.0, 59.0, 67.0
BLADE_WIDTH = 360 * 2 / PITCH  # degrees: 2 mm along X


def blade(start_deg):
    """A blade between two helicoids, ruled along radial lines (right hand)."""
    half = math.radians(BLADE_WIDTH / 2)
    c = math.radians(start_deg)
    inner, outer = 4.5, 9.0
    p0 = (inner * math.cos(c - half), inner * math.sin(c - half))
    p1 = (outer * math.cos(c - half), outer * math.sin(c - half))
    pm = (outer * math.cos(c), outer * math.sin(c))
    p2 = (outer * math.cos(c + half), outer * math.sin(c + half))
    p3 = (inner * math.cos(c + half), inner * math.sin(c + half))
    twist = 360 * (BLADE_X1 - BLADE_X0) / PITCH
    sketch = (cq.Workplane("YZ", origin=(BLADE_X0, 0, 0))
              .moveTo(*p0).lineTo(*p1).threePointArc(pm, p2).lineTo(*p3).close())
    # A right-hand blade turns from +Y towards +Z as X grows, which is a positive
    # twist about the YZ workplane's normal (+X); measured, not assumed.
    return sketch.twistExtrude(BLADE_X1 - BLADE_X0, twist).val()


NAME_X, NAME_T, NAME_DEPTH = 34.0, -45.0, 0.15


def name_recess(end_x):
    n = radial(NAME_T)
    # The text runs towards the nose, so it reads upright on the +Y side with
    # the tower up.
    plane = cq.Plane(origin=V(NAME_X, 0, 0) + n * 8, xDir=V(-1, 0, 0), normal=n)
    letters = (cq.Workplane(plane).text("SUBBY", 4, 9, kind="bold", font="Arial",
                                         halign="center", valign="center").val())
    inner = cq.Solid.extrudeLinear(cq.Face.makeFromWires(ring(20.0, end_x, -NAME_DEPTH)), V(26, 0, 0))
    return letters.cut(inner)


def tower_fillet_edges(shape):
    picked = []
    for e in shape.Edges():
        bb = e.BoundingBox()
        c = e.Center()
        if 21 < bb.xmin and bb.xmax < 43 and bb.zmin > 10 and bb.zmax < 13.6 and abs(c.y) < 7:
            picked.append(e)
    return picked


def build(version):
    end_x = 70.0 if version == "full" else 60.0
    part = hull(end_x)
    if version == "full":
        part = part.fuse(tower()).clean()
        part = part.fillet(2.5, tower_fillet_edges(part))
        part = part.fuse(periscope(), *dive_planes(), *[blade(a) for a in (0, 120, 240)]).clean()
    cuts = [keel_cut(), rope_band(end_x), *portholes(end_x)]
    if version == "full":
        cuts.append(name_recess(end_x))
    part = part.cut(*cuts).clean()
    return part, end_x


# ---------------------------------------------------------------- ids


def read_step(path):
    reader = STEPControl_Reader()
    reader.ReadFile(str(path))
    reader.TransferRoots()
    return reader.OneShape()


def classify_face(face, end_x):
    bb = face.BoundingBox()
    c = face.Center()
    kind = face.geomType()
    r_c = math.hypot(c.y, c.z)
    if is_mark_face(bb, math.degrees(math.atan2(c.z, c.y)) % 360):
        return "version"
    if bb.xmin >= BLADE_X0 - 0.05 and bb.xmax <= BLADE_X1 + 0.05 and bb.xlen < 8.5 and r_c > 5.05:
        tip = abs(r_c - 9.0) < 0.6 and kind != "PLANE"
        end = kind == "PLANE"
        return "propeller tips" if tip or end else "propeller flanks"
    if bb.xmin >= 17.9 and bb.xmax <= 26.1 and bb.zlen <= 1.01 and min(abs(bb.ymin), abs(bb.ymax)) >= 11.9:
        return "planes"
    if bb.xmin >= 17.9 and bb.xmax <= 26.1 and abs(bb.zmin + 0.5) < 1e-3 and abs(bb.zmax - 0.5) < 1e-3:
        return "planes"
    if bb.xlen < 3 and bb.ylen < 3 and abs(c.x - 34) < 1.5 and bb.zmin > TOWER_TOP - 1.01:
        return "periscope"
    if 20 < bb.xmin and bb.xmax < 44 and bb.zmin > 8 and bb.ylen < 14:
        return "tower"
    if 19.9 < bb.xmin and bb.xmax < 40.1 and bb.zmax < -10.5:
        return "keel"
    for x, t in HOLES:
        n = radial(t)
        lateral = (c - V(x, 0, 0)) - n * (c - V(x, 0, 0)).dot(n)
        along = (c - V(x, 0, 0)).dot(n)
        if lateral.Length < 1.6 and bb.xlen < 3.2 and 0 < along < 11.5:
            return "holes"
    t_c = math.degrees(math.atan2(c.z, c.y)) % 360
    if 22 < bb.xmin and bb.xmax < 46 and 290 < t_c < 340 and bb.xlen < 6:
        return "name"
    return "hull"


def ids(path, end_x):
    shape = read_step(path)
    faces, edges = TopTools_IndexedMapOfShape(), TopTools_IndexedMapOfShape()
    TopExp.MapShapes_s(shape, TopAbs_FACE, faces)
    TopExp.MapShapes_s(shape, TopAbs_EDGE, edges)
    kinds = {}
    by_index = {}
    for i in range(1, faces.Extent() + 1):
        kind = classify_face(cq.Face(faces.FindKey(i)), end_x)
        kinds.setdefault(kind, []).append(i - 1)
        by_index[i - 1] = kind
    # The name's outlines: edges between a letter face and the hull.
    owners = TopTools_IndexedDataMapOfShapeListOfShape()
    TopExp.MapShapesAndAncestors_s(shape, TopAbs_EDGE, TopAbs_FACE, owners)
    outline = []
    for i in range(1, owners.Extent() + 1):
        edge = owners.FindKey(i)
        around = {by_index[faces.FindIndex(f) - 1] for f in owners.FindFromIndex(i)}
        if around == {"name", "hull"}:
            outline.append(edges.FindIndex(edge) - 1)
    if outline:
        kinds["name outlines"] = sorted(outline)
    return {k: sorted(v) for k, v in sorted(kinds.items())}, faces.Extent(), edges.Extent()


def main(versions):
    for version in versions:
        part, end_x = build(version)
        label = os.environ.get("SUBBY_VERSION")  # a release build engraves its version
        if label:
            part = stamp(part, label, end_x, hull_r)
        MODELS.mkdir(exist_ok=True)
        step = MODELS / f"subby_{version}.step"
        cq.exporters.export(part, str(step))
        cq.exporters.export(part, str(MODELS / f"subby_{version}.stl"), tolerance=0.01,
                            angularTolerance=0.1)
        found, n_faces, n_edges = ids(step, end_x)
        (MODELS / f"subby_{version}.ids.json").write_text(json.dumps(found, indent=1), encoding="utf-8")
        bb = part.BoundingBox()
        print(f"{version}: valid {part.isValid()}, volume {part.Volume():.1f} mm3, "
              f"X {bb.xmin:.3f} to {bb.xmax:.3f}, Y {bb.ymin:.3f} to {bb.ymax:.3f}, "
              f"Z {bb.zmin:.3f} to {bb.zmax:.3f}; {n_faces} faces, {n_edges} edges")
        print("  ", {k: len(v) for k, v in found.items()})


if __name__ == "__main__":
    main(sys.argv[1:] or ["full", "lite"])
