# pop!calc Rev1 — Manual PCB completion guide

This guide replaces further automatic schematic/PCB work. No placement, routing, copper or electrical changes were made to produce it. Rev1 remains **DESIGN IN PROGRESS**.

> **12 November 2026:** the board is routed, double-sided (J2 on B.Cu; D50 on F.Cu), uses the compact U4/L1 and U9/L2 power stages, and verifies at 0 DRC / 0 unconnected / 0 parity with 0 ERC. The camera Halls are on F.Cu at 270° and SW53 is at 92.30,30.84 mm. The 26 October starting point and the placement/routing steps below are historical. Use `schematic-closure-status.md` and `hardware/fabrication/rev1-20261112-battflip/RELEASE.md` for the current state; do not repeat the already-completed routing.

## 1. Open the right project and preserve the starting point

Open `hardware/popcalc.kicad_pro`, then its root schematic and `hardware/popcalc.kicad_pcb`. Use the unified board, not the historical split-board or Quilter alternatives. Keep the project-local symbol and footprint libraries available.

Before editing, save a dated recoverable copy of the KiCad project files and local libraries. With limited laptop space, store that backup on the SD card/offload drive. Do not reset the working tree.

### Current verified starting point — 26 October 2026

| Item | Current state |
|---|---|
| Schematic | 204 components; all 204 have assigned, loadable footprints and checked terminal mappings |
| PCB | 199 footprints; not yet updated for the latest schematic changes |
| Architecture | One unified board, four copper layers, nominal 1.6 mm thickness |
| Outline | Rectangle, 85 × 163.5 mm; X 55.3–140.3, Y 23.33–186.83 mm |
| Keys | SW1–SW49 positioned and locked; centres checked against the updated Fusion coordinates |
| Other existing footprints | 150 staged off-board and unlocked; their locations are not final |
| Routing | No tracks, vias or copper zones |
| Schematic ERC | Default and expanded: 0 errors, 133 `isolated_pin_label` warnings; six obsolete storage-port warnings resolved without changing component connectivity |
| PCB checks | 470 unconnected items; 24 schematic-parity findings; 6 manufacturing violations |

The six manufacturing violations are four USB connector hole-clearance findings and two TPS63070 copper-clearance findings. They are separate from the expected unrouted/parity findings. Assigned footprints and passing pin mapping do **not** establish electrical closure or physical fit.

Latest detailed evidence: `D:/popcalc-offload/schematic-layout-current-20261026/`.

## 2. Synchronise the schematic before arranging components

Use KiCad's **Update PCB from Schematic** command and inspect its proposed changes before accepting them. Preserve the existing key positions, orientations, locks and outline. Do not choose an option that indiscriminately replaces or deletes unrelated existing footprints.

The expected additions are:

| Reference | Purpose |
|---|---|
| J59 | External RF U.FL connection |

The update will also add the display/touch, camera-enable and motor circuits that are in the schematic but not yet on the board.

Also check these changes explicitly:

- JP3 must change from its old through-hole placeholder to `popcalc:Samtec_TSM-103-01-L-SH_1x03_P2.54mm_Horizontal`. If the update does not replace it, use the footprint-change tool for JP3 specifically.
- JP3 connections must remain **1 REG_3V3 / 2 SYS +3V3 / 3 BENCH_3V3**.
- The RF feed is now `/Processor/RF_ANT_50R`.
- Component part-number and passive metadata changes should carry through without changing unrelated connectivity.

After updating, expect 246 board components, subject to checking the update preview. Place added SMT parts on F.Cu, initially outside the outline. Inspect every remaining parity finding individually. Verify all 49 key centres stayed put, and that the board still has four layers and the same outline.

**Keep SMT assembly on one side.** Existing footprints are on F.Cu; the old JP3 placeholder is an exception that must be replaced before this requirement is met. Bottom copper routing does not require bottom-side components.

## 3. Resolve the layout gates before freezing the placement

You can arrange verified circuitry now, but do not finish the board around interfaces that are still missing.

