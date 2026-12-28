"""Shared planning rules. No writes during discovery or planning."""
from __future__ import annotations

from contextvars import ContextVar
import fnmatch
import hashlib
import json
import os
import stat
import unicodedata
from dataclasses import asdict, dataclass, field
from pathlib import Path, PurePosixPath

STATE = ".tidystage"
RESERVED = {STATE, ".git", ".hg", ".svn"}


# Per-task callbacks keep CLI calls silent and allow desktop previews to stop.
watch = ContextVar("watch", default=None)


def progress(phase, step=0, total=0):
    callback = watch.get()
    if callback is not None:
        callback(phase, step, total)


class Refuse(ValueError):
    """The proposed operation cannot be performed as described."""


def redirected(s):
    attrs = getattr(s, "st_file_attributes", 0)
    # Windows reparse points and offline objects; macOS dataless placeholders.
    return (stat.S_ISLNK(s.st_mode) or bool(attrs & (0x400 | 0x1000 | 0x40000 | 0x400000))
            or bool(getattr(s, "st_flags", 0) & getattr(stat, "SF_DATALESS", 0x40000000)))


def root_path(value):
    path = Path(value).expanduser()
    s = path.lstat()
    if redirected(s) or not stat.S_ISDIR(s.st_mode):
        raise Refuse("Choose a local directory, not a link or placeholder.")
    return path.resolve(strict=True)


WIN_NAMES = {"AUX", "PRN", "CON", "NUL", "CONIN$", "CONOUT$"} | {
    prefix + str(num) for prefix in ("COM", "LPT") for num in "123456789¹²³"
}


def component(name):
    if (not name or name in (".", "..") or any(c in name for c in "/\\:\0")
            or name.rstrip(". ") != name or any(ord(c) < 32 for c in name)
            or name.casefold() in RESERVED
            or any(0xd800 <= ord(c) <= 0xdfff for c in name)
            or (os.name == "nt" and (any(c in name for c in '<>"|?*')
                or name.split(".")[0].rstrip().upper() in WIN_NAMES))):
        raise Refuse("Unsafe or reserved filename.")
    return name


def relative(value, *, allow_hold=False):
    if not isinstance(value, str) or not value or value.startswith("/"):
        raise Refuse("Expected a relative filename.")
    parts = value.split("/")
    if allow_hold and parts[:2] == [STATE, "held"] and len(parts) >= 3:
        parts = parts[2:]
    for part in parts:
        component(part)
    return value


def checked(root, name, *, create=False, hold=False):
    """Walk existing parents without accepting links or other mounts."""
    relative(name, allow_hold=hold)
    path = root
    device = root.stat().st_dev
    for part in name.split("/")[:-1]:
        path = path / part
        try:
            s = path.lstat()
        except FileNotFoundError:
            if not create:
                break
            path.mkdir(mode=0o700)
            s = path.lstat()
        if redirected(s) or not stat.S_ISDIR(s.st_mode) or s.st_dev != device:
            raise Refuse("Destination parent is not a plain directory on this volume.")
    return root / name


def exists(path):
    try:
        path.lstat()
        return True
    except FileNotFoundError:
        return False


@dataclass(frozen=True)
class Record:
    path: str
    size: int
    modified: int
    device: int
    inode: int

    @classmethod
    def read(cls, root, name, *, hold=False):
        s = checked(root, name, hold=hold).lstat()
        if (redirected(s) or not stat.S_ISREG(s.st_mode) or s.st_nlink != 1
                or s.st_dev != root.stat().st_dev):
            raise Refuse("A source is no longer a regular single-link file.")
        return cls(name, s.st_size, s.st_mtime_ns, s.st_dev, s.st_ino)


