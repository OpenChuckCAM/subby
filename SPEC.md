# Subby: a 4th-axis benchy test piece

Exported from the design document on 14 November 2026. Requirement IDs such as OP-05 and NFR-12 are OpenChuckCAM's ([requirements](https://github.com/OpenChuckCAM/OpenChuckCAM/blob/main/docs/requirements.md)).

## Purpose

Subby is a small submarine that shows, on one part, how well a 4-axis machine and its CAM cut. Each feature tests one thing, and most can be checked with calipers, so results can be compared between machines and software versions.

- **Subby Lite:** hull, portholes, rope band and keel flat. For a first test.
- **Subby Full:** adds the propeller, conning tower, fairing, dive planes, periscope, name and tagline.

This is a proposed design. The STEP model, made with CadQuery, and its source are in the OpenChuckCAM/subby repository, but it has not been cut, and its whole project has not yet been simulated on a current build. Generated G-code is the user's to verify before running on a machine (NFR-12).

## Part definition

Subby Full is 70 mm long, 28.5 mm wide and 24.5 mm high at the body, cut from a Ø44 round bar. Lite is 60 mm long, from Ø32. With an end Facing operation the bars are 110 and 100 mm long. OpenChuckCAM still refuses to face Subby's STEP model (see Reference project results), so for now they are cut and faced to 105.96 and 95.96 mm, so they end flush with the hub. All sizes are in millimetres.

**Axes.** X runs along the rotary axis from the nose (X 0), away from the chuck. The polar angle θ runs from +Y towards +Z, so θ 90° faces up at A 0 and carries the conning tower.

**Hull surface.** P(x) sets the size along the part, and s(x) fades the section to round at both ends:

```latex
r(x,\theta) = P(x) + s(x)\,(\cos 2\theta + 1.25\cos 4\theta)
```

| X range | Zone | P(x) | s(x) |
| --- | --- | --- | --- |
| 0 to 16 | Nose | 12 √(1 − ((16 − x) / 16)²) | P / 12 |
| 16 to 46 | Mid-body | 12 | 1 |
| 46 to 58 | Stern | 12 − 7 (3u² − 2u³), u = (x − 46) / 12 | (P − 5) / 7 |
| 58 to 68 | Propeller hub | 5 | 0 |
| 68 to 70 | Hub end | Rounded dome | 0 |

**Holding.** The chuck grips 20 mm of the bar, with its jaws 16 mm from X 0 (the air-cut procedure asks for at least 10). The nose ends in a flat of about Ø6 at X 0.5, so the part starts there. A frustum tab (OP-21) runs from Ø18 at the held stock (X −16) to Ø6 at that flat. The design assumes no tailstock.

**Machine fit.** In the project, the setup's frame starts at the rotary reference point, so the stock starts at X 0, the part is offset 36 mm and G54 X0 stays at the model's X 0. The 110 mm bar fits the Z1 profile's 180 mm of X from the rotary origin (its datum is unconfirmed, OI-60). The Z1's chuck holds the Ø44 bar (confirmed 6 Nov 2026), and the bar is inside the Ø80 safe cylinder. With each tool's stick-out, at least 48 mm remains between tool tip and axis at the top of Z, above the 40 mm safe Z.

## Features

Twelve features each test one behaviour, and the nose is part of the hull in Lite. The hull's concave dips are the core XYZA test, because they force the tool axis to turn back as the part rotates.

| Feature | In Lite | Where | Geometry | What it tests |
| --- | --- | --- | --- | --- |
| Hull | Yes | X 0 to 58 | Surface above. Dips at θ ±45° and ±135°; tightest concave radius 12.6; normal up to 27.6° from radial | XYZA motion, A smoothing and reversals (OP-05, OP-06, OP-15), concave gouge check (OP-12) |
| Rope band | Yes | X 46 to 58 | Helical groove on the stern, pitch 6, section R2, 1 deep, 3.46 wide | X and A synchronisation; X-slope up to 41° |
| Keel flat | Yes | X 20 to 40, θ −90° | Flat at Z −11.25, 1.0 deep, about 6.4 wide (wider than the 6 mm flat that finishes it) | Measuring datum, A zero |
| Portholes | Yes | θ 45° at X 20, 28, 36, 44; θ 135° at X 32 | Ø3 x 3 deep, radial; surface about 10° off square | Radial drilling (OP-10), X and A position, side-to-side asymmetry |
| Conning tower | No | X 24 to 40, θ 90° | Flat top at Z 16, 14 x 6 at the top, 10° draft | Floors and walls with a radial tool |
| Fairing | No | Tower base | Concave R2.5 blend, above the 3 mm ball's R1.5 | Tight concave blend |
| Propeller | No | X 59 to 67 | 3 blades, hub R5, tip R9, right-hand pitch 44, 2 thick along X | Twisted flanks: swarf on STEP (OP-07), hidden-surface passes on STL (OP-20); handedness |
| Dive planes | No | X 18 to 26, θ 0° and 180° | 1 thick, tips at Y ±17.5 | Thin walls (OI-66), hidden-surface passes (OP-20) |
| Periscope | No | X 34 on the tower | Ø2 top, 4 tall, up to Z 20 | Slender feature, tool pressure |
| Name | No | X 24 to 44, θ −45° | "SUBBY", 4 tall, 0.15 deep recess; 60° V on the outlines, 0.18 line width | Fine detail, curve following (OP-08), mirroring |
| Tagline | No | X 17 to 45, θ −135° | "part of OpenChuckCAM" in a single-stroke font, 1.78 cap height; 60° V groove 0.2 deep with a 0.1 flat bottom (0.33 wide), the section the library V-bit cuts, along each stroke, with the bit's cone at each end | Single-line engraving at constant depth on a curved surface, open and closed strokes, plunges and lifts, mirroring |
| Nose | Yes | X 0.5 to 3 | Nose from its Ø6 flat, normal nearly along X | Behaviour near the axis |