| Area | What must be settled before final placement/routing |
|---|---|
| LCD | Final connector/contact orientation, mating-tail thickness and physical panel fit. The 3.0 V TFT rail and backlight boost are now drawn. |
| Camera | Waveshare 20869 15-pin module on J60; verify FFC contact orientation, rail behaviour, CSI capture and moving-flex endpoints. |
| Camera motor | INEED 26.45:1 motor, 3.0 V rail, DRV8837, J63 and TMAG5231 endpoints are drawn; loaded performance, coupling and mechanism fit remain open. |
| Battery | Actual protected-pack dimensions, harness, temperature sensing and clearance. The recorded 0.3 mm rear-wall conflict remains open. |
| Side power button | SW54 is integrated on GPIO36; physical plunger location and fit still need verification. GPIO48 is now the motor endstop input. |
| Power | Effective capacitor values under bias, final ordering codes, battery-sense MOSFET behaviour and load/thermal verification remain open. |
| Fabrication | Chosen four-layer stackup, impedance geometry, and approval or correction of the local clearance issues. |

In particular, **do not connect the LCD VCI directly to the present regulator output on the assumption that “3.3 V” is sufficient**: the documented regulator upper corner exceeds the panel's stated maximum. The proposed additional display-power parts have not been approved/integrated.

Keep placeholders/reserved regions clearly identified. Do not create invented connectors or route speculative DSI/CSI signals to make the board appear complete.

## 4. Finish mechanical placement first

Placement determines whether routing will be straightforward. Work from fixed physical interfaces inward:

1. Keep all 49 switches locked at their existing coordinates. The updated layout uses 11.5 mm scientific-row spacing and 13 mm number-row spacing; do not re-grid the keys.
2. Position J1 USB-C against the actual Fusion opening, including its height, plug access and mating direction. It is currently staged, not centred. Use the shared PCB/Fusion datum rather than assuming the centre of the 95 mm case is the PCB coordinate centre.
3. Check the processor module, antenna/coax connection, camera travel, display/flex region and battery envelope together in Fusion.
4. Establish real height restrictions for each board region. A component that fits beside the battery may not fit underneath it.
5. Reserve access for JP3, programming/debug connections and useful test points. Ensure the cartridge can be inserted and removed with cables attached or disconnected in a practical sequence.

Do not alter the outline or add camera cutouts until the mechanical interface is actually settled. Export updated PCB geometry for Fusion checks before committing to a dense layout.

## 5. Place the electrical groups

Use the schematic to keep each circuit together. Rotate parts to simplify their real connections rather than lining references up cosmetically.

- **TPS63070 group:** place the regulator, inductor, input/output capacitors and feedback network as a compact group following TI's layout guidance. Keep switching loops short, give power returns an intentional path and keep the feedback trace away from the switch node. Do not run sensitive signals through this group.
- **BQ24074 group:** group input bypassing, power-path/battery connections, programming parts and thermal copper provisions around the charger. Keep its heat away from the battery. Charging stays hardware-disabled with JP1 open.
- **USB group:** place the approved GCT USB4105-GF-A connector and associated protection/configuration parts together. Route the data path without unnecessary detours or stubs.
- **Processor group:** put each bypass capacitor close to the supply connection it serves; retain module keepouts and access to reset/boot/debug functions. Avoid recreating circuitry already inside the Waveshare module.
- **Photo flash:** group U401 and its bypass/pull components near a practical SPI escape from the module. Confirm the production netlist and power-state requirements before routing; do not substitute an older proposed GPIO mapping.
- **RF:** place J59 to permit a short, fabricator-defined 50-ohm feed and practical coax access. Preserve its footprint's no-conductor rule area. Verify the actual module RF-link population before use; the module's onboard socket cannot simply be assumed connected.
- **Exam mode:** software-only. J58/R84/R85/C47 were removed; D50 remains an MCU-driven indicator. GPIO52 is now a no-connect.
- **Keyboard:** use the fixed switch positions as anchors. Arrange the remaining matrix parts to give short local switch/diode connections and orderly row/column routes without blocking higher-speed escape corridors.

Before routing, inspect ratsnests one group at a time. Move unfixed components until crossings and long connections are reduced. Lock genuinely fixed interfaces only after checking them mechanically.

## 6. Set the stackup and rules before critical routing

Retain the approved preliminary arrangement:

| Layer | Intended use |
|---|---|
| F.Cu | Components, critical signals and local connections |
| In1.Cu | Continuous ground reference |
| In2.Cu | Power distribution and suitable low-speed connections |
| B.Cu | Keyboard and supplementary signal routing |

