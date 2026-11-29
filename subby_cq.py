# SPDX-License-Identifier: AGPL-3.0-or-later
"""Subby, a 4th-axis benchy test piece, as STEP (CadQuery).

X runs along the rotary axis from the nose, away from the chuck. The polar angle
theta runs from +Y towards +Z, so theta 90 faces up at A 0. Millimetres. The
retaining tab belongs to the setup, not to this model.

    python subby_cq.py [full|lite ...] [--lines] [--out FOLDER]

writes models/subby_<version>.step, a preview models/subby_<version>.stl and
models/subby_<version>.ids.json: the face and edge IDs of each feature, numbered as
OpenChuckCAM's importer numbers them (TopExp order of the file as read back).
--lines draws Full's tagline as curves on the hull instead of cutting its
grooves; --out writes into FOLDER instead of models/.
"""
import json
import math
import os
import sys
from pathlib import Path

import cadquery as cq
from OCP.BRepBuilderAPI import BRepBuilderAPI_NurbsConvert
from OCP.BRepOffsetAPI import BRepOffsetAPI_NormalProjection
from OCP.BRep import BRep_Tool
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
from OCP.TopExp import TopExp
from OCP.TopoDS import TopoDS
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


# ---------------------------------------------------------------- tagline
# "part of OpenChuckCAM" in a single-stroke font, engraved as a 60 degree V
# groove along each stroke: what a V-bit leaves following the stroke at a fixed
# depth. Lower port side, the mirror of the name, reading forwards with the
# tower up (towards the stern seen from port).

TAG_TEXT, TAG_T, TAG_X0, TAG_X1, TAG_DEPTH = "part of OpenChuckCAM", 225.0, 17.0, 45.0, 0.2
TAG_HALF = math.radians(30)  # 60 degree V
TAG_FLAT = 0.1  # the library V-bit's flat tip
TAG_STYLE = "groove"  # or "lines": strokes drawn on the hull, cut only by the CAM

# Glyphs in cap heights: x-height 0.62, descender -0.3. A stroke is a list of
# segments, ("L", (u0, v0), (u1, v1)) or ("E", (cu, cv), ru, rv, a0, a1) for an
# elliptical arc from a0 to a1 degrees. Each glyph is (advance, strokes).
# Bowls and arches meet their stems at 45 degrees, never tangent to them: two
# grooves touching side by side leave slivers the importer can't tessellate.
_O = 0.31
_LOOP = ("E", (_O, _O), _O, _O, 0, 360)
GLYPHS = {
    " ": (0.45, []),
    "p": (0.53, [[("L", (0, 0.62), (0, -0.3))], [("E", (0.219, _O), _O, _O, 135, -135)]]),
    "a": (0.53, [[("E", (_O, _O), _O, _O, 45, 315)], [("L", (0.529, 0.62), (0.529, 0))]]),
    "r": (0.42, [[("L", (0, 0), (0, 0.62))], [("E", (0.212, 0.3), 0.3, 0.3, 135, 60)]]),
    "t": (0.45, [[("L", (0.2, 0.9), (0.2, 0.18)), ("E", (0.4, 0.18), 0.2, 0.18, 180, 300)],
                 [("L", (0, 0.62), (0.42, 0.62))]]),
    "o": (0.62, [[_LOOP]]),
    "f": (0.42, [[("L", (0.15, 0), (0.15, 0.8)), ("E", (0.35, 0.8), 0.2, 0.2, 180, 30)],
                 [("L", (0, 0.62), (0.4, 0.62))]]),
    "e": (0.62, [[("L", (0, _O), (0.62, _O)), ("E", (_O, _O), _O, _O, 0, 315)]]),
    "n": (0.51, [[("L", (0, 0), (0, 0.62))],
                 [("E", (0.212, 0.3), 0.3, 0.3, 135, 0), ("L", (0.512, 0.3), (0.512, 0))]]),
    "h": (0.51, [[("L", (0, 0), (0, 1))],
                 [("E", (0.212, 0.3), 0.3, 0.3, 135, 0), ("L", (0.512, 0.3), (0.512, 0))]]),
    "u": (0.51, [[("L", (0, 0.62), (0, 0.32)), ("E", (0.3, 0.32), 0.3, 0.3, 180, 315)],
                 [("L", (0.512, 0.62), (0.512, 0))]]),
    "c": (0.56, [[("E", (_O, _O), _O, _O, 40, 320)]]),
    "k": (0.5, [[("L", (0, 0), (0, 1))], [("L", (0, 0.22), (0.46, 0.62))],
                [("L", (0.16, 0.36), (0.5, 0))]]),
    "O": (0.8, [[("E", (0.4, 0.5), 0.4, 0.5, 0, 360)]]),
    "C": (0.75, [[("E", (0.4, 0.5), 0.4, 0.5, 45, 315)]]),
    "A": (0.76, [[("L", (0, 0), (0.38, 1)), ("L", (0.38, 1), (0.76, 0))],
                 [("L", (0.14, 0.36), (0.62, 0.36))]]),
    "M": (0.84, [[("L", (0, 0), (0, 1)), ("L", (0, 1), (0.42, 0.3)), ("L", (0.42, 0.3), (0.84, 1)),
                  ("L", (0.84, 1), (0.84, 0))]]),
}
TAG_GAP = 0.2


