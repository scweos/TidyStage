"""Local-only desktop engine. A native file chooser supplies each approved root.

One UTF-8 line per command with a native-only D prefix or Q + JSON from the UI.
Responses are ASCII JSON. No network. Only explicit version tracking stores folder history.
"""

from __future__ import annotations

import contextlib
import json
import os
import stat
import sys
import time
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread

if __package__:
    from .example import exercise
    from .versions import HistoryError, Versions, plain, private_folder, uid
else:
    from example import exercise
    from versions import HistoryError, Versions, plain, private_folder, uid

from escape_file_tools import __version__, journal
from escape_file_tools.dedup import find_duplicates
from escape_file_tools.demo import SAMPLE, populate
from escape_file_tools.organize import organize_by_extension
from escape_file_tools.rename import batch_rename
from escape_file_tools.utils import (
    STATE,
    protected_input,
    sync_folder,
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
    return stat.S_ISDIR(info.st_mode) and (
        sync_folder(path.name) or (path / ".git").exists()
    )


def skip_cleanup(path):
    # The history observer still needs to observe edits and owner-file hints.
    return ignored(path) or protected_input(path)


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
    if any(sync_folder(part) for part in root.parts):
        raise Problem("cloud")
    if (
        any(part.casefold() == ".git" for part in root.parts)
        or (root / ".git").exists()
    ):
        raise Problem("repo")
    return root


def issue(exc):
    if isinstance(exc, HistoryError):
        return "versions"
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


def read_pref(store, name, fallback):
    try:
        root = store.lstat()
        path = store / name
        if (
            redirected(root)
            or store.resolve() != store
            or (
                os.name == "posix"
                and (root.st_uid != os.getuid() or root.st_mode & 0o077)
            )
            or not plain(path.lstat())
            or path.stat().st_size > 262144
        ):
            return fallback
        return json.loads(path.read_text("utf8"))
    except (OSError, RuntimeError, ValueError):
        return fallback


def save_pref(store, name, value):
    store.mkdir(mode=0o700, parents=True, exist_ok=True)
    root = store.lstat()
    if (
        redirected(root)
        or store.resolve() != store
        or (os.name == "posix" and (root.st_uid != os.getuid() or root.st_mode & 0o077))
    ):
        raise HistoryError()
    temp = store / (uid() + ".tmp")
    fd = os.open(temp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf8") as out:
            json.dump(value, out)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temp, store / name)
    finally:
        with contextlib.suppress(FileNotFoundError):
            temp.unlink()


def overlaps(a, b):
    return a == b or a in b.parents or b in a.parents


LOCALES = ("en-US", "zh-TW", "fr-FR", "uk-UA")


class Session:
    def __init__(self, store=None):
        self.store = store or private_folder()
        self.pool = {}
        self.refs = {}
        self.restored = False
        self.testing = store is None and bool(os.environ.get("TIDYSTAGE_TEST"))
        self.tracker = None
        self.exercise = False
        self.root = self.demo = self.identity = self.plan = None
        self.keepers = {}
        self.settings = {}

    def close(self):
        self.detach()
        for t in self.pool.values():
            t.close()
        self.pool.clear()

    def detach(self):
        if self.tracker and self.pool.get(self.tracker.scope) is not self.tracker:
            self.tracker.close()
        self.tracker = None
        self.exercise = False
        if self.demo:
            self.demo.cleanup()
            self.demo = None

    def select(self, folder=None, exercise_mode=False):
        new_sample = None
        if folder is None:
            new_sample = TemporaryDirectory(prefix="TidyStage-demo-")
            folder = Path(new_sample.name).resolve()
            if not exercise_mode:
                populate(folder)
        root = allowed(Path(folder))
        st = root.stat()
        journal.history(root)
        self.detach()
        self.demo, self.root = new_sample, root
        self.identity = st.st_dev, st.st_ino
        self.plan = None
        self.keepers = {}
        self.exercise = exercise_mode
        if exercise_mode:
            # Keep the disposable database outside the demo's observed root.
            root = root / "Samples"
            root.mkdir()
            self.root = root
            self.identity = (root.stat().st_dev, root.stat().st_ino)
            self.tracker = Versions(
                root, ignored, Path(self.demo.name).resolve() / ".private"
            )
            exercise(self.tracker)
        elif not new_sample:
            t = Versions(root, ignored, self.store)
            self.tracker = self.pool.get(t.scope, t)
            if self.tracker is t:
                try:
                    # A database outside the active list is history only.
                    t.connect()
                    t.enabled = False
                except Exception:
                    t.issue = "history"
        return self.state("folder")

    def watched(self):
        result = []
        for key, root in self.refs.items():
            t = self.pool.get(key)
            result.append(
                dict(
                    key=key,
                    name=root.name,
                    path=str(root),
                    active=bool(t and t.enabled),
                    unavailable=not t or bool(t.issue),
                )
            )
        return result

    def update_list(self, refs):
        save_pref(self.store, "folders.json", {k: str(p) for k, p in refs.items()})
        self.refs = refs

    def attach(self, key, root):
        if key in self.pool:
            t = self.pool[key]
            t.check_root()
            return t
        if allowed(root) != root:
            raise Problem("scope")
        t = Versions(root, ignored, self.store)
        if t.scope != key or any(overlaps(root, x.root) for x in self.pool.values()):
            raise Problem("scope")
        t.check_root()
        try:
            if not t.connect():
                raise HistoryError()
            if t.enabled:
                if any(p.suffix == ".pending" for p in journal.history(root)):
                    t.pause()
                else:
                    t.start(automatic=True)
            self.pool[key] = t
        except Exception:
            t.close()
            raise
        return t

    def restore(self):
        if self.restored or self.testing:
            return
        self.restored = True
        if os.path.lexists(self.store / "folders.json"):
            data = read_pref(self.store, "folders.json", {})
            if isinstance(data, dict):
                for key, name in data.items():
                    if (
                        len(key) == 64
                        and all(c in "0123456789abcdef" for c in key)
                        and isinstance(name, str)
                        and Path(name).is_absolute()
                    ):
                        self.refs[key] = Path(name)
        else:
            # v0.4 kept only the last selected root.
            old = Versions.last(self.store)
            if old:
                try:
                    previous = Versions(allowed(old), ignored, self.store)
                    if previous.connect() and previous.enabled:
                        self.refs[previous.scope] = old
                    previous.close()
                except Exception:
                    pass
        for key, root in self.refs.items():
            # A disconnected volume must not disable other folders.
            try:
                self.attach(key, root)
            except Exception:
                continue

    def forget(self, key):
        if key not in self.refs:
            raise Problem("scope")
        t = self.pool.get(key)
        if t:
            t.pause()
        self.update_list({k: p for k, p in self.refs.items() if k != key})
        self.pool.pop(key, None)
        if t and self.tracker is not t:
            t.close()

    def wake(self):
        for t in self.pool.copy().values():
            if t.enabled:
                t.pulse.set()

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
            exercise=self.exercise,
            watches=self.watched(),
            recording=bool(self.tracker and self.tracker.enabled),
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
            self.root, settings.get("recursive") is True, exclude=skip_cleanup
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
        if verb == "language":
            locale = q.get("locale")
            if locale not in LOCALES:
                raise Problem("refused")
            try:
                if not self.testing:
                    save_pref(self.store, "language.json", locale)
            except (OSError, HistoryError):
                return {"kind": "language", "error": True}
            return {"kind": "language", "locale": locale}
        if verb in ("hello", "boot"):
            self.restore()
            locale = (
                read_pref(self.store, "language.json", "en-US")
                if not self.testing
                else "en-US"
            )
            return dict(
                locale=locale if locale in LOCALES else "en-US",
                kind=verb,
                version=__version__,
                system=sys.platform,
                resume=bool(self.refs),
                watches=self.watched(),
            )
        if verb == "resumeVersions":
            self.restore()
            if not self.root and self.pool:
                t = next(
                    (t for t in self.pool.values() if t.enabled),
                    next(iter(self.pool.values())),
                )
                return self.select(t.root)
            return {"kind": "dismiss", "watches": self.watched()}
        if verb == "watchList":
            return {"kind": "watchList", "watches": self.watched()}
        if verb in ("watchOpen", "watchRemove"):
            key = q.get("key")
            if not isinstance(key, str) or key not in self.refs:
                raise Problem("scope")
            if verb == "watchRemove":
                if q.get("confirmed") is not True:
                    raise Problem("confirm")
                self.forget(key)
                return {"kind": "watchList", "watches": self.watched()}
            return self.select(self.attach(key, self.refs[key]).root)
        if verb == "versionSample":
            return self.select(exercise_mode=True)
        if verb == "versionView" and (
            not self.root or q.get("folder") != ("" if self.demo else str(self.root))
        ):
            return {"kind": "versionView", "ignore": True}
        self.ensure()
        if verb == "versionLocate":
            if (
                sys.platform != "darwin"
                or self.demo
                or not self.tracker
                or q.get("folder") != str(self.root)
            ):
                return {"kind": "locateMiss"}
            try:
                return {"kind": "locateFile", "path": self.tracker.locate(q.get("key"))}
            except (OSError, ValueError, HistoryError):
                return {"kind": "locateMiss"}
        if verb in {"versionView", "versionStart", "versionPause", "versionClear"}:
            t = self.tracker
            if not t or (self.demo and not self.exercise):
                raise Problem("scope")
            left = 0
            if verb != "versionView":
                if self.demo or q.get("folder") != str(self.root):
                    raise Problem("scope")
                self.plan = None
                if verb == "versionStart":
                    if q.get("confirmed") is not True:
                        raise Problem("confirm")
                    if any(p.suffix == ".pending" for p in journal.history(self.root)):
                        raise Problem("pending")
                    if any(
                        k != t.scope and overlaps(self.root, p)
                        for k, p in self.refs.items()
                    ):
                        raise Problem("overlap")
                    t.check_root()
                    t.connect(True)
                    prior = self.refs
                    self.update_list({t.scope: self.root, **prior})
                    try:
                        t.start(markers=q.get("markers") is True)
                    except Exception:
                        t.pause()
                        self.update_list(prior)
                        raise
                    self.pool[t.scope] = t
                if verb == "versionPause":
                    t.pause()
                if verb == "versionClear":
                    if q.get("confirmed") is not True:
                        raise Problem("confirm")
                    if t.scope in self.refs:
                        self.forget(t.scope)
                    left = t.clear()
            contents = t.view(
                q.get("selected"), q.get("search", ""), q.get("offset", 0)
            )
            return self.state(verb, view=contents, seq=q.get("seq"), left=left)
        if self.exercise:
            raise Problem("scope")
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
                # Do not let a parent observer index an intermediate move.
                with contextlib.ExitStack() as locks:
                    for t in self.pool.values():
                        if overlaps(t.root, self.root):
                            locks.enter_context(t.lock)
                    journal.apply(self.root, replace(plan, moves=chosen))
                self.wake()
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
            if line == "F":
                session.wake()
                continue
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
