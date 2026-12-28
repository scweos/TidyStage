"""Group equal sizes, then hash candidates only."""
from __future__ import annotations

import hashlib
from collections import defaultdict

from .utils import STATE, Move, Plan, Record, Refuse, Targets, checked


def digest(root, record, *, hold=False):
    def unchanged():
        if Record.read(root, record.path, hold=hold) != record:
            raise Refuse("A file changed during inspection. Preview again.")

    unchanged()
    h = hashlib.sha256()
    with checked(root, record.path, hold=hold).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    unchanged()
    return h.hexdigest()


def find_duplicates(root, files, skipped):
    plan = Plan("dedup", len(files), skipped)
    sizes, hashes = defaultdict(list), defaultdict(list)
    for record in files:
        sizes[record.size].append(record)
    for group in sizes.values():
        if len(group) > 1:
            for record in group:
                hashes[digest(root, record)].append(record)
                plan.hashed += 1

    targets = Targets(root, files)
    for sha, group in hashes.items():
        if len(group) < 2:
            continue
        plan.groups += 1
        keep, *copies = sorted(group, key=lambda f: f.path)
        for record in copies:
            dest = targets.reserve(f"{STATE}/held/{record.path}", hold=True)
            plan.moves.append(Move(record, dest, sha, keep.path))
    return plan
