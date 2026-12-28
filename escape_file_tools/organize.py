from pathlib import PurePosixPath

from .utils import Move, Plan, Targets, component


def organize_by_extension(root, files, skipped):
    plan = Plan("organize", len(files), skipped)
    targets = Targets(root, files)
    for record in files:
        path = PurePosixPath(record.path)
        folder = component(path.suffix.lower().lstrip(".") or "no_extension")
        proposed = f"{folder}/{path.name}"
        if proposed != record.path:
            plan.moves.append(Move(record, targets.reserve(proposed)))
    return plan
