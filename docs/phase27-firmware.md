# Phase 27 firmware — bounded camera motion control

This is a tested software increment to the existing calculator, not a working physical camera or a hardware release. No GPIO, motor driver, endpoint sensor, camera driver, flash circuit or charging control was added or approved. The ESP32-P4 application still uses the explicit headless display and unavailable camera motor backend.

## Implemented behavior

`pc::CameraMotion` is an allocation-free, single-owner state machine shared by native and ESP-IDF builds. Its backend interface separates current endpoint/fault observations from synchronous, bounded motor commands. Production startup requests no movement. The default backend reports **unavailable**; tests inject an instrumented transport rather than pretending to drive a motor.

The controller provides explicit extension/retraction requests, monotonic operation IDs, stale cancellation rejection, no queued/reversing requests while busy, immediate target stop followed by a stable endpoint interval, separate origin departure and total travel deadlines, service-gap detection, obstruction/power/driver/sensor faults, contradictory-endpoint rejection, explicit healthy-state acknowledgement, inhibition and terminal shutdown. Cancellation discards the assumed position. A fault never automatically retries, reverses or homes the mechanism.

All control data fits in an **80-byte host object**, as measured by `sizeof(CameraMotion)` in the actual compiled regression executable. This is neither ESP32-P4 heap consumption nor an on-device measurement. The controller itself uses no dynamic allocation, worker thread or unbounded queue.

The shared `Runtime` owns the controller and services it from its existing UI update loop. Physical AC (SW7), existing operation cancellation, application-switch cancellation, exam policy, input faults and shutdown stop active camera operations. Successful application `shutdown` commands enter the same terminal Runtime shutdown path. Simulated sleep/idle stop and inhibit camera work; wake permits a fresh explicit request and never resumes old movement automatically. Calculator computation remains usable with missing motor hardware. Runtime diagnostics expose `camera_motion`, `camera_motion_fault`, `camera_operation`, `camera_moving`, `camera_inhibited` and `camera_stop_confirmed`.

`camera_moving` means an operation is active, including endpoint settling. **A failed stop does not prove physical motion ceased.** `camera_stop_confirmed=false` with `motor stop unconfirmed` explicitly preserves that uncertainty. A transport returning success must have actually disabled the drive, not merely queued a future command.

## Diagnostic interface and limits

The existing host command interface and optional headless ESP-IDF serial diagnostics accept:

```text
camera status
camera extend
camera retract
camera cancel
camera acknowledge
```

With the production default backend, movement requests return `UNAVAILABLE`; they do not configure pins or energize anything. These are engineering commands, not a completed keyboard-driven camera/photo application. Image capture, preview, JPEG encoding, photo filesystem integration, gallery and USB photo export remain unimplemented or separately blocked by verified sensor/driver/storage requirements. Existing scientific/graphing functionality was preserved.

Default software exploration limits are 3,000 ms total movement, 300 ms origin departure, 20 ms endpoint settling and 100 ms maximum service interval. The API rejects zero/unbounded configurations and total movement above 20,000 ms. **These values are not approved motor ratings or measured mechanism performance.** A future qualified backend and motor require measured values.

Servicing is cooperative. A late update detects the missed interval and commands stop when execution resumes; this cannot stop a motor while the entire processor is stalled. Independent current limiting, end-stop protection, a driver-disable strategy, watchdog behavior, power-loss holding/retraction behavior, electrical signal qualification and physical obstruction testing remain required. Software timeouts do not replace those protections. Backend calls must not block the UI indefinitely.

## Reproducible validation

From the existing repository root, without flashing or opening a device port:

```powershell
python firmware/tools/phase27_validate.py native
python firmware/tools/phase27_validate.py acceptance
python firmware/tools/phase27_validate.py live
python firmware/tools/phase27_validate.py target
```

The runner records commands, timestamps, exit codes, logs and source hashes beneath `firmware/validation/phase27/`. Baseline evidence is preserved under `firmware/validation/phase27/baseline/`: 1,081 native assertions, 1,081 UBSan assertions, CTest 1/1 and both target profiles linked before this implementation.

Final results are in the adjacent runner evidence, rather than inferred from historical counts. Regression cases exercise the actual controller and shared Runtime interface, including cancellation during ordinary calculation and policy/shutdown transitions. No native or cross-compiled result is a physical hardware test. AddressSanitizer is not reattempted: the available pinned Windows Zig configuration retains its already documented unsupported runtime-linker limitation; native UBSan remains available.

Actual final results (23 October 2026):

| Check | Result |
| --- | --- |
| Native assertions | 1,166 PASS; 85 added safety/runtime checks |
| UBSan assertions | 1,166 PASS |
| CMake / CTest | Build PASS; 1/1 PASS |
| Keyboard/process acceptance | 39 PASS |
| Scheduling/persistence process checks | 19 PASS |
| Resolution/persistence checks | 15 PASS at all three supported resolutions |
| Machine keymap/document consistency | 49 keys PASS |
| Live host UI/API suites | 158 PASS (68 + 24 + 66) |
| Independent math references | 65 PASS; 12 benchmark workloads completed |
| ESP32-P4 rev3 | Linked; 554,560-byte application |
| ESP32-P4 legacy | Linked; 553,104-byte application |
| Rev3 serial diagnostics | Linked; 559,920-byte application |
| Physical execution / flashing | None |

