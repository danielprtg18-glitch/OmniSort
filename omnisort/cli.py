"""Command line interface."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import List, Optional

from . import catalog, journal, planner, report, scanner

__all__ = ["main", "build_parser"]

EPILOG = (
    "Examples:\n"
    "  omnisort plan ~/Downloads\n"
    "  omnisort plan D:\\Downloads --by os --recursive\n"
    "  omnisort apply ~/Downloads --by kind-os --yes\n"
    "  omnisort undo ~/Downloads\n"
    "  omnisort catalog --kind installers\n"
)


def _size(text: str) -> int:
    lowered = str(text).strip().lower()
    factors = {"b": 1, "kb": 1024, "mb": 1024 ** 2, "gb": 1024 ** 3, "tb": 1024 ** 4,
               "": 1, "k": 1024, "m": 1024 ** 2, "g": 1024 ** 3}
    for suffix in ("tb", "gb", "mb", "kb", "b", "k", "m", "g", ""):
        if lowered.endswith(suffix):
            head = lowered[: len(lowered) - len(suffix)].strip() or "0"
            try:
                return int(float(head) * factors[suffix])
            except ValueError:
                raise argparse.ArgumentTypeError("bad size: %s" % text)
    raise argparse.ArgumentTypeError("bad size: %s" % text)


def _add_scan_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("path", help="personal folder to organise (never a system or drive root)")
    parser.add_argument("-b", "--by", dest="strategy", choices=planner.STRATEGIES,
                        default=planner.DEFAULT_STRATEGY,
                        help="kind (default), os, kind-os, ext, date or size")
    parser.add_argument("-o", "--out", dest="out", default=None,
                        help="destination folder (default: <path>/OmniSort-Organized)")
    parser.add_argument("-r", "--recursive", action="store_true",
                        help="descend into subfolders instead of only the top level")
    parser.add_argument("--max-depth", type=int, default=None, dest="max_depth")
    parser.add_argument("--date-granularity", choices=("year", "month", "day"),
                        default="month", dest="date_granularity")
    parser.add_argument("--keep-tree", action="store_true", dest="keep_tree",
                        help="preserve the original subfolder layout inside each group")
    parser.add_argument("--include-hidden", action="store_true", dest="include_hidden")
    parser.add_argument("--include-bundles", action="store_true", dest="include_bundles",
                        help="treat macOS packages and plugin folders as one item")
    parser.add_argument("--ext", action="append", default=None, dest="only_exts",
                        metavar="EXT", help="only consider these extensions (repeatable)")
    parser.add_argument("--exclude", action="append", default=None, dest="exclude_globs",
                        metavar="GLOB", help="skip names matching a glob (repeatable)")
    parser.add_argument("--exclude-dir", action="append", default=None, dest="exclude_dirs",
                        metavar="NAME", help="add a folder name to the guard list (repeatable)")
    parser.add_argument("--min-size", type=_size, default=0, dest="min_size", metavar="SIZE")
    parser.add_argument("--sniff", action="store_true",
                        help="read leading bytes to flag files whose content contradicts the extension")
    parser.add_argument("--system", choices=catalog.OS_KEYS, default=None,
                        help="override OS detection for the guard list")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="omnisort",
        description="Group files by type across Windows, macOS and Linux.",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="store_true", help="print the version and exit")
    sub = parser.add_subparsers(dest="command")

    plan = sub.add_parser("plan", help="show the grouping without touching files (default)")
    _add_scan_options(plan)
    plan.add_argument("-v", "--verbose", action="store_true")
    plan.add_argument("--limit", type=int, default=25)
    plan.add_argument("--json", dest="json_out", metavar="FILE")
    plan.add_argument("--csv", dest="csv_out", metavar="FILE")
    plan.set_defaults(handler="plan")

    apply_ = sub.add_parser("apply", help="perform the moves and record an undo journal")
    _add_scan_options(apply_)
    apply_.add_argument("-v", "--verbose", action="store_true")
    apply_.add_argument("--limit", type=int, default=25)
    apply_.add_argument("--json", dest="json_out", metavar="FILE")
    apply_.add_argument("--csv", dest="csv_out", metavar="FILE")
    apply_.add_argument("-y", "--yes", action="store_true", help="skip the confirmation prompt")
    apply_.add_argument("--allow-root", action="store_true", dest="allow_root",
                        help="permit an elevated run (discouraged)")
    apply_.set_defaults(handler="apply")

    rep = sub.add_parser("report", help="list what is in a folder, grouped by kind")
    rep.add_argument("path")
    rep.add_argument("-r", "--recursive", action="store_true")
    rep.add_argument("--include-hidden", action="store_true", dest="include_hidden")
    rep.add_argument("--include-bundles", action="store_true", dest="include_bundles")
    rep.add_argument("--system", choices=catalog.OS_KEYS, default=None)
    rep.add_argument("--sniff", action="store_true")
    rep.set_defaults(handler="report")

    undo = sub.add_parser("undo", help="reverse the most recent applied batch")
    undo.add_argument("path")
    undo.add_argument("--journal", default=None, help="specific journal file to reverse")
    undo.add_argument("-y", "--yes", action="store_true", help="skip the confirmation prompt")
    undo.add_argument("--lenient", action="store_true",
                      help="restore items even when their recorded size changed")
    undo.set_defaults(handler="undo")

    cat = sub.add_parser("catalog", help="list recognised file types and their owning OS")
    cat.add_argument("--kind", default=None)
    cat.add_argument("--search", default=None, metavar="EXT", help="look up an extension or name")
    cat.add_argument("--json", dest="json_out", action="store_true")
    cat.set_defaults(handler="catalog")
    return parser


def _scan_kwargs(args) -> dict:
    return {
        "recursive": getattr(args, "recursive", False),
        "max_depth": getattr(args, "max_depth", None),
        "include_hidden": getattr(args, "include_hidden", False),
        "include_bundles": getattr(args, "include_bundles", False),
        "exclude_dirs": getattr(args, "exclude_dirs", None),
        "exclude_globs": getattr(args, "exclude_globs", None),
        "only_exts": getattr(args, "only_exts", None),
        "min_size": getattr(args, "min_size", 0),
        "sniff": getattr(args, "sniff", False),
        "system": getattr(args, "system", None),
    }


def _confirm(prompt: str, assumed: bool) -> bool:
    if assumed:
        return True
    if not sys.stdin or not hasattr(sys.stdin, "isatty") or not sys.stdin.isatty():
        sys.stderr.write("Refusing to modify files without a terminal. Add --yes to confirm.\n")
        return False
    answer = input(prompt + " [y/N] ").strip().lower()
    return answer in ("y", "yes")


def _handle_plan(args, apply_changes: bool) -> int:
    root = Path(args.path)
    destination = Path(args.out) if args.out else planner.default_destination(root)
    result = scanner.scan(root, **_scan_kwargs(args))
    if result.refused:
        sys.stderr.write("Refusing to scan %s: %s\n" % (root, "; ".join(result.refused)))
        return 1
    if apply_changes and os.name == "posix" and os.geteuid() == 0 and not args.allow_root:
        sys.stderr.write("Refusing to run elevated. Use --allow-root if you mean it.\n")
        return 1
    try:
        plan = planner.build_plan(
            result,
            strategy=args.strategy,
            destination=destination,
            flatten=not args.keep_tree,
            date_granularity=args.date_granularity,
        )
    except ValueError as exc:
        sys.stderr.write("Cannot build a plan: %s\n" % exc)
        return 1

    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps(report.plan_to_json(plan, result.stats), indent=2), encoding="utf-8")
    if args.csv_out:
        Path(args.csv_out).write_text(report.plan_to_csv(plan), encoding="utf-8", newline="")

    if not plan.moves:
        print("No files matched in %s" % root)
        return 0

    if not apply_changes:
        for line in report.render_plan(plan, result.stats, args.verbose, args.limit):
            print(line)
        if result.items and any(item.suspicious for item in result.items):
            flagged = [item for item in result.items if item.suspicious]
            print("  %d file(s) have content that contradicts the extension (--sniff):" % len(flagged))
            for item in flagged[:10]:
                print("    %s -> looks like %s" % (item.name, item.signature[1] if item.signature else "?"))
        return 0

    if not _confirm("Move %d files into %s ?" % (len(plan.moves), plan.destination), args.yes):
        return 1

    try:
        path, moved, errors = journal.apply_plan(plan, strategy=args.strategy)
    except journal.JournalError as exc:
        sys.stderr.write("Cannot start this batch: %s\n" % exc)
        return 1
    print("Moved %d of %d files." % (moved, len(plan.moves)))
    print("Journal: %s" % path)
    print("Undo with: omnisort undo \"%s\"" % root)
    if errors:
        print("%d file(s) were left in place:" % len(errors))
        for src, reason in errors[:20]:
            print("  %s: %s" % (src.name, reason))
        return 1
    for line in report.render_report(result, "Result by group"):
        print(line)
    return 0


def _handle_report(args) -> int:
    root = Path(args.path)
    result = scanner.scan(root, recursive=args.recursive,
                          include_hidden=args.include_hidden,
                          include_bundles=args.include_bundles,
                          sniff=args.sniff, system=args.system)
    if result.refused:
        sys.stderr.write("Refusing to scan %s: %s\n" % (root, "; ".join(result.refused)))
        return 1
    for line in report.render_report(result):
        print(line)
    by_os = {}
    for item in result.items:
        by_os.setdefault(item.os_label, [0, 0])
        by_os[item.os_label][0] += 1
        by_os[item.os_label][1] += item.size
    print("\n  %-28s %7s %11s" % ("OWNER", "FILES", "SIZE"))
    print("  " + "-" * 48)
    for key in sorted(by_os, key=lambda name: -by_os[name][1]):
        count, total = by_os[key]
        print("  %-28s %7d %11s" % (key[:28], count, report.human_size(total)))
    return 0


def _handle_undo(args) -> int:
    root = Path(args.path)
    target = Path(args.journal) if args.journal else journal.latest_journal(root)
    if not target:
        print("No outstanding batch under %s" % (root / scanner.STATE_DIR_NAME))
        return 0
    if not _confirm("Undo batch %s ?" % target.name, args.yes):
        return 1
    try:
        outcome = journal.undo(root, target, strict=not args.lenient)
    except (journal.JournalError, OSError, ValueError) as exc:
        sys.stderr.write("Undo failed: %s\n" % exc)
        return 1
    print("Restored %d file(s) from %s" % (outcome["restored"], Path(outcome["journal"]).name))
    for path, reason in outcome["skipped"]:
        print("  skipped: %s (%s)" % (Path(path).name, reason))
    for path, reason in outcome["errors"]:
        print("  needs attention: %s (%s)" % (Path(path).name, reason))
    return 0 if outcome["clean"] else 1


def _handle_catalog(args) -> int:
    if args.search:
        found = catalog.resolve(args.search)
        print("%-18s kind=%-14s owners=%-16s via %s"
              % (args.search, found["label"], catalog.platform_label(found["platforms"]),
                 found["source"]))
        return 0
    if args.kind:
        kind = args.kind.lower()
        exts = catalog.extensions_for(kind)
        print("%s (%s): %d extensions" % (catalog.kind_label(kind), kind, len(exts)))
        print("  " + " ".join(exts))
        return 0
    if args.json_out:
        payload = {
            kind: {
                "label": catalog.kind_label(kind),
                "extensions": [
                    {"ext": ext, "owners": catalog.platform_label(catalog.platforms_for(ext))}
                    for ext in catalog.extensions_for(kind)
                ],
            }
            for kind in catalog.KINDS
        }
        print(json.dumps(payload, indent=2))
        return 0
    print("%d file kinds, %d extensions, %d exact names, %d directory bundles"
          % (len(catalog.KINDS) - 1, len(catalog.known_extensions()),
             len(catalog._NAME_RULES), len(catalog.BUNDLE_RULES)))
    print("")
    for kind in catalog.KINDS:
        exts = catalog.extensions_for(kind)
        if not exts and kind == "other":
            print("  %-22s fallback for anything unrecognised" % catalog.kind_label(kind))
            continue
        preview = " ".join(exts[:12])
        more = " +%d" % (len(exts) - 12) if len(exts) > 12 else ""
        print("  %-22s %s%s" % (catalog.kind_label(kind), preview, more))
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "version", False):
        from . import __version__

        print("omnisort %s" % __version__)
        return 0
    if not getattr(args, "command", None):
        parser.print_help()
        return 0
    if args.handler in ("plan", "apply"):
        return _handle_plan(args, apply_changes=args.handler == "apply")
    if args.handler == "report":
        return _handle_report(args)
    if args.handler == "undo":
        return _handle_undo(args)
    if args.handler == "catalog":
        return _handle_catalog(args)
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
