"""Console, JSON and CSV rendering for a plan."""

from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import List

from . import catalog


def human_size(number: float) -> str:
    step = 1024.0
    units = ("B", "KB", "MB", "GB", "TB", "PB")
    value = float(number)
    for unit in units:
        if abs(value) < step or unit == units[-1]:
            if unit == "B":
                return "%d B" % value
            return "%.1f %s" % (value, unit)
        value /= step
    return "%.1f PB" % value


def _rule(width: int) -> str:
    return "-" * width


def render_plan(plan, stats, verbose: bool = False, limit: int = 25) -> List[str]:
    lines: List[str] = []
    lines.append("OmniSort plan")
    lines.append("  source       : %s" % plan.root)
    lines.append("  destination  : %s" % plan.destination)
    lines.append("  strategy     : %s" % plan.strategy)
    lines.append("  files        : %d  (%s)" % (len(plan.moves), human_size(plan.total_bytes)))
    lines.append("")
    lines.append("  %-28s %7s %11s" % ("GROUP", "FILES", "SIZE"))
    lines.append("  " + _rule(48))
    for bucket in plan.ordered_buckets()[:limit]:
        lines.append(
            "  %-28s %7d %11s"
            % (bucket.name[:28], bucket.count, human_size(bucket.bytes))
        )
    hidden = plan.ordered_buckets()[limit:]
    if hidden:
        rest = sum(bucket.count for bucket in hidden)
        lines.append("  %-28s %7d" % ("(%d more groups)" % len(hidden), rest))
    lines.append("")
    if plan.renamed:
        lines.append("  %d destination name(s) will get a numeric prefix to avoid overwriting." % plan.renamed)
    lines.append("  scanned folders : %d" % stats.dirs_walked)
    notes = []
    if stats.hidden_skipped:
        notes.append("%d hidden skipped" % stats.hidden_skipped)
    if stats.links_skipped:
        notes.append("%d links skipped" % stats.links_skipped)
    if stats.denied_skipped:
        notes.append("%d folders blocked from descending" % stats.denied_skipped)
    if stats.unreadable:
        notes.append("%d unreadable" % stats.unreadable)
    if notes:
        lines.append("  skipped         : " + ", ".join(notes))
    if verbose:
        lines.append("")
        lines.append("  moves")
        for move in plan.moves[:400]:
            tag = " [renamed]" if move.renamed else ""
            lines.append("    %s -> %s%s" % (move.src.name, _relative(plan.destination, move.dst), tag))
        if len(plan.moves) > 400:
            lines.append("    ... %d more" % (len(plan.moves) - 400))
    lines.append("")
    lines.append("  Nothing was changed. Re-run with 'apply' to perform these moves.")
    return lines


def _relative(destination: Path, path: Path) -> str:
    try:
        return str(Path(path).relative_to(destination))
    except ValueError:
        return str(path)


def render_report(result, title: str = "OmniSort report") -> List[str]:
    groups = {}
    for item in result.items:
        key = item.bucket_hint or catalog.kind_label(item.kind)
        groups.setdefault(key, [0, 0])
        groups[key][0] += 1
        groups[key][1] += item.size
    lines = [title, "  source : %s" % result.root, "  items  : %d" % len(result.items), ""]
    lines.append("  %-28s %7s %11s" % ("GROUP", "FILES", "SIZE"))
    lines.append("  " + _rule(48))
    for key in sorted(groups, key=lambda name: (-groups[name][1], name)):
        count, total = groups[key]
        lines.append("  %-28s %7d %11s" % (key[:28], count, human_size(total)))
    return lines


def plan_to_json(plan, stats) -> dict:
    return {
        "tool": "omnisort",
        "version": "0.1.0",
        "root": str(plan.root),
        "destination": str(plan.destination),
        "strategy": plan.strategy,
        "files": len(plan.moves),
        "bytes": plan.total_bytes,
        "renamed": plan.renamed,
        "groups": [
            {"group": bucket.name, "files": bucket.count, "bytes": bucket.bytes}
            for bucket in plan.ordered_buckets()
        ],
        "skipped": stats.as_dict(),
        "moves": [
            {
                "name": move.src.name,
                "src": str(move.src),
                "dst": str(move.dst),
                "group": move.bucket,
                "kind": move.item.kind,
                "platforms": sorted(move.item.platforms),
                "size": move.item.size,
                "renamed": move.renamed,
            }
            for move in plan.moves
        ],
    }


def plan_to_csv(plan) -> str:
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(["name", "group", "kind", "platforms", "size_bytes", "src", "dst", "renamed"])
    for move in plan.moves:
        writer.writerow([
            move.src.name,
            move.bucket,
            move.item.kind,
            "+".join(sorted(move.item.platforms)) or "unknown",
            move.item.size,
            str(move.src),
            str(move.dst),
            "yes" if move.renamed else "no",
        ])
    return buffer.getvalue()