**Mirroring check.** A reversed A direction flips the propeller's twist, moves the odd porthole to the other side and mirrors the name and tagline.

**Tagline.** The model carries the finished grooves. Each groove's flat bottom is split down its middle, and `subby_full.ids.json` lists those centre lines as `tagline strokes`: the path the V-bit's tip follows. The reference project's Tagline operation follows them with edge following in `engrave` mode at a depth of 0.001 mm, since the depth is measured below the edge and must be above zero: the tip runs 0.001 below the modelled groove, a tenth of the 0.01 tolerance. The centre line lies between two faces that meet without a turn, so its edge set keeps tangent edges. The operation needs a stepover (0.1), like the name, because the 60° V has no cutting data for oak. On 0.55.0 it makes 99 chains (97 open, 2 closed) in 2,774 moves and removes 3 mm³. A run of Rough, the mid-body hull face only (exact contact off, to keep it under half an hour) and Tagline simulated with no overcut on the tagline; its one overcut, 0.114 mm, is on the hull above it, from the Hull pass. The full project wasn't simulated: its Hull operation, with exact contact on, ran for more than an hour without finishing.

**Tagline as lines.** `subby_cq.py --lines` builds the tagline instead as 40 curves lying on the hull, beside the solid, with no grooves; edge following cuts them the full 0.2 deep, in 30 chains and 1,464 moves on 0.55.0. That is how engraved text is normally cut, but 0.55.0 compares the cut with the model and reports every stroke as an overcut (up to 0.162 mm, 1,446 samples), so the grooved model is the one shipped until OpenChuckCAM can simulate an engraving as intended.

**Propeller clearances.** Each blade spans 81.8° of its 120°, so no blade hides another along the axis. The gap between blades is 7.4 at the hub, enough for the 3 mm tools.

## Tools and operations

Nightly 0.44.0 (`eaeba831d`) generated these operations from the STL parts. It estimates about 5.2 hours for Full and 1.75 hours for Lite, far above my first estimates of 70 and 35 minutes.

| # | Operation | Strategy | Tool | Full (min) | Lite (min) |
| --- | --- | --- | --- | --- | --- |
| 1 | Face the free end | `facing`, end | 6 mm flat (long flute on Full) | 13 | 8 |
| 2 | Rough the whole part | `rotary_roughing` | 6 mm flat | 70 | 25 |
| 3 | Finish hull and rope band | `simultaneous_finishing`, spiral | 3 mm ball, long flute | 124 | 72 |
| 4 | Finish keel flat | `indexed_finishing`, A 180 | 6 mm flat | Under 1 | Under 1 |
| 5 | Finish tower and fairing | `axial_finishing` | 3 mm ball, long flute | 14 |  |
| 6 | Engrave the name | `edge_following`, 9 outlines | 60° V, long flute | 2 |  |
| 6a | Engrave the tagline (STEP project only, not in this run) | `edge_following`, groove centre lines, 0.001 deep | 60° V, long flute |  |  |
| 7 | Finish propeller | `simultaneous_finishing` | 3 mm ball, long flute | 48 |  |
| 8 | Finish dive planes | `simultaneous_finishing` | 3 mm ball, long flute | 37 |  |
| 9 | Finish periscope | `axial_finishing` | Tapered ball r0.5, 5° | 4 |  |

All values use 12,000 rpm in oak, with the ball at 480 mm/min and 0.4 stepover on the hull. The machine's feed limits slow most moves, which is a large part of the time.

