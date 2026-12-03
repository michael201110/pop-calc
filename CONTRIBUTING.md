# Working on pop!calc

Use [the firmware quickstart](firmware/README.md) to build the host calculator. For firmware-only changes, verify the keymap and run the native tests and preview checks; you do not need ESP-IDF or physical hardware.

From the repository root, on a clean checkout:

```sh
python firmware/tools/keymap.py --check
python tools/check_workspace.py
python tools/check_first_article.py --json
```

After editing tracked files, stage new source files, run `python tools/check_workspace.py --write-manifest` and stage the updated `SHA256SUMS.txt`. Review the diff before committing. Keep local build products and preview sessions out of the commit.

To run the preview integration suite, point `POPCALC_SESSION_DIR` and `POPCALC_VALIDATION_DIR` at disposable directories and start the preview as shown in the [quickstart](firmware/README.md). In another terminal, with the same validation directory setting, run:

```sh
python firmware/tests/preview_test.py
```

The integration suite changes settings and session data, so don't run it against your regular preview session. Use a separate folder for generated test reports so they don't replace the checked-in release evidence.

Keep first-article changes tied to the [current Rev1 release](docs/first-article-release.md). The older thin PCB, matching flex and V7 case are an archived fit reference. Label results clearly as host, target build, or physical board measurements; the first two do not replace the third.
