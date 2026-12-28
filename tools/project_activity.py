"""Daily GitHub Actions summary. Only numeric counters and fixed labels leave the runner."""
import html
import io
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = "scweos/TidyStage"
API = "https://api.github.com/repos/"
PROJECT = "https://github.com/" + REPO
TAG = "web-preview-0.5.0b1"
ARTIFACT = "project-activity"
METRICS = {
    "stars": "Stars",
    "forks": "Forks",
    "downloads": "TidyStage.html downloads",
    "comments": "Replies to the sample invitation",
}
TICKETS = {
    "Awesome Indie Projects": "TPECKA180/awesome-indie-projects/issues/41",
    "OSSDrop": "OSSDrop/OSSDrop/pulls/298",
    "Lists Open Source": "Sofyan232/lists-opensource/issues/91",
    "Awesome CLI Apps": "toolleeo/awesome-cli-apps-in-a-csv/issues/1038",
}
FOS = "https://findopensources.com/search?q=TidyStage"
TILO = "https://www.tilobox.com/browse?q=TidyStage"


def request(url, token=None):
    for attempt in range(3):
        req = urllib.request.Request(url, headers={"User-Agent": "TidyStage-activity/1.0"})
        # The artifact endpoint redirects to storage. Never send it our token.
        if token and url.startswith(API):
            req.add_unredirected_header("Authorization", "Bearer " + token)
        try:
            with urllib.request.urlopen(req, timeout=12) as response:
                payload = response.read(4_000_001)
                if len(payload) > 4_000_000:
                    raise ValueError("response too large")
                return payload
        except OSError as exc:
            if attempt == 2 or getattr(exc, "code", 500) < 500:
                raise
            time.sleep(attempt + 1)


def github(path):
    url = API + path
    try:
        return json.loads(request(url, os.getenv("GH_TOKEN")))
    except urllib.error.HTTPError as exc:
        # Some public directories restrict access from other GitHub Apps.
        if path.startswith(REPO + "/") or exc.code not in (403, 404):
            raise
        return json.loads(request(url))


def previous():
    """Read only this workflow's last successful main-branch snapshot."""
    path = REPO + "/actions/workflows/activity.yml/runs?branch=main&status=success&per_page=5"
    for run in github(path)["workflow_runs"]:
        if run["event"] not in ("workflow_dispatch", "schedule"):
            continue
        if str(run["id"]) == os.getenv("GITHUB_RUN_ID"):
            continue
        items = github(f"{REPO}/actions/runs/{int(run['id'])}/artifacts")["artifacts"]
        for item in items:
            if item["name"] != ARTIFACT or item["expired"]:
                continue
            url = API + f"{REPO}/actions/artifacts/{int(item['id'])}/zip"
            with zipfile.ZipFile(io.BytesIO(request(url, os.getenv("GH_TOKEN")))) as bundle:
                if bundle.getinfo("activity.json").file_size > 32_768:
                    continue
                prior = json.loads(bundle.read("activity.json"))
                if prior.get("repo") == REPO:
                    return prior
    return {}


def change(value, old):
    if type(old) is not int:
        return "—"
    return f"{value - old:+,}" if value != old else "0"


def counts():
    repo = github(REPO)
    release = github(f"{REPO}/releases/tags/{TAG}")
    asset = next(a for a in release["assets"] if a["name"] == "TidyStage.html")
    return dict(stars=repo["stargazers_count"], forks=repo["forks_count"],
                downloads=asset["download_count"], comments=github(REPO + "/issues/1")["comments"])


def outside(user):
    return (user.get("type") == "User" and user.get("login", "").lower() != "scweos"
            and not user.get("login", "").endswith("[bot]"))


def feedback(since):
    """Return links only. Do not render titles, comments, account names or paths."""
    rows = []
    for path in ("issues", "issues/comments", "pulls/comments"):
        params = dict(since=since, sort="updated", direction="desc", per_page=100)
        if path == "issues":
            params["state"] = "all"
        records = github(f"{REPO}/{path}?" + urllib.parse.urlencode(params))
        links = set()
        for event in records:
            url = event.get("html_url", "")
            if not outside(event.get("user") or {}):
                continue
            match = re.fullmatch(re.escape(PROJECT) + r"/(issues|pull)/(\d+)(?:#[A-Za-z0-9_-]+)?", url)
            if not match:
                continue
            number = int(match[2])
            if path == "issues" and (number == 1 or event["created_at"] <= since):
                continue
            links.add((number, url))
        label = {"issues": "New issues and pull requests", "issues/comments": "Conversation replies",
                 "pulls/comments": "Code review comments"}[path]
        refs = " ".join(f"[#{n}]({url})" for n, url in sorted(links)[:15])
        tail = " · first 100 records only" if len(records) == 100 else ""
        rows.append(f"- {label}: {len(links)}{tail} {refs}".rstrip())
    return rows


