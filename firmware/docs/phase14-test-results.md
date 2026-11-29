# Phase 14 executed validation — 20 October 2026

All commands ran in the existing laptop repository on Windows. Baseline was executed before application changes. C++ compiler: workspace Zig 0.15.2, C++17 `-O1 -Wall -Wextra -Wpedantic`; UBSan uses `-fsanitize=undefined -fno-sanitize-recover=all`. Target: workspace ESP-IDF 6.1, RISC-V GCC 15.2.0 (`esp-15.2.0_20251204`), SDK profiles and optimization preserved. Toolchain versions, source hashes, compiler logs and artifacts are retained under `firmware/validation/phase14/`.

| Check | Fresh baseline | Final |
| --- | --- | --- |
| Native assertions | 845 PASS | 1,081 PASS |
| UBSan assertions | 845 PASS | 1,081 PASS |
| CMake + CTest | Build + 1/1 PASS | Build + 1/1 PASS |
| Inherited live UI/API | 68+24+66 = 158 PASS | 158 PASS |
| Existing process/keyboard acceptance | 39 PASS | 39 PASS |
| Three-resolution/persistence modes | 15 PASS | 15 PASS |
| Independent mathematical references | 65 PASS | 65 PASS |
| New scheduling/process acceptance | — | 19 PASS |
| Compiled/documented keymap | 49 PASS | 49 PASS |
| Default P4 rev3 / legacy | Both linked | Both linked |
| Separate rev3 serial diagnostics | — | Linked |
| Physical execution / flash | None | None |

The 236 added native assertions cover blocked storage I/O with live UI, coalescing and commit IDs, torn/full/failing stores, semantic corruption fallback, exact values, running symbolic/integration cancellation, latest replacement and queue saturation, app switching, shutdown, admission failure, graph versions/cache/preemption/retry, all 49 matrix scans, faults/releases, aligned mock transport/patterns, resolution changes and fast rectangle oracle comparisons. Tests use synchronization barriers rather than assuming a fast operation was cancelled while running. Retained tests were not removed or weakened; save/screenshot waits now await asynchronous completion before restart/capture.

Process tests exercise autonomous idle saves without further stdin polling, forced process restart, exact variable/history restore, held-key wall-clock timing, oversized input recovery, rapid math replacements, physical AC, simultaneous saving/calculating and five graph functions with repeated viewport changes. Existing keyboard-only workflows retain scientific/fraction/exact/history/variables/graph/trace/matrix/settings coverage and 13 deterministic screen captures. Full-frame comparison catches stale pixels; screenshot evidence is native simulation, not physical display verification.

## Reproduce

```powershell
python firmware/tools/phase14_validate.py native
python firmware/tools/phase14_validate.py acceptance
python firmware/tools/phase14_validate.py phase14
python firmware/tools/keymap.py --check
python firmware/tools/phase14_validate.py performance
python firmware/tools/phase14_validate.py target
python firmware/tools/phase14_validate.py diagnostics
python hardware/tools/review_phase1112.py
# With the preview running in another terminal:
$env:POPCALC_PREVIEW_URL='http://127.0.0.1:8767'
python firmware/tools/phase14_validate.py live
python firmware/tools/finalize_phase14.py
```

Native runner rebuilds actual executables, runs assertions/UBSan, then the existing CMake build and CTest configuration. `performance` runs a separate 30-sample CPU benchmark. Raw quiet rerun is `performance/render-quiet.json`; its exact command is `firmware/build-host-phase13/popcalc_render_bench.exe`. Process results are `process/results.json`; the 19-check runner log is also under `phase14/process.log`. Baseline counterparts are separately retained, including the initially refused preview connection followed by successful restart/retest.

## Target artifacts

| Profile | popcalc.bin bytes | Status |
| --- | ---: | --- |
| rev3 (minimum 3.01) | 551,360 | CROSS-COMPILED |
| legacy (0.00–1.99) | 549,904 | CROSS-COMPILED |
| rev3 diagnostics | 555,808 | CROSS-COMPILED |

Hashes and full source inventories accompany each build JSON. No unresolved symbols or project compiler warnings in the final incremental builds. SDK configuration/deprecation notices in earlier/full logs are retained, not hidden. `esp_idf_size` succeeds but warns about unassigned `sram_seg` for rev3: preserve the warning and do not equate its residual with free heap. Actual static layout JSON and compiler stack frames are retained. No runtime memory measurement is inferred from these files.

ASan was **not rerun**: the available Windows Zig setup previously failed linking the ASan runtime (`__asan_*` symbols; see Phase 13 test results), and no alternative compatible clang++/g++/cl was found. UBSan passed; this is not an ASan pass or complete leak/heap proof. No on-device tests, physical transport timings, flash endurance, hardware matrix tests, ERC/DRC or thermal measurements were executed. Native CAD files were unchanged, with 64 hashes rechecked.
