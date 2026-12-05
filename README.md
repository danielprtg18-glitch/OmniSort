# OmniSort

Group the files you already have by what they are — and by which desktop
operating system owns that format. Windows, macOS and Linux, from one
command.

`532 extensions · 26 kinds · 29 extension-less names · 15 directory bundles · zero dependencies`

OmniSort reads a folder you choose and sorts its contents into groups such as
`Images`, `Installers` or `Disk Images`. Every format also carries an owner:
`Windows`, `macOS`, `Linux`, `Cross-platform` or `Unknown`. Sorting `--by os`
answers a question no other organizer asks — *which of these files only make
sense on another system?*

```
$ omnisort plan ~/Downloads --by os --recursive

  GROUP                          FILES        SIZE
  ------------------------------------------------
  Cross-platform                    14       2.1 GB
  Windows                            8       740 MB
  macOS                              8        96 MB
  Linux                              7       310 MB
  Unknown                            2        12 MB
```

Nothing is deleted, nothing is overwritten, and every batch can be undone.

## Install

Requires Python 3.10 or newer. No third-party packages.

```bash
git clone https://github.com/danielprtg18-glitch/OmniSort.git
cd OmniSort
python -m omnisort --version
```

Or install the command on your PATH:

```bash
pip install .
omnisort --help
```

Prefer not to clone? Download `omnisort/` from this repository and run
`python -m omnisort` from inside it.

## Use

Start with `plan`. It is read-only and shows exactly what would happen.

```bash
omnisort plan ~/Downloads                     # group by file kind
omnisort plan ~/Downloads --by os             # group by owning OS
omnisort plan ~/Downloads --by kind-os        # Images/macOS, Installers/Windows ...
omnisort plan D:\Downloads --by ext -r        # every extension, subfolders too
omnisort plan ~/Desktop --by date --json out.json --csv out.csv
```

When the plan looks right, run the same line with `apply`:

```bash
omnisort apply ~/Downloads --by kind-os --recursive --include-bundles
```

`apply` asks for confirmation, then moves files into a new
`OmniSort-Organized` folder beside your originals and records a journal.

```bash
omnisort undo ~/Downloads        # put everything back
omnisort report ~/Downloads      # what is in here, no plan
omnisort catalog --search dmg    # how would this be classified, and why
```

### Grouping strategies

| `--by` | Buckets | Use it when |
| --- | --- | --- |
| `kind` (default) | `Images`, `Audio`, `Installers` … | you want a normal, tidy folder |
| `os` | `Windows`, `macOS`, `Linux`, `Cross-platform`, `Unknown` | cleaning a shared drive or a migrated home folder |
| `kind-os` | `Disk Images/macOS`, `Libraries/Windows` … | you need both views at once |
| `ext` | `PDF`, `TAR.GZ`, `NO EXTENSION` | auditing what formats you actually own |
| `date` | `2026-12` | archiving by when a file was last touched |
| `size` | `Medium (1 - 100 MB)` | finding what is eating the disk |

## Why it is safe to run

| Guard | Behaviour |
| --- | --- |
| Dry run first | `plan` never writes. Only `apply` moves anything. |
| Never overwrites | A name clash gets `.2`, `.3` … before the extension instead of replacing a file. |
| Undo by default | Every batch writes a journal before the first move; `undo` reverses it. |
| No deletion | Duplicate files are reported, never removed. |
| System guard list | `C:\Windows`, `~/Library`, `/etc` and friends are refused, both as the target and as a folder to descend into. |
| Links are off-limits | Symlinks, Windows junctions and reparse points are skipped, and traversal never follows them. |
| Hidden stays hidden | Dotfiles and files with the Windows hidden or system attribute are skipped unless you pass `--include-hidden`. |
| Own output excluded | `OmniSort-Organized` and `.omnisort` are never rescanned, so a run cannot feed itself. |
| Elevated runs refused | `apply` stops when it is run as root or Administrator unless you pass `--allow-root`. |
| Content check | `--sniff` reads leading bytes and reports files whose content contradicts their extension. |

## Choose your scope

```bash
-r, --recursive          descend subfolders (default: top level only)
--max-depth N            stop at a depth
--min-size 10MB          ignore small files
--ext pdf --ext epub     consider only these extensions
--exclude '*.tmp'        skip names matching a glob
--exclude-dir Vault      skip a folder by name
--include-bundles        move .app and .framework folders as single units
--keep-tree              rebuild the original subfolder layout inside each group
--out DIR                write results somewhere else
```

macOS packages and plugin folders (`.app`, `.framework`, `.kext`, `.vst3` …) are
recognised as one item and are never walked into, with or without the flag.

## How a file is classified

1. An exact-name rule wins first, so `Dockerfile`, `Thumbs.db` and `.DS_Store`
   are recognised even without a useful extension.
2. Otherwise the extension is taken, including compound ones such as `tar.gz`.
3. An unknown extension falls into `Unsorted` rather than being guessed at.

Ownership is separate from kind. `.dmg` is a `Disk Image` owned by `macOS`;
`.iso` is a `Disk Image` owned by no one in particular. See
[docs/CATEGORIES.md](docs/CATEGORIES.md) for the whole table and
[docs/OS_SUPPORT.md](docs/OS_SUPPORT.md) for per-platform notes.

## Limitations, stated plainly

- Conservative heuristics, not a security boundary. The guard list covers
  common system folders; it is not an exhaustive OS protection.
- No atomic multi-file transaction. A crash mid-batch leaves some files moved;
  the journal still lets you undo what completed.
- `--sniff` checks a small set of signatures. ZIP containers (`.docx`, `.key`)
  are deliberately not flagged.
- Cross-volume moves fall back to copy-then-delete. Interrupt one of those and
  you can end up with two copies; check the journal before deleting either.
- Paths longer than 260 characters need long-path support enabled on Windows.
- Cloud and network shares (OneDrive, Dropbox, SMB, NFS) are unsupported:
  files can be placeholders and folders can change underneath the plan.
- Case-insensitive filesystems (default Windows and macOS) treat `A.TXT` and
  `a.txt` as one destination and rename accordingly.
- No watcher, daemon, installer bundle or GUI. This is a command-line tool.
- No network calls are made at runtime. Everything runs on your machine.

## Development

```bash
python -m pip install pytest
python -m pytest -q
```

Tests run on Windows, macOS and Ubuntu in CI. Contributions, including extra
extensions and kinds, are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).

## Related

[FileNexus](https://github.com/danielprtg18-glitch/FileNexus) is a Rust
reorganiser in the same spirit, with duplicate detection by SHA-256 and
same-volume hard-link moves. OmniSort is the dependency-free Python take with
an OS-ownership axis on top.

## License

MIT — see [LICENSE](LICENSE). Documentation is also available in
[Bahasa Indonesia](README.id.md).
