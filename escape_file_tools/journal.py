"""Undo the most recent batch on a quiet, locally controlled filesystem."""
from __future__ import annotations

import json
import os
import re
import stat
from contextlib import contextmanager
from dataclasses import replace

from .dedup import digest
from .utils import (STATE, Move, Plan, Record, Refuse, checked, exists,
                    redirected, relative, progress, office_busy)

HISTORY = re.compile(r"^(\d{12})\.(pending|json|undone)$")


def state_dir(root):
    state = root / STATE
    if exists(state):
        s = state.lstat()
        if redirected(s) or not stat.S_ISDIR(s.st_mode) or s.st_dev != root.stat().st_dev:
            raise Refuse("Reserved state path is not a local directory.")
    return state


def history(root, *, include_done=False):
    state = state_dir(root)
    entries = []
    if exists(state):
        for p in state.iterdir():
            match = HISTORY.fullmatch(p.name)
            if match and (include_done or match.group(2) != "undone"):
                entries.append(p)
    return sorted(entries, key=lambda p: p.name)


@contextmanager
def exclusive(root):
    state = state_dir(root)
    state.mkdir(mode=0o700, exist_ok=True)
    lock = state / "busy"
    try:
        fd = os.open(str(lock), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError as exc:
        raise Refuse("Busy or interrupted. Inspect .tidystage/busy before retrying.") from exc
    try:
        os.close(fd)
        yield state
    finally:
        lock.unlink()


def start_batch(root, state, plan, verified):
    entries = history(root, include_done=True)
    if any(p.suffix == ".pending" for p in entries):
        raise Refuse("Unfinished batch. Preview undo first.")
    number = 1 + (int(entries[-1].stem) if entries else 0)
    pending = state / f"{number:012d}.pending"
    manifest = {
        "schema": 1, "command": plan.command,
        "root": [root.stat().st_dev, root.stat().st_ino],
        "actions": [{"from": m.source.path, "to": m.target, "sha256": m.digest,
                     "inode": m.source.inode} for m in verified],
    }
    # Finish the complete manifest before the first file move.
    with pending.open("x", encoding="utf-8") as stream:
        json.dump(manifest, stream, sort_keys=True)
        stream.flush()
        os.fsync(stream.fileno())
    return pending


def undo_plan(root):
    entries = history(root)
    if not entries:
        return Plan("undo", 0, 0)
    journal = entries[-1]
    s = journal.lstat()
    if redirected(s) or not stat.S_ISREG(s.st_mode) or s.st_nlink != 1:
        raise Refuse("Unsafe history entry.")
    try:
        manifest = json.loads(journal.read_text(encoding="utf-8"))
        if (manifest["schema"] != 1 or manifest["command"] not in ("dedup", "organize", "rename")
                or manifest["root"] != [root.stat().st_dev, root.stat().st_ino]
                or not isinstance(manifest["actions"], list)):
            raise Refuse("Unknown journal or different source directory.")
        held = manifest["command"] == "dedup"
        plan = Plan("undo", len(manifest["actions"]), 0, journal=journal.name)
        seen = set()
        for index, action in enumerate(reversed(manifest["actions"])):
            progress("restore", index, len(manifest["actions"]))
            old = relative(action["from"])
            new = relative(action["to"], allow_hold=held)
            if held and not new.startswith(STATE + "/held/"):
                raise Refuse("Unexpected staging path.")
            if old == new or old in seen or new in seen:
                raise Refuse("Overlapping paths in journal.")
            seen.update((old, new))
            prior = checked(root, old)
            current = checked(root, new, hold=held)
            if exists(prior) and exists(current):
                raise Refuse("Restore blocked. Original path is occupied.")
            if not exists(current) and not exists(prior):
                raise Refuse("Restore blocked. File is missing.")
            moved = exists(current)
            record = Record.read(root, new if moved else old, hold=held)
            if record.inode != action["inode"] or digest(root, record, hold=held) != action["sha256"]:
                raise Refuse("Restore blocked. A file was replaced or edited.")
            if moved:
                plan.moves.append(Move(record, old, action["sha256"]))
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise Refuse("Invalid journal. Check your backup.") from exc
    return plan


def verify(root, move):
    for name in (move.source.path, move.keep, move.target):
        if name and office_busy(checked(root, name, hold=True)):
            raise Refuse("Close the Office document and preview again.")
    if exists(checked(root, move.target, hold=True)):
        raise Refuse("Destination occupied. Nothing will be overwritten.")
    sha = digest(root, move.source, hold=True)
    if move.digest and sha != move.digest:
        raise Refuse("Source changed. Preview again.")
    if move.keep and digest(root, Record.read(root, move.keep)) != sha:
        raise Refuse("The retained copy changed. Preview again.")
    return replace(move, digest=sha)


def relocate(root, move):
    """Hard linking first gives no-replace semantics even on POSIX."""
    src = checked(root, move.source.path, hold=True)
    dst = checked(root, move.target, create=True, hold=True)
    if Record.read(root, move.source.path, hold=True) != move.source:
        raise Refuse("Source changed during the batch.")
    os.link(src, dst)
    # An interrupted unlink leaves two links. Never remove either on a mismatch.
    a, b = src.lstat(), dst.lstat()
    if (not os.path.samestat(a, b) or a.st_ino != move.source.inode
            or a.st_nlink != 2 or a.st_size != move.source.size
            or a.st_mtime_ns != move.source.modified):
        raise Refuse("Unexpected file change. Inspect the two paths manually.")
    src.unlink()


def apply(root, plan):
    if not plan.moves and not plan.journal:
        return
    with exclusive(root) as state:
        if plan.command == "undo" and undo_plan(root) != plan:
            raise Refuse("History changed. Preview undo again.")
        verified = []
        for index, move in enumerate(plan.moves):
            progress("check", index, len(plan.moves))
            verified.append(verify(root, move))
        if plan.command == "undo":
            journal = state / plan.journal
            final = journal.with_suffix(".undone")
        else:
            journal = start_batch(root, state, plan, verified)
            final = journal.with_suffix(".json")
        if exists(final):
            raise Refuse("History name already exists.")
        try:
            for index, move in enumerate(verified):
                progress("move", index, len(verified))
                # Recheck retained and staged content immediately before each move.
                verify(root, move)
                relocate(root, move)
            journal.rename(final)
        except (OSError, Refuse) as exc:
            raise Refuse("Batch stopped. Some files may have moved. Preview undo. " + str(exc)) from exc
