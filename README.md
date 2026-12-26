# Subby

![Subby Full from the starboard bow: a submarine with a drafted conning tower and periscope, four portholes, a dive plane, the name SUBBY engraved low on the hull and a three-blade propeller at the stern](images/subby_full.png)

**A benchmark part for 4-axis (XYZA) CNC machining.** Subby is a small submarine, like a benchy but for a rotary axis. Each feature tests one behaviour of the machine and its CAM, and most can be checked with calipers, so results can be compared between machines, materials and software versions.

It was designed with and for [OpenChuckCAM](https://github.com/OpenChuckCAM/OpenChuckCAM), but the STEP files work with any CAM.

> **Status: proposed design, not yet cut.** The models are complete. The OpenChuckCAM reference project is still being proven, and the G-code from it has open issues (see [Status](#status)). Generated G-code is yours to verify before running it on a machine.

## The two versions

| | Subby Lite | Subby Full |
| --- | --- | --- |
| Size | 60 mm long, 28.5 x 24.5 mm body | 70 mm long, 28.5 x 24.5 mm body, 35 mm across the dive planes |
| Stock | Ø32 round bar | Ø44 round bar |
| Features | Hull, rope band, keel flat, portholes | Adds conning tower and fairing, periscope, dive planes, propeller, name and tagline |
| Use it for | A first test of simultaneous XYZA motion | The full set |

![Subby Lite from the starboard bow: the same lobed hull, rope band and portholes, with no tower, dive planes or propeller](images/subby_lite.png)

## What each feature tests

| Feature | What it tests |
| --- | --- |
| Hull, lobed section with concave dips | Simultaneous XYZA motion, A smoothing and reversals, concave gouge protection |
| Rope band, helical groove on the stern | X and A synchronisation on a steep slope |
| Keel flat | A measuring datum and A zero |
| Portholes, 4 to starboard and 1 to port | Radial drilling, X and A position, mirroring |
| Conning tower and R2.5 fairing | Drafted walls, floors and a tight concave blend |
| Propeller, three right-hand twisted blades | Swarf on ruled flanks, handedness |
| Dive planes, 1 mm thick | Thin walls and chatter |
| Periscope, Ø2 | A slender feature under tool pressure |
| Name, engraved | Fine detail, curve following, mirroring |
| Tagline, "part of OpenChuckCAM" engraved in single-stroke text on the port side | Single-line V engraving at constant depth on a curved surface |

A reversed A direction shows up at once: the propeller's twist flips, the odd porthole moves to the other side, and the name and tagline are mirrored.

### Views of Subby Full

![Subby Full side profile from starboard, bow to the right](images/subby_full_side.png)

| | |
| --- | --- |
| ![The port side from the stern quarter, with the tagline low on the hull](images/subby_full_port.png) | ![The stern: the three right-hand blades, the hub and the rope-band groove](images/subby_full_stern.png) |
| Port side, with the tagline and the single port porthole | Stern: propeller blades, hub and rope band |
| ![Close-up of the name SUBBY engraved on the starboard side](images/subby_full_name.png) | ![Close-up of "part of OpenChuckCAM" in single-stroke text on the port side](images/subby_full_tagline.png) |
| The name, engraved 0.15 mm deep | The tagline, single-stroke V grooves 0.2 mm deep |

The full design, dimensions, operations and a results sheet to fill in after a cut are in **[SPEC.md](SPEC.md)**.

## Files

| Path | What it is |
| --- | --- |
| `models/subby_full.step`, `models/subby_lite.step` | The canonical models, exact B-rep |
| `models/subby_*.stl` | Tessellated previews (0.01 mm) |
| `models/subby_*.ids.json` | Each feature's face and edge IDs, in OpenChuckCAM's importer numbering |
| `subby_cq.py` | The CadQuery source that builds all of the above |
| `check_mesh.py` | Checks that every face tessellates as OpenChuckCAM's importer does |
| `check_surface.py` | Measures the hull against its formula (slow: about 40 minutes) |
| `build_step_project.py`, `openchuck_project.py` | Build the OpenChuckCAM reference project with `openchuck-cli` |
| `SPEC.md` | The design specification and results sheet |
| `CHANGELOG.md`, `CONTRIBUTING.md` | What changed in each release, and the rules for keeping it |
| `version_mark.py`, `check_keepout.py` | The engraved version, and the check that keeps its area clear |

## Rebuilding the models

CadQuery needs Python 3.12 (its OpenCASCADE wheels lag the newest Python).

```bash
uv venv --python 3.12 .venv
```

```bash
uv pip install --python .venv -r requirements.txt
```

```bash
.venv/bin/python subby_cq.py full lite
```

On Windows the interpreter is `.venv\Scripts\python.exe`. A build takes one to three minutes per version. `--lines` builds the tagline as lines on the hull instead of grooves, and `--out FOLDER` writes the files somewhere other than `models/`; see the tagline notes in [SPEC.md](SPEC.md).

## Building the OpenChuckCAM reference project

You need `openchuck-cli` 0.55.0 or later and OpenChuckCAM's sample tool library (`testdata/tools/library` in its repository).

```bash
python build_step_project.py <path to openchuck-cli> <path to tool library> project
```

This makes one project with a setup for each version, in oak on the Makera Z1 profile. The operations are roughing, simultaneous finishing of the hull, the keel flat, radial drilling of the portholes and, for Full, the tower, name, tagline, propeller (swarf on the flanks), dive planes and periscope. Cutting values are plausible starting points, not recommendations.

## Status

- **Facing Subby's STEP model is refused.** OpenChuckCAM can face STEP parts since [OpenChuckCAM/OpenChuckCAM#800](https://github.com/OpenChuckCAM/OpenChuckCAM/issues/800), but nightly 0.94.0 still refuses both versions of Subby, because it can't bound one of the curved faces (face 17). Until that's fixed, cut and face the bar to length so it ends flush with the hub: 105.96 mm for Full, 95.96 mm for Lite, with 20 mm in the chuck.
- **Simulation:** on nightly 0.94.0, Full's roughing, tower and fairing, propeller and periscope simulate with no problems, with exact contact turned off for the propeller tips. The rapid moves that removed material in earlier builds are fixed ([OpenChuckCAM/OpenChuckCAM#801](https://github.com/OpenChuckCAM/OpenChuckCAM/issues/801)). Full's other operations, and all of Lite, haven't been simulated on that build.
- **The name** is modelled into the part until OpenChuckCAM can engrave typed text ([OpenChuckCAM/OpenChuckCAM#749](https://github.com/OpenChuckCAM/OpenChuckCAM/issues/749)).
- The whole reference project hasn't yet run cleanly end to end, and no part has been cut.

## Licence

- **Designs** (everything in `models/` and `images/`, `SPEC.md` and this README) are licensed under [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt). You may cut, share and adapt Subby, including commercially, if you credit "Subby by OpenChuckCAM" and share adapted designs under the same licence.
- **Code** (`*.py`) is licensed under [AGPL-3.0-or-later](LICENSES/AGPL-3.0-or-later.txt), like OpenChuckCAM.

`REUSE.toml` records which licence applies to each file.
