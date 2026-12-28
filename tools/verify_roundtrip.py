"""Exercise every operation on a synthetic 1,200-file tree, then compare bytes."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def populate(root):
    for i in range(240):
        for group, variant in [("a", "0"), ("b", "0"), ("c", "1")]:
            path = root / group / f"unit-{i:03}.txt"
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(f"sample-{i:03}-{variant}".encode().ljust(64, b"."))
    for i in range(480):
        path = root / f"note-{i:03}.txt"
        path.write_bytes(b"N" * (128 + i))


def index(root):
    return {f.relative_to(root).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
            for f in root.rglob("*") if f.is_file() and
            ".tidystage" not in f.relative_to(root).parts}


def check(root, command, *flags):
    result = subprocess.run(
        [sys.executable, "-B", "-m", "tidystage", command, str(root), *flags, "--json"],
        cwd=Path(__file__).resolve().parent.parent, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr)
    return json.loads(result.stdout)


def main():
    with TemporaryDirectory(prefix="tidystage-roundtrip-") as temp:
        root = Path(temp).resolve()
        populate(root)
        original = index(root)
        if len(original) != 1200:
            raise RuntimeError("Unexpected input count")
        report = {"synthetic_files": len(original), "runs": []}
        for cmd, options in [
            ("dedup", []), ("organize", ["--recursive"]),
            ("rename", ["--prefix", "course_", "--recursive"]),
        ]:
            preview = check(root, cmd, *options)
            if index(root) != original:
                raise RuntimeError("Preview changed the inputs")
            if cmd == "dedup" and (preview["groups"], preview["candidates_hashed"]) != (240, 720):
                raise RuntimeError("Unexpected duplicate groups or hash count")
            destinations = {m["to"] for m in preview["moves"]}
            expected = 240 if cmd == "dedup" else 1200
            if len(destinations) != expected or len(preview["moves"]) != expected:
                raise RuntimeError("Missing or repeated destination")
            done = check(root, cmd, *options, "--apply", "--expect", preview["plan_id"])
            if done["moves"] != preview["moves"]:
                raise RuntimeError("Execution diverged from preview")
            for move in done["moves"]:
                dst = root / move["to"]
                if hashlib.sha256(dst.read_bytes()).hexdigest() != original[move["from"]]:
                    raise RuntimeError("Different content at destination")
            undo = check(root, "undo")
            check(root, "undo", "--apply", "--expect", undo["plan_id"])
            restored = index(root)
            if restored != original or len(undo["moves"]) != expected:
                raise RuntimeError("Incomplete restoration")
            report["runs"].append({
                "command": cmd, "moves": done["changes"],
                "unique_destinations": len(destinations),
                "paths_and_sha256_restored": len(restored),
                **({"candidates_hashed": preview["candidates_hashed"],
                    "groups": preview["groups"]} if cmd == "dedup" else {}),
            })
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