**Portholes aren't drilled.** Radial drilling refuses an STL ("add the part as a STEP file"), and OpenSCAD 2021.01 can't export STEP. The holes stay in the model as a gap in the program.

**STEP model.** The canonical file is now STEP, made with CadQuery from the same formulas, so the portholes are true cylinders and the blade flanks are ruled along radial lines. Its project drills the portholes and cuts the flanks with swarf. Five of Full's operations have been simulated on nightly 0.94.0 (see Reference project results). The table above is still the 0.44 STL run.

**Long-flute tools.** The nightly judges a finishing pass against the bar's full radius, including the stock in the chuck, so the library's 3 mm ball and 60° V are refused. I added 27 mm and 14 mm flute versions, which must be checked against real tools. Later commits on `main` change this check (OpenChuckCAM/OpenChuckCAM#551, OpenChuckCAM/OpenChuckCAM#554), so the library tools may work in the next nightly. Facing Full's Ø44 bar also needs a 25 mm flute 6 mm flat, because that end needs 22 mm.

## Results sheet

A run passes when every measured value is within its limit and the visual checks hold. The limits are proposals to adjust after the first cut, since none has been tried on a real part.

**Software checks,** before cutting. Reversals are calculated for the mid-body section and assume the strategy's taut-string rule removes any back-up smaller than twice `max_tilt`.

| Check | Expected | Result |
| --- | --- | --- |
| A reversals per turn at `max_tilt` 0 | 8 |  |
| A reversals per turn at `max_tilt` 5 | 8 |  |
| A reversals per turn at `max_tilt` 7 or more | 0 |  |
| Independent gouge check, operation 2 | No gouge beyond tolerance (0.01) |  |
| Output at 1, 2 and N threads (GC-07) | Byte-identical |  |

**Measured part,** with calipers.

| Measurement | Where | Nominal (mm) | Limit (mm) | In Lite | Measured (mm) |
| --- | --- | --- | --- | --- | --- |
| Beam | X 44, θ 0° to 180° | 28.50 | ±0.10 | Yes |  |
| Height | X 44, θ 90° to −90° | 24.50 | ±0.10 | Yes |  |
| Porthole spacing | X 20 to X 44 | 24.00 | ±0.10 | Yes |  |
| Porthole diameter | Any | 3.00 | ±0.10 | Yes |  |
| Rope band pitch | Along the top | 6.00 | ±0.10 | Yes |  |
| Tab shoulder to hub end | X 0.5 to X 70 (X 60 for Lite) | 69.50 (59.50) | ±0.15 | Yes |  |
| Keel to tower top | X 32 | 27.25 | ±0.10 | No |  |
| Dive plane span | Tip to tip | 35.00 | ±0.10 | No |  |
| Dive plane thickness | Middle of tip | 1.00 | ±0.10 | No |  |
| Blade thickness along X | Blade tip | 2.00 | ±0.20 | No |  |

**Visual checks,** Full only:

- [ ] Propeller is right-handed
- [ ] Odd porthole is at θ 135°
- [ ] Name reads forwards
- [ ] Tagline reads forwards on the port side, every stroke the same width
- [ ] Periscope is intact and straight
- [ ] No gouges or ridges along the hull dips or the fairing
- [ ] No chatter on the dive planes

Also record the machine, firmware, material, software version, cut time and the smallest clearly legible letter feature.

## Reference project results

**STEP project, nightly 0.94.0** (`bc7662f99`, 26 December 2026). Full's Rough, Tower and fairing, Propeller flanks, Propeller tips and Periscope simulate with no problems at the default 0.1 mm cell. Exact contact was turned off by hand for Propeller tips. Hull, Keel flat, Portholes, Name, Tagline and Dive planes, and all of Lite, have not been simulated on this build, and no G-code was exported.

| Check | Result | Status |
| --- | --- | --- |
| Rapid moves removing material | None | Pass (OpenChuckCAM/OpenChuckCAM#801 is closed) |
| Deepest overcut in simulation | 0.090 mm, at a blade tip; limit is one 0.1 mm cell | Pass, but the cell can't confirm the 0.01 tolerance |
| Propeller flanks | Tip held back 0.5 mm to clear the hub, 0.03 mm left on the flanks for their twist | Leaves a strip about 0.5 mm wide at each blade root |
| Facing the free end | Refused on Full and Lite: "face 17: bounding it needs more points than the work limit allows". Face 17 is a porthole face on Full and a hull face on Lite | **Fail**; cut the bar to length instead |

**STL project, nightly 0.44.0** (`eaeba831d`). This earlier run failed on rapids that remove material, since fixed. Two of its seven G-code files also fail the CLI's checks, which the owner judged expected behaviour. Don't run these programs. Only the Z1 post was run.

No results from either run have been checked against a cut part, LinuxCNC or the reversal predictions above.

| Check | Result | Status |
| --- | --- | --- |
| OpenSCAD models | Full 37,960 and Lite 23,932 triangles; closed, one piece, bounds as specified | Pass |
| Deepest overcut in simulation | Full 0.088 mm, Lite 0.051 mm; limit is one 0.1 mm cell | Pass, but the cell can't confirm the 0.01 tolerance |
| Rapid moves removing material | 7 on Full: Periscope 2 (0.016 and 0.001 mm³), Propeller 5 (rounds to 0.000 mm³) | **Fail**; fixed since (OpenChuckCAM/OpenChuckCAM#801) |
| `05-subby-full.nc` (hull) replay | Line 222859, `G92.4 A0 S0`: "rotary counter reset is not at a reached declared boundary", at A of about 63,762° | **Expected (owner)** |
| `07-subby-full.nc` (finishing) checks | 18 lines with F above the limit of 600 (F603 to F857), all in the Propeller; the one I inspected moves only Z and A | **Expected (owner)** |
| Other five G-code files | Replay matches the toolpath within 0.0009 mm and 0.0005° | Pass |
| Largest tilt, `max_tilt` 10 | Hull reports 103.1° on Full and 64.6° on Lite; Propeller 6.7° | To explain |
| Material left | Up to 2.47 mm in the undrilled portholes; the hull leaves up to 0.66 mm where the path can't follow | Expected for the holes; the rest to review |
| Uncut hidden areas | Hull 25 on Full and 3 on Lite; Propeller 33 | To review in the simulation |

## Open questions

The STEP route is the main decision, because it unlocks the portholes and swarf on the propeller. Item 2 is a possible OpenChuckCAM defect that needs triage.

1. **G-code failures.** Settled: not problems (owner, 14 Nov 2026). The `G92.4` reset ends each spiral so A doesn't build up, and the F limit follows the machine configuration. The CLI still reports both files as failing its checks.
2. **Tilt above** **`max_tilt`****.** A 103.1° tilt with `max_tilt` 10 looks at odds with OP-06. It may come from the hidden-surface passes, but that isn't confirmed. A low `max_hidden_lean` may keep them away from the portholes, and is untested.
3. **Rapids through material.** Settled: OpenChuckCAM/OpenChuckCAM#801 is fixed, and no rapid removes material in the operations simulated on nightly 0.94.0.
4. **STEP source.** Settled: the canonical file is now STEP, made with CadQuery from the same formulas. Radial drilling and swarf both need it, and OpenSCAD 2021.01 could only export meshes.
5. **Propeller flank error.** A true helicoid twists 16.6° along each flank. My estimate for a radial tool is ±0.24 mm with a 3 mm cylinder and ±0.08 mm with the tapered ball. On nightly 0.94.0, swarf with the tapered ball reports a twist of 9.5° along each ruling and an overcut of up to 0.095 mm with the tip held back 0.5 mm.
6. **Cycle time.** Recommendation: keep Full as the long, complete test and make Lite the under-an-hour check. For both, finish the hull at a 0.6 mm stepover instead of 0.4, which leaves a 0.03 mm scallop with the 3 mm ball, fine in oak. Turn off or limit the hull's hidden-surface passes, which only reach the porthole and groove walls. For Full, use a Ø42 bar instead of Ø44, since the periscope's top is at radius 20. My estimate is about a third off the hull's main passes and a tenth off roughing; the 0.55.0 run will measure it. From 0.55.0 the Z1's A is limited to 1800°/min (OpenChuckCAM/OpenChuckCAM#796), which lengthens A-bound moves.
7. **Name.** Covered by planned features, so no new issue: OpenChuckCAM/OpenChuckCAM#749 (typed text wrapped round the part, engraved by edge following or a V-bit) and OpenChuckCAM/OpenChuckCAM#734 (IMP-08, DXF and SVG curves). Until then the name is modelled into the part and engraved on its outlines, only 0.069 mm deep.
8. **Tab and tailstock.** Is a Ø6 neck stiff enough for the whole cantilevered part in oak? If not, widen the tab or support the hub end.
9. **Where it lives.** `subby/` now has its own repository, OpenChuckCAM/subby. Adding it to OpenChuckCAM as a reference job needs a decision record, a place under `testdata/`, and golden files if it uses the gates.
10. **Licence and name.** Settled: the designs (models, spec and images) are CC BY-SA 4.0, and the code is AGPL-3.0-or-later, like OpenChuckCAM. The name stays Subby.
