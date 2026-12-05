"""Render docs/CATEGORIES.md from the catalog tables.

Usage: python scripts/render_catalog.py > docs/CATEGORIES.md
"""

from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from omnisort import catalog  # noqa: E402


def render() -> str:
    owners: dict = {}
    for ext in catalog.known_extensions():
        label = catalog.platform_label(catalog.platforms_for(ext))
        owners[label] = owners.get(label, 0) + 1

    lines = [
        "# File type catalog",
        "",
        "Generated from `omnisort/catalog.py`. Regenerate with:",
        "",
        "```bash",
        "python scripts/render_catalog.py > docs/CATEGORIES.md",
        "```",
        "",
        "Every entry carries two independent facts: its **kind**, which becomes the",
        "folder name under `--by kind`, and its **owner**, which becomes the folder",
        "name under `--by os`. A format can be a disk image and belong to macOS at",
        "the same time, which is why the two axes are kept apart.",
        "",
        "Totals: %d kinds, %d extensions, %d exact names, %d directory bundles."
        % (len(catalog.KINDS) - 1, len(catalog.known_extensions()),
           len(catalog._NAME_RULES), len(catalog.BUNDLE_RULES)),
        "",
        "| Owner | Extensions |",
        "| --- | --- |",
    ]
    for label in sorted(owners, key=lambda key: -owners[key]):
        lines.append("| %s | %d |" % (label, owners[label]))
    lines += ["", "## Kinds", ""]

    for kind in catalog.KINDS:
        label = catalog.kind_label(kind)
        exts = catalog.extensions_for(kind)
        if exts:
            lines.append("### %s (`%s`) — %d extensions" % (label, kind, len(exts)))
            lines.append("")
            lines.append("| Extension | Owner |")
            lines.append("| --- | --- |")
            for ext in exts:
                lines.append("| `.%s` | %s |"
                             % (ext, catalog.platform_label(catalog.platforms_for(ext))))
        else:
            lines.append("### %s (`%s`)" % (label, kind))
            lines.append("")
            lines.append("Fallback for anything the catalog does not recognise.")
        lines.append("")

    lines += ["## Extension-less names", "", "| Name | Kind | Owner |", "| --- | --- | --- |"]
    for name in sorted(catalog._NAME_RULES):
        kind, platforms = catalog._NAME_RULES[name]
        lines.append("| `%s` | %s | %s |" % (name, catalog.kind_label(kind),
                                            catalog.platform_label(platforms)))

    lines += [
        "",
        "## Directory bundles",
        "",
        "Folders with these suffixes are one item to a user. OmniSort never",
        "walks into them, and `--include-bundles` moves them whole.",
        "",
        "| Suffix | Kind | Folder | Owner |",
        "| --- | --- | --- | --- |",
    ]
    for suffix in sorted(catalog.BUNDLE_RULES):
        kind, folder, platforms = catalog.BUNDLE_RULES[suffix]
        lines.append("| `%s` | %s | %s | %s |" % (suffix, catalog.kind_label(kind), folder,
                                                catalog.platform_label(platforms)))
    lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.stdout.write(render())
