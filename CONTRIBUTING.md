# Contributing

Start from the source tree with a supported Python 3 interpreter. No runtime or test packages are required.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B -m tidystage demo
python3 -B tools/verify_roundtrip.py
python3 -B tools/build_demo.py
python3 dist/tidystage.pyz demo
```

The last two commands rebuild and verify the portable Python application and offline example. The build records 22 previews, omitting machine-specific IDs. The web sources are under `web/`. Keep the bundled Inter font license with distribution files.

## A useful first contribution

Try the synthetic demo on a filesystem you use. Report your OS, filesystem type, Python version and expected behavior. If you propose a change to a move rule, include a failing test with invented paths, the corrected preview and an undo check. Test empty files, repeated names and interruptions. Never upload real records, logs with names, local journals or student information.

Keep contributions focused. Explain any change to the CLI, include usage notes in both READMEs and describe how someone can reproduce the result. File handling changes should preserve dry runs, explicit writes and refusal to overwrite. Report security issues using [SECURITY.md](SECURITY.md).
