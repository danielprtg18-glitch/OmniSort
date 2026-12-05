# Contributing

OmniSort is a small standard-library tool, so most contributions are catalog
entries or behaviour around them.

## Setup

```bash
git clone https://github.com/danielprtg18-glitch/OmniSort.git
cd OmniSort
python -m pip install pytest
python -m pytest -q
```

Only Python 3.10+ and pytest are needed. The package itself must stay free of
runtime dependencies.

## Pull requests

1. Branch from `main` and keep one idea per branch.
2. Run the full suite before opening the request.
3. Add or update a test for anything that changes behaviour.
4. Update `docs/CATEGORIES.md` when you touch the catalog; it is generated from
   the tables in `omnisort/catalog.py`.
5. Add a line to `CHANGELOG.md` under *Unreleased*.

## Catalog changes

Extensions live in `_CATALOG`, keyed by kind and then by owner:

```python
"disk-images": {
    CROSS: ("iso", "cue"),
    MACOS: ("dmg", "sparseimage"),
},
```

Say what you know. If a format belongs to one OS, put it under that OS rather
than under `CROSS`; the `--by os` strategy depends on that being accurate. A
format that behaves differently per OS belongs in `_NAME_RULES` or
`BUNDLE_RULES` instead.

Do not add a kind unless an existing one is genuinely wrong for the case — every
new kind changes the folder layout for everyone.

## Reporting issues

Include the OS and version, the Python version, the exact command, and the
output of `plan` rather than `apply`. Redact filenames you would rather not
share; journals contain local paths and sizes, so never attach one without
looking at it first.
