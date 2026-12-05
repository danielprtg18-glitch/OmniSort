"""Grouping strategies and conflict-free destination paths."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import catalog
from .scanner import OUTPUT_DIR_NAME

STRATEGIES = ("kind", "os", "kind-os", "ext", "date", "size")
DEFAULT_STRATEGY = "kind"

SIZE_BANDS = (
    (1024, "Tiny (under 1 KB)"),
    (1024 * 1024, "Small (1 KB - 1 MB)"),
    (100 * 1024 * 1024, "Medium (1 - 100 MB)"),
    (1024 * 1024 * 1024, "Large (100 MB - 1 GB)"),
    (float("inf"), "Huge (over 1 GB)"),
)

_UNSAFE = set('<>:"|?*\\/').union({chr(code) for code in range(32)})
_RESERVED = {
    "con", "prn", "aux", "nul",
    "com1", "com2", "com3", "com4", "com5", "com6", "com7", "com8", "com9",
    "lpt1", "lpt2", "lpt3", "lpt4", "lpt5", "lpt6", "lpt7", "lpt8", "lpt9",
}


@dataclass
class Move:
    src: Path
    dst: Path
    bucket: str
    item: object
    renamed: bool = False
    action: str = "move"


@dataclass
class Bucket:
    name: str
    count: int = 0
    bytes: int = 0


@dataclass
class Plan:
    root: Path
    destination: Path
    strategy: str
    flatten: bool
    moves: List[Move] = field(default_factory=list)
    buckets: Dict[str, Bucket] = field(default_factory=dict)
    renamed: int = 0
    skipped: List[Tuple[Path, str]] = field(default_factory=list)

    @property
    def total_bytes(self) -> int:
        return sum(move.item.size for move in self.moves)

    def ordered_buckets(self) -> List[Bucket]:
        return sorted(self.buckets.values(), key=lambda b: (-b.bytes, b.name))


def sanitize(segment: str) -> str:
    cleaned = "".join("_" if char in _UNSAFE else char for char in segment)
    cleaned = cleaned.strip().strip(".")
    if not cleaned:
        cleaned = "Unsorted"
    if cleaned.lower() in _RESERVED:
        cleaned = "_" + cleaned
    if len(cleaned) > 120:
        cleaned = cleaned[:120].rstrip()
    return cleaned


def bucket_for(item, strategy: str, date_granularity: str = "month") -> str:
    if strategy == "kind":
        label = item.bucket_hint or catalog.kind_label(item.kind)
        return sanitize(label)
    if strategy == "os":
        return sanitize(item.os_label)
    if strategy == "kind-os":
        label = item.bucket_hint or catalog.kind_label(item.kind)
        return "%s/%s" % (sanitize(label), sanitize(item.os_label))
    if strategy == "ext":
        if item.is_bundle:
            return sanitize(item.ext.upper().lstrip("."))
        if not item.ext:
            return "No Extension"
        return sanitize(item.ext.upper())
    if strategy == "date":
        stamp = dt.datetime.fromtimestamp(item.mtime, tz=dt.timezone.utc)
        if date_granularity == "year":
            return stamp.strftime("%Y")
        if date_granularity == "day":
            return stamp.strftime("%Y-%m-%d")
        return stamp.strftime("%Y-%m")
    if strategy == "size":
        for limit, label in SIZE_BANDS:
            if item.size < limit:
                return sanitize(label)
        return "Huge (over 1 GB)"
    raise ValueError("unknown strategy: %s" % strategy)


def split_name(name: str) -> Tuple[str, str]:
    if name.lower().endswith(".tar.gz"):
        return name[:-7], name[-7:]
    pos = name.rfind(".")
    if pos > 0:
        return name[:pos], name[pos:]
    return name, ""


def resolve(dst: Path, used: Dict[str, Path], destination: Path) -> Tuple[Path, bool]:
    """Return a collision-free path inside destination, plus whether it changed."""
    key = str(dst).lower()
    original = dst
    if not _blocked(key, dst, destination) and key not in used and not dst.exists():
        used[key] = dst
        return dst, False
    stem, suffix = split_name(dst.name)
    counter = 2
    while True:
        candidate = dst.with_name("%s.%d%s" % (stem, counter, suffix))
        key = str(candidate).lower()
        if not _blocked(key, candidate, destination) and key not in used and not candidate.exists():
            used[key] = candidate
            return candidate, True
        counter += 1
        if counter > 5000:
            raise RuntimeError("too many collisions for %s" % original)


def _blocked(lower_key: str, path: Path, destination: Path) -> bool:
    inside = str(path).lower().startswith(str(destination).lower())
    if not inside:
        return True
    parts = [part.lower() for part in path.parts]
    return any(part in _RESERVED for part in parts)


def build_plan(
    result,
    strategy: str = DEFAULT_STRATEGY,
    destination: Optional[Path] = None,
    flatten: bool = True,
    date_granularity: str = "month",
) -> Plan:
    root = result.root
    target = Path(destination) if destination else root / OUTPUT_DIR_NAME
    if Path(target).resolve() == Path(root).resolve():
        raise ValueError("destination must differ from the source folder")
    plan = Plan(root=root, destination=target, strategy=strategy, flatten=flatten)
    used: Dict[str, Path] = {}

    for item in result.items:
        bucket = bucket_for(item, strategy, date_granularity)
        if flatten:
            folder = plan.destination / Path(*[part for part in bucket.split("/") if part])
        else:
            relative = item.path.parent.relative_to(root)
            folder = plan.destination / Path(*[part for part in bucket.split("/") if part]) / relative
        wanted = folder / item.name
        resolved, renamed = resolve(wanted, used, plan.destination)
        if renamed:
            plan.renamed += 1
        plan.moves.append(Move(src=item.path, dst=resolved, bucket=bucket, item=item, renamed=renamed))
        summary = plan.buckets.setdefault(bucket, Bucket(bucket))
        summary.count += 1
        summary.bytes += item.size
    return plan


def default_destination(root: Path) -> Path:
    return Path(root) / OUTPUT_DIR_NAME