def snapshot(root, recursive, ignore=(), *, exclude=None):
    records, skipped = [], 0
    device = root.stat().st_dev

    def walk(directory):
        nonlocal skipped
        for path in sorted(directory.iterdir(), key=lambda p: p.name):
            name = path.relative_to(root).as_posix()
            progress("scan", len(records))
            if path.name.casefold() in RESERVED:
                continue
            if exclude and exclude(path):
                skipped += 1
                continue
            if any(fnmatch.fnmatchcase(s, pat) for s in (name, path.name)
                   for pat in ignore):
                skipped += 1
                continue
            s = path.lstat()
            if redirected(s) or s.st_dev != device:
                skipped += 1
            elif stat.S_ISDIR(s.st_mode):
                if recursive:
                    walk(path)
            elif stat.S_ISREG(s.st_mode) and s.st_nlink == 1:
                records.append(Record.read(root, name))
            else:
                skipped += 1

    walk(root)
    return sorted(records, key=lambda f: f.path), skipped


def key(path):
    return unicodedata.normalize("NFC", path).casefold()


def sync_folder(name):
    label = name.casefold()
    return (label in {"mobile documents", "cloudstorage", "onedrive", "dropbox",
                      "icloud drive", "google drive"}
            or label.startswith(("onedrive - ", "googledrive-")))


def office_busy(path):
    """Owner files are hints. Absence is not proof that a document is closed."""
    if path.name.startswith("~$"):
        return True
    suffix = path.suffix.casefold()
    if suffix in {".doc", ".docx", ".docm", ".dot", ".dotx", ".dotm"}:
        cuts = (0, 1, 2)
    elif suffix in {".xls", ".xlsx", ".xlsm", ".xlsb", ".xltx", ".xltm", ".ppt", ".pptx", ".pptm"}:
        cuts = (0,)
    else:
        return False
    return any(exists(path.with_name("~$" + path.name[i:]))
               for i in cuts if len(path.stem) > i)


def protected_input(path):
    if path.name.casefold().endswith(".icloud") or path.name.startswith("~$"):
        return True
    if sync_folder(path.name):
        return True
    return office_busy(path)


class Targets:
    """Reserve both current inputs and destinations earlier in this plan."""
    def __init__(self, root, files):
        self.root = root
        self.taken = {key(f.path) for f in files}
        self.next_id = {}

    def reserve(self, proposed, *, hold=False):
        p = PurePosixPath(proposed)
        if not hold and (any(sync_folder(part) for part in p.parts[:-1])
                         or p.name.startswith("~$")):
            raise Refuse("A destination would enter a reserved or synced location.")
        n = self.next_id.get(key(proposed), 0)
        while True:
            name = (p.with_name(f"{p.stem}_{n}{p.suffix}").as_posix()
                    if n else proposed)
            dest = checked(self.root, name, hold=hold)
            if key(name) not in self.taken and not exists(dest):
                self.taken.add(key(name))
                self.next_id[key(proposed)] = n + 1
                return name
            n += 1


@dataclass(frozen=True)
class Move:
    source: Record
    target: str
    digest: str = ""
    keep: str = ""


@dataclass
class Plan:
    command: str
    scanned: int
    skipped: int
    moves: list[Move] = field(default_factory=list)
    hashed: int = 0
    groups: int = 0
    journal: str = ""

    def token(self):
        blob = json.dumps(asdict(self), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(blob.encode()).hexdigest()[:16]

    def describe(self, applied=False, summary=False):
        out = {
            "command": self.command, "mode": "applied" if applied else "preview",
            "files": self.scanned, "skipped": self.skipped,
            "changes": len(self.moves), "bytes_moved": sum(m.source.size for m in self.moves),
        }
        if self.command == "dedup":
            out.update(candidates_hashed=self.hashed, groups=self.groups)
        if not summary:
            out["plan_id"] = self.token()
            out["moves"] = [
                {"from": m.source.path, "to": m.target, "bytes": m.source.size,
                 **({"keep": m.keep, "sha256": m.digest} if m.keep else {})}
                for m in self.moves
            ]
        return out
