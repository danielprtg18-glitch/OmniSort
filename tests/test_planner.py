"""Grouping strategies, name sanitising and collision handling."""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from omnisort import catalog, planner
from omnisort.scanner import ScanItem, ScanResult


def item(name, size=100, mtime=None, kind=None, platforms=None, bundle=False, hint=None):
    entry = catalog.lookup(name)
    return ScanItem(
        path=Path("/src") / name,
        name=name,
        ext=entry.extension,
        kind=kind or entry.kind,
        platforms=platforms if platforms is not None else entry.platforms,
        size=size,
        mtime=mtime if mtime is not None else time.time(),
        is_bundle=bundle,
        bucket_hint=hint,
    )


def result_of(*items, root=Path("/src")):
    result = ScanResult(root=root, system="windows", items=list(items))
    result.stats.files = len(items)
    return result


def test_kind_strategy_uses_readable_labels():
    plan = planner.build_plan(result_of(item("a.jpg")), strategy="kind")
    assert plan.moves[0].bucket == "Images"


def test_os_strategy_separates_platform_owners():
    plan = planner.build_plan(
        result_of(item("setup.msi"), item("disk.dmg"), item("pkg.deb"), item("pic.jpg")),
        strategy="os",
    )
    assert {move.bucket for move in plan.moves} == {
        "Windows", "macOS", "Linux", "Cross-platform"
    }


def test_kind_os_strategy_nests_two_levels():
    plan = planner.build_plan(result_of(item("disk.dmg")), strategy="kind-os")
    assert plan.moves[0].bucket == "Disk Images/macOS"
    assert plan.moves[0].dst.parent.parts[-2:] == ("Disk Images", "macOS")
    assert plan.moves[0].dst.name == "disk.dmg"


def test_extension_strategy_uppercases():
    plan = planner.build_plan(result_of(item("a.JPG"), item("Makefile")), strategy="ext")
    assert {move.bucket for move in plan.moves} == {"JPG", "No Extension"}


def test_date_strategy_granularity():
    stamp = time.mktime((2021, 7, 4, 12, 0, 0, 0, 0, -1))
    single = result_of(item("a.txt", mtime=stamp))
    assert planner.build_plan(single, "date").moves[0].bucket.startswith("2021-")
    assert planner.build_plan(single, "date", date_granularity="year").moves[0].bucket == "2021"


def test_size_strategy_uses_bands():
    assert planner.build_plan(result_of(item("a.txt", size=10)), "size").moves[0].bucket == "Tiny (under 1 KB)"
    assert planner.build_plan(result_of(item("a.txt", size=5_000_000)), "size").moves[0].bucket == "Medium (1 - 100 MB)"
    assert planner.build_plan(result_of(item("a.txt", size=9_000_000_000)), "size").moves[0].bucket == "Huge (over 1 GB)"


def test_bundle_hint_wins_over_kind():
    plan = planner.build_plan(result_of(item("Photos.app", bundle=True, hint="Applications")))
    assert plan.moves[0].bucket == "Applications"


def test_collisions_get_numeric_prefixes_and_never_overwrite(tmp_path):
    root = tmp_path / "src"
    (root / "one").mkdir(parents=True)
    (root / "two").mkdir(parents=True)
    for folder in ("one", "two"):
        (root / folder / "report.pdf").write_bytes(b"x")
    items = [
        ScanItem(root / "one" / "report.pdf", "report.pdf", "pdf", "pdf", catalog.ALL_OS, 1, 0.0),
        ScanItem(root / "two" / "report.pdf", "report.pdf", "pdf", "pdf", catalog.ALL_OS, 1, 0.0),
    ]
    plan = planner.build_plan(result_of(*items, root=root), strategy="kind")
    names = [move.dst.name for move in plan.moves]
    assert len(set(names)) == 2
    assert "report.pdf" in names
    assert plan.renamed == 1


def test_keep_tree_preserves_layout(tmp_path):
    root = tmp_path / "src"
    nested = root / "sub" / "deep.txt"
    nested.parent.mkdir(parents=True)
    nested.write_bytes(b"x")
    items = [ScanItem(nested, "deep.txt", "txt", "documents", catalog.ALL_OS, 1, 0.0)]
    plan = planner.build_plan(result_of(*items, root=root), "kind", flatten=False)
    assert plan.moves[0].dst.parts[-3:] == ("Documents", "sub", "deep.txt")


@pytest.mark.parametrize("dirty,wanted", [
    ("a<b>c:d", "a_b_c_d"),
    ("../escape", "_escape"),
    ("con", "_con"),
    ("   ", "Unsorted"),
    ("x" * 300, "x" * 120),
])
def test_sanitize_blocks_unsafe_names(dirty, wanted):
    assert planner.sanitize(dirty) == wanted


def test_destination_must_differ_from_source(tmp_path):
    with pytest.raises(ValueError):
        planner.build_plan(result_of(item("a.txt"), root=tmp_path), "kind", destination=tmp_path)


def test_bucket_names_are_unique_after_sanitising():
    assert planner.sanitize("Disk Images") == "Disk Images"
    assert planner.bucket_for(item("a.msi"), "os") == "Windows"


def test_unknown_owner_buckets_separately():
    plan = planner.build_plan(result_of(item("weird.qqqzzz")), strategy="os")
    assert plan.moves[0].bucket == "Unknown"