def tag_layout():
    """The text's strokes in cap heights, placed along the line, and its length."""
    strokes, u = [], 0.0
    for i, ch in enumerate(TAG_TEXT):
        advance, glyph = GLYPHS[ch]
        for stroke in glyph:
            placed = []
            for seg in stroke:
                if seg[0] == "L":
                    placed.append(("L", (seg[1][0] + u, seg[1][1]), (seg[2][0] + u, seg[2][1])))
                else:
                    placed.append(("E", (seg[1][0] + u, seg[1][1]), *seg[2:]))
            strokes.append(placed)
        u += advance + (TAG_GAP if i < len(TAG_TEXT) - 1 else 0)
    return strokes, u


def tag_points(seg):
    if seg[0] == "L":
        # Sampled, so the groove follows the curved hull at its depth rather
        # than cutting a chord.
        (u0, v0), (u1, v1) = seg[1], seg[2]
        return [(u0 + (u1 - u0) * i / 6, v0 + (v1 - v0) * i / 6) for i in range(7)]
    _, (cu, cv), ru, rv, a0, a1 = seg
    k = max(4, int(abs(a1 - a0) / 15))
    return [(cu + ru * math.cos(math.radians(a0 + (a1 - a0) * i / k)),
             cv + rv * math.sin(math.radians(a0 + (a1 - a0) * i / k))) for i in range(k + 1)]


def tag_runs(strokes):
    """Strokes split at their corners into smooth runs, each one sweep. Yields
    (run, starts the stroke, ends the stroke)."""
    def direction(a, b):
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        return ((b[0] - a[0]) / d, (b[1] - a[1]) / d)

    for stroke in strokes:
        runs = [[stroke[0]]]
        for seg in stroke[1:]:
            prev, here = tag_points(runs[-1][-1]), tag_points(seg)
            d0, d1 = direction(prev[-2], prev[-1]), direction(here[0], here[1])
            if d0[0] * d1[0] + d0[1] * d1[1] > math.cos(math.radians(20)):
                runs[-1].append(seg)
            else:
                runs.append([seg])
        for i, run in enumerate(runs):
            yield run, i == 0, i == len(runs) - 1


def tag_paths(end_x):
    """The tagline's runs as (path, aux, first, last): path along the bottom
    of the groove (TAG_DEPTH below the hull), aux 1 mm above it to set which
    way is out."""
    strokes, length = tag_layout()
    cap = (TAG_X1 - TAG_X0) / length
    r0 = hull_r(32.0, math.radians(TAG_T), end_x)

    def on_hull(u, v, lift):
        # u along X; v up the side (towards +Z), so theta falls as v grows.
        x = TAG_X0 + u * cap
        t = math.radians(TAG_T) - (v - 0.35) * cap / r0
        r = hull_r(x, t, end_x) - TAG_DEPTH + lift
        return V(x, r * math.cos(t), r * math.sin(t))

    def edge(pts, lift):
        p = [on_hull(u, v, lift) for u, v in pts]
        if (p[0] - p[-1]).Length < 1e-9:
            return cq.Edge.makeSpline(p[:-1], periodic=True)
        return cq.Edge.makeSpline(p)

    for run, first, last in tag_runs(strokes):
        pts = [tag_points(seg) for seg in run]
        yield (cq.Wire.assembleEdges([edge(q, 0) for q in pts]),
               cq.Wire.assembleEdges([edge(q, 1) for q in pts]),
               cq.Wire.assembleEdges([edge(q, TAG_DEPTH) for q in pts]), first, last)


