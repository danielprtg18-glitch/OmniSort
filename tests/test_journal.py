"""Journalled apply and undo, including the checks that protect the user."""

from __future__ import annotations

from pathlib import Path

import pytest

from omnisort import journal, planner, scanner


@pytest.fixture
def personal(tmp_path: Path) -> Path:
    root = tmp_path / "Downloads"
    for name, data in (
        ("setup.msi", b"MZ\x90\x00"),
        ("disk.dmg", b"koly"),
        ("module.ko", b"\x7fELF"),
        ("holiday.jpg", b"\xff\xd8\xff\xe0"),
        ("budget.xlsx", b"PK\x03\x04"),
        ("notes.md", b"# hello"),
        ("sub/old.iso", b"CD001"),
    ):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return root


def make_plan(root: Path, strategy: str = "kind"):
    result = scanner.scan(root, recursive=True, system="linux")
    return planner.build_plan(result, strategy=strategy)


def snapshot(root: Path):
    return {
        str(p.relative_to(root)): p.read_bytes()
        for p in root.rglob("*")
        if p.is_file() and ".omnisort" not in p.parts
    }


def test_apply_then_undo_restores_every_byte(personal):
    before = snapshot(personal)
    path, moved, errors = journal.apply_plan(make_plan(personal))
    assert moved == 7
    assert errors == []
    assert not (personal / "setup.msi").exists()
    assert (personal / "OmniSort-Organized" / "Installers" / "setup.msi").is_file()

    outcome = journal.undo(personal, path)
    assert outcome["clean"] is True
    assert outcome["restored"] == 7
    assert snapshot(personal) == before
    assert not (personal / "OmniSort-Organized").exists()


def test_journal_is_written_before_anything_moves(personal):
    plan = make_plan(personal)
    path, _, _ = journal.apply_plan(plan)
    data = journal.load_journal(path)
    assert data["status"] == "completed"
    assert len(data["planned"]) == 7
    assert data["destination"].endswith("OmniSort-Organized")
    applied = journal.read_applied(path)
    assert len(applied) == 7
    assert {record["method"] for record in applied} <= {"hardlink-move", "copy-move"}


def test_second_batch_is_refused_until_the_first_is_undone(personal):
    journal.apply_plan(make_plan(personal))
    with pytest.raises(journal.JournalError):
        journal.apply_plan(make_plan(personal, "os"))
    assert journal.pending_journals(personal)
    journal.undo(personal)
    assert journal.pending_journals(personal) == []
    journal.apply_plan(make_plan(personal, "os"))


def test_undo_refuses_to_touch_a_changed_file(personal):
    path, _, _ = journal.apply_plan(make_plan(personal))
    moved = personal / "OmniSort-Organized" / "Disk Images" / "disk.dmg"
    moved.write_bytes(b"totally different content now")
    outcome = journal.undo(personal, path)
    assert outcome["clean"] is False
    assert any("size changed" in reason for _, reason in outcome["errors"])
    assert moved.is_file()


def test_lenient_undo_still_restores_a_changed_file(personal):
    path, _, _ = journal.apply_plan(make_plan(personal))
    moved = personal / "OmniSort-Organized" / "Disk Images" / "disk.dmg"
    moved.write_bytes(b"changed")
    outcome = journal.undo(personal, path, strict=False)
    assert (personal / "disk.dmg").read_bytes() == b"changed"
    assert outcome["restored"] == 7


def test_undo_never_overwrites_an_occupied_original(personal):
    path, _, _ = journal.apply_plan(make_plan(personal))
    (personal / "holiday.jpg").write_bytes(b"someone put a new file here")
    outcome = journal.undo(personal, path)
    assert (personal / "holiday.jpg").read_bytes() == b"someone put a new file here"
    assert any("occupied" in reason for _, reason in outcome["errors"])


def test_undo_without_a_pending_batch_is_a_no_op(personal):
    assert journal.latest_journal(personal) is None
    with pytest.raises(journal.JournalError):
        journal.undo(personal)


def test_undo_rejects_a_journal_from_another_folder(personal):
    path, _, _ = journal.apply_plan(make_plan(personal))
    other = personal.parent / "Elsewhere"
    other.mkdir()
    with pytest.raises(journal.JournalError):
        journal.undo(other, path)


def test_undone_journal_cannot_be_replayed(personal):
    path, _, _ = journal.apply_plan(make_plan(personal))
    journal.undo(personal, path)
    with pytest.raises(journal.JournalError):
        journal.undo(personal, path)


def test_files_outside_the_scan_scope_are_untouched(personal):
    keeper = personal / "keep"
    keeper.mkdir()
    (keeper / "inner.txt").write_bytes(b"stay")
    result = scanner.scan(personal, system="linux")
    journal.apply_plan(planner.build_plan(result, strategy="kind"))
    assert (keeper / "inner.txt").read_bytes() == b"stay"
    assert not (personal / "OmniSort-Organized" / "keep").exists()


def test_excluded_folders_stay_put_even_when_recursing(personal):
    keeper = personal / "keep"
    keeper.mkdir()
    (keeper / "inner.txt").write_bytes(b"stay")
    result = scanner.scan(personal, recursive=True, exclude_dirs=["keep"], system="linux")
    journal.apply_plan(planner.build_plan(result, strategy="kind"))
    assert (keeper / "inner.txt").read_bytes() == b"stay"
    assert not (personal / "OmniSort-Organized" / "Documents" / "inner.txt").exists()
