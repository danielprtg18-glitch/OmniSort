"""Apply plans and reverse them.

A JSON plan is written before anything moves and an append-only log records each
completed move, so an interrupted run can still be undone from the log.
"""

from __future__ import annotations

import json
import os
import shutil
import time
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .scanner import STATE_DIR_NAME

VERSION = 1
FSYNC_EVERY = 200


class JournalError(RuntimeError):
    pass


def state_dir(root: Path) -> Path:
    return Path(root) / STATE_DIR_NAME


def journals_dir(root: Path) -> Path:
    return state_dir(root) / "journals"


def _stamp() -> str:
    return time.strftime("%Y%m%d-%H%M%S", time.gmtime())


def new_batch_id() -> str:
    return "%s-%s" % (_stamp(), uuid.uuid4().hex[:8])


def pending_journals(root: Path) -> List[Path]:
    folder = journals_dir(root)
    if not folder.is_dir():
        return []
    found = []
    for path in sorted(folder.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if data.get("status") != "undone":
            found.append(path)
    return found


def latest_journal(root: Path) -> Optional[Path]:
    pending = pending_journals(root)
    return pending[-1] if pending else None


def load_journal(path: Path) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("version") != VERSION:
        raise JournalError("unsupported journal version: %r" % data.get("version"))
    return data


def read_applied(journal_path: Path) -> List[dict]:
    log = Path(journal_path).with_suffix(".log")
    if not log.is_file():
        return []
    applied = []
    for line in log.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            applied.append(json.loads(line))
        except ValueError:
            break
    return applied


def move_one(src: Path, dst: Path) -> str:
    """Move with a hard-link fast path so a same-volume move stays cheap."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(str(src), str(dst))
    except OSError:
        shutil.move(str(src), str(dst))
        return "copy-move"
    os.unlink(str(src))
    return "hardlink-move"


def apply_plan(plan, strategy: str = "kind") -> Tuple[Path, int, List[Tuple[Path, str]]]:
    root = plan.root
    folder = journals_dir(root)
    folder.mkdir(parents=True, exist_ok=True)
    clash = pending_journals(root)
    if clash:
        raise JournalError(
            "an earlier batch has not been undone yet: %s" % ", ".join(p.name for p in clash)
        )

    batch = new_batch_id()
    journal_path = folder / ("%s.json" % batch)
    payload = {
        "version": VERSION,
        "batch": batch,
        "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "status": "in_progress",
        "root": str(root),
        "destination": str(plan.destination),
        "strategy": strategy,
        "planned": [
            {"src": str(move.src), "dst": str(move.dst), "size": move.item.size,
             "mtime": round(move.item.mtime, 4), "bucket": move.bucket}
            for move in plan.moves
        ],
    }
    _write_json(journal_path, payload)

    log_path = journal_path.with_suffix(".log")
    moved = 0
    errors: List[Tuple[Path, str]] = []
    with open(log_path, "a", encoding="utf-8") as log:
        for index, move in enumerate(plan.moves, start=1):
            try:
                if not move.src.exists():
                    raise OSError("source disappeared before the move")
                if move.dst.exists():
                    raise OSError("destination appeared during the run")
                method = move_one(move.src, move.dst)
            except OSError as exc:
                errors.append((move.src, str(exc)))
                continue
            log.write(json.dumps({
                "i": index, "src": str(move.src), "dst": str(move.dst),
                "size": move.item.size, "mtime": round(move.item.mtime, 4),
                "method": method,
            }) + "\n")
            if index % FSYNC_EVERY == 0:
                log.flush()
                os.fsync(log.fileno())
            moved += 1
        log.flush()
        os.fsync(log.fileno())

    payload["status"] = "completed" if not errors else "partial"
    payload["applied"] = moved
    payload["errors"] = len(errors)
    _write_json(journal_path, payload)
    return journal_path, moved, errors


def undo(root: Path, journal_path: Optional[Path] = None, strict: bool = True) -> Dict[str, object]:
    root = Path(root)
    journal_path = Path(journal_path) if journal_path else latest_journal(root)
    if not journal_path or not Path(journal_path).is_file():
        raise JournalError("no outstanding batch to undo under %s" % state_dir(root))
    data = load_journal(journal_path)
    if data.get("status") == "undone":
        raise JournalError("journal %s was already undone" % Path(journal_path).name)
    if str(Path(data.get("root", "")).resolve()) != str(root.resolve()):
        raise JournalError("journal belongs to a different root: %s" % data.get("root"))

    applied = read_applied(journal_path)
    restored = 0
    skipped: List[Tuple[str, str]] = []
    errors: List[Tuple[str, str]] = []

    for record in reversed(applied):
        src = Path(record["src"])
        dst = Path(record["dst"])
        if dst.is_symlink():
            skipped.append((str(dst), "refusing to move a link"))
            continue
        if not dst.exists():
            if src.exists():
                skipped.append((str(dst), "already restored"))
            else:
                errors.append((str(dst), "missing"))
            continue
        if src.exists():
            errors.append((str(src), "original name is occupied; keeping both copies"))
            continue
        size = record.get("size")
        is_dir = dst.is_dir()
        if (
            not is_dir
            and isinstance(size, int)
            and size >= 0
            and dst.stat().st_size != size
        ):
            message = "size changed from %s to %s" % (size, dst.stat().st_size)
            if strict:
                errors.append((str(dst), message))
                continue
            skipped.append((str(dst), message))
        move_one(dst, src)
        restored += 1

    data["status"] = "undone"
    data["restored"] = restored
    data["undone_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    _write_json(journal_path, data)
    Path(journal_path).with_suffix(".log").rename(
        journal_path.parent / (Path(journal_path).stem + ".undone.log")
    )
    _prune_empty(Path(data["destination"]))

    return {
        "journal": str(journal_path),
        "restored": restored,
        "skipped": skipped,
        "errors": errors,
        "clean": not errors and not skipped,
    }


def _prune_empty(destination: Path) -> None:
    if not destination.is_dir():
        return
    for dirpath, dirnames, filenames in os.walk(destination, topdown=False):
        del dirnames, filenames
        path = Path(dirpath)
        if path == destination:
            continue
        try:
            path.rmdir()
        except OSError:
            pass
    try:
        destination.rmdir()
    except OSError:
        pass


def _write_json(path: Path, payload: dict) -> None:
    tmp = path.parent / (path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=True)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(str(tmp), str(path))
