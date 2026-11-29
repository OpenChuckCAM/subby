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

## [0.1.0]

First proposed design: Subby Lite and Subby Full as STEP and STL, with their spec and source.

### Added

- Release workflow: pushing a `v*` tag builds the STEP and STL files for both versions,
  engraves the version on the part, and publishes them on a GitHub release with these notes.
- CI: licensing, Python and model-build checks on every change, and a check that nothing
  intrudes on the area reserved for the version mark.