def ticket(data):
    if data.get("merged"):
        return "Merged · check the catalog"
    if data["state"] == "closed":
        return "Closed · check the decision"
    if data.get("mergeable") is False:
        return "Merge conflict"
    if data.get("comments") or data.get("review_comments"):
        return "Open · review replies"
    return "Open"


def text_only(url):
    raw = request(url).decode("utf-8")
    raw = re.sub(r"<(script|style|svg)\b[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    return " ".join(html.unescape(re.sub("<[^>]+>", " ", raw)).split()).lower()


def directory(key):
    if key in TICKETS:
        return ticket(github(TICKETS[key]))
    if key == "TiloBox":
        page = text_only(TILO)
        if "tidystage" not in page:
            return "Check manually"
        return "No public result yet" if "no results found" in page else "Review search results"
    public = text_only(FOS)
    if "tidystage" not in public:
        return "Check manually"
    if "nothing matched" not in public:
        return "Review search results"
    ref = os.getenv("FOS_REFERENCE", "")
    if not re.fullmatch(r"[a-f0-9]{24}", ref):
        return "No public result yet"
    receipt = text_only("https://findopensources.com/submit/" + ref)
    if REPO.lower() in receipt and "waiting for editor approval" in receipt:
        return "Draft ready · awaiting editor"
    return "Review decision"


def collect():
    now = datetime.now(timezone.utc).replace(microsecond=0)
    warnings = []
    try:
        old = previous()
        stamp = old.get("at") or (now - timedelta(days=1)).isoformat()
        start = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except Exception:
        warnings.append("Previous snapshot unavailable. Changes omitted.")
        old, start = {}, now - timedelta(days=1)
    since = start.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    result = {"repo": REPO, "at": now.isoformat(), "metrics": counts(), "directories": {}}
    lines = ["# TidyStage activity", "", f"{now:%Y-%m-%d %H:%M} UTC · [Open issues]({PROJECT}/issues)",
             "", "| Metric | Total | Change |", "| --- | ---: | ---: |"]
    for key, label in METRICS.items():
        value = result["metrics"][key]
        if type(value) is not int or value < 0:
            raise ValueError("missing count")
        delta = change(value, old.get("metrics", {}).get(key))
        lines.append(f"| {label} | {value:,} | {delta} |")
    lines.extend(["", "Downloads count requests. They cannot identify users.",
                  "", "## External activity", "", f"Since {since}. Excludes the owner and bot accounts.", ""])
    lines.extend(feedback(since))
    lines.extend(["", f"[#1 is the sample invitation]({PROJECT}/issues/1). Its replies count as feedback.",
                  "", "## Directory review", "", "| Source | Status | Change |", "| --- | --- | --- |"])
    links = {k: "https://github.com/" + v.replace("/pulls/", "/pull/") for k, v in TICKETS.items()}
    for key, url in {**links, "FindOpenSources": FOS, "TiloBox": TILO}.items():
        before = old.get("directories", {}).get(key)
        try:
            state = directory(key)
        except Exception:
            state = "Check manually"
        if state == "Check manually":
            warnings.append(key + " could not be verified.")
            if before:
                result["directories"][key] = before
            delta = "—"
        else:
            result["directories"][key] = state
            delta = "Updated" if before and state != before else "—"
        lines.append(f"| [{key}]({url}) | {state} | {delta} |")
    lines.extend(["", "A closed ticket or a merge alone does not confirm publication."])
    for message in warnings:
        print("::warning::" + message)
        lines.append("\n" + message)
    return result, "\n".join(lines) + "\n"


if __name__ == "__main__":
    try:
        snapshot, summary = collect()
        Path("activity.json").write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
        Path(os.environ["GITHUB_STEP_SUMMARY"]).write_text(summary, encoding="utf-8")
    except Exception as error:
        # Do not log request URLs, returned data or private receipt IDs.
        print(f"::error::Activity check incomplete ({type(error).__name__}). No new baseline saved.")
        raise SystemExit(1)
