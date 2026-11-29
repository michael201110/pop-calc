# Phase 27 continuation — photo repository

Hardware checkpoint25October2026: productionR404–R406 exactYageoRC0603FR-0733RL now assigned without changing existing33R1%values/nets/footprints. FreshERC0/150,expanded0/155;canonicalPCB unchanged. OnlyC401/C402 remain exact-passiveMPNgaps in the drawn ten-part flash circuit. R406 is flash-drivenMISO, notCS; final series-element placement/SI remains unqualified. [Electrical evidence/commands](phase27-electrical.md). No firmware/physicalstorage/rail-reset qualification is implied by these part selections.

This implements portable photo-file storage, a real host file backend and a bounded baseline-JPEG software preview decoder. Camera capture, JPEG encoding, a physical SPI NOR filesystem and USB-device transfer remain unavailable. The existing production schematic now contains the W25Q512JVEIM circuit; that is distinct from executing a physical storage backend. The ESP32-P4 photo backend remains explicitly unavailable until its hardware/reset/power states and filesystem integration are qualified. The single project completion plan remains `docs/phase27-prototype-completion.md`.

## Interface and ownership

`firmware/components/media/include/pc/photos.hpp` provides `PhotoRepository`, `PhotoStore`, `UnavailablePhotoStore` and the host-only `FilePhotoStore`. The repository supports bounded catalog listing, capacity reporting, importing JPEG bytes, integrity verification, full reads, chunked reads and deletion. Callers can select a committed object by numeric ID or its exact generated logical name, such as `photo-00000001.jpg`. No caller-supplied name becomes a filesystem path.

One storage-worker owner must serialize all repository operations. The repository has no internal worker or mutex. The shared calculator runtime queues metadata listing, selected-file verification and explicitly confirmed deletion on its existing storage worker, which also serializes session persistence. Rendering and normal input do not perform repository I/O. Host developer tools may import/export real files directly when they have exclusive ownership; they must not concurrently access the same repository as a running preview.

The gallery displays stored-file metadata and checksum results, with a software pixel preview for supported baseline JPEGs. It never manufactures an image when the camera driver is unavailable. The JPEG fixtures in regression tests are original images encoded for software testing, never sensor captures. A gallery preview demonstrates file decoding, not camera operation.

## Format and commit sequence

The host directory contains two independently committed catalogs, `catalog-00.bin` and `catalog-01.bin`, and up to 66 fixed object slots named `object-00.jpg` through `object-65.jpg`. Physical slot names are internal; the catalog maps them to monotonically allocated logical IDs. Pending writes use the same fixed target path with `.pending` appended. Unknown files in the directory are not collected or deleted.

Catalog schema 1 is explicit little-endian binary data:

| Field | Bytes |
| --- | --- |
| Magic/version `POPCPH01` | 8 |
| Generation | 8 |
| Next logical ID | 4 |
| Entry count | 2 |
| Each entry: object slot, ID, byte count, width, height, JPEG CRC-32 | 21 |
| CRC-32 of preceding catalog bytes | 4 |

A full 64-entry catalog is 1,370 bytes. Reads are independently bounded to 8,192 catalog bytes. Validation checks the schema, exact encoded size, CRC, entry count, IDs, slot uniqueness, image bounds and configured byte quota. Unknown schemas and invalid data do not silently migrate or format storage. Conflicting equal-generation catalogs and conflicting immutable object references are rejected.

Importing a file follows this sequence:

1. Validate the supplied compressed JPEG container and size.
2. Choose a fixed object slot referenced by neither valid catalog generation.
3. Write the object atomically, then stream it back to verify its exact size and CRC.
4. Write the new catalog to the other journal slot.
5. Read back and validate the exact catalog before publishing the new in-memory generation.
6. Collect only object slots referenced by neither committed generation.

Deletion commits a catalog without the selected entry before collecting unused objects. Objects referenced by the older valid generation remain available for fallback. Consequently **logical deletion is not secure erasure**; a fallback can restore an entry deleted by a later damaged catalog. Erasure of private data, encryption, authenticated storage and exam-authority compliance are not implemented or claimed.

Initial creation is permitted only when both catalogs and all committed object slots are absent. The new empty catalog must pass readback before any object is written. Objects without catalogs or two damaged catalogs block normal use and remain preserved for explicit recovery. The code never formats an existing repository to conceal corruption.

## Failure and recovery behavior

On restart, the highest valid catalog generation wins. A damaged newest catalog falls back to the other valid slot **in read-only recovery mode**. Corrupt/unreadable, unexpectedly missing or nonconsecutive catalog history blocks imports and deletion, preserving hidden/orphan objects and identities. Verified older-generation files may still be exported. No automatic repair is attempted. Individual JPEG corruption does not stop unrelated catalog entries from being listed or verified; reading the damaged object returns an error. Full JPEG reads clear their output on failure. Chunked reads bound the offset and requested bytes, initialize the returned count to zero and clear the supplied bounded buffer on incomplete reads.

