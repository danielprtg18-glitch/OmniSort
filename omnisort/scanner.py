"""Filesystem traversal with per-OS guard rails.

Traversal never follows links, skips hidden entries unless asked, and refuses to
descend into directories the host OS relies on.
"""

from __future__ import annotations

import fnmatch
import os
import stat as stat_module
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, List, Optional, Set

from . import catalog, magic

OUTPUT_DIR_NAME = "OmniSort-Organized"
STATE_DIR_NAME = ".omnisort"

_COMMON_DENY = {
    "windows": {
        "windows", "winnt", "system32", "syswow64", "programdata",
        "program files", "program files (x86)", "perflogs", "$recycle.bin",
        "system volume information", "recovery", "boot", "efi", "appdata",
        "default user", "all users", "documents and settings",
    },
    "macos": {
        "system", "library", "bin", "sbin", "usr", "var", "etc", "private",
        "volumes", "applications", "automator", "corefoundation",
        ".trash", ".vol", ".fseventsd", ".spotlight-v100", ".documentrevisions-v100",
    },
    "linux": {
        "bin", "sbin", "usr", "var", "etc", "proc", "sys", "dev", "run",
        "boot", "lib", "lib32", "lib64", "libx32", "snap", ".local",
        ".cache", ".config", ".dbus-session", "lost+found",
    },
}

# A drive or volume root is never a legitimate personal folder.
_ROOT_NAMES = {"", "/", "\\", "."}

HIDDEN_MACOS_PREFIXES = (".",)


@dataclass
class ScanItem:
    path: Path
    name: str
    ext: str
    kind: str
    platforms: frozenset
    size: int
    mtime: float
    is_bundle: bool = False
    bucket_hint: Optional[str] = None
    signature: Optional[tuple] = None
    suspicious: bool = False

    @property
    def os_label(self) -> str:
        return catalog.platform_label(self.platforms)


@dataclass
class ScanStats:
    files: int = 0
    bundles: int = 0
    bundles_skipped: int = 0
    hidden_skipped: int = 0
    links_skipped: int = 0
    denied_skipped: int = 0
    too_small: int = 0
    filtered: int = 0
    unreadable: int = 0
    dirs_walked: int = 0

    def as_dict(self) -> dict:
        return {
            "files": self.files,
            "bundles": self.bundles,
            "bundles_skipped": self.bundles_skipped,
            "hidden_skipped": self.hidden_skipped,
            "links_skipped": self.links_skipped,
            "denied_skipped": self.denied_skipped,
            "too_small": self.too_small,
            "filtered": self.filtered,
            "unreadable": self.unreadable,
            "dirs_walked": self.dirs_walked,
        }


@dataclass
class ScanResult:
    root: Path
    system: str
    items: List[ScanItem] = field(default_factory=list)
    stats: ScanStats = field(default_factory=ScanStats)
    refused: List[str] = field(default_factory=list)


def current_system(name: Optional[str] = None) -> str:
    if name:
        return name.lower()
    platform = sys.platform
    if platform.startswith("win"):
        return "windows"
    if platform == "darwin":
        return "macos"
    return "linux"


def deny_names(system: str) -> Set[str]:
    return set(_COMMON_DENY.get(system, set()))


def is_hidden(entry: os.PathLike, name: str, system: str) -> bool:
    if name.startswith("."):
        return True
    if system == "windows":
        try:
            attrs = getattr(entry, "st_file_attributes", 0)
        except AttributeError:
            try:
                attrs = os.stat(entry, follow_symlinks=False).st_file_attributes
            except (OSError, AttributeError):
                return False
        hidden = getattr(stat_module, "FILE_ATTRIBUTE_HIDDEN", 2)
        system_attr = getattr(stat_module, "FILE_ATTRIBUTE_SYSTEM", 4)
        return bool(attrs & (hidden | system_attr))
    return False


