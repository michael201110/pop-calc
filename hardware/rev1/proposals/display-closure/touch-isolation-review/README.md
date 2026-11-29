# GT911 touch bus isolation review

This directory contains an isolated native KiCad schematic for the proposed TMUX1511PWR pass switch and TPS3839K33DBZR panel-rail supervisor. It is a bounded engineering review candidate only; the production schematic, PCB, BOM and connector remain unchanged.

## Candidate topology

- U801 is a four-channel bidirectional TMUX1511PW switch. TI pin numbers and functions follow the [TMUX1511 Rev B datasheet, Figure 4-1 and Table 4-1](https://www.ti.com/lit/ds/symlink/tmux1511.pdf).
- U802 is a TPS3839K33DBZ supervisor monitoring the panel `CTP_VDD` boundary. Pins follow the [TPS383x Rev D datasheet, SOT-23 pin table](https://www.ti.com/lit/ds/symlink/tps3839.pdf). Its active-low push-pull RESET drives all four switch selects, with R801 providing a 100 kΩ enable pull-down.
- X801 is a clearly marked nonphysical host/panel boundary for the eight pass-switch signals and the monitored `CTP_VDD` rail. Its nine endpoints are not production connector pins.
- The candidate uses +3V3 for the switch and a local 100 nF decoupler. This screen does not establish rail sequencing or host/panel voltage compatibility.

## Electrical limitation

TMUX1511 is a passive switch, not a level translator. When enabled, it conductively joins each host signal to its panel counterpart. The existing host shared-bus pull-ups are on +3V3. An existing unmeasured host upper planning screen of 3.5055 V exceeds the panel 3.108 V low screen by 0.3975 V. Exact GT911/panel absolute-maximum limits, logic thresholds, pull-up values, current paths and the supplied panel revision are not verified. Enabled-state overvoltage or contention therefore remains unresolved. Do not connect or enable the panel from this proposal.

The [Goodix GT911 Rev.09 data sheet](https://files.waveshare.com/wiki/common/GT911_EN_Datasheet.pdf), Tables 10.1, 10.2 and 10.4, specifies a 3.47 V absolute maximum for digital I/O, a 1.8–3.3 V recommended VDDIO range and a VIH minimum of 0.75 × VDDIO. Its VDDIO pin can be left floating for 1.8 V or connected to AVDD. The existing **unmeasured** 3.5055 V host planning screen exceeds that 3.47 V absolute maximum, so it cannot justify a direct enabled connection. HOTHMI's panel-level GT911 VDDIO wiring is not established: do not assume either mode. HOTHMI's reference permits optional 2–4.7 kΩ touch bus pull-ups, and says to omit them when the motherboard has pull-ups. Actual panel stuffing is also unconfirmed; in particular, a TCA980x B side cannot have an external pull-up, so it is not a drop-in solution without verifying that condition.

A possible replacement for the I²C channels is a [TCA980x](https://www.ti.com/lit/ds/symlink/tca9803.pdf) with its A side on the existing camera buffer's host B-side bus and its B supply tracking the **actual** GT911 VDDIO. This would require confirming that VDDIO is available or tied to the panel supply and that no prohibited external B-side pull-ups are fitted. An arbitrarily fixed 2.7 V B-side is not an acceptable way to cover both unknown modes: Goodix's recommended high-input maximum is VDDIO + 0.3 V, so 2.7 V exceeds that limit in its 1.8 V mode. INT and reset would still need separate, appropriately powered direction-controlled interfaces. This is a conditional topology to investigate, not an implemented or qualified replacement.

The TPS3839 K33 threshold has a 2.93 V nominal falling value and 2.857–2.974 V limits at 25 °C; the 200 ms delay is typical. The 2.7 V target panel low supply may keep the switch off. This is a fail-off candidate, not proof of availability or temperature/ramp behavior. TMUX1511 powered-off signal isolation is specified through 3.6 V; the 3.5055 V planning screen leaves 94.5 mV and is unmeasured. It does not establish enabled-state safety or transient margin.

The 100 kΩ common enable pull-down does not by itself prove the switches remain off when the supervisor output is undefined below its 0.6 V valid-output range. TI specifies up to ±2 µA input current per select at the stated 0 V test condition. A deliberately conservative hypothetical sum of four 2 µA source currents through 100 kΩ is 0.8 V, above the 0.45 V maximum input-low level; this is not a measured voltage or a valid complete intermediate-voltage leakage model. Analyze the full powered/partial-powered behavior and supervisor loading before asserting fail-off or changing the resistor.

## Validation

From the repository root, run:

```powershell
python hardware/tools/build_touch_isolation_review.py
```

The generator rebuilds this isolated schematic and records evidence under `D:/popcalc-offload/touch-isolation-20261026/`. It exports a KiCad native netlist and asserts component pin/net memberships, loads the stock TSSOP-14 and SOT-23 footprints with KiCad's native Python API and checks pad numbers, runs default ERC and expanded ERC, and exports a rendered sheet. Production schematic, PCB and BOM hashes are guarded and unchanged.

These are schematic/netlist checks, not electrical closure or physical tests. Exact panel mapping, GT911 limits, host and panel pull-ups, I/O compatibility, panel rail source and ramp, GPIO assignment, bus capacitance/rise time, ESD and layout remain open.
