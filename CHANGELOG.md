# Changelog

All notable changes to OmniSort are documented here. The format follows
Keep a Changelog and the project uses Semantic Versioning.

## [0.1.0] - 2026-12-05

First release.

### Added

- Cross-OS file-type catalog: 532 extensions, 26 kinds, 29 exact-name rules and
  15 directory-bundle rules, spanning Windows, macOS and Linux formats.
- Two independent axes per file: what it is (`kind`) and which OS owns the
  format (`Windows`, `macOS`, `Linux`, `Cross-platform`, `Unknown`).
- Six grouping strategies behind `--by`: `kind`, `os`, `kind-os`, `ext`, `date`
  and `size`.
- `plan` (read-only preview), `apply` (moves with confirmation), `undo`,
  `report` and `catalog` commands.
- JSON and CSV plan export via `--json` and `--csv`.
- Collision handling that never overwrites: duplicate destination names receive
  `.2`, `.3` prefixes before the extension.
- Undo journal written before the first move, with an append-only applied log so
  an interrupted batch can still be reversed.
- Per-OS guard list refusing system folders and volume roots, plus skipped
  symlinks, Windows junctions, hidden files and the tool's own output folder.
- macOS package awareness: `.app`, `.framework`, `.kext`, `.vst3` and similar
  directories are treated as one unit and never traversed.
- `--sniff` content check that reports files whose bytes contradict their
  extension, with ZIP containers such as `.docx` and `.key` excluded by design.
- Test suite of 75 tests and a CI matrix on Windows, macOS and Ubuntu.

[0.1.0]: https://github.com/danielprtg18-glitch/OmniSort/releases/tag/v0.1.0
