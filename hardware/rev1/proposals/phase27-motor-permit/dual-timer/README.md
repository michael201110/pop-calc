# Dual-timer open-RSET comparison — unapproved isolated circuit

This is a separate editable KiCad alternative to the parent study, preserving that earlier circuit and its known failure. **No production integration, hardware selection, PCB changes or physical testing.** It is not a complete motor safety circuit or a fabrication package.

The parent LTC6993-1 circuit can hold a pulse indefinitely if its RSET opens. This alternative adds a second exact **LTC6993IS6-1#TRMPBF**, with its own100kΩ SET resistor and1MΩ/887kΩ DIV network, then combines the two windows using a candidate **SN74LVC1G08DBVR**. `WINDOW_H = WINDOW_A_H AND WINDOW_B_H` feeds both the existing output gate and falling-window timeout latch. One frozen-HIGH timer cannot defeat a healthy other timer in the ideal model. A stuck-LOW timer inhibits motion. Separate SET/DIV nets are electrically checked in the actual exported netlist; do not join them to save parts.

The model only covers the stated fault abstraction. It does **not** make the circuit generally single-fault tolerant: the common AND gate stuck HIGH, both timing resistors open, inappropriate supply behaviour, latch/output/driver faults or a failed external safety source can still invalidate a stop. Both-open and gate-stuck-HIGH counterexamples are tested and explicitly remain unsafe. Passing their regression tests means the limitation is reproduced, not that those faults are tolerated.

| Comparison | Parent | This isolated alternative |
| --- | ---: | ---: |
| Physical ICs | 5 | 7 |
| Physical candidate parts including passives | 16 | 23 |
| Independent timing networks | 1 | 2 |
| One timing resistor opens / window freezes HIGH | Can enable indefinitely | Healthy timer bounds permit in the ideal model |
| Shared logic/rail single faults | Not tolerated | Still not generally tolerated |
| Clear/restart during an active window | Not supported by timer | Still not supported by either timer |

Both timers use the parent's nominal4.194304s pulse. The retained initial1% resistor and full-temperature3% timer screen gives4.02779–4.36334s for each healthy timer, excluding TCR/aging, startup/propagation/rail effects. With one failed-HIGH timer the remaining healthy timer sets the bound. This is **not an approved safe motor duration or pinch-force limit**. Healthy dual operation ends at the first expiry. Cancellation directly removes output permit, but the timers continue; an early re-arm only receives the remaining overlapping time, rather than a fresh full budget. A later complete design must enforce an appropriate reset/re-arm policy. No supervisor, endpoint, obstruction or force sensor is supplied here.

The block still needs a qualified clean3.3V `ARM_3V3`, `SAFETY_OK_FAST` and logic rail. Its output is a proposed replacement for the direct driver-STBY request, not a parallel bypass. No GPIO or power rail is assigned. Input transition, logic-threshold/load/fan-out, reset/recovery, partial-power, startup and propagation behaviour require detailed validation. The additional timer raises rail loading; include it in the actual module-domain current/capacitance budget before any adoption. All23 footprints and exact passive MPNs remain unassigned. IC height, solder, placement, sourcing, price and field reliability are unqualified.

Primary documentation: [ADI LTC6993 RevF](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC6993-6993-1-6993-2-6993-3-6993-4.pdf), printed page10 SET behaviour and S6 pin mapping; [TI SN74LVC1G08 RevAA](https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf), printed page3 DBV pin map and page5 operating conditions. Existing latch/OR/inverter/output-gate evidence remains in the parent study. The TI DBV mapping here is1=A,2=B,3=GND,4=Y,5=VCC; no footprint is implied by a correct symbol.

An independent review briefly considered TPS3431 as a potentially smaller resettable-watchdog alternative. Its documented fixed1.6s watchdog does not meet the existing nominal3s travel study. Adjustable timing and EN/WDI/reset semantics need a separate substantiated analysis before any circuit choice. It was **not** added as another design or recommended as a drop-in replacement. Do not multiply unverified candidate architectures.

Reproduce from the existing repository:

```powershell
python hardware/tools/phase27_dual_timer_review.py
python hardware/tools/phase27_dual_timer_test.py
python hardware/tools/phase27_verify_j1.py
```

The generator exports the native netlist/ERC/SVG, checks41 connected IC terminals and independent SET/DIV nets, then executes13 ideal discrete-event tests with10 rejected wiring mutations and two retained unsafe counterexamples. The first native run exposed a library-table type-detection problem, corrected through standard KiCad table formatting; initial ERC/command evidence is preserved under `evidence/failed-initial-library-detection/`. No ERC category was disabled and no exclusion was introduced. The actual sheet render is stored at `D:/popcalc-offload/phase27-dual-timer/review-render.png` to conserve laptop storage.

Before a physical logic-load fixture, review whether the added complexity is preferable to a smaller suitably documented alternative. Obtain approval for exact architecture/parts, verify native lands, rail/reset and safe-time policy, and instrument timing under fault injection. Use a logic load first. Never energise the motor or unqualified charger automatically. This alternative alone does not close the motor safety gate.
