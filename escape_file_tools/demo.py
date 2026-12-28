"""A real round trip using only synthetic data."""
from pathlib import Path
from tempfile import TemporaryDirectory

from .dedup import find_duplicates
from .journal import apply, undo_plan
from .utils import Refuse, snapshot

SAMPLE = {
    "agenda.txt": "Optics lab\nRoom 204\n09:00\n",
    "email/welcome.txt": "Optics lab\nRoom 204\n09:00\n",
    "lms/agenda.txt": "Optics lab\nRoom 206\n09:00\n",
    "rubric.csv": "task,points\nsetup,40\nreport,60\n",
    "rubric_v2.csv": "task,points\nsetup,40\nreport,60\n",
    "outline.MD": "# Optics\n\n1. Refraction\n2. Diffraction\n",
    "README": "Optics lab handover\n",
    "txt/agenda.txt": "Prior term | Room 101\n",
}


def populate(root):
    for name, contents in SAMPLE.items():
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(contents.encode("utf-8"))


def demo():
    with TemporaryDirectory(prefix="tidystage-") as temp:
        root = Path(temp).resolve()
        populate(root)
        print("TidyStage  /  synthetic course handover")
        plan = find_duplicates(root, *snapshot(root, True))
        print(f"PREVIEW   {plan.scanned} files   {plan.hashed} hashed   {plan.groups} groups")
        for move in plan.moves:
            print(f"  KEEP {move.keep}    STAGE {move.source.path}")
        if plan.groups != 2 or len(plan.moves) != 2:
            raise Refuse("Unexpected grouping in demo.")
        apply(root, plan)
        if any((root / m.source.path).exists() or
               (root / m.target).read_bytes() != SAMPLE[m.source.path].encode()
               for m in plan.moves):
            raise Refuse("Staging check failed.")
        print("APPLY     2 copies staged   0 bytes freed")
        reverse = undo_plan(root)
        apply(root, reverse)
        restored = {f.path: (root / f.path).read_bytes() for f in snapshot(root, True)[0]}
        if restored != {name: text.encode() for name, text in SAMPLE.items()}:
            raise Refuse("Round-trip verification failed.")
        print(f"UNDO      {len(restored)}/{len(SAMPLE)} original paths and contents verified")
    return 0
