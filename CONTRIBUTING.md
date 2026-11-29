<!--
SPDX-FileCopyrightText: 2026 Paul Hampson
SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Contributing to Subby

## Rules

1. **Keep the changelog.** Every change to the design, the models or the build (anything in
   `subby_cq.py`, `version_mark.py`, `models/`, `build_step_project.py` or
   `openchuck_project.py`) adds a line under `## [Unreleased]` in [CHANGELOG.md](CHANGELOG.md),
   in the same pull request, under Added, Changed, Deprecated, Removed, Fixed or Security.
   Write it for someone who cuts the part: what changed on it, not how the code changed.
   CI fails a pull request that changes those files without touching the changelog.
2. **Release through the changelog.** To release, rename `## [Unreleased]` to
   `## [X.Y.Z]` (add the date if you like), start a new empty `## [Unreleased]` above it, merge,
   then tag the merge commit `vX.Y.Z`. The release workflow publishes that section, and only
   that section, as the release text, and fails before building if the section is missing or
   empty. A tag with a hyphen, such as `v1.2.0-rc1`, is a pre-release and needs a
   `## [1.2.0-rc1]` section.
3. **The version mark is reserved.** The version is engraved on the +Y side of the hull
   (`version_mark.py`). No feature may be placed in its keep-out zone; `check_keepout.py`
   fails CI if one is. Move the feature, or move the zone in `version_mark.py` for both
   versions and say so in the changelog.
4. **Models are generated.** Change `subby_cq.py` and rebuild; don't edit the files in
   `models/` by hand. Committed models carry no version mark; release builds add it.
5. **Licensing.** `reuse lint` must pass: new files are covered by `REUSE.toml` or carry their
   own SPDX header.

## Checks

CI (`.github/workflows/ci.yml`) runs on every pull request: REUSE, Python errors, the
changelog rule, and for each version a model build, a validity check, `check_mesh.py` and
`check_keepout.py`. To run the build checks locally see the README.