No compiler `warning:` lines occurred in these three incremental target build logs. The native compiler remains pinned Zig 0.15.2 C++17; target builds use the workspace ESP-IDF 6.1 setup documented in the build guide. This does not qualify silicon or module identity. Process timing during the final acceptance run was host-only: scheduling-test command roundtrip median 17.57 ms, p95 33.09 ms, maximum 70.54 ms, and autonomous journal saving completed after 1,532.57 ms. These include Windows/process/render/file overhead and concurrent development load; they are not motor response or on-device timing measurements.

Independent review found two shutdown gaps and both were corrected before these final runs: an initialized transport returning `Unavailable` during stop now latches `StopFailed`, and successful application power transitions now synchronize the camera controller rather than only changing the rendered power state. Tests reproduce both faults through the actual interfaces, including command shutdown and simulated sleep/idle/wake.

The live runner owns an ephemeral loopback server, the actual current native executable and isolated data per test; it does not enter restricted mode on the user's running preview. The old benchmark tool's executable hash incorrectly referred to `build-host` even when another binary was selected. This was corrected to use `POPCALC_HOST_BINARY`; the recorded benchmark hash now matches the executable tested. Legacy frame timings of zero on unchanged graph frames describe skipped redraws, not instantaneous graph sampling. SDK archive Git metadata notices and Kconfig deprecation/default notifications remain in target logs; they are distinct from compilation failures. The embedded project version string remains the inherited `0.1.0-phase14`; identify these development artifacts by their profile and recorded SHA-256, not that older display string.

Packaging review also found the old build fingerprints covered only `.cpp`/`.hpp`, omitting compiled `keymap.inc`. The final wrappers were rerun with **fingerprint scope version 2**, including project `.inc`, `.c`, `.h` and C++ sources/headers, CMake/Kconfig files, keymap/generator/build inputs, and each target's selected SDK defaults/profile plus resolved `sdkconfig` and generated `sdkconfig.h`. Validation/baseline source copies are excluded. Native scope covers `components`, `host` and `tests`; target scope covers `components` and `main`. Each report identifies its precise scope; external SDK/toolchain source trees are outside this project fingerprint and remain identified by the pinned environment. The actual compiled `components/input/include/pc/keymap.inc` digest is recorded in every final native and target source set.

Earlier incomplete evidence is retained under `firmware/validation/phase27/fingerprint-upgrade-before/`; it is not retroactively described as containing those fingerprints. Native/UBSan/CTest, all three target wrappers, acceptance and live suites were actually rerun after the evidence-tool correction. `source-fingerprint-scope.json` and `binary-sha256.json` accompany final mode evidence, while `fingerprint-verification.json` records direct comparison against current files.

Target artifacts remain under `firmware/build-rev3/`, `firmware/build-legacy/` and `firmware/build-rev3-diagnostics/`. Each contains `popcalc.bin`, the matching bootloader, partition table, ELF/map and generated flash argument files. `firmware/validation/phase27/target/*-build.json` records each profile, exact binary size/hash and source hashes. These are cross-compiled development artifacts for an **identified compatible device only**, not manufacturing firmware or evidence that anything was flashed.

## Host preview

```powershell
$env:POPCALC_HOST_BINARY="$PWD/firmware/build-host-phase13/popcalc_host.exe"
$env:POPCALC_SESSION_DIR="$PWD/firmware/preview-session-phase27"
python firmware/tools/preview.py --port 8767
```

Use an available loopback port if 8767 is already occupied. Keep the same session directory to restore committed history, exact variables, settings and graph configuration after restarting. Stop a preview using this executable before rebuilding it on Windows, or use a copied ignored build artifact for the preview.

## Source changes owned by this firmware increment

- `firmware/components/camera/camera_motion.cpp` and `include/pc/camera_motion.hpp`: new portable controller and unavailable backend.
- `firmware/components/camera/CMakeLists.txt`: embedded source registration.
- `firmware/components/ui/runtime.cpp` and `include/pc/runtime.hpp`: shared application ownership, policy/cancellation hooks and diagnostics.
- `firmware/components/ui/CMakeLists.txt`: explicit camera dependency.
- `firmware/main/main.cpp`: truthful unavailable-camera startup message and serial command help.
- `firmware/tests/phase27_tests.cpp` and `tests/tests.cpp`: safety and shared Runtime regressions.
- `firmware/tools/phase27_validate.py`: reproducible local evidence runner.
- `firmware/tools/source_fingerprint.py` and `tools/build_idf.py`: complete project-input fingerprints and profile/configuration binding for final build evidence.
- `firmware/tools/benchmark.py`: identify the actual tested executable in benchmark metadata.
- `firmware/tools/component_files.py`: preserve camera dependency when regenerating component registration. The concurrent keyboard increment separately corrects its obsolete physical-map import.
- `firmware/docs/build.md`: current validation entry point and persistent-session instructions.
- `docs/phase27-firmware.md`: this implementation and validation record.

The separate Phase 27 keyboard work updates only approved physical coordinates/preview geometry and its generated documentation; it does not approve changes to the electrical matrix, calculator actions or PCB placement. KiCad source, electrical interfaces, mechanical source and component selections are outside this firmware increment.

Pre-change `runtime.cpp`, `runtime.hpp`, `main.cpp` and `tests.cpp` were recovered under `firmware/validation/phase27/baseline/source-before/` by reversing only this increment's edits and verifying exact equality against their captured baseline SHA-256 hashes. The benchmark tool was copied there before its first edit. `source-recovery.json` records this. The original complete CMake, component-generator and build-guide bytes were not separately backed up or independently hashed before editing; exact prior full-file recovery is not claimed for those four files. New source files and the full current file/hash inventory remain available under `firmware/validation/phase27/firmware-files.json`.
