"""Preview by default. Explicit apply and undo share one execution path."""
from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .dedup import find_duplicates
from .journal import apply, undo_plan
from .organize import organize_by_extension
from .rename import batch_rename
from .utils import Refuse, protected_input, root_path, snapshot, sync_folder


def build_parser():
    p = argparse.ArgumentParser(
        prog="tidystage", allow_abbrev=False,
        description="Preview local file cleanup. Stage copies. Undo a batch.",
        epilog="Try 'tidystage demo' on eight disposable samples.")
    p.add_argument("--version", action="version", version="TidyStage " + __version__)
    commands = p.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="stage and restore synthetic files in a temporary directory")
    for name, help_text in [
        ("dedup", "group exact duplicates using SHA-256"),
        ("organize", "group files into extension folders"),
        ("rename", "number files in sorted path order"),
        ("undo", "review the most recent batch in reverse"),
    ]:
        sub = commands.add_parser(name, help=help_text, allow_abbrev=False)
        sub.add_argument("path", help="local working directory")
        sub.add_argument("--json", action="store_true", help="emit structured output")
        sub.add_argument("--summary", action="store_true",
                         help="omit file paths, hashes and plan ID from output")
        sub.add_argument("--apply", action="store_true",
                         help="write changes and record history (default: preview)")
        sub.add_argument("--expect", metavar="ID", help="require the previewed plan ID")
        if name == "undo":
            continue
        sub.add_argument("--ignore", nargs="*", default=[], metavar="GLOB",
                         help="skip matching filenames and relative paths")
        if name == "dedup":
            sub.add_argument("--no-recursive", dest="recursive", action="store_false")
            sub.add_argument("--delete", action="store_true", help=argparse.SUPPRESS)
        else:
            sub.add_argument("--recursive", action="store_true",
                             help="include subfolders (organize flattens them)")
            sub.add_argument("--no-dry-run", dest="apply", action="store_true",
                             help=argparse.SUPPRESS)
        if name == "rename":
            sub.add_argument("--prefix", default="")
            sub.add_argument("--suffix", default="")
            sub.add_argument("--start", type=int, default=1)
            sub.add_argument("--date", action="store_true", help="prefix local YYYYMMDD_")
            sub.add_argument("--pattern", metavar="OLD=NEW", help="replace in the new stem")
    return p


def prepare(root, args):
    if args.command == "undo":
        return undo_plan(root)
    if any(sync_folder(p) for p in root.parts):
        raise Refuse("Choose a local folder outside known sync locations.")
    files, skipped = snapshot(root, args.recursive, args.ignore, exclude=protected_input)
    if args.command == "dedup":
        return find_duplicates(root, files, skipped)
    if args.command == "organize":
        return organize_by_extension(root, files, skipped)
    return batch_rename(root, files, skipped, prefix=args.prefix, suffix=args.suffix,
                        start=args.start, date=args.date, pattern=args.pattern)


def show(plan, args):
    doc = plan.describe(args.apply, args.summary)
    if args.json:
        print(json.dumps(doc, sort_keys=True))
        return
    print(f"{doc['mode'].upper()}  {plan.command}  |  {plan.scanned} files  |  "
          f"{len(plan.moves)} changes  |  {plan.skipped} skipped")
    if plan.command == "dedup":
        print(f"SHA-256  {plan.hashed} candidates  |  {plan.groups} groups  |  "
              f"{doc['bytes_moved']} duplicate bytes")
        print("Staging preserves copies and does not free disk space.")
    if not args.summary:
        for m in plan.moves:
            if m.keep:
                print(f"  KEEP  {m.keep}")
            print(f"  {m.source.path}  ->  {m.target}")
        print(f"Plan ID  {plan.token()}")
    if not args.apply:
        print("Preview only. No changes written.")
    elif plan.moves and plan.command != "undo":
        print("Review the reverse plan with tidystage undo <same-directory>.")


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.command == "demo":
            from .demo import demo
            return demo()
        if getattr(args, "delete", False):
            raise Refuse("--delete retired. Use --apply to stage copies for recovery.")
        root = root_path(args.path)
        plan = prepare(root, args)
        if args.expect is not None and args.expect != plan.token():
            raise Refuse("Plan ID changed. Preview again.")
        if args.apply:
            apply(root, plan)
        show(plan, args)
        return 0
    except (OSError, ValueError, RuntimeError) as exc:
        message = ("Operation stopped. Inspect locally before retrying."
                   if getattr(args, "summary", False) else str(exc))
        print("TidyStage: " + message, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
