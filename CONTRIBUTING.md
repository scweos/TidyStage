# Contributing

Start from the source tree with a supported Python 3 interpreter. The core Python tests use the standard library.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B -m tidystage demo
python3 -B tools/verify_roundtrip.py
python3 -B tools/build_demo.py
python3 dist/tidystage.pyz demo
```

The last two commands rebuild and verify the portable Python application and offline example. The build records 22 previews, omitting machine-specific IDs. The web sources are under `web/`. Keep the bundled Inter font license with distribution files.

## Browser checks

The [offline sample tests](tests/browser.cjs) also run in GitHub Actions. To run them locally, install Playwright 1.62.1 with Node.js in a temporary directory outside the project. Set `NODE_PATH` to that directory’s `node_modules` and `CHROMIUM_PATH` to a Chromium executable. From the repository root run `node tests/browser.cjs`. The test opens the generated HTML offline at 320, 390 and 1,280 pixels in English and Traditional Chinese. It downloads the two sample reports to a temporary browser profile and independently compares all eight digests.

## A useful first contribution

Try the synthetic demo on a filesystem you use. Report your OS, filesystem type, Python version and expected behavior. If you propose a change to a move rule, include a failing test with invented paths, the corrected preview and an undo check. Test empty files, repeated names and interruptions. Never upload real records, logs with names, local journals or student information.

Keep contributions focused. Explain any change to the CLI, include usage notes in both READMEs and describe how someone can reproduce the result. File handling changes should preserve dry runs, explicit writes and refusal to overwrite. Report security issues using [SECURITY.md](SECURITY.md).

## Desktop builds

Use a clean source checkout. Use Python 3.12 or later to package the app and UTF-8 mode on Windows. The CLI and tests work with older versions. The shared sources are in `desktop/ui`, the worker is in `desktop/worker.py` and the platform shells are under `desktop/mac`, `desktop/win` and `desktop/linux`. The app runs without an HTTP server.

```sh
python3 -B tools/release/build.py mac
python3 -B tools/release/build.py win
python3 -B tools/release/build.py linux
```

Choose one target per build. Artifacts go to `dist/`. Do not keep personal files under `build/desktop/`. The builder replaces each selected target's private staging directory.

- **mac** needs macOS and the Apple Command Line Tools. The builder checks the pinned Python.org installer, extracts its universal runtime without installing it on the host and builds the Cocoa and WebKit host for both architectures. For local testing, the builder applies ad hoc signatures. A public build needs a Developer ID signing and notarization process.
- **win** needs Zig 0.14.1 on PATH, or set `ZIG` to its full path. The build uses the official CPython embeddable package and WebView2 SDK. It can cross-compile from macOS. Keep the runtime and its license files together.
- **linux** produces a Debian package using only Python's standard library. The desktop installer must resolve system dependencies. Test on Debian 12 and Ubuntu 24.04 before claiming support.
- A first build fetches the required packages over HTTPS and compares their SHA-256 values to the pins in `tools/release/build.py`. For offline builds set `TIDYSTAGE_INPUTS` to a private directory containing the verified inputs. Never reuse an input cache from an untrusted build.
- The icon files are included. To regenerate them from `desktop/icon.svg` use Node with `sharp` installed and run `node tools/release/icons.cjs`.

Launch a built desktop app with `--self-test` to exercise the real interface, temporary sample, stage, undo and language switch. Check the process exit status. [Desktop CI](.github/workflows/desktop.yml) has separate packaging jobs for each OS. A configured workflow is not evidence of a hosted run.

### Release checks

Test an extracted package on a clean account. Open a new temporary folder using the native chooser. Include one Traditional Chinese name and an occupied target. Preview and cancel. Confirm the files have not changed. Review a partial batch, apply it, restart and undo it. Try an edited copy and check that recovery refuses to overwrite it. Record the OS, filesystem, package hash and outcome without sharing private paths.

Review the [release checklist](docs/release.md) before tagging.
