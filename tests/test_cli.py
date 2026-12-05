"""End-to-end command line behaviour."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from omnisort import cli


@pytest.fixture
def personal(tmp_path: Path) -> Path:
    root = tmp_path / "Desktop"
    for name, data in (
        ("setup.msi", b"MZ\x90\x00"),
        ("disk.dmg", b"koly"),
        ("module.ko", b"\x7fELF"),
        ("holiday.jpg", b"\xff\xd8\xff\xe0"),
        ("notes.md", b"# hello"),
    ):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return root


def test_plan_is_dry_and_lists_groups(personal, capsys):
    assert cli.main(["plan", str(personal), "--by", "os"]) == 0
    out = capsys.readouterr().out
    assert "Re-run with 'apply'" in out
    for group in ("Windows", "macOS", "Linux"):
        assert group in out
    assert list(personal.glob("*.jpg"))


def test_recursive_and_bundles(personal, capsys):
    (personal / "MyApp.app" / "Contents").mkdir(parents=True)
    (personal / "MyApp.app" / "Contents" / "Info.plist").write_bytes(b"<plist/>")
    assert cli.main(["plan", str(personal), "-r", "--include-bundles"]) == 0
    out = capsys.readouterr().out
    assert "Applications" in out


def test_json_and_csv_exports(personal, tmp_path):
    json_path = tmp_path / "plan.json"
    csv_path = tmp_path / "plan.csv"
    assert cli.main(["plan", str(personal), "--json", str(json_path),
                     "--csv", str(csv_path)]) == 0
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["strategy"] == "kind"
    assert payload["files"] == 5
    assert {group["group"] for group in payload["groups"]} >= {"Installers", "Images"}
    rows = csv_path.read_text(encoding="utf-8").strip().splitlines()
    assert rows[0].startswith("name,group,kind,platforms")
    assert len(rows) == 6


def test_apply_without_confirmation_does_nothing(personal, capsys, monkeypatch):
    monkeypatch.setattr("sys.stdin", type("ClosedStdin", (), {"isatty": lambda self: False})())
    assert cli.main(["apply", str(personal)]) == 1
    assert list(personal.glob("*.jpg"))


def test_apply_yes_then_undo_round_trip(personal, capsys):
    assert cli.main(["apply", str(personal), "--by", "kind-os", "--yes"]) == 0
    assert not (personal / "holiday.jpg").exists()
    assert (personal / "OmniSort-Organized" / "Images" / "Cross-platform" / "holiday.jpg").is_file()
    assert cli.main(["undo", str(personal), "--yes"]) == 0
    assert (personal / "holiday.jpg").is_file()
    assert not (personal / "OmniSort-Organized").exists()


def test_system_roots_are_refused(tmp_path, capsys):
    assert cli.main(["plan", str(tmp_path / "nope")]) == 1
    assert "does not exist" in capsys.readouterr().err


def test_guard_refuses_a_named_system_folder(tmp_path, capsys):
    folder = tmp_path / "Windows"
    folder.mkdir()
    (folder / "x.txt").write_bytes(b"x")
    assert cli.main(["plan", str(folder), "--system", "windows"]) == 1
    assert "guard list" in capsys.readouterr().err


def test_empty_folder_reports_nothing_to_do(personal, capsys):
    empty = personal / "empty"
    empty.mkdir()
    assert cli.main(["plan", str(empty)]) == 0
    assert "No files matched" in capsys.readouterr().out


def test_report_and_catalog_commands(personal, capsys):
    assert cli.main(["report", str(personal), "--system", "macos"]) == 0
    out = capsys.readouterr().out
    assert "OWNER" in out and "macOS" in out
    assert cli.main(["catalog", "--search", "dmg"]) == 0
    assert "Disk Images" in capsys.readouterr().out
    assert cli.main(["catalog", "--kind", "installers"]) == 0
    assert "msi" in capsys.readouterr().out
    assert cli.main(["catalog"]) == 0


def test_undo_without_a_batch_is_not_an_error(personal, capsys):
    assert cli.main(["undo", str(personal), "--yes"]) == 0
    assert "No outstanding batch" in capsys.readouterr().out


def test_version_flag(capsys):
    assert cli.main(["--version"]) == 0
    assert capsys.readouterr().out.strip() == "omnisort 0.1.0"


def test_bare_invocation_prints_help(capsys):
    assert cli.main([]) == 0
    assert "Group files by type across Windows, macOS and Linux." in capsys.readouterr().out


def test_sniff_flags_a_mislabelled_file(personal, capsys):
    (personal / "cover.txt").write_bytes(b"\xff\xd8\xff\xe0" + b"x" * 30)
    assert cli.main(["plan", str(personal), "--sniff"]) == 0
    assert "contradicts the extension" in capsys.readouterr().out


def test_min_size_and_ext_filters(personal, capsys):
    assert cli.main(["plan", str(personal), "--min-size", "1MB"]) == 0
    assert "No files matched" in capsys.readouterr().out
    assert cli.main(["plan", str(personal), "--ext", "jpg"]) == 0
    out = capsys.readouterr().out
    assert "files        : 1" in out
