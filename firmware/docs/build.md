# Build and preview

The [home build guide](home-bring-up.md) has the shortest path from desktop preview to USB diagnostics. The 854 × 480 preview option matches the Focus display's landscape raster.

Current Phase 27 verification: `python firmware/tools/phase27_validate.py native`, `python firmware/tools/phase27_validate.py acceptance`, `python firmware/tools/phase27_validate.py live`, and `python firmware/tools/phase27_validate.py target`. These run native/UBSan/CTest, keyboard/process/persistence acceptance, isolated live UI/math reference suites and both ESP32-P4 profiles plus the headless serial diagnostics build. Actual results and implementation boundaries are recorded in [Phase 27 firmware](../../docs/phase27-firmware.md). Earlier 376/581 assertion counts and 68 UI checks below are historical checkpoints, not current validation claims. The calculator runtime remains headless on ESP32-P4; display, camera, motor and battery hardware qualification are incomplete.

No source flashing or device access is part of these commands. The locally downloaded SDK/tools are ignored under `.tools/`; prior hardware/CAD is preserved. Python3.13 is used for the official IDF virtual environment. ESP-IDF is pinned to6.1; native host compiler is Zig0.15.2's C++17 driver. Vendor archive URLs and hashes are recorded in `.tools/*-source.json`; the Zig hash is checked against the official distribution index. SDK archive extraction excludes `.git` and does not create a remote in this project.

Recovery verified Python 3.14.7 for the host scripts and Python 3.13.15 for IDF, Zig 0.15.2, ESP-IDF 6.1.0, RISC-V GCC 15.2.0 (esp-15.2.0_20251204), IDF CMake 4.0.3 and Ninja 1.12.1. Host preview/build/test Python code uses standard-library modules only: no pip dependencies, browser package manager or JavaScript math engine is required. Use Windows x86-64, Python 3.10+ for host scripts (3.14.7 tested) and an installed browser. Host CMake/CTest is optional (4.4.3 tested); `build_host.py` needs only Python and the pinned Zig download. Stop a running preview before rebuilding on Windows.

For host-only setup, run only the Zig bootstrap, host build and preview commands below. Do not bootstrap over locally patched SDK/tool trees. Both vendor archives are now hash-pinned in the bootstrap: IDF's hash is the previous downloaded archive's recorded SHA-256, not an independently authenticated vendor checksum. The saved [IDF package lock](../tools/idf-python-requirements.txt), [SDK tool manifest](../../hardware/validation/handover-2026-10-20/idf-tools-manifest.json) and [recorded constraints](../../hardware/validation/handover-2026-10-20/idf-python-constraints.txt) retain the tested dependency versions.

From repository root:

```powershell
python firmware/tools/bootstrap_tools.py zig
python firmware/tools/bootstrap_tools.py idf
$env:IDF_TOOLS_PATH = Join-Path (Get-Location) '.tools/idf-tools'
$env:IDF_PATH = Join-Path (Get-Location) '.tools/idf'
py -3.13 .tools/idf/tools/idf_tools.py install --targets esp32p4
py -3.13 .tools/idf/tools/idf_tools.py install-python-env
# Restore the recorded package set in the workspace-local IDF environment:
& .tools/idf-tools/python_env/idf6.1_py3.13_env/Scripts/python.exe -m pip install -r firmware/tools/idf-python-requirements.txt -c hardware/validation/handover-2026-10-20/idf-python-constraints.txt
python firmware/tools/build_host.py
python firmware/tools/preview.py --port 8765
```

Open http://127.0.0.1:8765 for the loopback-only native C++ UI preview. History, exact variables, settings and supported graph configurations use the native recoverable session journal; restarting restores successfully committed data. Set `POPCALC_SESSION_DIR` to choose the session location and `POPCALC_HOST_BINARY` to select `firmware/build-host-phase13/popcalc_host.exe` after a Phase 27 build. The server limits command sizes, validates host/origin and serves only fixed resources. Stop with Ctrl+C. It does not access any hardware or enable charging.

In a second terminal, while the preview runs, execute `python firmware/tests/preview_test.py` and the additional live suites documented in [Phase 14](../../docs/phase14-handover.md). The historical Phase 9 checkpoints were 68 UI checks and 376 native assertions; current commands execute the expanded suites rather than assuming those counts. `python firmware/tools/build_host.py --phase13` builds native tests, the calculator host and `popcalc_photo_tool`, and runs all current native assertions. No target runtime or physical performance is inferred from a host pass.

Photo listing, baseline JPEG viewing, verification and deletion are available through physical-key Apps navigation. On Photos, EXACT opens the selected image; BACK closes the preview. Set `POPCALC_PHOTO_DIR` to choose a trusted host repository directory; otherwise it is beside the native session files with `.photos` appended. The separate host tool imports/exports original JPEG files while the preview is stopped. See [photo storage](../../docs/phase27-photo-storage.md) for supported JPEG encodings and limits. Camera capture, physical SPI flash/filesystem operation and USB-device transfer remain unavailable.

For the space-constrained development laptop, downloaded tool archives and old generated build backups are on `D:\popcalc-offload\2026-10-24\`. Installed tools and canonical sources remain local. Optional SD-backed native compiler caching is per process:

```powershell
$env:ZIG_GLOBAL_CACHE_DIR='D:\popcalc-offload\build-cache\zig'
python firmware/tools/phase27_validate.py native
```

The SD card must be connected for that cache setting. Offload manifests under `hardware/validation/phase27-continuation/` record every moved path and verification; do not rerun bootstrap downloads merely because cached archives are absent.

Builds default to one worker on this laptop: `POPCALC_BUILD_JOBS=1` controls native CMake, and the target wrapper supplies ESP-IDF6.1's supported `IDF_PY_BUILD_JOBS=1`. These are process-local settings, not global system changes. The first concurrent build/import run exhausted RAM/pagefile; keep heavy Fusion imports and compiler runs sequential. Failed-run logs are retained alongside final evidence. Current input-fingerprint scope3 includes Python acceptance/live tools and the browser resource for native validation.

Optional `POPCALC_FRAME_DIR` selects a small replaceable frame directory independently of `POPCALC_SESSION_DIR`. The native journal remains at the original persistent `frame.ppm.session` prefix, including when frame output is local and user data is on the SD card. Eleven real process/restart checks cover this mode. A single800×480 PPM is approximately1.15 MB, plus its temporary replacement; set a unique scratch folder per preview. Large fixtures/recovery exports/packages can stay on D: without making every preview frame an SD write.

Build target profiles explicitly:

```powershell
python firmware/tools/build_idf.py rev3
python firmware/tools/build_idf.py legacy
```

Builds use separate directories/configs; do not infer actual module revision from whichever binary compiles. IDF6.1 defaults to P4 rev3 class and requires `CONFIG_ESP32P4_SELECTS_REV_LESS_V3=y` for older silicon. [Official release notes](https://github.com/espressif/esp-idf/releases/tag/v6.1). Neither32MB PSRAM configuration nor its timings are guessed; physical matrix and RAM rendering are opt-in. Identify actual module/flash/silicon and qualified pin domains before any future flashing. No panel/camera init or charge enable is included.

`firmware/validation/` records actual build/test logs, host render captures and measurements. A compilation pass is not on-device validation. CMake also provides the `POPCALC_HOST_BUILD` option for a normal C++17 toolchain; the Python host build is the simplest workspace-specific entry point. Optional `component_files.py` regenerates IDF registration and the map export from source; do not use it over later manual component-file edits without review.
