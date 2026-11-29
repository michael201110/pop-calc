# Phase 14 runtime audit — 20 October 2026

Implementation: `main/main.cpp`, `components/ui/runtime.cpp`, `host/main.cpp`. Host and target own the same Runtime/Application, math, editor, input actions and renderer. No second calculator implementation was introduced.

| Startup/service | Actual implementation | Validation |
| --- | --- | --- |
| Startup | ESP-IDF `app_main`, mode journal initialization; unknown mode remains restricted | Cross-compiled, not booted |
| Application | One UI owner starts Runtime and services input, completion collection and rendering | Native tests; target cross-build |
| Compute | One long-lived worker, notification-driven on FreeRTOS; mathematics and graph jobs share it | Native concurrent tests; target cross-build |
| Storage | Separate worker owns two-slot journal I/O; UI captures bounded snapshots | Blocked-I/O, corruption and process restart tests; NVS cross-compiled only |
| Rendering | Headless backend by default; optional RAM framebuffer; dirty region presentation interface | Native full/partial oracle and mock transport tests |
| Input | Same 49 identities; injectable matrix scanner; physical GPIO initialization remains gated | All 49 simulated; no physical keypad |
| Diagnostics | Optional serial commands, heap/stack/failure counters; no display required | Diagnostics profile cross-compiled |
| Shutdown | Cancel compute, reject new mutations, drain storage and join workers; target quiesces rather than switching power rails | Native tests; target not executed |

Target tasks: UI/main 32 KiB stack, compute 64 KiB, storage 16 KiB. These reservations and compiler frame reports are not measured stack peaks. Worker creation failure disables the affected service and reports it. Workers sample their own high-water marks; UI reads atomics rather than dereferencing deleted task handles. Wakeups use task notifications; no detached work, per-request task creation or idle worker spin. UI yields between updates.

The existing configuration does **not enable SPIRAM**. `SOC_SPIRAM_SUPPORTED` is capability metadata, not initialization. Optional 768,000-byte framebuffer allocation can fail and leave functional headless operation. Configuring identified module RAM is a required bring-up step. Largest-block admission checks preserve a 16 KiB reserve for snapshots, but do not guarantee recovery from every STL allocation failure.

The task watchdog remains enabled, initialized, five seconds, monitoring both idle tasks. Cooperative compute checkpoints yield through `vTaskDelay(1)` and enforce deadlines. No watchdog was disabled. Driver calls, startup storage loading and compatibility synchronous commands are not hard real-time. Hardware power states, display rails, camera, wireless isolation and physical sleep/wake remain unqualified.

See [scheduling](phase14-scheduling.md), [memory](phase14-memory.md) and bring-up (archive reference `../../hardware/docs/phase14-bringup.md`). Successful linking is the only target execution evidence in this phase; no firmware was flashed.
