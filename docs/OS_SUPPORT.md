# Operating system support

OmniSort is one pure-Python package with no platform-specific branches in the
grouping logic. The differences below are about the filesystem underneath it.

| | Windows | macOS | Linux |
| --- | --- | --- | --- |
| Grouping, plan, report, catalog | Yes | Yes | Yes |
| Apply and undo | Yes | Yes | Yes |
| Guard list blocks | `Windows`, `Program Files`, `System32`, `ProgramData`, `Recovery` | `System`, `Library`, `usr`, `private`, `.Trash` | `bin`, `etc`, `usr`, `var`, `proc`, `sys`, `run` |
| Hidden means | dotfile **or** the hidden/system attribute | dotfile | dotfile |
| Link handling | symlinks, junctions, reparse points skipped | symlinks skipped | symlinks skipped |
| Path separator in buckets | `\` | `/` | `/` |
| Case sensitivity | off by default | off by default | on by default |
| Fast move | hard link on NTFS | hard link on APFS | hard link on ext4/btrfs |
| Long paths | needs long-path support past 260 chars | fine | fine |

## Windows

- A drive letter on its own is refused, as is any path that resolves to one.
- Files carrying `FILE_ATTRIBUTE_HIDDEN` or `FILE_ATTRIBUTE_SYSTEM` are skipped
  unless `--include-hidden` is given. This is why `ntuser.dat` and `desktop.ini`
  normally stay where they are.
- Junctions and other reparse points are detected through `st_file_attributes`
  and never followed, so a `C:\Users\All Users` style loop cannot trap a scan.
- Group names avoid the reserved device names (`con`, `nul`, `com1`, `lpt3` …);
  a collision is renamed with a leading underscore instead of failing later.
- Characters that Windows forbids in names (`<>:"|?*`) are replaced with `_`
  when a bucket label is built.
- On ReFS, exFAT and FAT32 hard links are unavailable, so moves fall back to
  copy-then-delete. Interrupted copies can leave two copies; check the journal.

## macOS

- Packages (`.app`, `.framework`, `.kext`, `.bundle`, `.vst3`, `.prefPane`,
  `.dSYM`, …) are treated as one item. Traversal stops at them, and
  `--include-bundles` moves them whole rather than shredding their contents.
- `.DS_Store`, `.localized` and `.folderactions` are catalogued as macOS
  metadata. Because they are dot-prefixed they are skipped by default, and
  AppleDouble `._*` companions are skipped for the same reason.
- Time Machine mounts under `/Volumes` are refused by the guard list; unmount or
  pick a specific folder instead.
- `~/Library` is blocked both as a scan root and as a folder to descend into.

## Linux

- `.directory` (KDE folder metadata) is catalogued and, being dot-prefixed,
  skipped by default.
- System directories are blocked, so `sudo` buys you nothing here; run it as
  your own user against your own home subfolders.
- Extensions are matched case-insensitively even though the filesystem is not,
  so `Photo.JPG` and `photo.jpg` land in the same group. On a case-sensitive
  filesystem both can then exist, and the second gets a numeric prefix.
- `--min-size` is the practical way to skip the noise from `~/.cache`-style
  trees if you choose to scan them.

## What is out of scope

- **Cloud and network folders.** OneDrive, Dropbox, Google Drive, SMB and NFS
  mounts present placeholder files and can change while a plan is built.
- **Special filesystems.** `/proc`, `/sys`, `/dev`, device roots and drive
  roots are refused outright.
- **Windows drive-letter moves.** Moving between two different volumes falls
  back to copy-then-delete; it is not atomic.
- **Permission repair.** OmniSort reads the OS ownership rules to group files,
  not to change them. It never touches ACLs, modes, or owners.
- **macOS Rosetta or Windows-on-ARM differences.** Behaviour is identical;
  only the test runners differ.

## Tested versions

Development checks were run on CPython 3.11 and 3.15 on Windows 11 x64. CI runs
the suite and a real apply/undo round trip on `windows-latest`, `macos-latest`
and `ubuntu-latest` with Python 3.11 and 3.13. The minimum supported version is
3.10 because that is the oldest release with binaries GitHub Actions still
provides on all three OS images.
