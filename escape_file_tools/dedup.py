"""Group equal sizes, then hash candidates only."""
from __future__ import annotations

import hashlib
from collections import defaultdict

from .utils import STATE, Move, Plan, Record, Refuse, Targets, checked, progress


def digest(root, record, *, hold=False):
    def unchanged():
        if Record.read(root, record.path, hold=hold) != record:
            raise Refuse("A file changed during inspection. Preview again.")

    unchanged()
    h = hashlib.sha256()
    with checked(root, record.path, hold=hold).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            progress("read")
            h.update(chunk)
    unchanged()
    return h.hexdigest()


def find_duplicates(root, files, skipped, *, keepers=None):
    plan = Plan("dedup", len(files), skipped)
    sizes, hashes = defaultdict(list), defaultdict(list)
    for record in files:
        sizes[record.size].append(record)
    candidates = sum(len(g) for g in sizes.values() if len(g) > 1)
    for group in sizes.values():
        if len(group) > 1:
            for record in group:
                progress("hash", plan.hashed, candidates)
                hashes[digest(root, record)].append(record)
                plan.hashed += 1

    targets = Targets(root, files)
    for sha, group in hashes.items():
        if len(group) < 2:
            continue
        plan.groups += 1
        wanted = (keepers or {}).get(sha)
        keep, *copies = sorted(group, key=lambda f: (f.path != wanted, f.path))
        if wanted is not None and wanted != keep.path:
            raise Refuse("The requested keeper is missing. Preview again.")
        for record in copies:
            dest = targets.reserve(f"{STATE}/held/{record.path}", hold=True)
            plan.moves.append(Move(record, dest, sha, keep.path))
    return plan
