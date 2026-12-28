"""Local-only desktop engine. A native file chooser supplies the sole root.

One UTF-8 line per command with a native-only D prefix or Q + JSON from the UI.
Responses are ASCII JSON. No network or globally saved path history.
"""

from __future__ import annotations

import json
import os
import stat
import sys
import time
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread

from escape_file_tools import __version__, journal
from escape_file_tools.dedup import find_duplicates
from escape_file_tools.demo import SAMPLE, populate
from escape_file_tools.organize import organize_by_extension
from escape_file_tools.rename import batch_rename
from escape_file_tools.utils import (
    STATE,
    redirected,
    root_path,
    snapshot,
    watch,
)


class Stop(Exception):
    pass


class Problem(Exception):
    pass


PROTECTED = (
    ".app",
    ".bundle",
    ".framework",
    ".photoslibrary",
    ".photolibrary",
    ".library",
    ".musiclibrary",
    ".imovielibrary",
    ".sparsebundle",
    ".pages",
    ".key",
    ".numbers",
    ".rtfd",
    ".xcodeproj",
    ".xcworkspace",
    ".icloud",
    ".pvm",
    ".vmwarevm",
    ".localized",
    ".kext",
    ".pkgdir",
)
SKIP = {
    "desktop.ini",
    "thumbs.db",
    "$recycle.bin",
    "system volume information",
    "node_modules",
    "__macosx",
    "lost+found",
}


def ignored(path):
    name = path.name.casefold()
    if name.startswith(".") or name in SKIP or name.endswith(PROTECTED):
        return True
    info = path.lstat()
    if redirected(info) or bool(getattr(info, "st_file_attributes", 0) & 0x6):
        return True
    return stat.S_ISDIR(info.st_mode) and (path / ".git").exists()


def allowed(path):
    if not path.is_absolute() or str(path).startswith(("//", "\\\\")):
        raise Problem("scope")
    root = root_path(path)
    # Protect broad roots, package contents, tool state and known system folders.
    if (
        root == root.parent
        or root == Path.home().resolve()
        or root in Path(sys.executable).resolve().parents
        or any(
            p.casefold() == STATE or p.casefold().endswith(PROTECTED)
            for p in root.parts
        )
    ):
        raise Problem("scope")
    if os.name == "nt":
        if root.parts[1].casefold() in {
            "windows",
            "program files",
            "program files (x86)",
            "programdata",
            "$recycle.bin",
            "system volume information",
        }:
            raise Problem("scope")
        if root.name.casefold() == "users" and len(root.parts) == 2:
            raise Problem("scope")
    elif str(root) in {
        "/Users",
        "/Volumes",
        "/private",
        "/tmp",
        "/var",
        "/home",
        "/private/tmp",
        "/private/var",
        "/opt",
        "/mnt",
        "/media",
    } or root.parts[1] in {
        "bin",
        "lib",
        "usr",
        "System",
        "Library",
        "etc",
        "sys",
        "boot",
        "dev",
        "proc",
        "Applications",
        "sbin",
    }:
        raise Problem("scope")
    if any(
        part.casefold() in {"mobile documents", "cloudstorage", "onedrive", "dropbox"}
        or part.casefold().startswith("onedrive - ")
        for part in root.parts
    ):
        raise Problem("cloud")
    if (
        any(part.casefold() == ".git" for part in root.parts)
        or (root / ".git").exists()
    ):
        raise Problem("repo")
    return root


def issue(exc):
    if isinstance(exc, Problem):
        return str(exc)
    if isinstance(exc, Stop):
        return "cancel"
    if isinstance(exc, PermissionError):
        return "permission"
    if isinstance(exc, FileNotFoundError):
        return "missing"
    message = str(exc).lower()
    for word, code in [
        ("occupied", "occupied"),
        ("missing", "missing"),
        ("replaced or edited", "edited"),
        ("changed", "stale"),
        ("busy", "busy"),
        ("unfinished", "pending"),
        ("journal", "history"),
        ("manifest", "history"),
        ("history", "history"),
        ("batch stopped", "pending"),
        ("reserved filename", "names"),
        ("unsafe", "names"),
        ("placeholder", "scope"),
        ("too long", "names"),
        ("space left", "full"),
        ("not supported", "volume"),
    ]:
        if word in message:
            return code
    if isinstance(exc, OSError):
        return "io"
    return "refused"


