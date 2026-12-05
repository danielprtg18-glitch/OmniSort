"""Magic-byte sniffing so an extension can be checked against real content.

Only the leading bytes of a file are read. Detection stays deliberately coarse:
it answers "what family is this" well enough to catch mislabelled files, and it
never claims to identify a precise format.
"""

from __future__ import annotations

import struct
from typing import Callable, Dict, Optional, Tuple

HEADER_SIZE = 4096

# kind, suggested extension
Signature = Tuple[str, str]


def _riff_magic(data: bytes, offset: int, magic: bytes) -> bool:
    return len(data) >= offset + 4 and data[offset:offset + 4] == magic


def _check_zip(data: bytes) -> Optional[Signature]:
    if data[:4] in (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"):
        return ("archives", "zip")
    return None


def _check_riff(data: bytes) -> Optional[Signature]:
    if not _riff_magic(data, 0, b"RIFF"):
        return None
    fourcc = data[8:12]
    if fourcc == b"WEBP":
        return ("images", "webp")
    if fourcc == b"WAVE":
        return ("audio", "wav")
    if fourcc == b"AVI ":
        return ("videos", "avi")
    if fourcc == b"XML ":
        return ("markup", "xmp")
    return ("archives", "zip")


def _check_fourcc(data: bytes) -> Optional[Signature]:
    if len(data) < 16:
        return None
    brand = data[4:8]
    if brand in (b"ftyp", b"mdat", b"free", b"skip", b"uuid"):
        return ("videos", "mp4")
    if data[8:16] == b"WEBPVP8 ":
        return ("images", "webp")
    return None


def _check_mach_o(data: bytes) -> Optional[Signature]:
    if len(data) < 4:
        return None
    magic = struct.unpack_from(">I", data, 0)[0]
    if magic in (0xFEEDFACE, 0xFEEDFACF, 0xCAFEBABE, 0xBEBAFECA, 0xCEFAEDFE,
                 0xCFFAEDFE, 0xCAFEBABF, 0xBFBAFECA):
        return ("executables", "macho")
    return None


def _check_pe(data: bytes) -> Optional[Signature]:
    if data[:2] != b"MZ":
        return None
    if len(data) < 0x40:
        return ("executables", "exe")
    header = struct.unpack_from("<I", data, 0x3C)[0]
    if header + 4 <= len(data) and data[header:header + 4] == b"PE\x00\x00":
        machine = struct.unpack_from("<H", data, header + 4)[0] if header + 6 <= len(data) else 0
        if machine == 0xAA64:
            return ("executables", "arm64.exe")
        return ("executables", "exe")
    return ("executables", "exe")


def _check_tar(data: bytes) -> Optional[Signature]:
    if len(data) >= 262 and data[257:262] == b"ustar":
        return ("archives", "tar")
    return None


_SIGNATURES = (
    (b"%PDF", ("pdf", "pdf")),
    (b"\x89PNG\r\n\x1a\n", ("images", "png")),
    (b"\xff\xd8\xff", ("images", "jpeg")),
    (b"GIF87a", ("images", "gif")),
    (b"GIF89a", ("images", "gif")),
    (b"BM", ("images", "bmp")),
    (b"II*\x00", ("images", "tiff")),
    (b"MM\x00*", ("images", "tiff")),
    (b"fLaC", ("audio", "flac")),
    (b"OggS", ("audio", "ogg")),
    (b"ID3", ("audio", "mp3")),
    (b"\xff\xfb", ("audio", "mp3")),
    (b"\xff\xf3", ("audio", "mp3")),
    (b"\xff\xf2", ("audio", "mp3")),
    (b"FORM", ("audio", "aiff")),
    (b"7z\xbc\xaf\x27\x1c", ("archives", "7z")),
    (b"Rar!\x1a\x07\x00", ("archives", "rar")),
    (b"Rar!\x1a\x07\x01", ("archives", "rar")),
    (b"\x1f\x8b", ("archives", "gz")),
    (b"BZh", ("archives", "bz2")),
    (b"\xfd7zXZ", ("archives", "xz")),
    (b"\x04\x22\x4d\x18", ("archives", "lz4")),
    (b"\x28\xb5\x2f\xfd", ("archives", "zst")),
    (b"\x06\x06", None),
    (b"SQLite format 3\x00", ("databases", "sqlite")),
    (b"PAR1", ("data", "parquet")),
    (b"ORC", ("data", "orc")),
    (b"#!", ("code", "script")),
    (b"\x7fELF", ("executables", "elf")),
    (b"\xca\xfe\xba\xbe", ("virtual-machines", "hfs")),
    (b"\x90\x2d\x33\x6d", ("disk-images", "iso")),
    (b"CD001", ("disk-images", "iso")),
    (b"\x30\x37\x39", None),
    (b"KDMODEL", None),
    (b"kml", ("markup", "kml")),
    (b"<html", ("markup", "html")),
    (b"<!DOC", ("markup", "html")),
    (b"<?xml", ("markup", "xml")),
    (b"PK", _check_zip),
    (b"RIFF", _check_riff),
)

_CALLABLE_CHECKS: Tuple[Callable[[bytes], Optional[Signature]], ...] = (
    _check_pe,
    _check_mach_o,
    _check_tar,
    _check_fourcc,
)

TEXT_KINDS = ("code", "markup", "configs", "logs", "data")


def sniff(path, max_bytes: int = HEADER_SIZE) -> Optional[Signature]:
    """Return (kind, suggested extension) or None when the content is opaque."""
    try:
        with open(path, "rb") as handle:
            data = handle.read(max_bytes)
    except (OSError, ValueError):
        return None
    if not data:
        return None

    for prefix, signature in _SIGNATURES:
        if signature is None:
            continue
        if data.startswith(prefix):
            if callable(signature):
                found = signature(data)
                if found:
                    return found
            else:
                return signature

    for check in _CALLABLE_CHECKS:
        found = check(data)
        if found:
            return found

    if _looks_textual(data):
        return ("text", "txt")
    return None


def _looks_textual(data: bytes) -> bool:
    sample = data[:2048]
    if b"\x00" in sample:
        return False
    try:
        sample.decode("utf-8")
    except UnicodeDecodeError:
        try:
            sample.decode("latin-1")
        except UnicodeDecodeError:
            return False
    printable = sum(1 for byte in sample if byte >= 32 or byte in (9, 10, 13, 12))
    return printable >= max(1, len(sample)) * 0.85


ZIP_CONTAINERS = (
    "documents", "spreadsheets", "presentations", "applications",
    "installers", "data", "databases", "markup",
)


def mismatch(entry_kind: str, entry_ext: str, signature: Optional[Signature]) -> bool:
    """True when the catalog kind and the content disagree materially."""
    if signature is None or entry_kind == "other":
        return False
    kind, _ = signature
    if kind == "text" and entry_kind in TEXT_KINDS:
        return False
    if kind == "archives" and entry_kind in ZIP_CONTAINERS:
        return False
    if kind in ("images", "audio", "videos", "pdf", "archives", "disk-images"):
        return kind != entry_kind
    return False


def signature_table() -> Dict[bytes, Signature]:
    return {key: value for key, value in _SIGNATURES if isinstance(value, tuple)}
