"""Folder-scoped observation. A candidate never authorizes a move or a deletion."""

import hashlib
import json
import os
import sqlite3
import stat
import sys
import threading
import time
from pathlib import Path

from escape_file_tools.utils import checked, redirected, relative

if __package__:
    from . import documents

    if sys.platform == "darwin":
        from . import macids
else:
    import documents

    if sys.platform == "darwin":
        import macids

MAC = sys.platform == "darwin"
POSSIBLE = {"open", "same", "office", "content", "replace", "lost"}
MAX_SIZE = 512 * 1024 * 1024
MAX_FILES = 10000
MAX_EVENTS = 60000


def uid():
    return os.urandom(16).hex()


def private_folder():
    home = Path.home()
    if MAC:
        return home / "Library/Application Support/TidyStage/Versions"
    if os.name == "nt":
        return (
            Path(os.environ.get("LOCALAPPDATA", str(home / "AppData/Local")))
            / "TidyStage/Versions"
        )
    return home / ".local/state/tidystage/versions"


def identity(st):
    return [st.st_dev, st.st_ino]


def stamp(st):
    return [
        st.st_dev,
        st.st_ino,
        st.st_size,
        st.st_mtime_ns,
        st.st_ctime_ns,
        int(getattr(st, "st_birthtime", 0) * 1000000),
    ]


def plain(st):
    return stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and not redirected(st)


def digest(obj):
    return hashlib.sha256(
        json.dumps(
            obj, sort_keys=True, ensure_ascii=True, separators=(",", ":")
        ).encode("ascii")
    ).hexdigest()


def matches_handle(st, expected):
    """Compare an open handle with the identity observed through the path."""
    actual = stamp(st)
    if sys.platform == "win32":
        # CPython issue 157671: stat and fstat can use different clocks for
        # ctime. Compare ctime only within one API, never across the two.
        return actual[:4] == expected[:4] and actual[5:] == expected[5:]
    return actual == expected


def safe_open(root, name, expected):
    relative(name)
    path = checked(root, name)
    before = path.lstat()
    if not plain(before) or stamp(before) != expected:
        raise ValueError("File changed")
    flag = (
        os.O_RDONLY
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_BINARY", 0)
    )
    if os.name == "posix":
        parts = name.split("/")
        parent = os.open(root, os.O_DIRECTORY | flag)
        try:
            for part in parts[:-1]:
                child = os.open(part, os.O_DIRECTORY | flag, dir_fd=parent)
                os.close(parent)
                parent = child
            fd = os.open(parts[-1], flag, dir_fd=parent)
        finally:
            os.close(parent)
    else:
        fd = os.open(path, flag)
    stream = os.fdopen(fd, "rb")
    st = os.fstat(fd)
    if not plain(st) or not matches_handle(st, expected):
        stream.close()
        raise ValueError("File changed")
    return stream


class HistoryError(Exception):
    pass


class Cancelled(Exception):
    pass


