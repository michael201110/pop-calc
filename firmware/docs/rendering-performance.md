# Rendering and host performance

Implemented and regression tested: Runtime skips identical visual states (including release/status-only events), omits unchanged PPM output, and clips Home content invalidation to logical (0,80,800,374) when its header/page is unchanged. Other changed pages use the full fallback. Framebuffer clear/pixel writes honor clipping. The renderer still traverses drawing code; this is conservative region clipping, not a tile compositor, DMA driver or double-buffer swap. No second full framebuffer was added to production runtime. `Runtime::render(frame,true)` forces full rendering.

Native tests compare every pixel with independent full Application rendering after edits, selections, undo, power transitions, graph pan, history/settings, app/context forms and matrix navigation at 800x480, 1024x600 and 1280x720. Visual invalidation includes menu/focus/cell/field/variable state. Thirteen deterministic captures cover scientific/fraction/history/variables/settings/graph/trace/matrix/statistics/error and powers at three resolutions; native screenshots were inspected for obvious clipping and repaired caret/format issues. Browser click automation was not performed. Long/oversized natural layouts still fall back to cursor-centered linear source; no full natural-math scrolling or subscript system is claimed.

Measured Windows 11, Zig 0.15.2 C++17 -O1. Run `python firmware/tools/phase13_benchmark.py`: 3 warmups, 30 samples per workload, perf_counter_ns roundtrip plus steady_clock dispatch/render. Roundtrip includes PPM output for changed frames; it excludes PNG retrieval, browser paint, physical keypad/display latency. Zero render time means the frame was skipped. Some repeated graph/navigation requests are legitimately unchanged. The inherited Phase 12 benchmark remains a correctness/reference workload; its old 'cold graph' label does not guarantee a forced raster under the new renderer.

| Workload | Median native command roundtrip ms | Median raster ms | Skipped frames |
| --- | ---: | ---: | --- |
| idle status | 0.163 | 0.000 | 30 / 30 |
| changed expression | 13.421 | 1.425 | 1 / 30 |
| evaluation and changed history | 13.049 | 1.452 | 0 / 30 |
| graph resampling and full raster | 12.552 | 1.453 | 10 / 30 |
| application navigation | 12.884 | 0.367 | 1 / 30 |
| explicit durable session save | 6.780 | 0.000 | 30 / 30 |

Process creation plus first PPM: 16.975 ms in this run. These are development-host measurements, not ESP32-P4 promises or HP Prime comparisons. Raw distributions: `validation/phase13/performance/benchmarks.json`; acceptance has a separately measured mixed workflow. Storage sync cost remains visible in the table. Key processing, worker duration, storage duration, rendered/skipped/partial counts and allocation counters are exposed in diagnostics. Layout-only/parser-only/graph-sampling-only timings, browser input-to-paint and worst-case device latency remain uninstrumented.