class Session:
    def __init__(self):
        self.root = self.demo = self.identity = self.plan = None
        self.keepers = {}
        self.settings = {}

    def close(self):
        if self.demo:
            self.demo.cleanup()
            self.demo = None

    def select(self, folder=None):
        new_sample = None
        if folder is None:
            new_sample = TemporaryDirectory(prefix="TidyStage-demo-")
            folder = Path(new_sample.name).resolve()
            populate(folder)
        root = allowed(Path(folder))
        st = root.stat()
        journal.history(root)
        self.close()
        self.demo, self.root = new_sample, root
        self.identity = st.st_dev, st.st_ino
        self.plan = None
        self.keepers = {}
        return self.state("folder")

    def state(self, kind, **more):
        pending = False
        batches = 0
        if self.root:
            entries = journal.history(self.root)
            pending = any(p.suffix == ".pending" for p in entries)
            batches = len(entries)
        return dict(
            kind=kind,
            name=self.root.name if self.root else "",
            folder="" if self.demo or not self.root else str(self.root),
            sample=bool(self.demo),
            pending=pending,
            batches=batches,
            **more,
        )

    def ensure(self):
        if not self.root:
            raise Problem("scope")
        st = self.root.lstat()
        if redirected(st) or (st.st_dev, st.st_ino) != self.identity:
            raise Problem("stale")

    def build(self):
        settings = self.settings
        action = settings.get("action")
        if action == "undo":
            return journal.undo_plan(self.root)
        if action not in ("dedup", "organize", "rename"):
            raise Problem("refused")
        if any(p.suffix == ".pending" for p in journal.history(self.root)):
            raise Problem("pending")
        files, skipped = snapshot(
            self.root, settings.get("recursive") is True, exclude=ignored
        )
        if action == "dedup":
            return find_duplicates(self.root, files, skipped, keepers=self.keepers)
        if action == "organize":
            return organize_by_extension(self.root, files, skipped)
        prefix = settings.get("prefix", "")
        start = settings.get("start", 1)
        suffix = settings.get("suffix", "")
        if (
            type(start) is not int
            or start < 0
            or start > 99999999
            or any(
                not isinstance(x, str)
                or len(x) > 80
                or any(c in x for c in '<>:"/\\|?*')
                for x in [prefix, suffix]
            )
        ):
            raise Problem("names")
        return batch_rename(
            self.root,
            files,
            skipped,
            prefix=prefix,
            suffix=suffix,
            date=settings.get("date") is True,
            start=start,
        )

    def command(self, q):
        verb = q.get("op")
        if verb == "sample":
            return self.select()
        if verb == "hello":
            return {"kind": "hello", "version": __version__, "system": sys.platform}
        self.ensure()
        if verb == "preview":
            self.plan = None
            self.settings = dict(q.get("settings", {}))
            self.keepers = {}
            self.plan = self.build()
        elif verb in ("keep", "apply"):
            plan, self.plan = self.plan, None
            if not plan or q.get("id") != plan.token() or self.build() != plan:
                raise Problem("stale")
            if verb == "keep":
                i = q.get("index")
                if (
                    plan.command != "dedup"
                    or type(i) is not int
                    or i not in range(len(plan.moves))
                ):
                    raise Problem("stale")
                candidate = plan.moves[i]
                self.keepers[candidate.digest] = candidate.source.path
                self.plan = self.build()
            else:
                selected = q.get("indexes")
                if q.get("confirmed") is not True or type(selected) is not list:
                    raise Problem("confirm")
                if (
                    any(
                        type(i) is not int or i not in range(len(plan.moves))
                        for i in selected
                    )
                    or len(set(selected)) != len(selected)
                    or (not selected and not plan.journal)
                    or (plan.command == "undo" and len(selected) != len(plan.moves))
                ):
                    raise Problem("confirm")
                chosen = [plan.moves[i] for i in sorted(selected)]
                self.ensure()
                journal.apply(self.root, replace(plan, moves=chosen))
                verified = False
                if (
                    self.demo
                    and plan.command == "undo"
                    and not journal.history(self.root)
                ):
                    result = {
                        f.path: (self.root / f.path).read_bytes()
                        for f in snapshot(self.root, True)[0]
                    }
                    verified = result == {
                        n: t.encode("utf8") for n, t in SAMPLE.items()
                    }
                    if not verified:
                        raise Problem("edited")
                return self.state(
                    "done", count=len(chosen), action=plan.command, verified=verified
                )
        else:
            raise Problem("refused")
        return self.state(
            "plan", plan=self.plan.describe(), journal=bool(self.plan.journal)
        )


def run(stream, send):
    session = Session()
    stop = Event()
    job = None

    def execute(line):
        stamp = [0.0, "", 0, 0]
        cancellable = False

        def notify(phase, step=0, total=0):
            if cancellable and stop.is_set():
                raise Stop()
            now = time.monotonic()
            if phase == "read":
                phase, step, total = stamp[1:]
            if now - stamp[0] > 0.12:
                stamp[:] = now, phase, step, total
                send(dict(kind="progress", phase=phase, step=step, total=total))

        t = watch.set(notify)
        try:
            if line.startswith("D"):
                result = session.select(json.loads(line[1:]))
            elif line.startswith("Q"):
                query = json.loads(line[1:])
                cancellable = query.get("op") in ("preview", "keep")
                result = session.command(query)
                if cancellable and stop.is_set():
                    raise Stop()
            else:
                raise Problem("refused")
        except Exception as exc:
            session.plan = None
            result = {"kind": "error", "code": issue(exc)}
            try:
                result = session.state("error", code=issue(exc))
            except Exception:
                pass
        finally:
            watch.reset(t)
        send(result)

    try:
        for raw in stream:
            line = raw.decode("utf-8").rstrip("\r\n")
            if line == "C":
                stop.set()
                continue
            if job:
                job.join()
            stop.clear()
            job = Thread(target=execute, args=(line,))
            job.start()
    finally:
        if job:
            job.join()
        session.close()


def main():
    def emit(message):
        try:
            sys.stdout.buffer.write(
                json.dumps(message, ensure_ascii=True, separators=(",", ":")).encode(
                    "ascii"
                )
                + b"\n"
            )
            sys.stdout.buffer.flush()
        except (BrokenPipeError, OSError):
            # A window closing must never interrupt an in-progress move.
            pass

    run(sys.stdin.buffer, emit)


if __name__ == "__main__":
    main()
