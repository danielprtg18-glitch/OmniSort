"""Catalog lookups and the OS axis that drives cross-platform grouping."""

from __future__ import annotations

from omnisort import catalog


def test_cross_platform_extensions_are_known():
    assert catalog.lookup("notes.md").kind == "documents"
    assert catalog.lookup("clip.mp4").kind == "videos"
    assert catalog.lookup("font.ttf").kind == "fonts"
    assert catalog.lookup("notes.md").platforms == catalog.ALL_OS


def test_windows_only_formats():
    for name in ("setup.msi", "driver.sys", "app.dll", "backup.wim", "pagefile.sys"):
        entry = catalog.lookup(name)
        assert entry.platforms == frozenset({catalog.WINDOWS}), name


def test_macos_only_formats():
    for name in ("image.dmg", "sheet.numbers", "slides.key", "icon.icns", "crash.ips"):
        entry = catalog.lookup(name)
        assert entry.platforms == frozenset({catalog.MACOS}), name


def test_linux_only_formats():
    for name in ("package.deb", "module.ko", "disk.qcow2", "app.AppImage"):
        entry = catalog.lookup(name)
        assert entry.platforms == frozenset({catalog.LINUX}), name


def test_compound_extensions():
    assert catalog.lookup("site.tar.gz").kind == "archives"
    assert catalog.lookup("site.tar.gz").extension == "tar.gz"
    assert catalog.extension_of("snapshot.tar.xz") == "tar.xz"
    assert catalog.extension_of("archive.tar") == "tar"


def test_case_and_dot_handling():
    assert catalog.extension_of("IMAGE.JPG") == "jpg"
    assert catalog.extension_of("archive.TAR.GZ") == "tar.gz"
    assert catalog.extension_of("Makefile") == ""
    assert catalog.extension_of(".bashrc") == ""


def test_extension_less_names_are_recognised():
    assert catalog.lookup("Dockerfile").kind == "code"
    assert catalog.lookup("Makefile").kind == "code"
    assert catalog.lookup("Thumbs.db").platforms == frozenset({catalog.WINDOWS})
    assert catalog.lookup(".DS_Store").platforms == frozenset({catalog.MACOS})
    assert catalog.lookup(".directory").platforms == frozenset({catalog.LINUX})


def test_unknown_files_fall_back():
    entry = catalog.lookup("mystery.qqqzzz")
    assert entry.kind == "other"
    assert entry.os_label == catalog.UNKNOWN_LABEL
    assert entry.known is False


def test_platform_labels():
    assert catalog.platform_label(catalog.ALL_OS) == "Cross-platform"
    assert catalog.platform_label(frozenset({catalog.MACOS})) == "macOS"
    assert catalog.platform_label(frozenset({catalog.LINUX, catalog.MACOS})) == "macOS + Linux"
    assert catalog.platform_label(frozenset()) == "Unknown"


def test_bundle_rules_treat_packages_as_one_unit():
    found = catalog.bundle_of("Photoshop.app")
    assert found is not None
    entry, label = found
    assert entry.kind == "applications"
    assert entry.platforms == frozenset({catalog.MACOS})
    assert label == "Applications"
    assert catalog.bundle_of("regular-folder") is None


def test_labels_are_unique_and_short_enough_for_paths():
    labels = [catalog.kind_label(kind) for kind in catalog.KINDS]
    assert len(set(labels)) == len(labels)
    assert all(len(label) <= 28 for label in labels)


def test_resolve_query_forms():
    assert catalog.resolve("dmg")["source"] == "extension"
    assert catalog.resolve(".app")["source"] == "directory bundle"
    assert catalog.resolve("Dockerfile")["source"] == "exact name"
    assert catalog.resolve("photo.jpg")["kind"] == "images"
    assert catalog.resolve("totally-unknown-qqq")["source"] == "not in catalog"