`verify` streams the entire recorded object through CRC-32 using a 4 KiB buffer. `read_chunk` checks the recorded object size and returns at most 64 KiB per call; it does **not** independently verify the whole-file checksum on every chunk. Exporters should verify once before streaming, then check every returned status and byte count. CRC detects accidental corruption; it is not authentication or protection against an attacker who can rewrite both data and its checksum.

An error or allocation failure after a catalog write can leave the commit outcome uncertain. The repository invalidates its cached generation and reloads the catalogs before a subsequent operation. It retains data needed for recovery rather than attempting a destructive rollback. Failure of orphan cleanup after a confirmed commit is separately indicated by `cleanup_pending()`; the committed delete itself stays successful.

Runtime cancellation removes unclaimed work or suppresses late publication. It does not terminate a filesystem operation unsafely or undo a committed deletion. A deletion that committed before cancellation must be refreshed as committed, while an unconfirmed outcome requires reloading. Application switching, sleep/idle, shutdown and restricted mode prevent stale photo results from replacing newer UI state.

Native exception-enabled builds catch `std::bad_alloc` at repository boundaries, clear unsafe outputs and return `Unavailable`, invalidating cached metadata so a partial transaction is reloaded. The runtime also contains storage-worker exceptions. ESP-IDF configurations with C++ exceptions disabled cannot catch standard-library allocation failures this way. Bounded sizes reduce demand, but graceful recovery from every embedded allocation failure is **not** established; heap headroom and failure behavior require target measurements and potentially a different allocation strategy before physical qualification.

## Bounds and capacity

| Resource | Default software bound |
| --- | --- |
| Committed gallery entries | 64 |
| Compressed JPEG size | 2 MiB per file |
| Live-photo byte quota | 48 MiB |
| Physical transaction slots | 66 |
| Stream verification buffer | 4 KiB |
| Maximum read chunk | 64 KiB |
| Supported image dimensions | Each dimension ≤ 8,192; total ≤ 16,777,216 pixels |

The live quota does not represent detected flash capacity. It leaves conceptual transaction space relative to the proposed 64 MiB device, but filesystem overhead, erase geometry, endurance, bad/full storage behavior and the final partition must be qualified separately. Older-generation retained objects and a staged new object temporarily consume additional space. The host can report write errors even below the software quota if its real filesystem is full or inaccessible.

ID and generation exhaustion fail explicitly rather than wrapping. Limits can be reduced; requests exceeding the compiled maxima are rejected. The storage objects, metadata and read buffers are bounded, but this is not a measured ESP32-P4 peak-heap or stack report.

## JPEG validation scope

Import accepts structurally bounded 8-bit baseline or progressive JPEG containers with one or three components, bounded dimensions and well-formed marker/segment boundaries. It checks basic frame/scan structure, quantization/Huffman table segment bounds and an exact final EOI marker, rejecting truncated files, unsupported frame coding, oversized images and trailing data. Work is bounded by file size and at most 4,096 parsed segments.

Repository import validation is **structural validation, not entropy decoding**. Referenced quantization and DC/AC Huffman tables must exist when required by the scan, including progressive scan distinctions. Complete entropy consistency and successful pixel reconstruction are not guaranteed; a container that passes these checks is not proof that an arbitrary decoder will reconstruct every image. Storage deliberately accepts some progressive images that the separate baseline preview decoder cannot display. OCR, a sensor driver and physical image-quality qualification remain unavailable.

## Bounded software image preview

`firmware/components/media/include/pc/jpeg_preview.hpp` exposes `decode_jpeg_preview`. It consumes immutable JPEG bytes and returns native numeric RGB565 pixels with source dimensions. It has no dependency on the renderer, filesystem, camera or hardware JPEG accelerator. The storage worker verifies the stored object's CRC and structure before invoking the decoder; only successful output is published to the UI as an immutable shared image. Application copies share those pixels instead of copying a framebuffer.

The portable core comes from Espressif's official `esp_jpeg` component, pinned to commit `e853ea7317f92b33435efd6b13ab92677895c1ec`. ChaN's retained permissive source notice, Espressif's Apache 2.0 license, original checksums and local modifications are in `firmware/components/media/third_party/tjpgd/`. `jpeg_preview.cpp` includes the core once; do not separately compile `tjpgd.c`. No ROM implementation or target hardware acceleration is assumed.

