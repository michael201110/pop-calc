# Phase23D external flash diagnostic

Standalone ESP-IDF6.1.0 project, separate from the production calculator. Built only; never flashed or run on hardware here. No filesystem, NVS, battery charging, display or wireless functionality. Startup prints CPU/revision, read-only JTAG fields, raw strap register and reset/wake bitmap. No external SPI GPIO is configured before operator fixture attestation.

Build from repository root:

```powershell
python firmware/diagnostics/flash23d/build.py rev3
python firmware/diagnostics/flash23d/build.py legacy
```

These scripts compile only and never open a device. Choose profile AFTER identifying actual module/silicon. With a separately configured ESP-IDF6.1 shell, change to this directory and run:

```powershell
idf.py -B build-rev3 -D SDKCONFIG=build-rev3/sdkconfig -D "SDKCONFIG_DEFAULTS=sdkconfig.defaults;sdkconfig.rev3" -D IDF_TARGET=esp32p4 build
```

For legacy substitute `build-legacy` and `sdkconfig.legacy`. Build artifacts/logs remain separate per profile. This project uses a default factory partition table, NOT the calculator partition layout. Before any separately authorised flash operation, identify a spare development module, back up its16MiB boot contents/configuration and review generated flash arguments and module boot-flash mode/frequency. No programming is done automatically.

Console is USB Serial/JTAG: GPIO24/25, module pads50 D-/51 D+, NOT dedicated HS pair48/49. Use an appropriate documented carrier/USB port. USB eFuse restrictions may prevent this console. No guessed UART pins or custom-board USB-switch control are provided.

| Command | Action |
|---|---|
| `info` | CPU/revision, reset/wake, raw strap register and read-only JTAG eFuses |
| `fixture VERIFIED-3V3` | Operator attestation of inspected test fixture; does NOT measure or energise power |
| `attach` | Set CS HIGH before enabling output; CLK/MOSI LOW;34 input/pulls disabled. Probe9F/05/35/15/5A; require IM EF7020 with QE0 or IQ EF4020 with QE1, matching raw and driver IDs, valid SFDP, BUSY0/ADS0/ADP0. Then attach separate SPI2 FASTRD20MHz/input-delay7ns, require64MiB and dump four GPIO configurations |
| `scan` | Two bounded read-only64MiB sweeps,4KiB reads, per16MiB FNV32 comparison and wall times including hashing/yields |
| `scratch SACRIFICIAL-CHIP` | Refuse if any designated sector is nonblank. Erase/program20 fixed sectors, verify all address-dependent patterns simultaneously, erase/check FF on success |
| `detach` | Remove flash/free SPI2, restore CS HIGH and idle outputs; no supply switching |
| `light-sleep` / `deep-sleep` | Quiesce/detach,2s timer wake. Deep wake returns to identity-only boot and resets fixture attestation; re-attest/attach/scan manually |
| `restart` | Orderly software restart after detach; NOT equivalent to hardware EN reset or watchdog fault |

No globalB7, flash reset, status/OTP or eFuse write commands are issued by this app. Raw flash status probes precede ESP-IDF device initialisation. Factory/default ADP0 expected. Bus errors, unexpected part/configuration, allocation failure or mismatches are reported; failed scan/scratch disallows further access until attach. Watchdogs remain configured and loops yield. No unsafe task termination. USB can reconnect across sleep/reset: save logs externally.

Scratch whitelist in `main/policy.hpp`: base, address bits12..25,16/32/48MiB window ends,48MiB start, final sector;20 sectors/80KiB total. Helpers prohibit arbitrary offsets and cross-sector writes. Patterns vary within each page/sector. An aliased decoder can still redirect logical scratch writes: use a SACRIFICIAL CHIP or a verified full-chip external backup, never live files. No formatting/whole-chip erase/automatic recovery. Failure or power cuts can leave nonblank scratch; future refusal is intentional. Manually export/review before recovery.

Uniform/erased full-range reads alone cannot prove alias freedom. Scratch tests exercise the listed address bits and boundaries, not every possible memory defect. The host policy test covers range/overflow/whitelist,8 JTAG combinations, positive64MiB model and negative16/32MiB wrapping models; it does not execute SPI. Hardware timing numbers exist only when the app runs on a device. `SOFT_DIS_JTAG` is reported separately; security/HMAC may further restrict access.

See physical procedure (archive reference `../../../hardware/docs/phase23d-flash-bringup.md`). No actual flash, voltage, reset or sleep measurement has occurred.
