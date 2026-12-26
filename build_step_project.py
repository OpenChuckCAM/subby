#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Build the Subby reference project from the STEP parts with an openchuck-cli.

The CLI makes the project, machine, models, setups and tools. It has no command
for selections or operations, so this writes those files in the project's own
format. Selections use the face and edge IDs that subby_cq.py wrote beside each
STEP file, which are the importer's numbering.

    python build_step_project.py <openchuck-cli> <tool library folder> [project folder]

SUBBY_SETUPS (full,lite), SUBBY_SKIP (operation names) and SUBBY_NO_VALIDATE
narrow or speed up a run while testing; SUBBY_MODELS reads the models from
another folder, such as one written by `subby_cq.py --out`.
"""
import json
import os
import re
import shutil
import sys
from pathlib import Path

from openchuck_project import (HERE, ORDER, SCHEMA, cli, import_model, model_hash, setup_id,
                               stable_id, tool_ids, write_operation)

RPM = 12000.0
ROUGH = dict(feed=720.0, plunge_feed=150.0, stepover=2.4, stepdown=1.5, stock_to_leave=0.3,
             tolerance=0.05)
FACE = dict(feed=720.0, plunge_feed=150.0, stepover=2.4, stepdown=1.5, tolerance=0.05, shape="end")
BALL = dict(feed=480.0, plunge_feed=150.0, tolerance=0.01)
HULL = dict(BALL, stepover=0.4, max_angle_step=2.0, max_tilt=10.0)
FINE = dict(BALL, stepover=0.3)
KEEL = dict(feed=720.0, plunge_feed=150.0, stepover=2.4, tolerance=0.01, angles="180")
DRILL = dict(feed=120.0, plunge_feed=120.0, peck_depth=1.0)
FLANK = dict(feed=360.0, plunge_feed=100.0, tolerance=0.01)
# The tip rounds off 0.5 past the end of the flank, so without this it cuts 0.49 into
# the hub. Held back by its radius, it leaves that strip at the blade's root.
# The flank's twist makes the straight tool cut about 0.1 too deep at the blade's
# tip, so 0.03 is left on.
SWARF = dict(FLANK, tip_extension=-0.5, stock_to_leave=0.03)
NAME = dict(feed=240.0, plunge_feed=100.0, stepover=0.1, tolerance=0.01, mode="engrave",
            line_width=0.18)
# Edge following puts the tip a depth below the edge. A grooved model's edges
# are the centre lines of the groove bottoms, already 0.2 deep, and the depth
# must be above zero, so the tip runs 0.001 below them; a model with the
# tagline as lines on the hull is cut the full 0.2.
TAGLINE = dict(feed=240.0, plunge_feed=100.0, stepover=0.1, tolerance=0.01, mode="engrave",
               depth=0.001)
TAGLINE_LINES = dict(TAGLINE, depth=0.2)


def write_set(project, set_id, order, name, model, key, members, keep_tangent=False):
    model_id, hashed = model
    body = [
        f"schema = {SCHEMA}",
        f'id = "{set_id}"',
        f'order = "{ORDER[order]}"',
        f'name = "{name}"',
        f'model = "{model_id}"',
        f'model_hash = "{hashed}"',
        "descriptors = []",
        *(["keep_tangent_edges = true"] if keep_tangent else []),
        "",
        "[target]",
        f"{key} = [",
        *[f"    {i}," for i in members],
        "]",
        "",
    ]
    folder = project / "selections"
    folder.mkdir(exist_ok=True)
    (folder / f"{set_id}.toml").write_text("\n".join(body), encoding="utf-8", newline="\n")


def add_sets(project, prefix, model, ids_file):
    found = json.loads(ids_file.read_text(encoding="utf-8"))
    ids = {}
    for order, (kind, members) in enumerate(found.items()):
        set_id = stable_id(prefix, "step set", kind)
        key = "edges" if kind in ("name outlines", "tagline strokes") else "faces"
        # A groove's centre line lies between the two halves of its flat
        # bottom, which meet without a turn: only kept with tangent edges.
        write_set(project, set_id, order, f"{prefix} {kind}", model, key, members,
                  keep_tangent=kind == "tagline strokes")
        ids[kind] = set_id
    print(prefix, {k: len(v) for k, v in found.items()})
    return ids


def main():
    exe, library = Path(sys.argv[1]), Path(sys.argv[2])
    project = Path(sys.argv[3]) if len(sys.argv) > 3 else HERE / "project_step"
    wanted = os.environ.get("SUBBY_SETUPS", "full,lite").split(",")
    skip = os.environ.get("SUBBY_SKIP", "").split(",")
    if project.exists():
        shutil.rmtree(project)
    cli(exe, "new", project, "--name", "Subby reference (STEP)")
    cli(exe, "machine", project, "makera-z1")
    folder = Path(os.environ.get("SUBBY_MODELS", HERE / "models"))
    models = {v: import_model(exe, project, folder / f"subby_{v}.step") for v in wanted}
    for tool in ("6 mm flat", "3 mm ball", "60 degree V", "Tapered ball r0.5 5 deg", "3 mm drill"):
        cli(exe, "tool", project, tool, "--add", "--library", library)

    # A setup's frame starts at the machine's rotary reference point, so the
    # stock starts at X 0 and the part is offset along it; G54 X0 stays at the
    # model's X 0, 16 mm from the jaws. The tab joins the held stock to the
    # nose's flat. 0.55.0's Facing refuses a STEP part (it checks completion only on
    # exact mesh triangles), so the bar is cut to length: it ends flush with the
    # hub's end flat, at model X 69.956 (Full) or 59.956 (Lite).
    #
    # Newer builds read the stock's and tab's X from the work zero, 0.55.0 from the
    # rotary reference point. With the work zero at 0 the two are the same, so it is
    # moved to the part afterwards, which leaves the stock and the tab where they are.
    stock = {"full": "cylinder=44,105.956,0", "lite": "cylinder=32,95.956,0"}
    names = {"full": "Subby Full", "lite": "Subby Lite"}
    for v in wanted:
        cli(exe, "setup", project, "--new", names[v], "--part", models[v], "--stock", stock[v],
            "--material", "oak", "--part-offset", "36", "--work-x", "0", "--held-start", "20",
            "--tab", "frustum=20,16.5,18,6")
        cli(exe, "setup", project, names[v], "--work-x", "36")

    tools = tool_ids(project)
    flat, ball, vee = tools["6 mm flat"], tools["3 mm ball"], tools["60 degree V"]
    taper, drill = tools["Tapered ball r0.5 5 deg"], tools["3 mm drill"]
    for v in wanted:
        prefix = names[v].split()[-1]
        sets = add_sets(project, prefix, model_hash(project, models[v]), folder / f"subby_{v}.ids.json")
        s = setup_id(project, names[v])
        steps = [
            ("Rough", "rotary_roughing", flat, [], ROUGH, RPM),
            ("Hull", "simultaneous_finishing", ball, ["hull"], HULL, RPM),
            ("Keel flat", "indexed_finishing", flat, ["keel"], KEEL, RPM),
            ("Portholes", "radial_drilling", drill, [], DRILL, 6000.0),
        ]
        if v == "full":
            steps += [
                ("Tower and fairing", "axial_finishing", ball, ["tower"], FINE, RPM),
                ("Name", "edge_following", vee, ["name outlines"], NAME, RPM),
                ("Tagline", "edge_following", vee, ["tagline strokes"],
                 TAGLINE if "tagline" in sets else TAGLINE_LINES, RPM),
                ("Propeller flanks", "swarf", taper, ["propeller flanks"], SWARF, RPM),
                ("Propeller tips", "simultaneous_finishing", ball, ["propeller tips"], HULL, RPM),
                ("Dive planes", "simultaneous_finishing", ball, ["planes"], HULL, RPM),
                ("Periscope", "axial_finishing", taper, ["periscope"],
                 dict(FLANK, stepover=0.15), RPM),
            ]
        for order, (name, strategy, tool, picked, parameters, rpm) in enumerate(steps):
            if name in skip:
                continue
            write_operation(project, stable_id(prefix, "step op", name), order, name, s, strategy,
                            tool, [sets[k] for k in picked], parameters, spindle=rpm)

    if not os.environ.get("SUBBY_NO_VALIDATE"):
        cli(exe, "validate", project)
        cli(exe, "report", project)


if __name__ == "__main__":
    main()
