"""Traversal behaviour: guard lists, hidden entries, links, depth and bundles."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from omnisort import scanner


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    for name in (
        "readme.md", "photo.jpg", "notes.txt", ".secret", "sub/deep.pdf",
        "sub/more/app.dll", "sub/more/data.sqlite",
    ):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x" * 32)
    (tmp_path / "big.bin").write_bytes(b"x" * 5000)
    return tmp_path


def test_top_level_only_by_default(tree):
    result = scanner.scan(tree, system="windows")
    names = {item.name for item in result.items}
    assert names == {"readme.md", "photo.jpg", "notes.txt", "big.bin"}
    assert result.stats.denied_skipped == 0


def test_recursive_reaches_nested_files(tree):
    result = scanner.scan(tree, recursive=True, system="windows")
    names = {item.name for item in result.items}
    assert {"deep.pdf", "app.dll", "data.sqlite"} <= names


def test_hidden_entries_are_skipped_then_included(tree):
    hidden = scanner.scan(tree, system="windows")
    assert ".secret" not in {item.name for item in hidden.items}
    assert hidden.stats.hidden_skipped >= 1
    shown = scanner.scan(tree, system="windows", include_hidden=True)
    assert ".secret" in {item.name for item in shown.items}


@pytest.mark.parametrize("system,folder", [
    ("windows", "Windows"),
    ("windows", "Program Files"),
    ("macos", "Library"),
    ("linux", "etc"),
])
def test_os_guard_blocks_own_directories(tmp_path, system, folder):
    inner = tmp_path / folder
    inner.mkdir()
    (inner / "file.txt").write_bytes(b"x")
    (tmp_path / "keep.txt").write_bytes(b"x")
    result = scanner.scan(tmp_path, recursive=True, system=system)
    names = {item.name for item in result.items}
    assert "file.txt" not in names
    assert "keep.txt" in names
    assert result.stats.denied_skipped >= 1


def test_guard_list_is_per_os(tmp_path):
    (tmp_path / "Library").mkdir()
    (tmp_path / "Library" / "note.txt").write_bytes(b"x")
    assert "note.txt" not in {i.name for i in scanner.scan(tmp_path, True, system="macos").items}
    assert "note.txt" in {i.name for i in scanner.scan(tmp_path, True, system="windows").items}


def test_extra_exclusions_and_filters(tree):
    only_pdf = scanner.scan(tree, recursive=True, only_exts=["pdf"], system="windows")
    assert {item.name for item in only_pdf.items} == {"deep.pdf"}
    globbed = scanner.scan(tree, recursive=True, exclude_globs=["*.jpg"], system="windows")
    assert "photo.jpg" not in {item.name for item in globbed.items}
    named = scanner.scan(tree, recursive=True, exclude_dirs=["more"], system="windows")
    assert "data.sqlite" not in {item.name for item in named.items}


def test_depth_and_size_limits(tree):
    shallow = scanner.scan(tree, recursive=True, max_depth=1, system="windows")
    assert "data.sqlite" not in {item.name for item in shallow.items}
    large = scanner.scan(tree, recursive=True, min_size=1000, system="windows")
    assert {item.name for item in large.items} == {"big.bin"}
    assert large.stats.too_small >= 1


def test_output_and_state_folders_are_never_rescanned(tree):
    (tree / scanner.OUTPUT_DIR_NAME / "Images").mkdir(parents=True)
    (tree / scanner.OUTPUT_DIR_NAME / "Images" / "already.jpg").write_bytes(b"x")
    result = scanner.scan(tree, recursive=True, system="linux")
    assert "already.jpg" not in {item.name for item in result.items}


def test_drive_and_system_roots_are_refused(tmp_path):
    assert scanner.validate_root(Path("/"), "linux") is not None
    assert scanner.validate_root(Path("C:\\"), "windows") is not None
    assert scanner.validate_root(tmp_path / "missing", "macos") is not None


def test_macos_packages_are_units_not_folders(tmp_path):
    app = tmp_path / "MyApp.app"
    (app / "Contents" / "MacOS").mkdir(parents=True)
    (app / "Contents" / "Info.plist").write_bytes(b"<plist/>")
    (app / "Contents" / "MacOS" / "MyApp").write_bytes(b"bin")
    ignored = scanner.scan(tmp_path, recursive=True, system="macos")
    assert "Info.plist" not in {item.name for item in ignored.items}
    bundles = scanner.scan(tmp_path, recursive=True, include_bundles=True, system="macos")
    items = [item for item in bundles.items if item.is_bundle]
    assert [item.name for item in items] == ["MyApp.app"]
    assert items[0].kind == "applications"
    assert items[0].os_label == "macOS"


def test_symlinks_are_never_followed(tmp_path):
    target = tmp_path / "real.txt"
    target.write_bytes(b"x" * 10)
    link = tmp_path / "link.txt"
    try:
        os.symlink(str(target), str(link))
    except (OSError, NotImplementedError):
        pytest.skip("symlinks require extra privileges here")
    result = scanner.scan(tmp_path, system="linux")
    assert "link.txt" not in {item.name for item in result.items}
    assert result.stats.links_skipped >= 1


def test_sniff_marks_a_relabelled_file(tmp_path):
    (tmp_path / "cover.txt").write_bytes(b"\xff\xd8\xff\xe0" + b"x" * 20)
    result = scanner.scan(tmp_path, system="windows", sniff=True)
    item = [i for i in result.items if i.name == "cover.txt"][0]
    assert item.suspicious is True
    assert item.signature[0] == "images"
