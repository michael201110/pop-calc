# Memory evidence and limits

Host measured Application object: 94,040 bytes including 76,832 bytes of fixed graph samples, excluding string heap storage. One RGB565 framebuffer uses 768,000 / 1,228,800 / 1,843,200 bytes at the three supported resolutions. The runtime uses one production framebuffer; tests intentionally allocate a second reference. A worker creates at most one additional Application snapshot on the heap.

The host allocation.cpp replacement new/delete tracker counts requested C++ live bytes, peak bytes and calls, including aligned/nothrow forms. It excludes malloc outside these operators, allocator metadata, OS/RSS, stack and device allocations. The acceptance run measured peak 1,862,248 requested bytes across its supported resolutions. This is not a complete process-memory figure or a leak proof; ASan could not link in this toolchain. Raw evidence: `acceptance/results.json` and `performance/benchmarks.json`.

Linker accounting from esp_idf_size, not device measurement:

| Profile | Application binary bytes | DIRAM .bss bytes | DIRAM linked usage bytes |
| --- | ---: | ---: | ---: |
| rev3 | 539,248 | 104,944 | 173,096 |
| legacy | 537,792 | 104,936 | 172,124 |

The rev3 size utility emitted 'cannot assign memory region sram_seg to chip memory type'; retain the raw JSON/map and do not treat the reported aggregate free space as a certified heap budget. Linked usage excludes runtime task stacks, snapshots, temporary strings and eventual framebuffer/driver allocations. UI stack is configured 32 KiB and math worker requests 32 KiB. No PSRAM timing/allocation policy was enabled. The 800x480 framebuffer exceeds the currently reported internal free memory; optional RAM render may fail gracefully until qualified PSRAM exists.

Embedded Diagnostics hooks read internal free/minimum/largest heap block, free PSRAM, and UI/worker stack high-water marks (bytes per this ESP-IDF port). They have been compiled but not executed. Fragmentation over time, stack peaks, PSRAM bandwidth, full-process peak allocations and memory-failure recovery across all STL operations remain unmeasured.

Bounds: 256 source bytes, 128 AST nodes, depth 48, 16 undo and 16 redo entries, 32 history records, 26 variables, four graphs with at most 800 samples each, 8x8 matrices, 256 statistical samples, one queued/running job and a 32,768-byte storage envelope cap. Framebuffer budget rejection, oversize expressions and storage/job limits are tested. Catching every allocation failure is unfinished; no crash-proof exhaustion claim is made.
