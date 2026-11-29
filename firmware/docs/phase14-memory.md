# Phase 14 memory and resource report

No ESP32-P4 runtime heap, stack, fragmentation or PSRAM measurements exist. Target values below are cross-build reports or reservations. `diag` provides free/minimum/largest heap, internal and PSRAM capacity, worker stack high-water marks and allocation-failure counters for later device measurements. Failure callbacks only update atomics; no allocation/logging occurs in the callback.

| Item | Bytes / bound | Evidence type |
| --- | --- | --- |
| RGB565 framebuffer 800×480 | 768,000 | Exact pixel allocation |
| RGB565 1024×600 / 1280×720 | 1,228,800 / 1,843,200 | Exact pixel allocation |
| Staging tile 800×8 RGB565 | 12,800 | Mock tested; target DMA/internal allocator cross-compiled |
| Application object | 94,072 | Host `sizeof`, not target ABI size |
| Four-function graph cache | 76,832 | Host benchmark object accounting |
| Render benchmark requested C++ allocation peak | 1,563,832 | Host counter; includes second mock framebuffer, excludes malloc/SDK/OS/stack |
| UI / compute / storage stacks | 32,768 / 65,536 / 16,384 | Target reservations, not observed peaks |
| Expression / AST / matrix / history | 256 chars / 128 nodes / 8×8 / 32 entries | Explicit implementation bounds |
| Graph functions / samples | 4 / 2–800 each | Validated limits |
| Session slot | 32,768 maximum including envelope | Existing journal bound; default NVS capacity is smaller |
| Compute / storage queues | One running + one latest pending each | Bounded ownership, no per-request task creation |

Postorder polynomial normalization uses a nothrow fixed 128-element workspace on the heap instead of recursively copying Polynomial objects. It reports workspace allocation failure. Snapshot admission can reject insufficient largest-block headroom before allocation, with a 16 KiB reserve on target. This is not universal out-of-memory recovery: ordinary standard-library strings/containers and runtime/SDK startup allocations still require real pressure testing.

## Compiler frame audit

GCC `-fstack-usage` was added to project calculator/UI/storage/display/main components. Before/after `.su` files are preserved in `validation/phase14/stack-before` and `stack-final`.

| Function | Before bytes | After bytes |
| --- | ---: | ---: |
| Polynomial node evaluation | 7,088 recursive | 1,568 nonrecursive |
| Application::render | 21,120 | 2,048 |
| Application::command | 8,928 | 4,784 |

Final largest individual project frame is `symbolic` 6,592 bytes, followed by `restore_session` 6,528. These are individual frames, **not whole call-chain peaks**. Remaining bounded recursive parsing/differentiation/serialization and library frames require actual stack high-water measurements; 64 KiB compute is a provisional reservation, not stack safety certification.

`esp_idf_size` reports rev3 DIRAM used 173,608 bytes (BSS 105,432, text 54,082, data 14,094), legacy DIRAM used 172,636 bytes. Rev3 size tool warns it cannot assign `sram_seg` to a chip memory type. Linker residuals are not runtime free heap. See preserved JSON/maps and warning logs. SPIRAM remains disabled in current builds: optional framebuffer failure retains headless mode. The 32 MB product target is not a measurement or an enabled allocation pool.

Next device gates: verify exact PSRAM wiring/profile, enable only supported RAM configuration, capture startup/graph/CAS/storage minima and stack marks, verify fragmentation and failure recovery, then right-size stacks/buffers and NVS partitions with measured evidence.
