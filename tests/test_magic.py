"""Magic-byte sniffing used to flag files whose content contradicts the name."""

from __future__ import annotations

from pathlib import Path

from omnisort import magic

SAMPLES = {
    "fake.png": b"\x89PNG\r\n\x1a\n" + b"0" * 40,
    "fake.jpg": b"\xff\xd8\xff\xe0" + b"0" * 40,
    "fake.pdf": b"%PDF-1.7\n" + b"0" * 40,
    "fake.zip": b"PK\x03\x04" + b"0" * 40,
    "fake.gz": b"\x1f\x8b" + b"0" * 40,
    "fake.7z": b"7z\xbc\xaf\x27\x1c" + b"0" * 40,
    "fake.rar": b"Rar!\x1a\x07\x01" + b"0" * 40,
    "fake.wav": b"RIFF\x24\x00\x00\x00WAVEfmt " + b"0" * 40,
    "fake.webp": b"RIFF\x24\x00\x00\x00WEBPVP8 " + b"0" * 40,
    "fake.mp4": b"\x00\x00\x00\x18ftypmp42" + b"0" * 40,
    "fake.flac": b"fLaC" + b"0" * 40,
    "fake.elf": b"\x7fELF\x02\x01\x01" + b"0" * 40,
    "fake.sqlite": b"SQLite format 3\x00" + b"0" * 40,
    "notes.txt": b"just plain text\n" * 4,
    "script.sh": b"#!/bin/sh\necho hi\n",
}


def write(tmp_path: Path, name: str, data: bytes) -> Path:
    path = tmp_path / name
    path.write_bytes(data)
    return path


def test_signatures_match_their_family(tmp_path):
    expected = {
        "fake.png": "images",
        "fake.jpg": "images",
        "fake.pdf": "pdf",
        "fake.zip": "archives",
        "fake.gz": "archives",
        "fake.7z": "archives",
        "fake.rar": "archives",
        "fake.wav": "audio",
        "fake.webp": "images",
        "fake.mp4": "videos",
        "fake.flac": "audio",
        "fake.elf": "executables",
        "fake.sqlite": "databases",
    }
    for name, kind in expected.items():
        found = magic.sniff(write(tmp_path, name, SAMPLES[name]))
        assert found is not None, name
        assert found[0] == kind, name


def test_text_detection(tmp_path):
    assert magic.sniff(write(tmp_path, "notes.txt", SAMPLES["notes.txt"]))[0] == "text"
    assert magic.sniff(write(tmp_path, "script.sh", SAMPLES["script.sh"]))[0] == "code"


def test_unreadable_and_empty_are_tolerated(tmp_path):
    assert magic.sniff(tmp_path / "does-not-exist") is None
    assert magic.sniff(write(tmp_path, "empty.bin", b"")) is None


def test_mismatch_flags_a_relabelled_image(tmp_path):
    path = write(tmp_path, "picture.txt", SAMPLES["fake.jpg"])
    signature = magic.sniff(path)
    assert magic.mismatch("documents", "txt", signature) is True


def test_office_bundles_are_not_reported_as_archives():
    for kind in ("spreadsheets", "presentations", "documents"):
        assert magic.mismatch(kind, "xxx", ("archives", "zip")) is False


def test_unknown_extension_never_flags():
    assert magic.mismatch("other", "", ("images", "png")) is False
    assert magic.mismatch("images", "png", None) is False
