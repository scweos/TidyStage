"""Check a browser export against the four disposable files, without network access."""

import argparse
import json
import re
from pathlib import Path

from origin import trace, validate
from sample import NAMES, change, fixture


def verify(folder, report, doc):
    """Check the known fixtures and the added room edit. Never follow paths from JSON."""
    records = report["records"]
    branch = report["history"]
    if (
        branch not in ("A", "B")
        or len(records) != 5
        or report["newEventAnchored"] is not False
    ):
        raise ValueError("Expected one local edit after the four samples")
    events = [row["event"] for row in records]
    if [e["name"] for e in events[:4]] != NAMES:
        raise ValueError("Unexpected sample names")
    inputs = [(Path(folder) / name).read_bytes() for name in NAMES]
    start = fixture()
    revised = change(start, b"Room 204", b"Room 206")
    if inputs != [start, start, revised, change(revised, b"09:00", b"10:00")]:
        raise ValueError("Unexpected sample contents")
    lookup = {e["id"]: n for n, e in enumerate(events)}
    links = [None, 0, 1 if branch == "A" else 0, 2]
    for n, source in enumerate(links):
        if events[n]["parent"] != (None if source is None else events[source]["id"]):
            raise ValueError("History does not match the chosen example")
    originals = {e["id"]: raw for e, raw in zip(events[:4], inputs)}
    receipt = report["firstFourOnly"]
    if receipt["status"] != 1 or not receipt["calldata"].startswith("0x"):
        raise ValueError("Invalid local receipt")
    validate(records[:4], originals, receipt["calldata"][2:])
    last = events[4]
    match = re.fullmatch(r"Room ([0-9]{3})\.docx", last["name"])
    source = lookup.get(last["parent"])
    if not match or source not in range(4) or last["action"] != "save_as":
        raise ValueError("Invalid edit")
    old = b"Room 204" if source < 2 else b"Room 206"
    new = b"Room " + match[1].encode("ascii")
    if new == old or change(inputs[source], old, new) != doc:
        raise ValueError("Word file does not match the recorded edit")
    files = dict(originals)
    files[last["id"]] = doc
    trail = trace(records, files, report["head"], last["id"])
    return [events[lookup[key]]["name"] for key in reversed(trail)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("history", type=Path)
    parser.add_argument("revision", type=Path)
    args = parser.parse_args()
    try:
        path = verify(
            args.folder,
            json.loads(args.history.read_text(encoding="utf-8")),
            args.revision.read_bytes(),
        )
    except (
        ValueError,
        OSError,
        TypeError,
        KeyError,
        AttributeError,
        IndexError,
    ) as error:
        parser.error("Cannot verify this export. " + str(error))
    print("Consistent local record. No independent attestation.")
    print(" -> ".join(path))
