![TidyStage — Preview file cleanup before anything moves](docs/social-preview.png)

# TidyStage

[简体中文](README.zh-CN.md) · [How recovery works](docs/recovery.md) · [Architecture](docs/architecture.svg) · [Changes since Escape File Tools](CHANGELOG.md)

**Review a file cleanup, stage duplicate copies, and undo the latest batch.** A local Python CLI for handovers, mixed downloads and messy project folders. No runtime packages, account or upload.

Two files called `agenda.txt` disagree about a room number. A third called `welcome.txt` is an exact copy of one of them. Which two match? Run a real cleanup and restore all eight sample files in a disposable directory.

```sh
python3 -m tidystage demo
```

Run from this source folder with Python 3.8+ and a filesystem supporting hard links. On Windows, use `py` instead of `python3`. For the standalone application, run `python3 tidystage.pyz demo` from its download folder.

```text
PREVIEW   8 files   5 hashed   2 groups
  KEEP agenda.txt    STAGE email/welcome.txt
  KEEP rubric.csv    STAGE rubric_v2.csv
APPLY     2 copies staged   0 bytes freed
UNDO      8/8 original paths and contents verified
```

**Prefer a browser?** Open [docs/index.html](docs/index.html) locally. On GitHub, download the raw HTML file first. Change one byte, compare 22 previews with captured Python runs and reverse a simulated move. The demo works offline with synthetic data. The numbers above describe those samples only.

<details>
<summary>Watch the 12-second walkthrough with three of the eight samples</summary>

![The two Room 204 files match. Room 206 differs. After staging and undo, all eight original files are verified.](docs/demo.gif)

</details>

## Preview your own working copy

Use a backed-up, quiet local folder. These commands only preview changes.

```sh
python3 -m tidystage dedup ./handover
python3 -m tidystage organize ./handover --recursive
python3 -m tidystage rename ./handover --prefix lab_ --start 10
```

| Command | What the plan does | Default scope |
| --- | --- | --- |
| `dedup` | Group by byte size, hash equal-size candidates with SHA-256, keep the first path in lexical order and stage other copies. | Includes subfolders. Use `--no-recursive` to limit the scan. |
| `organize` | Use lowercase extension folders, reserving destinations across the batch. An existing `txt/agenda.txt` stays put. Two more get `_1` and `_2`. | Top level. `--recursive` flattens folders. |
| `rename` | Sort paths, replace stems with numbered names, preserve the parent directory and last extension. | Top level. Add `--recursive` for subfolders. |
| `undo` | Reverse the latest outstanding batch after checking content, file identity and original paths. | Same root as the original operation. |

A content match cannot decide whether two courses need separate records. Review the proposed keeper. Exclude material with `--ignore 'archive/*' '*.tmp'` and preview again. Patterns match basenames and relative paths, case-sensitively.

## Apply a reviewed plan

Supply the plan ID from your preview to catch changes in the plan. The commands containing `--apply` **write to disk**.

```sh
python3 -m tidystage dedup ./handover --apply --expect YOUR_PLAN_ID
python3 -m tidystage undo ./handover
python3 -m tidystage undo ./handover --apply
```

`--expect` is optional. Without it the tool acts on a fresh scan. Plan IDs identify planned operations, not every byte in the directory. The recovery journal is stored under `.tidystage/`. **Staging frees no disk space.** The tool does not purge held copies. Keep a backup and read the [recovery limits](docs/recovery.md) before applying a plan.

## Use in a script

```sh
python3 -m tidystage dedup ./handover --json --summary
python3 -m tidystage rename ./handover --date --prefix lab_ --suffix _final --pattern lab=optics
```

`--json` returns relative paths, sizes and a plan ID. Duplicate entries include a keeper and digest. `--summary` omits paths, digests and the ID. Exit codes are 0 on success, 1 on an operational error and 2 on invalid CLI syntax. Check the exit code before parsing stdout.

## Reproduce the 1,200-file check

Run `python3 -B tools/verify_roundtrip.py`. The test generates a fresh tree, applies each command to the same starting files and reverses it. It checks every restored path and SHA-256 digest. The [local results](docs/roundtrip.json) include 240 duplicate groups, 720 size candidates and 1,200 distinct organization destinations. This is a correctness check on small synthetic files. It provides no throughput estimate.

## Install locally or contribute

Use Python 3.9+ for a source install and a new virtual environment to avoid sharing files with the earlier distribution. From the checkout, run `python3 -m pip install .` to install `tidystage` and the legacy `escape-files` entry point. For a fully offline demo, run the module directly. Version `0.2.0rc1` is a release candidate. The old `--delete` flag fails explicitly.

[Tests and contributions](CONTRIBUTING.md) · [Private reporting](SECURITY.md) · [MIT license](LICENSE)
