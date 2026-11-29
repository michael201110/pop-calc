> Historical Phase 11-12 baseline. Current Phase 13 measurements and allocation instrumentation are in [rendering-performance.md](rendering-performance.md) and [memory-profile.md](memory-profile.md).

# Host performance and memory — 20 October2026

Actual results: `validation/phase12/benchmarks.json` (archive reference `../validation/phase12/benchmarks.json`). Run `python firmware/tools/benchmark.py` with the preview running. Python standard library only. The script runs3 warmups then20 timed samples per case, records minimum/median/p95/maximum, checks arithmetic results or operation success, and performs65 additional independent Fraction/analytic comparisons. All pass. No HP Prime measurements or ESP32-P4 runtime figures are available.

Native Windows x86-64, Zig0.15.2 C++17 `-O1 -Wall -Wextra -Wpedantic`; Python3.14.7 transports. `steady_clock` measures command dispatch and application render; Python `perf_counter_ns` measures HTTP command roundtrip including native PPM output and transport. These are separate scopes; they exclude PNG retrieval/conversion/browser paint and physical key/display latency. Graph rendering includes sampling on a dirty cache, excludes sampling on a warm cache. Parse/evaluate are combined in dispatch; parser-only timing, cold process startup and peak allocation tracking remain uninstrumented.

| Workload | Median native dispatch ms | Median render ms | Median HTTP command ms |
| --- | ---: | ---: | ---: |
| Arithmetic |0.0200|0.381|16.42|
| Scientific |0.0191|0.330|16.49|
| Polynomial simplification |0.0232|0.352|15.49|
| Symbolic differentiation |0.0199|0.333|16.43|
| Bracketed root |0.0369|0.321|15.74|
| Numerical integral |0.0344|0.352|17.39|
| Cold single-function graph |0.0055|1.555|17.30|
| Cached graph |0.0044|1.517|18.02|
| App switching |0.0036|0.456|16.57|

This is an observed development-host baseline, not a guaranteed latency budget. The graph roundtrip includes full-frame file I/O and often dominates CPU work. Desktop scheduling and concurrent builds affect variance; compare distributions in JSON rather than treating tiny median differences as improvements. A provisional host target is≤50ms median command roundtrip for these bounded workloads; actual physical input-to-screen target needs a qualified display/key test fixture. No dual-core acceleration/threading was added; operations run synchronously with finite bounds and may still block input for harder workloads.

Measured host object sizes: application91,344 bytes including76,832 bytes of fixed graph caches, excluding string heap storage; RGB565 frame768,000 bytes.1024×600 requires1,228,800 bytes;1280×720 requires1,843,200 bytes. Only one framebuffer is allocated. Failed allocation is reported; higher resolutions require an explicit larger budget. The fixed cache trades RAM for repeated graph sampling. No large temporary framebuffer is allocated for small updates, but full raster redraw/PPM output remain.

AST node/source/depth limits,4 curves,800 samples,32 history records,256 data values and8×8 matrices bound workloads. Strings and `std::function` integration callbacks can allocate; checked rational arithmetic can reject valid large exact answers. **Peak heap, worst-case stack, fragmentation and leak behavior are not measured.** UBSan passes all581 assertions; it is not ASan, a heap leak checker or proof of allocation-failure recovery throughout STL containers. Target NVS/panel/PSRAM/stack headroom must be measured before enabling the diagnostic render loop or actual device UI. Target main remains default-disabled for matrix and large RAM rendering.

Next performance work: extend benchmarks to rational/CAS overflow boundaries, matrices and cold/multiple-curve render distributions; instrument allocation/stack high-water marks and parser-only time; eliminate full-frame host transport overhead; then validate DMA/partial redraw and cancellation on real hardware. High-precision arithmetic benchmarks are unavailable because no such backend is implemented.