The viewer supports a deliberately limited single-scan, 8-bit baseline subset: grayscale and common YCbCr 4:4:4, 4:2:2 or 4:2:0, canonical component/table assignments, explicit quantization/Huffman tables. Progressive, arithmetic, CMYK, multiscan and unsupported assignments report an explicit unsupported status, leaving the original file intact. Marker/table/dimension preflight runs before pixel allocation. Widened fixed-point arithmetic and checked DC/IDCT narrowing prevent signed overflow or wrapping from hostile coefficients. This hardening and a mutated-input corpus are not a formal security audit or proof that every malformed JPEG is rejected.

| Preview resource | Compiled limit/default |
| --- | --- |
| Maximum RGB565 output | 320 × 240, 153,600 bytes |
| Decoder work pool | Fixed 8,192 bytes, includes 1 KiB input buffer |
| Compressed input | 2 MiB |
| Source dimensions | Each ≤ 8,192 and total ≤ 16 Mi pixels |
| Default decode deadline | 2,000 ms, caller may lower it |
| Optional scheduler yield | Every 16 output MCU tiles |

Software scaling uses the decoder's bounded MCU buffer and an aspect-preserving final resample; no full-resolution source framebuffer is allocated. The verified compressed input is temporarily held separately, so the complete job can consume approximately 2 MiB input plus output/work memory and normal application/catalog state. An existing published preview can coexist briefly with a new worker result. These are allocation bounds, not measured embedded peak heap/stack usage.

The renderer now uses a clipped RGB565 blit with a1,284-byte boundary table on the UI stack. Regression tests compare every output pixel with the former per-cell rectangle path, including maximum preview dimensions, clipping and all three screen sizes. The same-process host drawing benchmark measured median1,279.85 µs for the former raster and117.55 µs for the blit (O1,three warm-ups,30 samples). This excludes JPEG decoding, frame-file delivery, DMA and physical display timing. Real ESP32 stack high-water marks remain unmeasured.

Cancellation and deadlines are checked in preflight, input and output callbacks. The optional pause hook must be bounded and nonthrowing; embedded integration can yield using its existing worker scheduler. Work is cooperative rather than unsafe thread termination. Every failure clears the returned image, so partial pixels are never presented. Errors distinguish unsupported encoding, invalid input, cancellation, timeout, unavailable memory and resource limits. Physical ESP32-P4 decode time and watchdog behavior remain to be measured.

`run_phase27_jpeg_tests()` checks actual RGB565 pixels against independent Pillow/libjpeg samples, grayscale/odd dimensions, scaling, all truncated prefixes of the tiny fixture, table references, oversized inputs, cancellation/timeouts, and deterministic mutated entropy/high-quantizer inputs. The isolated current decoder check passed **24 assertions under UBSan** on Windows using the existing Zig toolchain; the complete current-suite and cross-build outcomes belong in the consolidated validation report. Test fixtures are original software images and do not demonstrate a working camera.

## Host filesystem behavior and access boundary

`FilePhotoStore` uses a trusted application-configured local directory and fixed internal record names. It rejects symbolic links and, on Windows, reparse points/junctions detected along the selected directory path or at record/pending paths. It refuses nonregular records. A process-owned lock prevents two cooperating backends from opening the same repository for mutation; the OS releases the lock on process exit even if the lock file remains.

Writes commit the temporary file contents before atomic replacement. POSIX additionally syncs the directory; Windows uses `_commit` and write-through replacement. Windows directory durability does not have an identical portable directory-fsync contract. Simulated torn writes and real host restart tests do not prove survival of every physical power-loss event, storage controller cache or filesystem. Those claims require destructive power-cut testing on the actual medium.

Path checks and the repository lock are not a security sandbox against a privileged adversary concurrently changing filesystem objects. Keep the directory under the user's normal access controls. Restricted mode gates calculator runtime access and redacts UI metadata; it does not encrypt the host folder or prevent a developer/admin reading the underlying files with external tools. No cloud connection or network access is needed for local calculator or repository use.

## Reproduction and next hardware gate

From the existing repository root:

```powershell
python firmware/tools/phase27_validate.py native
python firmware/tools/phase27_validate.py acceptance
python firmware/tools/phase27_validate.py live
python firmware/tools/phase27_validate.py target
```

The repository regression entry is `run_phase27_media_tests()` in `firmware/tests/phase27_media_tests.cpp`; runtime/gallery tests use the same actual JPEG repository interface. Tests exercise real host files and restart, corruption, truncated JPEGs, capacity, interrupted object/catalog writes, lost acknowledgements, allocation faults where supported, exclusive ownership and symbolic-link refusal where the OS permits creating test links. Refer to the current continuation validation logs for actual counts rather than treating an earlier phase count as current.

The host CLI import/list/verify/export/delete workflow and launch commands are documented in the consolidated continuation handover. A host file export is not a USB-device driver. Before enabling a physical storage backend, verify the existing flash circuit against the actual module and its GPIO/power-domain/reset behavior, then qualify addressing, filesystem durability, wear behavior and safe export on identified ESP32-P4 hardware. Battery charging remains disabled.
