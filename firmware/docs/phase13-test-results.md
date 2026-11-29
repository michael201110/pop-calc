# Phase 13 executed validation

20 October 2026. Final native/UBSan/CMake/CTest and process-level tests executed in the existing Windows laptop project. Evidence under firmware/validation/phase13; command JSON includes argv, UTC time, elapsed time and return code.

| Check | Result |
| --- | --- |
| Baseline native / UBSan | 581 / 581 assertions PASS |
| Baseline old native HTTP/UI | 68 + 24 + 66 PASS |
| Final native | 845 assertions PASS, preserving all 581 original checks |
| Final UBSan | 845 assertions PASS, no recover-on-error |
| Final CMake / CTest | build PASS / 1 of 1 suite PASS |
| Final inherited HTTP/UI | 68 + 24 + 66 = 158 checks PASS |
| Independent Fraction/analytic references | 65 PASS |
| Process acceptance | 39 checks PASS, 13 deterministic PNG captures |
| Isolated host resolutions/preferences | 15 checks PASS against Phase 13 binary |
| Keymap consistency | all 49 compiled/documented assignments PASS |
| Host performance | 6 workloads, 3 warmups + 30 samples each |
| ESP32-P4 rev3 / legacy | build/link PASS; no flashing/device execution |
| AddressSanitizer | ATTEMPTED, unavailable: Zig Windows linker lacks __asan runtime symbols |
| Hardware preservation | 64 native CAD hashes and approved key hash unchanged |

Native coverage includes scanner-level ALPHA, A-F workflows, exact rational/radical variables, transactional/corrupt/truncated/version/size/write-failure persistence, repeated full history, bounded worker queue, queued physical-key cancellation, active quadrature cancellation checkpoints, stale completion discard, subsequent work, matrix forms/operands, equation coefficient forms/real-root storage, and per-pixel incremental/full comparison including focus/cell/field navigation at all resolutions.

The process suite exercises real threads and native stdin/scanner/renderer/file stores. Its AC test accepts cancellation state even when a bounded operation finishes before AC arrives; deterministic active-algorithm checks are native tests, not a claim that a particular host timing always interrupts mid-algorithm. Forced process termination after Save and corrupt-file recovery do not simulate an electrical flash failure. UBSan is not ASan, TSan or a leak checker. Native screen comparison does not prove all typography or physical display timing. No browser automation, NVS power-loss test, target execution, battery/charging/PCB testing or new ERC/DRC was performed.

Reproduce:

```powershell
python firmware/tools/phase13_validate.py native
python firmware/tools/phase13_validate.py acceptance
python firmware/tools/keymap.py --check
python firmware/tools/phase13_validate.py target
# Requires a running preview; configure POPCALC_PREVIEW_URL for a non-default port:
python firmware/tools/phase13_validate.py live
```

The asan mode preserves the actual unsuccessful attempt. Do not describe it as passed. Native rendering equivalence takes several seconds and is stronger than a screenshot-only check. Raw target compiler logs include SDK configuration/deprecation notices; source warnings found during development were fixed rather than suppressed.
