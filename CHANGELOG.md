<!--
SPDX-FileCopyrightText: 2026 Paul Hampson
SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Changelog

All notable changes to Subby's design, models and build are recorded here, newest first. The
format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the versions
follow [Semantic Versioning](https://semver.org/): a change that alters how the part is cut or
measured (a feature moved, resized, added or removed) is a major or minor version, a fix that
doesn't is a patch. The rules for keeping it are in [CONTRIBUTING.md](CONTRIBUTING.md).

## [Unreleased]

### Added

- Subby Full: "part of OpenChuckCAM" engraved in single-stroke text on the lower port side
  (X 17 to 45, θ 225°), the mirror of the name. Each stroke is a 60° V groove 0.2 mm deep with a
  0.1 mm flat bottom, the section a V-bit with a 0.1 mm tip cuts. Its faces and stroke centre
  lines are in `subby_full.ids.json` as `tagline` and `tagline strokes`.
- Reference project: a Tagline edge-following operation on the stroke centre lines.
- `subby_cq.py --lines` builds the tagline as curves on the hull instead of grooves, and
  `--out FOLDER` writes the models somewhere other than `models/`.

### Changed

- Release builds no longer run a clean-up pass after engraving the version, which merged the
  tagline grooves' split floors and lost 8 of their 107 centre lines.
- The reference project targets OpenChuckCAM 0.55.0, and links follow its move to
  `OpenChuckCAM/OpenChuckCAM`.

### Fixed

- The reference project builds again with current OpenChuckCAM nightlies, which measure the
  stock's and the tab's X from the work zero. Both stay where they were on the bar.
- Reference project: the Propeller flanks operation no longer cuts up to 0.49 mm into the hub.
  The tool stops 0.5 mm short of the blade roots, so a narrow strip is left there.
  It also leaves 0.03 mm on the flanks, which keeps the overcut from the blades' twist under
  the simulation's 0.1 mm limit.

## [0.1.0]

First proposed design: Subby Lite and Subby Full as STEP and STL, with their spec and source.

### Added

- Release workflow: pushing a `v*` tag builds the STEP and STL files for both versions,
  engraves the version on the part, and publishes them on a GitHub release with these notes.
- CI: licensing, Python and model-build checks on every change, and a check that nothing
  intrudes on the area reserved for the version mark.
