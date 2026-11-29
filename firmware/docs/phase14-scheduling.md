# Phase 14 scheduling and ownership

One UI owner mutates Application. A metadata mutex protects job handoff, never filesystem/NVS I/O or mathematical execution. One compute worker handles math and graph work; one storage worker handles durability. Host uses owned joinable threads; FreeRTOS workers block on notifications. Host stdin polling is bounded and nonblocking, so autosaves, held-key timing and result collection continue without another host command.

## Mathematics and graphing

Mathematical jobs have monotonic IDs and explicit queued/running/completed/cancelled/failed/timed-out states. `replace <command>` cancels the active operation and retains only the newest pending descriptor. Ordinary busy submissions still reject clearly. Snapshot generation checks discard stale results. Application switching and physical AC request cooperative cancellation. Bounded matrix work may finish internally before cancellation suppresses publication; threads are never forcibly killed.

WorkScope checks cancel/progress at algorithm checkpoints, checking deadlines/yield every 32 checkpoints. Default math budget is two seconds, graph one second. Checkpoint counts are progress indicators, not percentages or guaranteed maximum wall time between arbitrary library calls. Tests use barriers to cancel genuinely running symbolic/integration operations and replace them safely.

Graph sampling runs outside rendering when Runtime owns the app. Each desired function/environment/viewport combination has a version and cache signature. One running sample, one latest pending request and one completion are bounded. New pan/zoom cancels older work. Only the current version publishes on the UI owner. Valid compatible cache is reused; incompatible samples stay hidden while axes/status render. Math preempts sampling, then desired graph work resumes. `graph retry` retries a resource failure. Sampling bounds are 2–800 points per function, at most four functions. Standalone Application keeps synchronous sampling for reference tests and compatibility.

## Storage

Normal keypad/API Save requests enqueue one captured session; one active and one latest pending write coalesce rapid changes. The worker commits and reads back the existing alternating journal. Completion IDs distinguish acceptance from durability. Failed requests and I/O are visible; the last committed snapshot advances only on success. Unchanged committed state does not rewrite flash. Automatic writes debounce 1.5 seconds and are rate-limited to one per 30 seconds. Explicit Save may write sooner.

Envelope CRC/schema/generation and transactional semantic validation select the newest usable generation; an invalid latest session falls back to the older valid one. Exact values retain their tagged representations. Schema 1 remains supported; unsupported versions reject/fall back, with no invented migration. Restricted startup denies user-data load/save. This is not secure erasure or exam certification.

`Runtime::save()` is a synchronous boot/test compatibility helper and refuses overlapping queued/running storage; ordinary user actions use `request_save()`. Boot load, snapshot serialization, rasterization, synchronous developer math commands, PPM output and a future transport's bounded presentation remain potentially blocking. A filesystem/NVS transaction cannot be safely force-terminated. Shutdown waits for it; supported tests use finite faulting stores. Default NVS is only 24 KiB, less than two maximum 32 KiB journal slots: real capacity/partition qualification remains required; errors preserve the prior valid generation without erasing NVS.
