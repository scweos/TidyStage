"""Generate fresh Word fixtures, optional local test receipts, and one offline page."""

import base64
import json
import tempfile
from pathlib import Path

from checkpoint import anchor
from sample import scenarios

root = Path(__file__).resolve().parent
project = root.parent.parent
with tempfile.TemporaryDirectory() as tmp:
    demo = scenarios(tmp)
demo["receipts"] = anchor(demo["histories"])
colors = (
    (root / "theme.css")
    .read_text()
    .replace(
        "@@FONT@@",
        base64.b64encode((project / "web/inter.woff2").read_bytes()).decode(),
    )
)
html = (
    (root / "view.html")
    .read_text()
    .replace("@@THEME@@", colors)
    .replace("@@EDITOR@@", (root / "edit.js").read_text())
    .replace("@@ICON@@", (project / "desktop/icon.svg").read_text())
    .replace("@@LICENSE@@", (project / "web/INTER-LICENSE.txt").read_text())
    .replace(
        "@@DATA@@", json.dumps(demo, separators=(",", ":")).replace("<", r"\u003c")
    )
)
(root / "index.html").write_text(html)
print("Two local transactions checked", [x["block"] for x in demo["receipts"].values()])
