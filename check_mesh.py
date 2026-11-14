# SPDX-License-Identifier: AGPL-3.0-or-later
"""List the faces of a STEP file that OpenCASCADE cannot tessellate the way
OpenChuckCAM's importer does (linear 0.01 mm, angular 0.1 rad).

    python check_mesh.py models/subby_lite.step
"""
import sys

import cadquery as cq
from OCP.BRep import BRep_Tool
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepTools import BRepTools
from OCP.TopAbs import TopAbs_FACE
from OCP.TopExp import TopExp
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from OCP.TopTools import TopTools_IndexedMapOfShape

from subby_cq import read_step

shape = read_step(sys.argv[1])
BRepTools.Clean_s(shape)
BRepMesh_IncrementalMesh(shape, 0.01, False, 0.1, False)
faces = TopTools_IndexedMapOfShape()
TopExp.MapShapes_s(shape, TopAbs_FACE, faces)
bad = 0
for i in range(1, faces.Extent() + 1):
    f = TopoDS.Face_s(faces.FindKey(i))
    tri = BRep_Tool.Triangulation_s(f, TopLoc_Location())
    face = cq.Face(f)
    if tri is None or tri.NbTriangles() == 0:
        bad += 1
        bb = face.BoundingBox()
        print(f"face {i - 1}: {face.geomType()}, area {face.Area():.4f}, "
              f"X {bb.xmin:.2f}..{bb.xmax:.2f} Y {bb.ymin:.2f}..{bb.ymax:.2f} Z {bb.zmin:.2f}..{bb.zmax:.2f}")
print(f"{faces.Extent()} faces, {bad} without a tessellation")