The native stack is now the JLCPCB 4-layer 1.0 mm JLC3313 allocation: 0.035 mm outer copper, 0.0994 mm 3313 prepreg, 0.0152 mm inner copper, 0.70 mm core, 0.035 mm bottom copper. That is 0.9992 mm copper/dielectric and 1.0192 mm including the KiCad mask entries. Confirm the current JLCPCB order code, pressed thickness/tolerance and finish, and recheck connector heights, cartridge clearance and Fusion fit because the board is now 0.6 mm thinner than the previous 1.6 mm assumption. Have the fabricator calculate/confirm controlled-impedance geometry; do not copy arbitrary widths or assume four layers automatically provide correct impedance.

Keep a continuous reference under high-speed routes. Avoid plane splits and voids beneath them; provide appropriate nearby ground return vias at layer transitions. Keep differential-pair paths together and use the interface's actual skew/length requirements rather than matching every signal to an invented target. Calculate power widths from expected current and acceptable temperature rise.

Two existing problems require explicit resolution:

- **TPS63070:** its manufacturer-derived footprint has 0.15 mm copper gaps against the project's 0.20 mm global clearance. Obtain fabricator approval before applying a narrowly scoped exception. Do not globally lower clearance or distort the IC lands to silence DRC.
- **J1 USB-C:** four hole-clearance checks report approximately 0.1944 mm against a 0.25 mm requirement. Review the exact footprint, manufacturing interpretation and fabricator capability. Do not suppress the findings without an accepted disposition.

## 7. Route in a deliberate order

Plan all important escape paths before committing to a routing order. A practical sequence is:

1. Route the converter's critical local power loops and establish its ground-return geometry.
2. Reserve/route verified high-speed paths and RF using the agreed stackup and constraints. Leave unqualified LCD/camera endpoints open.
3. Route USB, external flash and processor control/debug connections.
4. Route power distribution using the verified current requirements.
5. Complete keyboard rows/columns, low-speed controls and test points.
6. Add ground/power zones deliberately, refill them and inspect actual connectivity and return paths.

Do not enlarge the switch-node copper unnecessarily, route high-speed signals across reference interruptions, or let motor currents share narrow sensitive-signal return paths. Avoid gratuitous vias, but use them where they improve a controlled return path or eliminate a poor route.

After each group, run DRC and inspect the affected nets. Zones are not a substitute for verifying that pads and return paths are genuinely connected. Remove unintended isolated copper and inspect thermal reliefs and narrow necks.

## 8. Check the completed board before ordering

Use this as a release gate, not just a final error-count exercise:

- Re-run schematic ERC; explain the remaining 133 isolated-label warnings rather than treating zero errors as proof of completeness. All 139 original records have been traced: six obsolete storage-port warnings resolved, with 19 unfinished signals still represented by 133 label warnings.
- Re-run schematic/PCB parity and resolve unintended differences.
- Verify every connector's pin numbering, mating orientation and actual part footprint.
- Resolve manufacturing violations; document any approved local exceptions.
- Check all remaining unconnected items individually. Intentional omissions must be explicit, not hidden by exclusions.
- Refill and inspect copper zones, power returns, high-speed reference continuity, antenna keepouts and exposed-pad thermal connections.
- Check solder-mask geometry, silkscreen polarity/pin-one markings, board-edge clearances and assembly access.
- Confirm one-side SMT assembly, including the JP3 replacement. Label JP3 REG / SYS / BENCH clearly.
- Export PCB STEP and check real component heights, USB alignment, battery clearance, camera travel and cartridge insertion in Fusion.
- Reconcile the BOM's exact ordering codes and lifecycle notes before purchasing. Current reference codes are not all purchase-ready.
- Inspect fabrication previews, drill files, assembly outputs and the final schematic against one another before releasing anything.

JP3 takes **one shunt only**: pins 1–2 for regulator power **or** 2–3 for bench power. Change it only with all sources off; never bridge both selections. This does not authorise fitting JP1 or enabling charging.

Do not order a populated board while the display/camera/motor/power decisions remain unresolved. Completing the layout will still leave physical power, thermal, signal-integrity, battery and mechanical qualification to perform.

## Recommended first session

Back up the project, synchronise the five new components and JP3 footprint, verify the locked keys, then position USB and the major mechanical envelopes. Group the power and processor circuitry next. Stop before routing an interface whose connector, supply or actual mechanical endpoint is still undecided.
