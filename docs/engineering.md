# Which copy should stay?

A course coordinator receives two files called `agenda.txt`. One sends students to Room 204, the other to Room 206. A third attachment, `welcome.txt`, repeats the instructions for Room 204. Each file is 26 bytes. Sorting by name would pair the two revisions. Sorting by size would group all three.

TidyStage first groups files by length, then reads each candidate in 1 MiB blocks and compares full SHA-256 digests. Only the two Room 204 documents match. The sample fixture is in [demo.py](../escape_file_tools/demo.py). Change one byte in the [browser exercise](index.html) and watch the group disappear.

## Why the reviewer chooses the keeper

A matching digest says nothing about who approved the document or which course needs a copy. The CLI proposes the first path in lexical order. The desktop reviewer can choose a different path or leave both copies in place. That choice is checked again against the scanned group before the program builds a new plan.

![Desktop shell, local pipe, shared Python planner and recovery path](desktop.svg)

The native host passes a folder chosen through the operating system to a [Python worker](../desktop/worker.py). The user interface sends row selections and settings over local pipes. It never supplies an arbitrary destination for a move. The worker reconstructs the full plan and compares it with the reviewed plan before applying a subset. Desktop scans exclude hidden items, common packages and links. The command reference lists the differences.

## A collision that only appeared in preview

Consider `txt/agenda.txt`, `spring/agenda.txt` and `autumn/agenda.txt`. The [original organizer](https://github.com/scweos/Escape-file-tools/blob/bfc46e036e1808a424544849a481b9e1e73153ab/escape_file_tools/organize.py) checked names already on disk. During preview, nothing was written. Both incoming files could therefore be assigned the same next name.

The [destination planner](../escape_file_tools/utils.py) reserves names while it prepares the batch. The existing file stays put. The incoming files receive `agenda_1.txt` and `agenda_2.txt`. Case folding and Unicode normalization make the reservations conservative across filesystems.

## What happens if a move stops halfway?

The [journal](../escape_file_tools/journal.py) stores the manifest before the first move. Each move creates a hard link at an unused path, checks file identity and removes the old name. A crash between these steps can leave both names. If a destination was edited or the original path is now occupied, recovery stops. The operator can preserve the newer work and consult an independent backup. Empty folders and past journal entries may remain. [Recovery details](recovery.md)

## What was checked

| Check | Recorded local result | Scope |
| --- | --- | --- |
| Unit and protocol tests | 94 passed on each of Python 3.9.6 and 3.12.16 | macOS, local fixtures |
| Desktop self-test | Both native arm64 and translated x86_64 completed the eight-file sample | macOS 15.8 on one Apple silicon Mac |
| Offline case | 22 of 22 previews matched captured Python output in both languages | Same fixtures, rendered in Microsoft Edge |
| File restoration | 1,200 original paths and contents after each of three separate undo operations | Small generated files on a local volume |

The [larger check](../tools/verify_roundtrip.py) creates 240 sets of three 64-byte files and 480 files with distinct sizes. Within each set two files match. The third has the same length and different bytes. The test checks the target contents, compares executed moves to the preview, reverses the batch, then compares paths and digests to the initial map. Recovery metadata is outside that comparison. [Recorded counts](roundtrip.json)

These checks do not establish throughput, crash resilience on every filesystem, adoption by a school or time savings. [Hosted package tests](https://github.com/scweos/TidyStage/actions/workflows/desktop.yml) run the macOS app, the Windows WebView2 host and the installed Ubuntu package. Testing a signed download on clean consumer machines is still pending.

[Desktop source](../desktop) · [CLI architecture](architecture.svg) · [Build instructions](../CONTRIBUTING.md)

## What runs in the browser?

The [standalone exercise](try.html) shares the desktop layout, keyboard controls and review dialog. Its [sample adapter](../web/trial.js) holds eight strings in memory. It groups them by byte length and compares SHA-256 digests using Web Crypto where available. A browser without Web Crypto can display precomputed digests for these fixed samples. The browser records simulated moves in a stack and checks the original names and contents after undo. Reload to start again.

The sample adapter has no file picker, native worker or persistent journal. The [case study](index.html) compares a separate set of 22 predefined previews with output from the Python CLI. Those checks cover the recorded combinations only. They say nothing about custom rename inputs, file permissions or filesystem support.


## Version history

[Versions](versions.md) runs in a separate observer in the desktop worker. A folder scan yields a snapshot. The observer compares that snapshot against the last completed one, then commits new events and the current file index together in SQLite. It never returns move instructions. File changes do not relax the cleanup engine’s existing preview checks.