def tagline(end_x):
    """The grooves, one sweep per stroke, with a half cone at each open end
    where the V-bit plunges and lifts. The section is the V-bit's: 60 degrees
    with a TAG_FLAT flat at the bottom, split down its middle so the groove
    keeps a centre line for edge following."""
    top = TAG_DEPTH + 0.3  # the groove reaches 0.3 above the surface
    half_flat = TAG_FLAT / 2
    wide = half_flat + top * math.tan(TAG_HALF)

    def frame(path, aux, at):
        p, tangent = path.positionAt(at), path.tangentAt(at)
        n = aux.positionAt(at) - p
        n = (n - tangent * n.dot(tangent)).normalized()
        return p, tangent, n, tangent.cross(n).normalized()

    cuts = []
    for path, aux, _, first, last in tag_paths(end_x):
        p, tangent, n, side = frame(path, aux, 0)
        section = cq.Wire.makePolygon([p, p + side * half_flat, p + n * top + side * wide,
                                       p + n * top - side * wide, p - side * half_flat], close=True)
        groove = cq.Solid.sweep(section, [], path, True, False, aux, "transformed")
        cuts.append(groove)
        if path.IsClosed():
            continue
        # The V-bit's plunge and lift: half a cone beyond each end of the stroke,
        # built from the end cap's own vertices so the two share the face
        # exactly. At a corner the previous run's end cone fills the corner.
        caps = [f for f in groove.Faces() if f.geomType() == "PLANE"]
        ends = [(path.startPoint(), -path.tangentAt(0))] if first else []
        ends += [(path.endPoint(), path.tangentAt(1))]
        for end, out in ends:
            cap_face = min(caps, key=lambda f: (f.Center() - end).Length)
            corners = sorted((V(*v.toTuple()) for v in cap_face.Vertices()),
                             key=lambda q: (q - end).Length)
            centre, bottom, tops = corners[0], corners[1], corners[3:]
            near = min(tops, key=lambda q: (q - bottom).Length)
            mid = (tops[0] + tops[1]) * 0.5
            half = cq.Face.makeFromWires(cq.Wire.makePolygon([centre, bottom, near, mid], close=True))
            cone = cq.Solid.revolve(half, 180, centre, mid)
            if (cone.Center() - centre).dot(out) < 0:
                cone = cq.Solid.revolve(half, -180, centre, mid)
            # As a B-spline: the hull meets an exact cone in edges too loose
            # (up to 0.009) for the importer's 0.01 tessellation.
            cuts.append(cq.Solid(BRepBuilderAPI_NurbsConvert(cone.wrapped, True).Shape()))
    return cuts


