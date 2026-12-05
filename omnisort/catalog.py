"""File-type catalog: extension and name rules mapped to a kind and owning OSes.

Each kind declares which extensions are shared by every desktop OS and which are
owned by Windows, macOS or Linux. That dual axis is what lets OmniSort group a
folder by file kind, by owning OS, or by both at once.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, FrozenSet, Iterable, List, Tuple

WINDOWS = "windows"
MACOS = "macos"
LINUX = "linux"

OS_KEYS: Tuple[str, ...] = (WINDOWS, MACOS, LINUX)
ALL_OS: FrozenSet[str] = frozenset(OS_KEYS)
CROSS = "cross"

OS_LABELS: Dict[str, str] = {WINDOWS: "Windows", MACOS: "macOS", LINUX: "Linux"}
UNKNOWN_LABEL = "Unknown"
CROSS_LABEL = "Cross-platform"

_CATALOG: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "documents": {
        CROSS: (
            "txt", "md", "markdown", "rst", "org", "adoc", "asciidoc", "tex",
            "ltx", "dvi", "rtf", "odt", "ott", "sxw", "doc", "docx", "docm",
            "dotx", "abw", "epub", "mobi", "azw", "azw3", "fb2", "djvu",
            "cbr", "cbz", "lit", "pdb", "kfx", "mj2",
        ),
        WINDOWS: ("wps", "wks", "pub", "one", "onetoc2", "chm", "hlp"),
        MACOS: ("pages", "note"),
        LINUX: (),
    },
    "pdf": {
        CROSS: ("pdf",),
        WINDOWS: ("xps", "oxps"),
        MACOS: (),
        LINUX: (),
    },
    "spreadsheets": {
        CROSS: (
            "csv", "tsv", "xls", "xlsx", "xlsm", "xlsb", "xlt", "xlm", "ods",
            "ots", "sxc", "fods", "gnumeric",
        ),
        WINDOWS: ("et",),
        MACOS: ("numbers",),
        LINUX: (),
    },
    "presentations": {
        CROSS: ("ppt", "pptx", "pptm", "potx", "ppsx", "odp", "otp", "sxi", "fodp"),
        WINDOWS: ("ppa",),
        MACOS: ("key",),
        LINUX: (),
    },
    "images": {
        CROSS: (
            "jpg", "jpeg", "jpe", "jfif", "png", "gif", "bmp", "dib", "tif",
            "tiff", "webp", "avif", "apng", "ico", "ppm", "pgm", "pbm", "pnm",
            "tga", "pcx", "psd", "xcf", "kra", "saf", "cr2", "nef", "arw",
            "orf", "rw2", "dng", "sr2", "raf",
        ),
        WINDOWS: ("cur", "ddl"),
        MACOS: ("icns",),
        LINUX: ("xpm",),
    },
    "vector-graphics": {
        CROSS: ("svg", "svgz", "ai", "eps", "ps", "cdr", "sketch", "drawio"),
        WINDOWS: ("emf", "wmf"),
        MACOS: (),
        LINUX: ("fig",),
    },
    "videos": {
        CROSS: (
            "mp4", "m4v", "mov", "mkv", "mk3d", "webm", "avi", "wmv", "flv",
            "f4v", "mpg", "mpeg", "m2ts", "mts", "vob", "ogv", "3gp", "3g2",
            "divx", "rm", "rmvb", "m2v", "mpv", "swf",
        ),
        WINDOWS: ("asf", "wtv", "dvr-ms", "m4s"),
        MACOS: (),
        LINUX: (),
    },
    "audio": {
        CROSS: (
            "mp3", "wav", "flac", "alac", "aac", "m4a", "ogg", "oga", "opus",
            "aiff", "aif", "au", "mka", "mid", "midi", "mod", "s3m", "xm",
            "it", "ape", "wv", "dsf", "dff", "m4r", "nsf", "speex",
        ),
        WINDOWS: ("wma", "wax"),
        MACOS: (),
        LINUX: (),
    },
    "subtitles": {
        CROSS: ("srt", "vtt", "sub", "ass", "ssa", "smi", "usf", "lrc"),
        WINDOWS: (),
        MACOS: (),
        LINUX: (),
    },
    "fonts": {
        CROSS: ("ttf", "otf", "woff", "woff2", "pfb", "pfm", "ttc"),
        WINDOWS: ("eot", "fnt"),
        MACOS: ("dfont",),
        LINUX: ("pcf", "snf"),
    },
    "archives": {
        CROSS: (
            "zip", "tar", "gz", "tgz", "tar.gz", "bz2", "tbz", "tbz2", "tar.bz2",
            "xz", "txz", "tar.xz", "lz", "lzma", "tar.lzma", "zst", "zstd",
            "tzst", "tar.zst", "lz4", "tar.lz4", "br", "brotli", "7z", "rar",
            "ace", "alz", "arc", "arj", "cpio", "jar", "war", "ear", "aar",
            "whl", "egg", "gem", "nupkg", "vsix", "crx", "xpi", "zpaq",
        ),
        WINDOWS: ("cab", "esd"),
        MACOS: ("sit", "sitx", "bom"),
        LINUX: ("pkg", "tlz"),
    },
    "disk-images": {
        CROSS: ("iso", "cue", "bin", "nrg", "img"),
        WINDOWS: ("wim", "vhd", "vhdx"),
        MACOS: ("dmg", "sparseimage", "sparsebundle"),
        LINUX: ("squashfs", "appimg"),
    },
    "installers": {
        CROSS: ("installer",),
        WINDOWS: ("msi", "msu", "msp", "mst", "appx", "msix", "deskg"),
        MACOS: ("pkg", "mpkg", "distro"),
        LINUX: ("deb", "rpm", "snap", "appimage", "flatpakref", "flatpakrepo", "pkgspec"),
    },
    "applications": {
        CROSS: ("apk", "ipa", "nx", "adobe"),
        WINDOWS: ("application", "ref-ms"),
        MACOS: ("app", "widget", "wdgt"),
        LINUX: ("flatpak",),
    },
    "executables": {
        CROSS: ("wasm", "out", "elf"),
        WINDOWS: (
            "exe", "com", "scr", "pif", "bat", "cmd", "jse", "vbe", "wsf",
            "wsh", "vbs", "msc", "msstyle", "themepack",
        ),
        MACOS: ("command", "workflow", "shortcut", "automatoraction"),
        LINUX: (),
    },
    "shortcuts": {
        CROSS: (),
        WINDOWS: ("lnk", "url", "search-ms"),
        MACOS: ("alias", "webloc"),
        LINUX: ("desktop",),
    },
    "libraries": {
        CROSS: ("a", "o", "obj", "lib", "slo", "la", "pyd", "pyc", "pyo", "class", "dylib"),
        WINDOWS: ("dll", "ocx", "sys", "drv", "cpl", "winmd", "mui", "efi"),
        MACOS: ("framework", "tbd", "bundle"),
        LINUX: ("so", "so.1", "ko", "la"),
    },
    "virtual-machines": {
        CROSS: ("vmdk", "vmx", "ovf", "ova", "box", "raw", "vdi"),
        WINDOWS: ("vmcx", "avh", "avhd"),
        MACOS: (),
        LINUX: ("qcow2", "qed"),
    },
    "code": {
        CROSS: (
            "py", "pyi", "pyw", "ipynb", "rb", "js", "jsx", "ts", "tsx", "mjs",
            "cjs", "go", "rs", "c", "h", "cpp", "cc", "cxx", "hh", "hpp",
            "java", "kt", "kts", "swift", "m", "mm", "scala", "groovy", "pl",
            "pm", "lua", "r", "jl", "dart", "php", "hs", "clj", "cljs", "cs",
            "fs", "vb", "ml", "nim", "zig", "ex", "exs", "erl", "hrl", "sol",
            "f", "for", "pas", "pp", "d", "v", "sv", "tcl", "awk", "asm",
            "s", "lisp", "scm", "rkt", "pro", "cr", "vala", "hack", "sh",
            "bash", "zsh", "fish", "sql", "psm1", "psd1",
        ),
        WINDOWS: ("ps1", "ps1xml", "clixml", "csc", "cabal"),
        MACOS: ("storyboard", "xib", "playground", "xcconfig"),
        LINUX: ("spec", "desktop", "po", "pot"),
    },
    "markup": {
        CROSS: (
            "html", "htm", "xhtml", "css", "scss", "sass", "less", "xml",
            "xsl", "xslt", "dtd", "sgml", "json", "jsonl", "ndjson", "yaml",
            "yml", "graphql", "proto", "avsc",
        ),
        WINDOWS: ("hta",),
        MACOS: ("strings", "dict", "xib"),
        LINUX: (),
    },
    "data": {
        CROSS: (
            "parquet", "avro", "orc", "arrow", "pkl", "npy", "npz", "mat",
            "h5", "hdf5", "hdf", "sav", "ods-data", "dat", "bin", "saf",
        ),
        WINDOWS: ("chk", "tmp"),
        MACOS: (),
        LINUX: ("core",),
    },
    "databases": {
        CROSS: ("sqlite", "sqlite3", "db", "rdb", "dump", "duckdb", "mongo"),
        WINDOWS: ("accdb", "mdb"),
        MACOS: ("sqlitedb",),
        LINUX: ("pgsql",),
    },
    "configs": {
        CROSS: (
            "ini", "cfg", "conf", "config", "env", "properties", "toml",
            "editorconfig", "crontab", "manifest",
        ),
        WINDOWS: (
            "inf", "ins", "reg", "theme", "settingcontent-ms",
            "autounattend", "unattend",
        ),
        MACOS: ("plist", "preferences", "mobileconfig", "sdef"),
        LINUX: (
            "list", "sources", "pacnew", "pacsave", "repo", "service",
            "socket", "timer", "mount", "path", "target", "slice", "device",
            "network",
        ),
    },
    "logs": {
        CROSS: ("log", "trace", "log.gz", "journal"),
        WINDOWS: ("evtx", "dmp", "etl", "mdmp", "bdlog"),
        MACOS: ("crash", "ips", "dsym"),
        LINUX: ("syslog", "dmesg", "audit"),
    },
    "other": {
        CROSS: (),
        WINDOWS: (),
        MACOS: (),
        LINUX: (),
    },
}

# Exact basenames carry no usable extension but are still recognisable.
_NAME_RULES: Dict[str, Tuple[str, FrozenSet[str]]] = {
    "dockerfile": ("code", ALL_OS),
    "makefile": ("code", ALL_OS),
    "cmakelists.txt": ("code", ALL_OS),
    "gemfile": ("code", ALL_OS),
    "rakefile": ("code", ALL_OS),
    "vagrantfile": ("configs", ALL_OS),
    "procfile": ("configs", ALL_OS),
    "pipfile": ("configs", ALL_OS),
    ".gitignore": ("configs", ALL_OS),
    ".gitattributes": ("configs", ALL_OS),
    ".dockerignore": ("configs", ALL_OS),
    ".editorconfig": ("configs", ALL_OS),
    ".env": ("configs", ALL_OS),
    ".htaccess": ("configs", ALL_OS),
    ".bashrc": ("configs", frozenset({LINUX, MACOS})),
    ".zshrc": ("configs", frozenset({LINUX, MACOS})),
    ".profile": ("configs", frozenset({LINUX, MACOS})),
    ".tmux.conf": ("configs", frozenset({LINUX, MACOS})),
    ".vimrc": ("configs", ALL_OS),
    ".inputrc": ("configs", ALL_OS),
    ".ds_store": ("configs", frozenset({MACOS})),
    ".localized": ("configs", frozenset({MACOS})),
    ".folderactions": ("configs", frozenset({MACOS})),
    "thumbs.db": ("configs", frozenset({WINDOWS})),
    "desktop.ini": ("configs", frozenset({WINDOWS})),
    "ntuser.dat": ("configs", frozenset({WINDOWS})),
    ".directory": ("configs", frozenset({LINUX})),
    "authorized_keys": ("configs", frozenset({LINUX, MACOS})),
    "known_hosts": ("configs", frozenset({LINUX, MACOS})),
}

# Directory bundles are files to a human and folders to the filesystem.
BUNDLE_RULES: Dict[str, Tuple[str, str, FrozenSet[str]]] = {
    ".app": ("applications", "Applications", frozenset({MACOS})),
    ".prefpane": ("applications", "Preferences Panes", frozenset({MACOS})),
    ".qlgenerator": ("plugins", "Plugins", frozenset({MACOS})),
    ".plugin": ("plugins", "Plugins", ALL_OS),
    ".bundle": ("libraries", "Libraries", frozenset({MACOS})),
    ".framework": ("libraries", "Libraries", frozenset({MACOS})),
    ".kext": ("drivers", "Drivers", frozenset({MACOS})),
    ".xcassets": ("code", "Source Code", frozenset({MACOS})),
    ".dsym": ("logs", "Logs and Crashes", frozenset({MACOS})),
    ".pkg": ("installers", "Installers", frozenset({MACOS})),
    ".distpkg": ("installers", "Installers", frozenset({MACOS})),
    ".vst3": ("plugins", "Plugins", ALL_OS),
    ".component": ("plugins", "Plugins", frozenset({MACOS})),
    ".wdgt": ("applications", "Applications", frozenset({MACOS})),
    ".appimage": ("applications", "Applications", frozenset({LINUX})),
}

# Two-part extensions such as archive.tar.gz resolve as a single type.
_COMPOUND = frozenset(
    {"tar.gz", "tar.bz2", "tar.xz", "tar.lz4", "tar.lzma", "tar.zst", "log.gz"}
)


@dataclass(frozen=True)
class Entry:
    name: str
    extension: str
    kind: str
    platforms: FrozenSet[str]

    @property
    def known(self) -> bool:
        return self.kind != "other"

    @property
    def os_label(self) -> str:
        return platform_label(self.platforms)


_EXT_KIND: Dict[str, str] = {}
_EXT_OS: Dict[str, FrozenSet[str]] = {}

for _kind, _owners in _CATALOG.items():
    for _ext in _owners.get(CROSS, ()):
        _EXT_KIND[_ext] = _kind
        _EXT_OS[_ext] = ALL_OS
    for _os_key in OS_KEYS:
        for _ext in _owners.get(_os_key, ()):
            _EXT_KIND[_ext] = _kind
            _EXT_OS[_ext] = _EXT_OS.get(_ext, frozenset()) | frozenset({_os_key})

KINDS: Tuple[str, ...] = tuple(_CATALOG) + ("plugins", "drivers")

KIND_LABELS: Dict[str, str] = {
    "documents": "Documents",
    "pdf": "PDF",
    "spreadsheets": "Spreadsheets",
    "presentations": "Presentations",
    "images": "Images",
    "vector-graphics": "Vector Graphics",
    "videos": "Videos",
    "audio": "Audio",
    "subtitles": "Subtitles",
    "fonts": "Fonts",
    "archives": "Archives",
    "disk-images": "Disk Images",
    "installers": "Installers",
    "applications": "Applications",
    "executables": "Executables",
    "shortcuts": "Shortcuts and Aliases",
    "libraries": "Libraries",
    "virtual-machines": "Virtual Machines",
    "code": "Source Code",
    "markup": "Markup and Data Text",
    "data": "Data Files",
    "databases": "Databases",
    "configs": "Configs",
    "logs": "Logs and Crashes",
    "plugins": "Plugins",
    "drivers": "Drivers",
    "other": "Unsorted",
}


def kind_label(kind: str) -> str:
    return KIND_LABELS.get(kind, kind.replace("-", " ").title())


def platform_label(platforms: FrozenSet[str]) -> str:
    if not platforms:
        return UNKNOWN_LABEL
    if platforms >= ALL_OS:
        return CROSS_LABEL
    return " + ".join(OS_LABELS[key] for key in OS_KEYS if key in platforms)


def extension_of(filename: str) -> str:
    lower = filename.lower()
    if lower.startswith("."):
        rest = lower[1:]
        if "." not in rest:
            return ""
    pos = lower.rfind(".")
    if pos <= 0:
        return ""
    prev = lower.rfind(".", 0, pos)
    if prev > 0 and lower[prev + 1:] in _COMPOUND:
        return lower[prev + 1:]
    return lower[pos + 1:]


def lookup(filename: str) -> Entry:
    lower = filename.lower()
    if lower in _NAME_RULES:
        kind, platforms = _NAME_RULES[lower]
        return Entry(lower, "", kind, platforms)
    ext = extension_of(filename)
    if ext in _EXT_KIND:
        return Entry(lower, ext, _EXT_KIND[ext], _EXT_OS.get(ext, frozenset()))
    return Entry(lower, ext, "other", frozenset())


def bundle_of(dirname: str):
    lower = dirname.lower()
    for suffix, (kind, label, platforms) in BUNDLE_RULES.items():
        if lower.endswith(suffix) and len(lower) > len(suffix):
            return Entry(lower, suffix, kind, platforms), label
    return None


def known_extensions() -> List[str]:
    return sorted(_EXT_KIND)


def extensions_for(kind: str) -> List[str]:
    return sorted(ext for ext, value in _EXT_KIND.items() if value == kind)


def is_supported(ext: str) -> bool:
    return ext.lower().lstrip(".") in _EXT_KIND


def platforms_for(ext: str) -> FrozenSet[str]:
    return _EXT_OS.get(ext.lower().lstrip("."), frozenset())


def resolve(token: str) -> dict:
    """Answer a user query such as 'dmg', '.app', 'Dockerfile' or 'photo.jpg'."""
    text = token.lower().strip().rstrip("/")
    probe = ("name" + text) if text.startswith(".") else text
    bundle = bundle_of(probe)
    result = {
        "query": token,
        "kind": "other",
        "label": kind_label("other"),
        "platforms": frozenset(),
        "source": "not in catalog",
        "bundle_label": None,
    }
    if bundle is not None:
        entry, label = bundle
        result.update(kind=entry.kind, label=kind_label(entry.kind),
                      platforms=entry.platforms, source="directory bundle",
                      bundle_label=label)
        return result
    if text in _NAME_RULES:
        kind, platforms = _NAME_RULES[text]
        result.update(kind=kind, label=kind_label(kind), platforms=platforms,
                      source="exact name")
        return result
    candidates = [text, text.lstrip(".")]
    if "." in text:
        candidates.append(extension_of(text))
    for ext in candidates:
        if ext and ext in _EXT_KIND:
            result.update(kind=_EXT_KIND[ext], label=kind_label(_EXT_KIND[ext]),
                          platforms=_EXT_OS.get(ext, frozenset()), source="extension")
            return result
    return result
