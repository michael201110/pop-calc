# Phase 14 performance report

Windows native CPU measurements, 20 October 2026. These are not ESP32-P4 timings or physical display refresh rates. Workspace Zig native optimized build; steady_clock, three warmups and 30 samples per workload. Raw data: `validation/phase14/performance/render-quiet.json`. Measurements vary with Windows scheduling and background load.

| Workload | Median µs | p95 µs |
| --- | ---: | ---: |
| full calculator raster | 48.2 | 56.1 |
| clipped calculator raster | 44.9 | 66.8 |
| idle runtime update | 11.5 | 11.7 |
| math layout measure and draw | 3.1 | 3.2 |
| bitmap text 100 labels | 382.45 | 491.1 |
| x^2 | 141.95 | 158.9 |
| sin(x) | 138.95 | 232.1 |
| 1/x | 193.45 | 253.8 |
| tan(x) | 149.5 | 177 |
| sin(x)/x | 179.85 | 215.4 |
| cached graph full raster | 119.95 | 127.3 |
| mock full staging copy | 36.2 | 53 |
| mock 64x64 staging copy | 0.8 | 0.9 |

Actual host process command roundtrip median **16.32 ms**, p95 **32.29 ms**, maximum **65.22 ms**. This includes stdin/stdout, JSON, UI scheduling and PPM output; it is not key-to-photon latency. Idle automatic save completed after 1531 ms with no further stdin polling. Five graph workloads each received 12 viewport changes and published the latest version.

Rectangle fills now clip once and fill physical row spans. Independent slow pixel oracles validate all three resolutions, alongside incremental/full-frame comparisons. Earlier same-workload observations before this change were full calculator 245.05 µs, clipped calculator 1664.05 µs and cached graph 1261.05 µs; those runs had different background load, so do not treat ratios as a controlled hardware speedup. The preserved samples support the implementation choice but do not establish embedded performance.

Runtime diagnostics expose key, evaluation, graph, storage and render durations, dirty regions, pixels updated, operation IDs/checkpoints and persistence IDs. Host requested-new counters are partial accounting. Target esp_timer/heap/task hooks are cross-compiled only. No HP Prime comparison, DMA bandwidth, actual panel latency, power or thermal measurement is claimed.

Remaining latency sources: synchronous framebuffer raster/presentation, host PPM writing, session serialization, boot load, explicit legacy developer math commands and driver/library calls between cooperative checkpoints. Optimize further only after target measurements; no double-buffer allocation is assumed.