def tagline_lines(part, end_x):
    """The part with the tagline as curves lying on the hull, for edge
    following to cut: each stroke projected along the surface normal onto the
    mid-body face. They are free edges beside the solid, not edges of its
    faces: an open curve inside a face doesn't survive the STEP writer, and
    OpenChuckCAM 0.55.0 follows an edge with no faces like any other."""
    face = max((f for f in part.Faces() if f.geomType() == "EXTRUSION"),
               key=lambda f: f.Area())
    edges = []
    for _, _, on_surface, _, _ in tag_paths(end_x):
        projection = BRepOffsetAPI_NormalProjection(face.wrapped)
        projection.Add(on_surface.wrapped)
        projection.Build()
        edges += cq.Shape.cast(projection.Shape()).Edges()
    return cq.Compound.makeCompound([part, *edges])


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
    if version == "full" and TAG_STYLE == "lines":
        part = tagline_lines(part, end_x)
    elif version == "full":
        # One at a time: fused all at once, most of the flat-bottomed grooves
        # are lost.
        grooves = tagline(end_x)
        tool = grooves[0]
        for groove in grooves[1:]:
            tool = tool.fuse(groove)
        # clean() here merges faces into an invalid shape, so the cut stays as made.
        part = part.cut(tool)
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
    if 15 < bb.xmin and bb.xmax < 47 and 205 < t_c < 245 and bb.xlen < 4:
        # Lines leave the hull whole: what they close off is still hull.
        return "hull" if TAG_STYLE == "lines" else "tagline"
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
    # The name's outlines: edges between a letter face and the hull. The
    # tagline's strokes: the bottoms of its V grooves, where two walls meet at
    # the engraving depth.
    owners = TopTools_IndexedDataMapOfShapeListOfShape()
    TopExp.MapShapesAndAncestors_s(shape, TopAbs_EDGE, TopAbs_FACE, owners)
    outline, strokes = [], []
    for i in range(1, owners.Extent() + 1):
        edge = owners.FindKey(i)
        around = {by_index[faces.FindIndex(f) - 1] for f in owners.FindFromIndex(i)}
        if around == {"name", "hull"}:
            outline.append(edges.FindIndex(edge) - 1)
        elif BRep_Tool.Degenerated_s(TopoDS.Edge_s(edge)):
            continue
        elif TAG_STYLE == "lines" and not around:
            strokes.append(edges.FindIndex(edge) - 1)  # a free tagline curve
        elif TAG_STYLE != "lines" and around == {"tagline"}:
            # The centre line of a groove's flat: between two faces at the
            # engraving depth that meet without a turn.
            c = cq.Edge(edge).positionAt(0.5, "parameter")
            t = math.atan2(c.z, c.y)
            sides = [cq.Face(f).normalAt(c) for f in owners.FindFromIndex(i)]
            flat = len(sides) == 2 and sides[0].dot(sides[1]) > math.cos(math.radians(5))
            if flat and abs(hull_r(c.x, t, end_x) - math.hypot(c.y, c.z) - TAG_DEPTH) < 0.01:
                strokes.append(edges.FindIndex(edge) - 1)
    if outline:
        kinds["name outlines"] = sorted(outline)
    if strokes:
        kinds["tagline strokes"] = sorted(strokes)
    return {k: sorted(v) for k, v in sorted(kinds.items())}, faces.Extent(), edges.Extent()


def main(args):
    """[full|lite ...] [--lines] [--out FOLDER]"""
    global TAG_STYLE
    out = MODELS
    if "--out" in args:
        at = args.index("--out")
        out = Path(args[at + 1])
        args = args[:at] + args[at + 2:]
    if "--lines" in args:
        TAG_STYLE = "lines"
        args = [a for a in args if a != "--lines"]
    for version in args or ["full", "lite"]:
        part, end_x = build(version)
        label = os.environ.get("SUBBY_VERSION")  # a release build engraves its version
        if label:
            part = stamp(part, label, end_x, hull_r)
        out.mkdir(exist_ok=True)
        step = out / f"subby_{version}.step"
        cq.exporters.export(part, str(step))
        cq.exporters.export(part, str(out / f"subby_{version}.stl"), tolerance=0.01,
                            angularTolerance=0.1)
        found, n_faces, n_edges = ids(step, end_x)
        (out / f"subby_{version}.ids.json").write_text(json.dumps(found, indent=1), encoding="utf-8")
        bb = part.BoundingBox()
        print(f"{version}: valid {part.isValid()}, volume {part.Volume():.1f} mm3, "
              f"X {bb.xmin:.3f} to {bb.xmax:.3f}, Y {bb.ymin:.3f} to {bb.ymax:.3f}, "
              f"Z {bb.zmin:.3f} to {bb.zmax:.3f}; {n_faces} faces, {n_edges} edges")
        print("  ", {k: len(v) for k, v in found.items()})


if __name__ == "__main__":
    main(sys.argv[1:])
