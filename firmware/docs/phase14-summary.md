# Phase 14 summary — validated software milestone, hardware blocked

The existing shared application now uses independent bounded compute and storage workers. Saves coalesce and report durability IDs without holding the UI across file/NVS I/O. Graph sampling is asynchronous, viewport-versioned, cancellable and cache-aware. Mathematical replacement, cancellation, app-switch cleanup and stale-result rejection have running-worker regression coverage. Host idle scheduling now progresses saves, held keys and background results without another command.

A tested display transport interface supplies validated dirty regions, owned aligned staging, errors, timeout/retry contracts and simulated diagnostic patterns. A reusable matrix scan backend releases rows safely and publishes only complete scans through the existing 49-key input model. Physical GPIO and display enablement remain gated; no guessed panel commands were installed.

Embedded startup owns shared Runtime, notification-driven FreeRTOS compute/storage workers, headless rendering, optional serial diagnostics and heap/stack failure counters. GCC stack auditing led to bounded postorder polynomial normalization and removal of large render temporaries. Rectangle row filling measurably reduced host raster work with independent pixel equivalence tests.

Final results: 1,081 native and 1,081 UBSan assertions, CTest 1/1, inherited 158 live UI/API checks, 39 process workflows, 15 host-mode checks, 65 references and 19 new process checks pass. Both default P4 profiles and a separate serial diagnostics profile link. Physical execution and ASan are not validated.

Outstanding: identified board/PSRAM setup and heap/stack measurements; actual DSI controller/rotation/rails/backlight; physical keypad qualification; default NVS capacity; bounded driver/presentation latency; comprehensive allocation-failure handling; battery/power/camera and four mechanical failures. Full framebuffers cannot be assumed to fit while SPIRAM is disabled. No hardware or manufacturing readiness is declared.

See the [consolidated handover](../../docs/phase14-handover.md) for inventory, commands, limitations and next steps.
