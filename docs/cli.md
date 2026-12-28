# TidyStage command reference

Run the source with Python 3.8+ from its root. Use a current, supported interpreter for everyday work. For an install, open a fresh environment with Python 3.9+ and run `python3 -m pip install .`. Use `py` on Windows where appropriate. Both `tidystage` and `escape-files` invoke the same code. Avoid installing the original distribution in the same environment because the import name is shared.

## Preview

```sh
python3 -m tidystage demo
python3 -m tidystage dedup ./handover --ignore 'archive/*' '*.tmp'
python3 -m tidystage organize ./handover --recursive
python3 -m tidystage rename ./handover --prefix course_ --suffix _final --start 10
python3 -m tidystage undo ./handover
```

- `dedup` includes subfolders unless `--no-recursive` is set. Equal-length candidates are read in 1 MiB chunks to compute SHA-256. The first path in lexical order stays. In the desktop app, the reviewer can choose another copy.
- `organize` and `rename` default to the top level. Add `--recursive` to include subfolders. Organization combines source folders, lowercases extensions for folder names, and uses `no_extension` when necessary. Rename keeps parent folders. `--date` prefixes the local date. `--pattern OLD=NEW` replaces text in the generated stem.
- Cleanup excludes known sync locations, `.icloud` files and [Office documents with owner files](recovery.md#working-folders). Close editors before scanning.
- `--ignore` takes case-sensitive basename or relative-path globs. The desktop host applies additional exclusions to hidden files, known packages and repositories. Review counts can differ across the two interfaces.
- `--json` emits a plan identifier, paths and sizes. Deduplication adds the keeper path and digest. `--summary` removes paths, digests and the identifier. Exit status is 0 on success, 1 on an operational error and 2 on invalid syntax. Check the status before consuming the result.

## Write a reviewed plan

Back up the local folder, pause sync and review [the recovery guide](recovery.md). Substitute the ID shown in your own preview. A changed plan causes the first command to stop. The first and last commands modify files.

```sh
python3 -m tidystage dedup ./handover --apply --expect YOUR_PLAN_ID
python3 -m tidystage undo ./handover
python3 -m tidystage undo ./handover --apply
```

Without `--expect` the CLI builds a fresh plan and acts on it. The ID covers the planned operations. It cannot certify every byte of an entire directory. `--delete` is retired. `--no-dry-run` remains a writing alias for `organize` and `rename`. Staging a duplicate keeps all of its data on disk.

[CLI architecture](architecture.svg) · [Back to the project](../README.md)