class Versions:
    def __init__(self, root, ignored, store=None):
        self.root = root
        self.ignored = ignored
        self.store = store or private_folder()
        self.identity = identity(root.lstat())
        self.scope = digest([str(root), self.identity])
        self.stop = threading.Event()
        self.pulse = threading.Event()
        self.lock = threading.RLock()
        self.thread = None
        self.enabled = self.markers = False
        self.connection = None
        self.issue = ""
        self.generation = 0
        self.skipped = self.unmarked = 0
        self.owners = set()
        self.closed = {}
        self.observed = {}
        self.pending = False
        self.active = {}
        self.log = {}
        self.head = ""
        self.salt = ""
        self.loading = False

    @staticmethod
    def last(store=None):
        base = store or private_folder()
        p = base / "last.json"
        try:
            if (
                redirected(base.lstat())
                or not plain(p.lstat())
                or p.stat().st_size > 65536
            ):
                return None
            ref = json.loads(p.read_text("utf8"))
            target = Path(ref["folder"])
            if not target.is_absolute() or target.resolve(strict=True) != target:
                return None
            if identity(target.lstat()) != ref["identity"]:
                return None
            return target
        except (OSError, ValueError, KeyError, TypeError, RuntimeError):
            return None

    def connect(self, create=False):
        if self.connection is not None:
            return True
        db = self.store / (self.scope + ".sqlite3")
        if not create and not db.exists():
            return False
        self.store.mkdir(mode=0o700, parents=True, exist_ok=True)
        st = self.store.lstat()
        if (
            redirected(st)
            or not stat.S_ISDIR(st.st_mode)
            or self.store.resolve() != self.store
        ):
            raise HistoryError()
        if os.name == "posix" and (st.st_uid != os.getuid() or st.st_mode & 0o077):
            raise HistoryError()
        if not db.exists():
            fd = os.open(db, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
        if not plain(db.lstat()):
            raise HistoryError()
        con = sqlite3.connect(str(db), timeout=1, check_same_thread=False)
        try:
            con.execute("PRAGMA trusted_schema=OFF")
            con.execute("PRAGMA secure_delete=ON")
            con.execute(
                "CREATE TABLE IF NOT EXISTS info (n INTEGER PRIMARY KEY, data TEXT)"
            )
            con.execute(
                "CREATE TABLE IF NOT EXISTS events (k TEXT PRIMARY KEY, body TEXT, h TEXT)"
            )
            con.execute(
                "CREATE TABLE IF NOT EXISTS files (name TEXT PRIMARY KEY, data TEXT)"
            )
            row = con.execute("SELECT data FROM info WHERE n=1").fetchone()
            if row:
                data = json.loads(row[0])
                if data["scope"] != self.scope:
                    raise HistoryError()
                self.salt = data["salt"]
                self.markers = MAC and data["markers"] is True
                self.generation = data["generation"]
                head = ""
                for key, body, h in con.execute(
                    "SELECT k,body,h FROM events ORDER BY rowid"
                ):
                    e = json.loads(body)
                    if (
                        e["id"] != key
                        or e["prev"] != head
                        or h != digest(e)
                        or (e["parent"] and e["parent"] not in self.log)
                    ):
                        raise HistoryError()
                    relative(e["path"])
                    self.log[key] = e
                    head = h
                if head != data["head"]:
                    raise HistoryError()
                self.head = head
                for name, raw in con.execute("SELECT name,data FROM files"):
                    item = json.loads(raw)
                    e = self.log[item["id"]]
                    if e["path"] != name or e["sha"] != item["sha"]:
                        raise HistoryError()
                    self.active[name] = item
                if data.get("index") != digest(self.active) or data.get(
                    "options"
                ) != digest([data["enabled"], data["markers"], self.salt]):
                    raise HistoryError()
                self.enabled = data["enabled"] is True
            elif not create:
                con.close()
                return False
            else:
                self.salt = uid()
            self.connection = con
            return True
        except Exception:
            con.close()
            self.enabled = False
            self.active.clear()
            self.log.clear()
            raise HistoryError()

    def persist(self, new, events):
        con = self.connection
        generation = self.generation + 1
        head = self.head
        with con:
            con.execute("BEGIN IMMEDIATE")
            row = con.execute("SELECT data FROM info WHERE n=1").fetchone()
            if (json.loads(row[0])["generation"] if row else 0) != self.generation:
                raise HistoryError()
            for e in events:
                e["prev"] = head
                head = digest(e)
                con.execute(
                    "INSERT INTO events VALUES (?,?,?)", (e["id"], json.dumps(e), head)
                )
            for path in self.active.keys() - new.keys():
                con.execute("DELETE FROM files WHERE name=?", (path,))
            for path, item in new.items():
                if item != self.active.get(path):
                    con.execute(
                        "INSERT OR REPLACE INTO files VALUES (?,?)",
                        (path, json.dumps(item)),
                    )
            meta = dict(
                index=digest(new),
                options=digest([self.enabled, self.markers, self.salt]),
                scope=self.scope,
                markers=self.markers,
                enabled=self.enabled,
                salt=self.salt,
                head=head,
                generation=generation,
            )
            con.execute("INSERT OR REPLACE INTO info VALUES (1,?)", (json.dumps(meta),))
        self.generation = generation
        self.head = head
        self.log.update((e["id"], e) for e in events)
        self.active = new

    def check_root(self):
        st = self.root.lstat()
        if (
            redirected(st)
            or identity(st) != self.identity
            or self.root.resolve(strict=True) != self.root
            or not stat.S_ISDIR(st.st_mode)
            or (self.root / ".git").exists()
            or self.root == self.store
            or self.root in self.store.parents
            or self.store in self.root.parents
        ):
            raise HistoryError()

    def start(self, markers=False, automatic=False, background=True):
        self.check_root()
        self.connect(True)
        if self.thread and self.thread.is_alive():
            return
        self.stop.clear()
        self.pulse.clear()
        if not automatic:
            self.markers = markers is True and MAC
        self.enabled = True
        self.issue = ""
        self.owners = set()
        self.closed.clear()
        self.observed.clear()
        self.pending = False
        self.persist(self.active, [])
        temp = self.store / (uid() + ".tmp")
        with temp.open("x", encoding="utf8") as out:
            json.dump(dict(folder=str(self.root), identity=self.identity), out)
        os.replace(temp, self.store / "last.json")
        if background:
            self.loading = True
            self.thread = threading.Thread(
                target=self.work, daemon=True, name="TidyStage versions"
            )
            self.thread.start()
        else:
            self.scan()

    def work(self):
        try:
            while not self.stop.is_set():
                try:
                    self.scan()
                except Cancelled:
                    return
                except (OSError, ValueError, sqlite3.Error, HistoryError):
                    self.issue = "history"
                    self.enabled = False
                    return
                finally:
                    self.loading = False
                # FSEvents wakes us promptly on macOS. Poll even if notifications drop.
                self.pulse.wait(0.55 if self.pending else (5.0 if MAC else 2.0))
                self.pulse.clear()
                if self.stop.wait(0.32):
                    return
        except Exception:
            self.issue = "history"
            self.enabled = False
        finally:
            self.loading = False

    def halt(self):
        self.stop.set()
        self.pulse.set()
        if self.thread:
            self.thread.join()
        self.thread = None

    def pause(self):
        self.halt()
        self.enabled = False
        if self.connection:
            self.persist(self.active, [])

    def close(self):
        self.halt()
        if self.connection:
            self.connection.close()
        self.connection = None

    def clear(self):
        self.pause()
        self.check_root()
        remaining = 0
        if not self.connection:
            return remaining
        if MAC:
            for name, item in self.active.items():
                if not item.get("marked"):
                    continue
                try:
                    with safe_open(self.root, name, item["stamp"]) as stream:
                        if not macids.remove(stream.fileno(), self.label(item["id"])):
                            remaining += 1
                except (OSError, ValueError):
                    remaining += 1
        with self.connection:
            self.connection.execute("DELETE FROM files")
            self.connection.execute("DELETE FROM events")
            self.connection.execute("DELETE FROM info")
        self.close()
        if self.last(self.store) == self.root:
            (self.store / "last.json").unlink()
        self.active.clear()
        self.log.clear()
        self.generation = 0
        self.head = ""
        self.salt = ""
        self.markers = False
        self.issue = ""
        self.skipped = self.unmarked = 0
        return remaining

    def inspect(self):
        seen = {}
        locks = set()
        skipped = 0
        queue = [self.root]
        while queue:
            directory = queue.pop()
            if self.stop.is_set():
                raise Cancelled()
            if (
                redirected(directory.lstat())
                or directory.resolve(strict=True) != directory
            ):
                raise HistoryError()
            for path in directory.iterdir():
                if self.stop.is_set():
                    raise Cancelled()
                try:
                    name = path.relative_to(self.root).as_posix()
                    if path.name.startswith("~$"):
                        if plain(path.lstat()):
                            locks.add(name)
                        continue
                    if path.name.startswith((".", "~")):
                        continue
                    st = path.lstat()
                    if (
                        self.ignored(path)
                        or st.st_dev != self.identity[0]
                        or path.name.casefold()
                        in {"mobile documents", "cloudstorage", "dropbox", "onedrive"}
                        or path.name.casefold().startswith("onedrive - ")
                    ):
                        skipped += 1
                        continue
                    if stat.S_ISDIR(st.st_mode):
                        queue.append(path)
                    elif plain(st) and st.st_size <= MAX_SIZE:
                        relative(name)
                        seen[name] = stamp(st)
                        if len(seen) > MAX_FILES:
                            raise HistoryError()
                    else:
                        skipped += 1
                except FileNotFoundError:
                    continue
                except (PermissionError, ValueError):
                    skipped += 1
        return seen, locks, skipped

    def read(self, path, stamp0):
        h = hashlib.sha256()
        with safe_open(self.root, path, stamp0) as stream:
            opened = stamp(os.fstat(stream.fileno()))
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                if self.stop.is_set():
                    raise Cancelled()
                h.update(chunk)
            shape = documents.features(stream, path, bytes.fromhex(self.salt))
            marker = macids.read(stream.fileno()) if self.markers else ""
            if stamp(os.fstat(stream.fileno())) != opened:
                raise ValueError("File changed")
        return h.hexdigest(), shape, marker

    def label(self, key):
        # Avoid exporting the private, per-folder key or a folder identifier.
        prefix = hashlib.blake2s(
            key.encode("ascii"), key=bytes.fromhex(self.salt), digest_size=16
        ).hexdigest()
        return prefix + "." + key

    def tag(self, path, item, marker):
        if not self.markers:
            return
        target = self.label(item["id"])
        if marker == target:
            item["marked"] = True
            return
        if marker is None or (marker and self.label(marker[33:]) != marker):
            return
        try:
            with safe_open(self.root, path, item["stamp"]) as stream:
                if self.stop.is_set():
                    raise Cancelled()
                if macids.write(stream.fileno(), marker, target):
                    after = stamp(os.fstat(stream.fileno()))
                    if after[:4] == item["stamp"][:4]:
                        item["stamp"] = after
                        item["marked"] = True
        except (ValueError, OSError):
            pass

    def choose(
        self, path, st, sha, shape, marker, seen, by_inode, by_sha, office, curr, prior
    ):
        """Only a pre-existing ID or file identity yields an observed link."""
        prev = self.active.get(path)
        token = marker[33:] if marker and self.label(marker[33:]) == marker else None
        source = self.log.get(token)
        exact = by_inode.get(tuple(st[:2]))
        if exact:
            old = self.active[exact]
            samebirth = old["stamp"][5] == st[5]
            if (exact == path or exact not in seen) and (
                samebirth or token == old["id"]
            ):
                if exact == path and sha == old["sha"]:
                    return old["id"], "unchanged", []
                if token in (None, old["id"]) and (samebirth or old["sha"] == sha):
                    return old["id"], "rename" if old["sha"] == sha else "edit", []
        if source:
            original = source["path"]
            other = self.active.get(original)
            if (
                original != path
                and original in seen
                and other
                and other["id"] == token
                and sha == source["sha"]
                and other.get("marked")
                and seen[original][:4] == other["stamp"][:4]
                and seen[original][5] == other["stamp"][5]
            ):
                return token, "copy", []
            # Stale or modified tags never establish a definite parent.
            if source["sha"] == sha or documents.match(source["features"], shape):
                return token, "lost", []
        category = documents.family(path)
        if prev:
            if sha == prev["sha"] or (
                category and documents.match(prev["features"], shape)
            ):
                return prev["id"], "replace", []
            return None, "replaced", []
        if not self.active:
            return None, "first", []
        same = by_sha.get(sha, []) if st[2] else []
        if category and shape:
            similar = [
                n
                for n in office.get(category, [])
                if n in seen and documents.match(self.active[n]["features"], shape)
            ]
            if path in curr:
                locked = [
                    n
                    for n in similar
                    if n not in curr and (n in prior or n in self.closed)
                ]
                if len(locked) == 1:
                    return self.active[locked[0]]["id"], "office", []
                if len(locked) > 1:
                    return None, "ambiguous", locked[:8]
                # Some Word builds keep the old lock even after Save As.
                opened = [n for n in similar if n in prior and n in curr]
                if len(opened) == 1:
                    return self.active[opened[0]]["id"], "open", []
            if not same:
                if len(similar) == 1:
                    return self.active[similar[0]]["id"], "content", []
                if len(similar) > 1:
                    return None, "ambiguous", similar[:8]
        if len(same) == 1:
            return self.active[same[0]]["id"], "same", []
        if len(same) > 1:
            return None, "ambiguous", same[:8]
        return None, "first", []

    def scan(self):
        with self.lock:
            self.check_root()
            seen, locks, skipped = self.inspect()
            now = time.monotonic()
            prior = self.owners
            owners = {
                name
                for name in seen
                if any(alias in locks for alias in documents.owner_names(name))
            }
            self.closed = {
                p: t
                for p, t in self.closed.items()
                if now - t <= 12 and p not in owners
            }
            self.closed.update({p: now for p in prior - owners})
            self.owners = owners
            self.pending = False
            for name in list(self.observed):
                if name not in seen:
                    del self.observed[name]
            by_inode, by_sha, office = {}, {}, {}
            for p, info in self.active.items():
                by_inode[tuple(info["stamp"][:2])] = p
                by_sha.setdefault(info["sha"], []).append(p)
                family = documents.family(p)
                if family:
                    office.setdefault(family, []).append(p)
            events = []
            new = {}
            # Compare against the previous completed scan only. The order of a
            # directory listing must never create a parent/child relationship.
            for path, st in sorted(seen.items()):
                if self.stop.is_set():
                    raise Cancelled()
                prev = self.active.get(path)
                if (
                    prev
                    and prev["stamp"] == st
                    and (not self.markers or prev.get("attempted"))
                ):
                    new[path] = prev
                    continue
                # Office may create an empty placeholder, then atomically
                # replace it after its compatibility prompt is dismissed.
                if documents.family(path) and not st[2]:
                    if prev:
                        new[path] = prev
                    skipped += 1
                    continue
                if self.thread and documents.family(path) and not self.loading:
                    previous = self.observed.get(path)
                    if not previous or previous[0] != st:
                        self.observed[path] = (st, now)
                        self.pending = True
                        if prev:
                            new[path] = prev
                        continue
                    if now - previous[1] < 0.75:
                        self.pending = True
                        if prev:
                            new[path] = prev
                        continue
                    self.observed.pop(path, None)
                try:
                    sha, shape, marker = self.read(path, st)
                    if stamp((self.root / path).lstat()) != st:
                        raise ValueError("Changed")
                except (ValueError, OSError):
                    if prev:
                        new[path] = prev
                    skipped += 1
                    continue
                parent, kind, others = self.choose(
                    path,
                    st,
                    sha,
                    shape,
                    marker,
                    seen,
                    by_inode,
                    by_sha,
                    office,
                    owners,
                    prior,
                )
                key = parent if kind == "unchanged" else uid()
                if kind != "unchanged":
                    events.append(
                        dict(
                            id=key,
                            path=path,
                            sha=sha,
                            parent=parent,
                            kind=kind,
                            at=time.time_ns() // 1000000,
                            others=others,
                            features=shape,
                        )
                    )
                item = dict(
                    id=key,
                    stamp=st,
                    sha=sha,
                    features=shape,
                    marked=False,
                    attempted=self.markers,
                )
                if (
                    not self.markers
                    and prev
                    and prev.get("marked")
                    and prev["id"] == key
                ):
                    item["marked"] = True
                self.tag(path, item, marker)
                new[path] = item
            if len(self.log) + len(events) > MAX_EVENTS:
                raise HistoryError()
            self.check_root()
            if new != self.active:
                self.persist(new, events)
            self.skipped = skipped
            self.unmarked = (
                sum(not x["marked"] for x in new.values()) if self.markers else 0
            )

    def locate(self, key):
        """Return only a still-current event in the approved, local folder."""
        with self.lock:
            self.check_root()
            if not self.enabled or not isinstance(key, str) or key not in self.log:
                raise HistoryError()
            row = self.log[key]
            name = row["path"]
            if self.active.get(name, {}).get("id") != key:
                raise HistoryError()
            with safe_open(self.root, name, self.active[name]["stamp"]) as stream:
                path = checked(self.root, name)
                if not plain(path.lstat()) or path.resolve() != path:
                    raise HistoryError()
                if identity(os.fstat(stream.fileno())) != identity(path.lstat()):
                    raise HistoryError()
            return str(path)

    def view(self, selection=None, search="", offset=0):
        # Polling the UI never reads a document. The observer owns disk access.
        status = dict(
            active=self.enabled,
            markers=self.markers,
            exists=bool(self.connection),
            loading=self.loading,
            issue=self.issue,
            skipped=self.skipped,
            unmarked=self.unmarked,
            generation=self.generation,
            total=len(self.active),
            count=len(self.log),
            items=[],
            trail=[],
            matches=0,
        )
        if self.loading or not self.connection:
            return status
        if not self.lock.acquire(timeout=0.03):
            status["updating"] = True
            return status
        try:
            q = search.strip().casefold()[:200] if isinstance(search, str) else ""
            pool = [
                self.log[item["id"]]
                for name, item in self.active.items()
                if q in name.casefold()
            ]
            pool.sort(key=lambda e: (-e["at"], e["path"].casefold()))
            status["matches"] = len(pool)
            offset = (
                min(((len(pool) - 1) // 60) * 60 if pool else 0, max(offset, 0))
                if type(offset) == int
                else 0
            )
            status["offset"] = offset
            if selection:
                index = next(
                    (i for i, e in enumerate(pool) if e["id"] == selection), None
                )
                if index is not None:
                    offset = (index // 60) * 60
                    status["offset"] = offset
            subset = pool[offset : offset + 60]
            status["items"] = [
                {k: e[k] for k in ("id", "path", "at", "kind")} for e in subset
            ]
            choice = next(
                (e for e in subset if e["id"] == selection),
                subset[0] if subset else None,
            )
            if not choice:
                return status
            history = []
            node = choice
            possible = False
            while node:
                possible = possible or node["kind"] in POSSIBLE
                details = {
                    k: node[k] for k in ("id", "path", "at", "kind", "others", "sha")
                }
                details["available"] = (
                    self.enabled
                    and self.active.get(node["path"], {}).get("id") == node["id"]
                )
                history.append(details)
                node = self.log.get(node["parent"])
            status["possible"] = possible
            status["length"] = len(history)
            status["trail"] = (
                history if len(history) <= 100 else history[:99] + [history[-1]]
            )
            return status
        finally:
            self.lock.release()
