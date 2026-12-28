from datetime import datetime
from pathlib import PurePosixPath

from .utils import Move, Plan, Refuse, Targets, component


def batch_rename(root, files, skipped, *, prefix="", suffix="", start=1,
                 date=False, pattern=None):
    if start < 0:
        raise Refuse("--start must be nonnegative.")
    if pattern is not None and ("=" not in pattern or pattern.startswith("=")):
        raise Refuse("--pattern needs a nonempty old value in old=new.")
    plan = Plan("rename", len(files), skipped)
    date_part = datetime.now().strftime("%Y%m%d_") if date else ""
    targets = Targets(root, files)
    for index, record in enumerate(files, start):
        path = PurePosixPath(record.path)
        stem = f"{date_part}{prefix}{index:04d}{suffix}"
        if pattern is not None:
            stem = stem.replace(*pattern.split("=", 1))
        proposed = path.with_name(component(stem + path.suffix)).as_posix()
        if proposed != record.path:
            plan.moves.append(Move(record, targets.reserve(proposed)))
    return plan