def is_link(path: Path, system: str) -> bool:
    try:
        if path.is_symlink():
            return True
    except OSError:
        return True
    if system == "windows":
        try:
            info = path.lstat()
        except OSError:
            return True
        reparse = getattr(stat_module, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
        return bool(getattr(info, "st_file_attributes", 0) & reparse)
    return False


def validate_root(root: Path, system: str) -> Optional[str]:
    """Return a refusal reason, or None when the root looks safe to scan."""
    if not root.exists():
        return "path does not exist"
    if not root.is_dir():
        return "path is a file, not a folder"
    name = root.name.lower()
    if name in _ROOT_NAMES:
        return "drive or volume roots are not supported; pick a personal folder"
    if system == "windows":
        if len(str(root).rstrip("\\").replace("/", "\\")) <= 2:
            return "drive roots are not supported; pick a personal folder"
    else:
        if str(root) == "/":
            return "the filesystem root is not supported; pick a personal folder"
    blocked = deny_names(system)
    if name in blocked:
        return "'%s' is protected by the %s guard list" % (name, system)
    if name.endswith(":") or name.endswith(":\\"):
        return "drive roots are not supported; pick a personal folder"
    return None


def _matches_any(name: str, patterns: Iterable[str]) -> bool:
    lowered = name.lower()
    for pattern in patterns:
        if fnmatch.fnmatch(lowered, pattern.lower()):
            return True
    return False


def scan(
    root: Path,
    recursive: bool = False,
    max_depth: Optional[int] = None,
    include_hidden: bool = False,
    include_bundles: bool = False,
    exclude_dirs: Optional[Iterable[str]] = None,
    exclude_globs: Optional[Iterable[str]] = None,
    only_exts: Optional[Iterable[str]] = None,
    min_size: int = 0,
    sniff: bool = False,
    system: Optional[str] = None,
) -> ScanResult:
    host = current_system(system)
    root = Path(root).expanduser()
    result = ScanResult(root=root, system=host)
    reason = validate_root(root, host)
    if reason:
        result.refused.append(reason)
        return result

    blocked = deny_names(host) | {item.lower() for item in (exclude_dirs or ())}
    blocked.add(OUTPUT_DIR_NAME.lower())
    blocked.add(STATE_DIR_NAME.lower())
    globs = list(exclude_globs or ())
    only = {item.lower().lstrip(".") for item in only_exts} if only_exts else None
    root_key = str(root.resolve()) if root.exists() else str(root)
    depth_limit = 0 if not recursive else max_depth

    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        depth = _relative_depth(root_key, dirpath)
        if depth_limit is not None and depth > depth_limit:
            dirnames[:] = []
            continue
        result.stats.dirs_walked += 1

        kept_dirs = []
        for dirname in sorted(dirnames):
            path = Path(dirpath) / dirname
            lowered = dirname.lower()
            if lowered in blocked:
                result.stats.denied_skipped += 1
                continue
            if _matches_any(dirname, globs):
                result.stats.denied_skipped += 1
                continue
            if not include_hidden and lowered.startswith("."):
                result.stats.hidden_skipped += 1
                continue
            if is_link(path, host):
                result.stats.links_skipped += 1
                continue
            bundle = catalog.bundle_of(dirname)
            if bundle is not None:
                # A package is one item to a user, so never walk inside it.
                entry, bucket = bundle
                if include_bundles and _size_ok(path, min_size, result):
                    result.items.append(ScanItem(
                        path=path,
                        name=dirname,
                        ext=entry.extension,
                        kind=entry.kind,
                        platforms=entry.platforms,
                        size=_dir_size(path),
                        mtime=_mtime(path),
                        is_bundle=True,
                        bucket_hint=bucket,
                    ))
                    result.stats.bundles += 1
                else:
                    result.stats.bundles_skipped += 1
                continue
            kept_dirs.append(dirname)
        dirnames[:] = kept_dirs

        for filename in sorted(filenames):
            path = Path(dirpath) / filename
            if _matches_any(filename, globs):
                result.stats.filtered += 1
                continue
            entry = catalog.lookup(filename)
            if only is not None and entry.extension not in only:
                result.stats.filtered += 1
                continue
            try:
                info = path.lstat()
            except OSError:
                result.stats.unreadable += 1
                continue
            if stat_module.S_ISLNK(info.st_mode):
                result.stats.links_skipped += 1
                continue
            if not include_hidden and is_hidden(path, filename, host):
                result.stats.hidden_skipped += 1
                continue
            if info.st_size < min_size:
                result.stats.too_small += 1
                continue
            item = ScanItem(
                path=path,
                name=filename,
                ext=entry.extension,
                kind=entry.kind,
                platforms=entry.platforms,
                size=info.st_size,
                mtime=info.st_mtime,
            )
            if sniff:
                item.signature = magic.sniff(path)
                item.suspicious = magic.mismatch(item.kind, item.ext, item.signature)
            result.items.append(item)
            result.stats.files += 1

    return result


def _relative_depth(root_key: str, dirpath: str) -> int:
    remainder = os.path.relpath(dirpath, root_key)
    if remainder in (".", ""):
        return 0
    return remainder.count(os.sep) + 1


def _size_ok(path: Path, min_size: int, result: "ScanResult") -> bool:
    if min_size <= 0:
        return True
    if _dir_size(path) < min_size:
        result.stats.too_small += 1
        return False
    return True


def _dir_size(path: Path) -> int:
    total = 0
    for dirpath, dirnames, filenames in os.walk(path, followlinks=False):
        for name in filenames:
            try:
                total += (Path(dirpath) / name).lstat().st_size
            except OSError:
                continue
        del dirnames
    return total


def _mtime(path: Path) -> float:
    try:
        return path.lstat().st_mtime
    except OSError:
        return 0.0
